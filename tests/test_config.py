"""Tests for settings loading. No network calls, so these are fast."""

import pytest

from agentcache.config import PROVIDER_BASE_URLS, load_settings


def test_rejects_unknown_provider(monkeypatch):
    """A typo in LLM_PROVIDER should fail immediately with a clear message."""
    monkeypatch.setenv("LLM_PROVIDER", "not-a-real-provider")
    with pytest.raises(ValueError, match="Must be one of"):
        load_settings()


def test_rejects_empty_api_key(monkeypatch):
    """An empty key is the most common setup mistake, so it must be caught here
    rather than surfacing as a confusing 401 later."""
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.0-flash")
    with pytest.raises(ValueError, match="API_KEY is empty"):
        load_settings()


def test_loads_valid_settings(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key-for-testing")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.0-flash")

    settings = load_settings()

    assert settings.provider == "gemini"
    assert settings.model == "gemini-2.0-flash"
    assert settings.base_url == PROVIDER_BASE_URLS["gemini"]


def test_ollama_needs_no_key(monkeypatch):
    """Ollama runs locally, so an empty key is valid for it."""
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_API_KEY", "")
    monkeypatch.setenv("OLLAMA_MODEL", "llama3.2:3b")

    settings = load_settings()

    assert settings.api_key == "not-needed"
