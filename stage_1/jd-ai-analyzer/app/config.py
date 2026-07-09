from functools import lru_cache

from pydantic import BaseSettings, Field


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables or .env."""

    app_name: str = "jd-ai-analyzer"
    llm_api_key: str = Field("", env="LLM_API_KEY")
    llm_model: str = Field("your-model-name", env="LLM_MODEL")
    llm_base_url: str = Field(
        "https://api.openai.com/v1/chat/completions",
        env="LLM_BASE_URL",
    )
    llm_timeout_seconds: int = Field(30, env="LLM_TIMEOUT_SECONDS")
    llm_max_retries: int = Field(2, env="LLM_MAX_RETRIES")
    llm_retry_delay_seconds: float = Field(0.5, env="LLM_RETRY_DELAY_SECONDS")
    llm_temperature: float = Field(0.0, env="LLM_TEMPERATURE")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()
