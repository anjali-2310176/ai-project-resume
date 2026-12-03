"""The one place where the LLM is actually called.

Everything else in the project goes through this. That matters later: the
cache wraps this single function, so nothing else needs to change.
"""

import time
from dataclasses import dataclass

from openai import OpenAI

from agentcache.config import Settings, load_settings


@dataclass(frozen=True)
class LLMResponse:
    """One reply from the model, plus the numbers the benchmark needs."""

    text: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: float

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


class LLMClient:
    """A thin wrapper over the OpenAI-compatible chat API."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or load_settings()
        self._client = OpenAI(
            api_key=self.settings.api_key,
            base_url=self.settings.base_url,
        )
        # Running totals, so a benchmark can report cost without extra plumbing.
        self.call_count = 0
        self.total_tokens = 0

    def complete(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.0,
    ) -> LLMResponse:
        """Send one prompt and return the reply.

        temperature defaults to 0.0 on purpose. At higher values the same
        prompt gives different answers every time, which would make caching
        meaningless: you would be storing one random sample and replaying it.
        Determinism is a precondition for this whole project.
        """
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        started = time.perf_counter()
        response = self._client.chat.completions.create(
            model=self.settings.model,
            messages=messages,
            temperature=temperature,
        )
        latency_ms = (time.perf_counter() - started) * 1000

        # Some providers omit usage data; treat it as zero rather than crashing.
        usage = response.usage
        prompt_tokens = getattr(usage, "prompt_tokens", 0) or 0
        completion_tokens = getattr(usage, "completion_tokens", 0) or 0

        self.call_count += 1
        self.total_tokens += prompt_tokens + completion_tokens

        return LLMResponse(
            text=response.choices[0].message.content or "",
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            latency_ms=latency_ms,
        )
