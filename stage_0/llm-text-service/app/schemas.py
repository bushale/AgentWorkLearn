from pydantic import BaseModel, Field, validator

# 定义一个叫text request的数据结构，继承自pydantic的BaseModel类，BaseModel是一个数据验证和设置管理的基类，可以确保请求数据是否符合格式要求
class TextRequest(BaseModel):
    text: str = Field(..., description="Text to process")

    @validator("text")#定义一个验证器，确保text字段不为空
    def text_must_not_be_empty(cls, value: str) -> str:#表示最终返回的值是一个字符串类型
        value = value.strip()
        if not value:
            raise ValueError("text must not be empty")
        return value


class SummaryResponse(BaseModel):
    summary: str
    latency_ms: int


class KeywordsResponse(BaseModel):
    keywords: list[str]
    latency_ms: int
