import logging

from fastapi import FastAPI, HTTPException

from .llm_client import LLMClientError, LLMConfigurationError, LLMRequestError
from .logging_config import LOGGER_NAME, setup_logging
from .schemas import KeywordsResponse, SummaryResponse, TextRequest
from .services import extract_keywords, summarize_text


setup_logging()#启动日志
logger = logging.getLogger(LOGGER_NAME)#创建日志对象

app = FastAPI(title="LLM Text Service", version="0.1.0")#创建服务器


def _handle_llm_error(endpoint: str, text_length: int, exc: LLMClientError) -> None:
    logger.error(
        "endpoint=%s text_length=%s success=false reason=%s",
        endpoint,
        text_length,
        str(exc),
    )
    if isinstance(exc, LLMConfigurationError):#判断exc是不是LLMConfigurationError类型
        status_code = 500
    elif isinstance(exc, LLMRequestError) and exc.status_code:
        status_code = exc.status_code
    else:
        status_code = 502
    raise HTTPException(status_code=status_code, detail=str(exc))


@app.post("/summarize", response_model=SummaryResponse)
def summarize(request: TextRequest) -> SummaryResponse:
    try:
        result = summarize_text(request.text)
    except LLMClientError as exc:
        _handle_llm_error("summarize", len(request.text), exc)

    logger.info(
        "endpoint=summarize text_length=%s latency_ms=%s success=true",
        len(request.text),
        result.latency_ms,
    )
    return result


@app.post("/keywords", response_model=KeywordsResponse)
def keywords(request: TextRequest) -> KeywordsResponse:
    try:
        result = extract_keywords(request.text)
    except LLMClientError as exc:
        _handle_llm_error("keywords", len(request.text), exc)

    logger.info(
        "endpoint=keywords text_length=%s latency_ms=%s success=true",
        len(request.text),
        result.latency_ms,
    )
    return result
