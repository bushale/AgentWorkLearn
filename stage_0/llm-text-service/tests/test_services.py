import pytest

from app.config import Settings
from app.llm_client import LLMConfigurationError, LLMRequestError, call_llm
from app.services import extract_keywords


def test_missing_api_key_has_clear_error(monkeypatch):
    monkeypatch.setattr(
        "app.llm_client.get_settings",
        lambda: Settings(
            api_key="",
            base_url="https://api.example.com/v1/chat/completions",
            model="test-model",
        ),
    )

    with pytest.raises(LLMConfigurationError, match="LLM API key is not configured"):
        call_llm("hello")


def test_llm_request_retries_on_failure(monkeypatch):
    attempts = []

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def post(self, *args, **kwargs):
            attempts.append(1)
            raise __import__("httpx").ConnectError("network down")

    monkeypatch.setattr(
        "app.llm_client.get_settings",
        lambda: Settings(
            api_key="fake-key",
            base_url="https://api.example.com/v1/chat/completions",
            model="test-model",
            retry_delay_seconds=0,
        ),
    )
    monkeypatch.setattr("app.llm_client.httpx.Client", FakeClient)
    monkeypatch.setattr("app.llm_client.time.sleep", lambda seconds: None)

    with pytest.raises(LLMRequestError, match="LLM request failed after retries"):
        call_llm("hello")

    assert len(attempts) == 3


def test_bad_keyword_format_does_not_crash(monkeypatch):
    monkeypatch.setattr(
        "app.services.llm_client.call_llm",
        lambda prompt: "Python, FastAPI, RAG",
    )

    result = extract_keywords("熟悉 Python、FastAPI 和 RAG。")

    assert result.keywords == ["Python", "FastAPI", "RAG"]
    assert isinstance(result.latency_ms, int)
