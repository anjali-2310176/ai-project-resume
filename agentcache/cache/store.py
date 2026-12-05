"""SQLite storage for cache entries.

SQLite is used because it ships with Python, needs no server, and keeps the
whole cache in one file that can be deleted to reset an experiment.

Vectors are stored as raw bytes (a BLOB). SQLite has no array type, so the
NumPy array is converted with .tobytes() on the way in and np.frombuffer() on
the way out. The dimension is fixed, so no shape needs storing.
"""

import sqlite3
import time
from dataclasses import dataclass

import numpy as np

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    prompt_hash   TEXT NOT NULL UNIQUE,
    prompt        TEXT NOT NULL,
    response      TEXT NOT NULL,
    embedding     BLOB NOT NULL,
    context_hash  TEXT NOT NULL DEFAULT '',
    created_at    REAL NOT NULL,
    last_used_at  REAL NOT NULL,
    hit_count     INTEGER NOT NULL DEFAULT 0
);
-- The exact-match path looks up by hash, so that column needs an index.
CREATE INDEX IF NOT EXISTS idx_prompt_hash ON entries(prompt_hash);
"""


@dataclass
class Entry:
    id: int
    prompt: str
    response: str
    created_at: float


class CacheStore:
    def __init__(self, path: str = "cache.db", dim: int = 512) -> None:
        self.path = path
        self.dim = dim
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        # Older cache files predate context_hash. Add it rather than crash.
        columns = {r["name"] for r in self.conn.execute("PRAGMA table_info(entries)")}
        if "context_hash" not in columns:
            self.conn.execute("ALTER TABLE entries ADD COLUMN context_hash TEXT NOT NULL DEFAULT ''")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_context_hash ON entries(context_hash)")
        self.conn.commit()

    def get_by_hash(self, prompt_hash: str) -> Entry | None:
        row = self.conn.execute(
            "SELECT id, prompt, response, created_at FROM entries WHERE prompt_hash = ?",
            (prompt_hash,),
        ).fetchone()
        return Entry(row["id"], row["prompt"], row["response"], row["created_at"]) if row else None

    def load_vectors(self, context_hash: str = "") -> tuple[np.ndarray, list[int]]:
        """Stored vectors that share this context, as one matrix, plus row ids.

        Only entries whose agent history is identical are candidates. Without
        this filter, two transcripts that differ in one tool result (an error
        versus the right answer) embed almost identically and get confused.

        Loading everything looks wasteful but is not at this scale: a few
        thousand rows of 512 floats is a handful of megabytes, and one matrix
        multiply over it takes about two milliseconds.
        """
        rows = self.conn.execute(
            "SELECT id, embedding FROM entries WHERE context_hash = ?", (context_hash,)
        ).fetchall()
        if not rows:
            return np.zeros((0, self.dim), dtype=np.float32), []
        matrix = np.vstack([np.frombuffer(r["embedding"], dtype=np.float32) for r in rows])
        return matrix, [r["id"] for r in rows]

    def get(self, entry_id: int) -> Entry | None:
        row = self.conn.execute(
            "SELECT id, prompt, response, created_at FROM entries WHERE id = ?", (entry_id,)
        ).fetchone()
        return Entry(row["id"], row["prompt"], row["response"], row["created_at"]) if row else None

    def add(
        self,
        prompt_hash: str,
        prompt: str,
        response: str,
        embedding: np.ndarray,
        context_hash: str = "",
    ) -> None:
        now = time.time()
        self.conn.execute(
            "INSERT OR REPLACE INTO entries "
            "(prompt_hash, prompt, response, embedding, context_hash, "
            "created_at, last_used_at, hit_count) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
            (
                prompt_hash,
                prompt,
                response,
                embedding.astype(np.float32).tobytes(),
                context_hash,
                now,
                now,
            ),
        )
        self.conn.commit()

    def touch(self, entry_id: int) -> None:
        """Record a hit. last_used_at drives LRU eviction."""
        self.conn.execute(
            "UPDATE entries SET hit_count = hit_count + 1, last_used_at = ? WHERE id = ?",
            (time.time(), entry_id),
        )
        self.conn.commit()

    def delete(self, entry_id: int) -> None:
        self.conn.execute("DELETE FROM entries WHERE id = ?", (entry_id,))
        self.conn.commit()

    def evict_lru(self, max_entries: int) -> int:
        """Drop the least recently used rows once the cache is over size.

        Without this the cache grows forever: the disk fills and the search
        matrix gets slower on every lookup.
        """
        count = self.conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
        if count <= max_entries:
            return 0
        removed = count - max_entries
        self.conn.execute(
            "DELETE FROM entries WHERE id IN "
            "(SELECT id FROM entries ORDER BY last_used_at ASC LIMIT ?)",
            (removed,),
        )
        self.conn.commit()
        return removed

    def count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0]

    def close(self) -> None:
        self.conn.close()
