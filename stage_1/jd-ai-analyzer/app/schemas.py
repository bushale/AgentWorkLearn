from typing import Literal, Optional

from pydantic import BaseModel, Field, validator


PromptVersion = Literal["v1_basic", "v2_rules", "v3_few_shot"]
JobType = Literal["实习", "校招", "社招", "未知"]
Difficulty = Literal["low", "medium", "high", "unknown"]


class AnalyzeJDRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=20000)
    prompt_version: PromptVersion = "v2_rules"

    @validator("text")
    def text_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("text must not be blank")
        return stripped

    class Config:
        extra = "forbid"


class JDAnalysis(BaseModel):
    job_title: Optional[str] = None
    job_type: JobType = "未知"
    direction: Optional[str] = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    requirements: list[str] = Field(default_factory=list)
    difficulty: Difficulty = "unknown"
    agent_related: bool
    rag_related: bool
    summary: str = Field(..., min_length=1)

    @validator(
        "required_skills",
        "preferred_skills",
        "responsibilities",
        "requirements",
        pre=True,
    )
    def list_fields_must_be_lists(cls, value):
        if value is None:
            return []
        if not isinstance(value, list):
            raise TypeError("must be a list")
        return value

    @validator("summary")
    def summary_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("summary must not be blank")
        return stripped

    class Config:
        extra = "forbid"


class AnalyzeJDResponse(BaseModel):
    analysis: JDAnalysis
    prompt_version: PromptVersion
    latency_ms: int

    class Config:
        extra = "forbid"
