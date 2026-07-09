import json
import re
from typing import Any


class OutputParseError(ValueError):
    """Raised when an LLM response cannot be converted to a JSON object."""


_CODE_BLOCK_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.IGNORECASE | re.DOTALL)


def _strip_markdown_code_block(text: str) -> str:
    match = _CODE_BLOCK_RE.search(text.strip())
    if match:
        return match.group(1).strip()
    return text.strip()


def _extract_json_object_text(text: str) -> str:
    stripped = _strip_markdown_code_block(text)
    if stripped.startswith("{"):
        return stripped

    start = stripped.find("{")
    end = stripped.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise OutputParseError("LLM output does not contain a JSON object")
    return stripped[start : end + 1]


def parse_json_object(text: str) -> dict[str, Any]:
    """Parse pure JSON, fenced JSON, or JSON surrounded by short text."""

    if not isinstance(text, str) or not text.strip():
        raise OutputParseError("LLM output is empty")

    json_text = _extract_json_object_text(text)
    try:
        data = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise OutputParseError(f"Invalid JSON from LLM: {exc.msg}") from exc

    if not isinstance(data, dict):
        raise OutputParseError("LLM JSON output must be an object")
    return data
