import json

import pytest

from app.services import AnalysisError, AnalysisService


class FakeLLMClient:
    def __init__(self, responses: list[str]) -> None:
        self.responses = responses
        self.calls = 0

    def chat(self, prompt: str) -> str:
        self.calls += 1
        return self.responses.pop(0)


def _valid_llm_output() -> str:
    return json.dumps(
        {
            "job_title": "AI Agent 实习生",
            "job_type": "实习",
            "direction": "AI Agent / RAG 应用开发",
            "required_skills": ["Python"],
            "preferred_skills": ["LangChain"],
            "responsibilities": ["参与智能体应用开发"],
            "requirements": ["熟悉 Python"],
            "difficulty": "medium",
            "agent_related": True,
            "rag_related": True,
            "summary": "该岗位偏向 AI Agent 和 RAG 应用开发。",
        },
        ensure_ascii=False,
    )


def test_service_returns_valid_response() -> None:
    fake_client = FakeLLMClient([_valid_llm_output()])
    service = AnalysisService(llm_client=fake_client)

    response = service.analyze_jd("岗位：AI Agent 实习生", "v2_rules")

    assert response.analysis.agent_related is True
    assert response.prompt_version == "v2_rules"
    assert fake_client.calls == 1


def test_service_retries_once_after_bad_output() -> None:
    fake_client = FakeLLMClient(["not json", _valid_llm_output()])
    service = AnalysisService(llm_client=fake_client)

    response = service.analyze_jd("岗位：AI Agent 实习生", "v2_rules")

    assert response.analysis.job_type == "实习"
    assert fake_client.calls == 2


def test_service_raises_analysis_error_after_retry_fails() -> None:
    fake_client = FakeLLMClient(["not json", '{"difficulty": "超级难"}'])
    service = AnalysisService(llm_client=fake_client)

    with pytest.raises(AnalysisError, match="after retry"):
        service.analyze_jd("岗位：AI Agent 实习生", "v2_rules")
