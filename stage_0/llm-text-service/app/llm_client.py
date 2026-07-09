import logging
import time
from typing import Any

import httpx

from .config import get_settings
from .logging_config import LOGGER_NAME


logger = logging.getLogger(LOGGER_NAME)


class LLMClientError(Exception):#代表所有与LLM客户端相关的异常的基类。它继承自Python内置的Exception类，用于捕获和处理与LLM客户端操作相关的错误情况。
    """Base exception for LLM client failures."""


class LLMConfigurationError(LLMClientError):
    """Raised when required LLM configuration is missing."""


class LLMInvalidResponseError(LLMClientError):#代表LLM API返回的响应格式不符合预期的异常。它继承自LLMClientError类，用于在处理LLM API响应时捕获和处理意外的响应结构或数据类型错误。
    """Raised when the LLM API response shape is unexpected."""


class LLMRequestError(LLMClientError):#代表在调用LLM API时发生的请求错误的异常。它继承自LLMClientError类，用于在处理LLM API请求时捕获和处理网络错误、超时、非200状态码等问题。该异常类还包含一个可选的status_code属性，用于存储与请求相关的HTTP状态码，以便在处理异常时提供更多上下文信息。
    """Raised when the LLM request fails after retries."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


def _shorten(value: str, max_length: int = 500) -> str:#作用是将输入的字符串value进行缩短处理，如果字符串长度超过max_length，则截取前max_length个字符并在末尾添加省略号，否则返回原字符串
    value = " ".join(value.split())
    if len(value) <= max_length:
        return value
    return f"{value[:max_length]}..."


def _response_error_reason(response: httpx.Response) -> str:#作用是从HTTP响应对象中提取错误原因，如果响应的内容是JSON格式，则尝试解析JSON并提取错误信息，否则返回响应文本的简短版本
    try:
        data = response.json()
    except ValueError:
        return _shorten(response.text)

    if not isinstance(data, dict):
        return _shorten(str(data))

    error = data.get("error")
    if isinstance(error, dict):
        parts: list[str] = []
        message = error.get("message")
        code = error.get("code")
        metadata = error.get("metadata")

        if message:
            parts.append(f"message={message}")
        if code:
            parts.append(f"code={code}")
        if isinstance(metadata, dict) and metadata.get("raw"):
            parts.append(f"raw={metadata['raw']}")

        if parts:
            return _shorten("; ".join(parts))

    detail = data.get("detail") or data.get("message")
    if detail:
        return _shorten(str(detail))

    return _shorten(str(data))


def _extract_message_content(payload: dict[str, Any]) -> str:#作用是从LLM API返回的JSON响应中提取消息内容，首先尝试访问嵌套的字典结构以获取消息内容，如果访问过程中出现KeyError、IndexError或TypeError异常，则抛出LLMInvalidResponseError异常，表示LLM API返回了意外的响应格式。如果成功获取到消息内容但其类型不是字符串，也会抛出LLMInvalidResponseError异常。最终返回提取到的消息内容字符串。
    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMInvalidResponseError(
            "LLM API returned unexpected response format"
        ) from exc

    if not isinstance(content, str):
        raise LLMInvalidResponseError(
            "LLM API returned unexpected response format"
        )
    return content


def call_llm(prompt: str) -> str:#详细解释：这个函数的作用是调用LLM（大语言模型）API来处理给定的提示（prompt），并返回生成的文本内容。它首先获取配置设置，包括API密钥、模型、超时时间和重试次数。然后，它构建HTTP请求的头部和请求体，并使用httpx库发送POST请求到LLM API。如果请求成功且返回状态码为200，它会解析JSON响应并提取消息内容。如果请求失败或返回非200状态码，它会根据错误类型记录日志并进行重试，直到达到最大重试次数。如果所有尝试都失败，它会抛出LLMRequestError异常，包含最后一次错误的详细信息。
    settings = get_settings()
    if not settings.api_key:
        raise LLMConfigurationError("LLM API key is not configured")

    headers = {
        "Authorization": f"Bearer {settings.api_key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": settings.model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
    }

    total_attempts = settings.max_retries + 1#设置最大重试次数
    last_error: Exception | None = None#

    for attempt in range(1, total_attempts + 1):
        started = time.perf_counter()
        try:
            with httpx.Client(timeout=settings.timeout_seconds) as client:
                response = client.post(settings.base_url, headers=headers, json=body)

            latency_ms = int((time.perf_counter() - started) * 1000)
            if response.status_code != 200:
                reason = _response_error_reason(response)
                last_error = LLMRequestError(
                    f"LLM API returned status_code={response.status_code}, "
                    f"reason={reason}",
                    status_code=response.status_code,
                )
                logger.warning(
                    "llm_request attempt=%s latency_ms=%s success=false status_code=%s reason=%s",
                    attempt,
                    latency_ms,
                    response.status_code,
                    reason,
                )
            else:
                try:
                    payload = response.json()
                except ValueError as exc:
                    raise LLMInvalidResponseError(
                        "LLM API returned invalid JSON"
                    ) from exc

                content = _extract_message_content(payload)
                logger.info(
                    "llm_request attempt=%s latency_ms=%s success=true",
                    attempt,
                    latency_ms,
                )
                return content

        except httpx.TimeoutException as exc:
            last_error = LLMRequestError(
                f"LLM API timeout after {settings.timeout_seconds} seconds",
                status_code=504,
            )
            logger.warning(
                "llm_request attempt=%s success=false status_code=504 reason=timeout",
                attempt,
            )
        except httpx.RequestError as exc:
            reason = str(exc) or exc.__class__.__name__
            last_error = LLMRequestError(
                f"LLM API network error, reason={reason}"
            )
            logger.warning(
                "llm_request attempt=%s success=false status_code=none reason=%s",
                attempt,
                reason,
            )
        except LLMInvalidResponseError as exc:
            last_error = LLMRequestError(
                f"LLM API returned invalid response, status_code=200, reason={exc}"
            )
            logger.warning(
                "llm_request attempt=%s success=false status_code=200 reason=%s",
                attempt,
                exc,
            )

        if attempt < total_attempts:
            time.sleep(settings.retry_delay_seconds)

    final_status_code = None
    if isinstance(last_error, LLMRequestError):
        final_status_code = last_error.status_code
    raise LLMRequestError(
        f"LLM request failed after retries: {last_error}",
        status_code=final_status_code,
    ) from last_error
