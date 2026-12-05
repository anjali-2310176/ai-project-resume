"""Cache tests.

Both the LLM and the embedder are faked, so these run instantly and give the
same answer every time. A real embedder would make the tests slow and would
test the model rather than the cache logic.
"""

import time
from dataclasses import dataclass

import numpy as np
import pytest

from agentcache.cache.semantic_cache import CachedLLM
from agentcache.cache.store import CacheStore


@dataclass
class FakeReply:
    text: str
    prompt_tokens: int = 100
    completion_tokens: int = 20
    latency_ms: float = 800.0


class FakeLLM:
    def __init__(self) -> None:
        self.calls = 0

    def complete(self, prompt, system=None, temperature=0.0):
        self.calls += 1
        return FakeReply(text=f"answer-{self.calls}")


class FakeEmbedder:
    """Returns a fixed vector per text, so similarity is fully controlled."""

    dim = 3

    def __init__(self, vectors: dict[str, list[float]]) -> None:
        self.vectors = vectors

    def encode_one(self, text: str) -> np.ndarray:
        raw = np.array(self.vectors.get(text, [1.0, 0.0, 0.0]), dtype=np.float32)
        return raw / np.linalg.norm(raw)

    def encode(self, texts):
        return np.vstack([self.encode_one(t) for t in texts])


@pytest.fixture
def store(tmp_path):
    s = CacheStore(path=str(tmp_path / "test.db"), dim=3)
    yield s
    s.close()


def make_cache(store, vectors, **kwargs):
    return CachedLLM(FakeLLM(), store=store, embedder=FakeEmbedder(vectors), **kwargs)


def test_first_call_is_a_miss_and_calls_the_llm(store):
    cache = make_cache(store, {"hello": [1, 0, 0]})
    reply = cache.complete("hello")

    assert reply.text == "answer-1"
    assert cache.misses == 1
    assert cache.hits == 0


def test_identical_prompt_is_an_exact_hit(store):
    cache = make_cache(store, {"hello": [1, 0, 0]})
    cache.complete("hello")
    reply = cache.complete("hello")

    assert reply.text == "answer-1"          # the first answer, replayed
    assert cache.llm.calls == 1              # the API was not called again
    assert cache.exact_hits == 1


def test_a_hit_reports_zero_tokens(store):
    """This is how the saving shows up in the benchmark: a hit costs nothing
    at the API, so it contributes no tokens."""
    cache = make_cache(store, {"hello": [1, 0, 0]})
    cache.complete("hello")
    reply = cache.complete("hello")

    assert reply.prompt_tokens == 0
    assert reply.completion_tokens == 0


def test_similar_prompt_above_threshold_is_a_semantic_hit(store):
    vectors = {"what is a cache": [1.0, 0.0, 0.0], "explain caches": [0.95, 0.31, 0.0]}
    cache = make_cache(store, vectors, threshold=0.80)

    cache.complete("what is a cache")
    reply = cache.complete("explain caches")

    assert reply.text == "answer-1"
    assert cache.semantic_hits == 1
    assert cache.llm.calls == 1


def test_different_prompt_below_threshold_is_a_miss(store):
    vectors = {"what is a cache": [1.0, 0.0, 0.0], "who made python": [0.0, 1.0, 0.0]}
    cache = make_cache(store, vectors, threshold=0.80)

    cache.complete("what is a cache")
    reply = cache.complete("who made python")

    assert reply.text == "answer-2"
    assert cache.misses == 2
    assert cache.llm.calls == 2


def test_threshold_controls_the_tradeoff(store):
    """The same pair is a hit at a loose threshold and a miss at a strict one.
    This is the precision/recall knob the project is built around."""
    vectors = {"a": [1.0, 0.0, 0.0], "b": [0.9, 0.436, 0.0]}  # cosine ~= 0.9

    loose = make_cache(store, vectors, threshold=0.85)
    loose.complete("a")
    loose.complete("b")
    assert loose.semantic_hits == 1

    store.conn.execute("DELETE FROM entries")
    strict = make_cache(store, vectors, threshold=0.95)
    strict.complete("a")
    strict.complete("b")
    assert strict.semantic_hits == 0


def test_expired_entry_is_not_served(store):
    cache = make_cache(store, {"hello": [1, 0, 0]}, ttl_seconds=0.05)
    cache.complete("hello")
    time.sleep(0.1)
    reply = cache.complete("hello")

    assert reply.text == "answer-2"   # a fresh call, not the stale entry
    assert cache.llm.calls == 2


def test_lru_eviction_keeps_the_cache_bounded(store):
    vectors = {f"q{i}": [1.0, float(i), 0.0] for i in range(5)}
    cache = make_cache(store, vectors, threshold=0.99, max_entries=3)

    for i in range(5):
        cache.complete(f"q{i}")

    assert store.count() == 3


def test_disabled_cache_passes_everything_through(store):
    """The A/B benchmark depends on this: the same code path with the cache off."""
    cache = make_cache(store, {"hello": [1, 0, 0]}, enabled=False)
    cache.complete("hello")
    cache.complete("hello")

    assert cache.llm.calls == 2
    assert cache.hits == 0


def test_broken_cache_still_answers(store, monkeypatch):
    """Graceful degradation: the cache is an optimisation, not a dependency."""
    cache = make_cache(store, {"hello": [1, 0, 0]})

    def explode(*args, **kwargs):
        raise RuntimeError("database is on fire")

    monkeypatch.setattr(cache.store, "get_by_hash", explode)
    reply = cache.complete("hello")

    assert reply.text == "answer-1"   # the request still succeeded


def test_stats_report_the_headline_numbers(store):
    cache = make_cache(store, {"hello": [1, 0, 0]})
    cache.complete("hello")
    cache.complete("hello")

    stats = cache.stats()
    assert stats["cache_hit_rate_pct"] == 50.0
    assert stats["cache_entries"] == 1


# --- Regression tests for the bug found in the first cached benchmark run ---
# The cache embedded the whole agent transcript. Two transcripts that differed
# only in one tool result embedded almost identically, so the agent was served
# the reply meant for the other one and looped until the step limit.


def test_different_tool_result_is_never_a_semantic_hit(store):
    task = "Task: What is 2 to the power of 10?"
    error_step = task + "\nAction: calculator\nObservation: Error: '^' not supported\n"
    good_step = task + "\nAction: calculator\nObservation: 1024\n"
    # Same question, so the question embeds identically in both prompts.
    cache = make_cache(store, {}, threshold=0.80)

    cache.complete(error_step)
    reply = cache.complete(good_step)

    assert reply.text == "answer-2"
    assert cache.semantic_hits == 0
    assert cache.llm.calls == 2


def test_paraphrased_task_with_same_history_is_a_semantic_hit(store):
    history = "\nAction: calculator\nObservation: 84\n"
    vectors = {
        "Task: What is 12 * (3 + 4)?": [1.0, 0.0, 0.0],
        "Task: Calculate 12 times the sum of 3 and 4.": [0.95, 0.31, 0.0],
    }
    cache = make_cache(store, vectors, threshold=0.80)

    cache.complete("Task: What is 12 * (3 + 4)?" + history)
    reply = cache.complete("Task: Calculate 12 times the sum of 3 and 4." + history)

    assert reply.text == "answer-1"
    assert cache.semantic_hits == 1


def test_old_cache_file_without_context_column_still_opens(tmp_path):
    import sqlite3

    path = str(tmp_path / "old.db")
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE entries (id INTEGER PRIMARY KEY, prompt_hash TEXT UNIQUE, "
        "prompt TEXT, response TEXT, embedding BLOB, created_at REAL, "
        "last_used_at REAL, hit_count INTEGER DEFAULT 0)"
    )
    conn.commit()
    conn.close()

    s = CacheStore(path=path, dim=3)
    matrix, ids = s.load_vectors("anything")
    assert ids == []
    s.close()
