from functools import lru_cache
import os

from dotenv import load_dotenv
from pydantic import BaseModel


class Settings(BaseModel):
    """Runtime configuration loaded from environment variables or .env."""

    app_name: str = "jd-ai-analyzer"
    llm_api_key: str = ""
    llm_model: str = "your-model-name"
    llm_base_url: str = "https://api.openai.com/v1/chat/completions"
    llm_timeout_seconds: int = 30
    llm_max_retries: int = 2
    llm_retry_delay_seconds: float = 0.5
    llm_temperature: float = 0.0


@lru_cache()
def get_settings() -> Settings:
    load_dotenv()
    return Settings(
        app_name=os.getenv("APP_NAME", "jd-ai-analyzer"),
        llm_api_key=os.getenv("LLM_API_KEY", ""),
        llm_model=os.getenv("LLM_MODEL", "your-model-name"),
        llm_base_url=os.getenv(
            "LLM_BASE_URL",
            "https://api.openai.com/v1/chat/completions",
        ),
        llm_timeout_seconds=os.getenv("LLM_TIMEOUT_SECONDS", "30"),
        llm_max_retries=os.getenv("LLM_MAX_RETRIES", "2"),
        llm_retry_delay_seconds=os.getenv("LLM_RETRY_DELAY_SECONDS", "0.5"),
        llm_temperature=os.getenv("LLM_TEMPERATURE", "0"),
    )
