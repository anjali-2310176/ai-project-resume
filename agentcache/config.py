"""Loads settings from the .env file.

Why this file exists: the API key must never be hardcoded or committed. It
lives in .env (which git ignores) and is read here, in one place, so the rest
of the code never touches os.environ directly.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Every provider below speaks the OpenAI API format, so one client works for
# all of them. Switching provider means changing LLM_PROVIDER in .env only.
PROVIDER_BASE_URLS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "groq": "https://api.groq.com/openai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "ollama": "http://localhost:11434/v1",
}

# Ollama runs on your own machine, so it needs no key.
PROVIDERS_WITHOUT_KEY = {"ollama"}

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    """Everything the app needs to talk to an LLM.

    frozen=True makes it read-only, so settings cannot be changed by accident
    halfway through a benchmark run.
    """

    provider: str
    api_key: str
    model: str
    base_url: str


def load_settings() -> Settings:
    """Read .env and return validated settings.

    Fails loudly with a clear message rather than letting a missing key turn
    into a confusing error deep inside an API call later.
    """
    load_dotenv(PROJECT_ROOT / ".env")

    provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    if provider not in PROVIDER_BASE_URLS:
        valid = ", ".join(sorted(PROVIDER_BASE_URLS))
        raise ValueError(f"LLM_PROVIDER is '{provider}'. Must be one of: {valid}")

    # Env var names follow the provider, e.g. GEMINI_API_KEY and GEMINI_MODEL.
    api_key = os.getenv(f"{provider.upper()}_API_KEY", "").strip()
    model = os.getenv(f"{provider.upper()}_MODEL", "").strip()

    if not api_key and provider not in PROVIDERS_WITHOUT_KEY:
        raise ValueError(
            f"{provider.upper()}_API_KEY is empty.\n"
            f"Open .env and paste your key after {provider.upper()}_API_KEY="
        )
    if not model:
        raise ValueError(f"{provider.upper()}_MODEL is not set in .env")

    return Settings(
        provider=provider,
        # Ollama ignores the key but the client library requires a non-empty one.
        api_key=api_key or "not-needed",
        model=model,
        base_url=PROVIDER_BASE_URLS[provider],
    )
