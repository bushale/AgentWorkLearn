from fastapi.testclient import TestClient

from app.llm_client import LLMRequestError
from app.main import app


client = TestClient(app)


def test_summarize_returns_summary(monkeypatch):
    monkeypatch.setattr(
        "app.services.llm_client.call_llm",
        lambda prompt: "这是摘要",
    )

    response = client.post("/summarize", json={"text": "这是一段需要摘要的文本"})

    assert response.status_code == 200
    data = response.json()
    assert data["summary"] == "这是摘要"
    assert isinstance(data["latency_ms"], int)


def test_keywords_returns_keywords(monkeypatch):
    monkeypatch.setattr(
        "app.services.llm_client.call_llm",
        lambda prompt: '{"keywords":["Python","RAG","Agent","FastAPI"]}',
    )

    response = client.post(
        "/keywords",
        json={"text": "熟悉 Python、RAG、Agent、FastAPI，有大模型应用经验。"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["keywords"] == ["Python", "RAG", "Agent", "FastAPI"]
    assert isinstance(data["latency_ms"], int)


def test_empty_text_returns_validation_error():
    response = client.post("/summarize", json={"text": ""})

    assert response.status_code == 422


def test_llm_error_returns_status_code_and_reason(monkeypatch):
    def fake_summarize_text(text):
        raise LLMRequestError(
            "LLM request failed after retries: "
            "LLM API returned status_code=429, reason=message=rate limited",
            status_code=429,
        )

    monkeypatch.setattr("app.main.summarize_text", fake_summarize_text)

    response = client.post("/summarize", json={"text": "hello"})

    assert response.status_code == 429
    assert "status_code=429" in response.json()["detail"]
    assert "rate limited" in response.json()["detail"]
