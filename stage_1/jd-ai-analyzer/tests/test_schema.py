import pytest
from pydantic import ValidationError

from app.schemas import AnalyzeJDRequest, JDAnalysis


def _valid_analysis_data() -> dict:
    return {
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
    }


def test_valid_jd_analysis_passes_schema() -> None:
    analysis = JDAnalysis.parse_obj(_valid_analysis_data())

    assert analysis.job_type == "实习"
    assert analysis.difficulty == "medium"


def test_invalid_difficulty_enum_fails_schema() -> None:
    data = _valid_analysis_data()
    data["difficulty"] = "比较难"

    with pytest.raises(ValidationError):
        JDAnalysis.parse_obj(data)


def test_blank_request_text_fails_schema() -> None:
    with pytest.raises(ValidationError):
        AnalyzeJDRequest(text="   ", prompt_version="v2_rules")
