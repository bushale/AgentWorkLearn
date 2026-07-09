from fastapi.testclient import TestClient

from app.main import app, get_analysis_service
from app.schemas import AnalyzeJDResponse, JDAnalysis
from app.services import AnalysisError


client = TestClient(app)


class FakeService:
    def __init__(self, response: AnalyzeJDResponse | None = None, error: Exception | None = None) -> None:
        self.response = response
        self.error = error

    def analyze_jd(self, text: str, prompt_version: str) -> AnalyzeJDResponse:
        if self.error:
            raise self.error
        assert self.response is not None
        return self.response


def _response() -> AnalyzeJDResponse:
    return AnalyzeJDResponse(
        analysis=JDAnalysis(
            job_title="AI Agent 实习生",
            job_type="实习",
            direction="AI Agent / RAG 应用开发",
            required_skills=["Python"],
            preferred_skills=["LangChain"],
            responsibilities=[],
            requirements=["熟悉 Python"],
            difficulty="medium",
            agent_related=True,
            rag_related=True,
            summary="该岗位偏向 AI Agent 和 RAG 应用开发。",
        ),
        prompt_version="v2_rules",
        latency_ms=12,
    )


def test_analyze_jd_api_returns_structured_json() -> None:
    app.dependency_overrides[get_analysis_service] = lambda: FakeService(response=_response())
    try:
        response = client.post(
            "/analyze-jd",
            json={"text": "岗位：AI Agent 实习生", "prompt_version": "v2_rules"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["analysis"]["agent_related"] is True
    assert body["prompt_version"] == "v2_rules"


def test_empty_text_returns_422() -> None:
    response = client.post(
        "/analyze-jd",
        json={"text": "   ", "prompt_version": "v2_rules"},
    )

    assert response.status_code == 422


def test_llm_bad_output_does_not_crash_api() -> None:
    app.dependency_overrides[get_analysis_service] = lambda: FakeService(
        error=AnalysisError("bad output")
    )
    try:
        response = client.post(
            "/analyze-jd",
            json={"text": "岗位：AI Agent 实习生", "prompt_version": "v2_rules"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 502
    assert "LLM 输出无法解析" in response.json()["detail"]
