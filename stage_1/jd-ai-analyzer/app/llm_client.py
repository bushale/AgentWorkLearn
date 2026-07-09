import time
from typing import Any

import requests

from app.config import Settings, get_settings


class LLMClientError(RuntimeError):
    """Raised when the remote LLM API cannot return usable content."""


class LLMClient:
    """Small OpenAI-compatible chat completions client.

    The project uses requests instead of a vendor SDK so the same code can call
    OpenAI-compatible providers such as DeepSeek or OpenRouter.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def chat(self, prompt: str) -> str:
        if not self.settings.llm_api_key:
            raise LLMClientError("LLM_API_KEY is not configured")

        payload: dict[str, Any] = {
            "model": self.settings.llm_model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a strict JSON extraction engine.",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": self.settings.llm_temperature,
        }
        headers = {
            "Authorization": f"Bearer {self.settings.llm_api_key}",
            "Content-Type": "application/json",
        }

        last_error: Exception | None = None
        for attempt in range(self.settings.llm_max_retries + 1):
            try:
                response = requests.post(
                    self.settings.llm_base_url,
                    headers=headers,
                    json=payload,
                    timeout=self.settings.llm_timeout_seconds,
                )
                response.raise_for_status()
                data = response.json()
                return self._extract_content(data)
            except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as exc:
                last_error = exc
                if attempt >= self.settings.llm_max_retries:
                    break
                time.sleep(self.settings.llm_retry_delay_seconds)

        raise LLMClientError(f"LLM API call failed: {last_error}") from last_error

    @staticmethod
    def _extract_content(data: dict[str, Any]) -> str:
        content = data["choices"][0]["message"]["content"]
        if not isinstance(content, str) or not content.strip():
            raise LLMClientError("LLM response content is empty")
        return content
