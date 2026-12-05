"""The cache itself: wraps an LLM client and serves near-duplicate prompts.

It exposes the same .complete() method as LLMClient, so the agent cannot tell
the difference and needs no changes. That is the whole reason the agent takes
its LLM as a constructor argument.
"""

import hashlib
import time

import numpy as np

from agentcache.cache.embedder import get_embedder
from agentcache.cache.store import CacheStore
from agentcache.llm_client import LLMResponse

# Chosen by measurement, not intuition. See docs/architecture.md section 9
# and scripts/threshold_sweep.py.
DEFAULT_EMBEDDER = "transformer"
DEFAULT_THRESHOLD = 0.90
DEFAULT_TTL_SECONDS = 24 * 60 * 60
DEFAULT_MAX_ENTRIES = 5000


class CachedLLM:
    """A drop-in replacement for LLMClient that checks the cache first."""

    def __init__(
        self,
        llm,
        store: CacheStore | None = None,
        embedder=None,
        threshold: float = DEFAULT_THRESHOLD,
        ttl_seconds: float = DEFAULT_TTL_SECONDS,
        max_entries: int = DEFAULT_MAX_ENTRIES,
        enabled: bool = True,
    ) -> None:
        self.llm = llm
        self.enabled = enabled
        self.threshold = threshold
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries

        self.embedder = embedder or get_embedder(DEFAULT_EMBEDDER)
        self.store = store or CacheStore(dim=self.embedder.dim)

        self.hits = 0
        self.misses = 0
        self.exact_hits = 0
        self.semantic_hits = 0
        self.tokens_saved = 0
        self.lookup_ms: list[float] = []

    # The agent sends system and prompt separately, but a cached answer is only
    # valid for the same pair, so both go into the key.
    @staticmethod
    def _hash(prompt: str, system: str | None) -> str:
        return hashlib.sha256(f"{system or ''}\n---\n{prompt}".encode()).hexdigest()

    @staticmethod
    def _split(prompt: str, system: str | None) -> tuple[str, str]:
        """Split a prompt into (question, context hash).

        The agent's prompt is the task on the first line, then every step so
        far. Only the question is compared by meaning: that is what the
        threshold sweep measured. The steps are compared exactly, through a
        hash, because one changed tool result changes what the right next move
        is, while barely changing the embedding.
        """
        question, _, history = prompt.partition("\n")
        context = hashlib.sha256(f"{system or ''}\n---\n{history}".encode()).hexdigest()
        return question, context

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return 100 * self.hits / total if total else 0.0

    def _expired(self, created_at: float) -> bool:
        return (time.time() - created_at) > self.ttl_seconds

    def _lookup(self, prompt: str, system: str | None) -> tuple[str | None, str]:
        """Return (cached response, how it was found)."""
        # Stage 1: exact match. Cheap, and catches genuine repeats with no
        # embedding work at all.
        entry = self.store.get_by_hash(self._hash(prompt, system))
        if entry and not self._expired(entry.created_at):
            self.store.touch(entry.id)
            return entry.response, "exact"
        if entry:
            self.store.delete(entry.id)  # expired

        # Stage 2: semantic match on the question, among entries whose agent
        # history is exactly the same.
        question, context = self._split(prompt, system)
        matrix, ids = self.store.load_vectors(context)
        if len(ids) == 0:
            return None, "miss"

        query = self.embedder.encode_one(question)
        # Vectors are unit length, so this dot product IS cosine similarity.
        scores = matrix @ query
        best = int(np.argmax(scores))
        if float(scores[best]) < self.threshold:
            return None, "miss"

        match = self.store.get(ids[best])
        if match is None:
            return None, "miss"
        if self._expired(match.created_at):
            self.store.delete(match.id)
            return None, "miss"

        self.store.touch(match.id)
        return match.response, "semantic"

    def complete(self, prompt: str, system: str | None = None, temperature: float = 0.0) -> LLMResponse:
        if not self.enabled:
            return self.llm.complete(prompt, system=system, temperature=temperature)

        started = time.perf_counter()
        try:
            cached, how = self._lookup(prompt, system)
        except Exception:
            # Graceful degradation: the cache is an optimisation, never a
            # dependency. If it breaks, the system must still answer.
            cached, how = None, "miss"
        lookup_ms = (time.perf_counter() - started) * 1000
        self.lookup_ms.append(lookup_ms)

        if cached is not None:
            self.hits += 1
            if how == "exact":
                self.exact_hits += 1
            else:
                self.semantic_hits += 1
            # Zero tokens is the point: a hit costs nothing at the API.
            return LLMResponse(text=cached, prompt_tokens=0, completion_tokens=0, latency_ms=lookup_ms)

        self.misses += 1
        response = self.llm.complete(prompt, system=system, temperature=temperature)

        try:
            question, context = self._split(prompt, system)
            vector = self.embedder.encode_one(question)
            self.store.add(self._hash(prompt, system), prompt, response.text, vector, context)
            self.store.evict_lru(self.max_entries)
        except Exception:
            pass  # a failed write must not fail the request

        return response

    def stats(self) -> dict:
        return {
            "cache_hit_rate_pct": round(self.hit_rate, 1),
            "cache_hits": self.hits,
            "cache_exact_hits": self.exact_hits,
            "cache_semantic_hits": self.semantic_hits,
            "cache_misses": self.misses,
            "cache_entries": self.store.count(),
            "cache_threshold": self.threshold,
            "cache_lookup_p50_ms": round(float(np.percentile(self.lookup_ms, 50)), 2) if self.lookup_ms else 0,
        }
