import httpx
import pytest

from marg import providers


@pytest.mark.parametrize("payload", [{"embeddings": []}, {"embeddings": [None]}, {"embeddings": [["0"] * 768]}])
def test_malformed_embedding_uses_recoverable_error(monkeypatch, payload):
    monkeypatch.setenv("OLLAMA_URL", "http://localhost")
    monkeypatch.setenv("OLLAMA_EMBED_MODEL", "test")
    response = httpx.Response(200, json=payload, request=httpx.Request("POST", "http://localhost"))
    monkeypatch.setattr(httpx, "post", lambda *args, **kwargs: response)
    with pytest.raises(ValueError):
        providers.embed("synthetic clause")


@pytest.mark.parametrize("payload", [{}, {"candidates": []}, {"candidates": [None]}, {"candidates": [{"content": {"parts": [{"text": ""}]}}]}])
def test_malformed_gemini_help_raises_recoverable_error(monkeypatch, payload):
    providers._HELP_CACHE.clear()
    monkeypatch.setenv("MARG_ENABLE_GEMINI", "1")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    response = httpx.Response(200, json=payload, request=httpx.Request("POST", "https://example.invalid"))
    monkeypatch.setattr(httpx, "post", lambda *args, **kwargs: response)
    with pytest.raises(ValueError):
        providers.format_hint("mapping")


def test_gemini_help_retries_transient_429(monkeypatch):
    providers._HELP_CACHE.clear()
    monkeypatch.setenv("MARG_ENABLE_GEMINI", "1")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    monkeypatch.setattr(providers.time, "sleep", lambda *_: None)
    calls = []
    def fake_post(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(429, json={"error": "rate"}, request=httpx.Request("POST", "https://example.invalid"))
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "Use header row."}]}}]}, request=httpx.Request("POST", "https://example.invalid"))
    monkeypatch.setattr(httpx, "post", fake_post)
    assert providers.format_hint("mapping") == "Use header row."
    assert len(calls) == 2
