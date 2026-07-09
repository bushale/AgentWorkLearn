import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    api_key: str
    base_url: str
    model: str
    timeout_seconds: float = 30.0
    max_retries: int = 2
    retry_delay_seconds: float = 0.5


def _float_env(name: str, default: float) -> float:
    value = os.getenv(name)
    if not value:
        return default
    try:
        return float(value)
    except ValueError:
        return default


def _int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if not value:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def get_settings() -> Settings:
    return Settings(
        api_key=os.getenv("LLM_API_KEY", "").strip(),
        base_url=os.getenv(
            "LLM_BASE_URL",
            "https://api.example.com/v1/chat/completions",#这一行是设置默认的LLM API的基础URL，如果环境变量LLM_BASE_URL没有设置，则使用这个默认值。这个URL通常指向一个大语言模型（LLM）服务的端点，用于处理聊天或文本生成请求。用户可以通过设置环境变量来指定不同的API端点，以便在不同的环境中使用不同的服务。
        ).strip(),
        model=os.getenv("LLM_MODEL", "your-model-name").strip(),
        timeout_seconds=_float_env("LLM_TIMEOUT_SECONDS", 30.0),
        max_retries=_int_env("LLM_MAX_RETRIES", 2),
        retry_delay_seconds=_float_env("LLM_RETRY_DELAY_SECONDS", 0.5),
    )
