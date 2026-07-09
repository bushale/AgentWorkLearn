import json
import re
import time

from . import llm_client
from .llm_client import LLMInvalidResponseError
from .schemas import KeywordsResponse, SummaryResponse


def summarize_text(text: str) -> SummaryResponse:
    started = time.perf_counter()#记录开始时间
    prompt = (
        "请用中文为下面文本生成简洁摘要，只返回摘要正文：\n\n"
        f"{text}"
    )
    summary = llm_client.call_llm(prompt).strip()#作用是调用llm_client模块中的call_llm函数，将prompt作为参数传入，并去除返回结果的首尾空白字符，得到摘要文本
    if not summary:
        raise LLMInvalidResponseError("LLM returned empty summary")

    latency_ms = int((time.perf_counter() - started) * 1000)
    return SummaryResponse(summary=summary, latency_ms=latency_ms)


def extract_keywords(text: str) -> KeywordsResponse:
    started = time.perf_counter()
    prompt = (
        "请从下面文本中提取关键词，只返回 JSON，格式必须是："
        '{"keywords":["关键词1","关键词2"]}。\n\n'
        f"{text}"
    )
    raw_result = llm_client.call_llm(prompt).strip()
    keywords = parse_keywords(raw_result)
    if not keywords:
        keywords = fallback_keywords(text)

    latency_ms = int((time.perf_counter() - started) * 1000)
    return KeywordsResponse(keywords=keywords, latency_ms=latency_ms)


def parse_keywords(raw_result: str) -> list[str]:#作用是解析从LLM返回的原始结果，提取关键词列表
    cleaned = raw_result.strip()
    if cleaned.startswith("```"):#判断cleaned是否以```开头，如果是，则使用正则表达式去掉开头的```和可选的json标记，并去掉结尾的```，得到干净的JSON字符串
        cleaned = re.sub(r"^```(?:json)?", "", cleaned, flags=re.IGNORECASE).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()

    try:
        data = json.loads(cleaned)#作用是将cleaned字符串解析为JSON对象
    except json.JSONDecodeError:
        return fallback_keywords(raw_result)

    if isinstance(data, dict):
        values = data.get("keywords")
    elif isinstance(data, list):
        values = data
    else:
        return []

    if not isinstance(values, list):
        return []

    keywords: list[str] = []
    for item in values:
        if isinstance(item, str):
            keyword = item.strip()
            if keyword and keyword not in keywords:
                keywords.append(keyword)
    return keywords


def fallback_keywords(text: str) -> list[str]:
    candidates = re.findall(r"[A-Za-z][A-Za-z0-9+#.-]*|[\u4e00-\u9fff]{2,}", text)#详细解释：使用正则表达式从输入文本中提取候选关键词。正则表达式匹配两种模式：
    # 1. 英文关键词：以字母开头，后面可以跟字母、数字、加号、井号、点或连字符的字符串。
    # 2. 中文关键词：连续的两个或更多汉字字符。
    # 这样可以提取出文本中的潜在关键词，包括英文和中文的词汇。
    # 这些候选关键词会被存储在candidates列表中，供后续处理使用。
    keywords: list[str] = []
    for candidate in candidates:
        candidate = candidate.strip(" ，。；;、,.")
        if candidate and candidate not in keywords:
            keywords.append(candidate)
        if len(keywords) >= 8:
            break
    return keywords
