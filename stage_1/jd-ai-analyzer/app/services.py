import time

from pydantic import ValidationError

from app.llm_client import LLMClient, LLMClientError
from app.parser import OutputParseError, parse_json_object
from app.prompt_loader import load_prompt
from app.schemas import AnalyzeJDResponse, JDAnalysis, PromptVersion


class AnalysisError(RuntimeError):
    """Raised when the JD analysis pipeline cannot produce valid schema data."""


class AnalysisService:
    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self.llm_client = llm_client or LLMClient()

    def analyze_jd(self, text: str, prompt_version: PromptVersion) -> AnalyzeJDResponse:
        started_at = time.perf_counter()
        prompt = self._render_prompt(text=text, prompt_version=prompt_version)

        first_raw = self._call_llm(prompt)
        try:
            analysis = self._parse_and_validate(first_raw)
        except (OutputParseError, ValidationError) as first_error:
            repair_prompt = self._build_repair_prompt(
                jd_text=text,
                bad_output=first_raw,
                error_message=str(first_error),
            )
            second_raw = self._call_llm(repair_prompt)
            try:
                analysis = self._parse_and_validate(second_raw)
            except (OutputParseError, ValidationError) as second_error:
                raise AnalysisError(
                    f"LLM output failed JSON/schema validation after retry: {second_error}"
                ) from second_error

        latency_ms = int((time.perf_counter() - started_at) * 1000)
        return AnalyzeJDResponse(
            analysis=analysis,
            prompt_version=prompt_version,
            latency_ms=latency_ms,
        )

    @staticmethod
    def _render_prompt(text: str, prompt_version: PromptVersion) -> str:
        template = load_prompt(prompt_version)
        return template.replace("{{JD_TEXT}}", text.strip())

    def _call_llm(self, prompt: str) -> str:
        try:
            return self.llm_client.chat(prompt)
        except LLMClientError:
            raise
        except Exception as exc:
            raise LLMClientError(f"Unexpected LLM client error: {exc}") from exc

    @staticmethod
    def _parse_and_validate(raw_output: str) -> JDAnalysis:
        data = parse_json_object(raw_output)
        return JDAnalysis.parse_obj(data)

    @staticmethod
    def _build_repair_prompt(jd_text: str, bad_output: str, error_message: str) -> str:
        return f"""
你上一次的输出无法通过 JSON 解析或 JDAnalysis schema 校验。

请根据下面的招聘 JD 重新输出，只返回一个 JSON 对象，不要 markdown，不要解释。

必须满足：
- job_type 只能是 "实习"、"校招"、"社招"、"未知"
- difficulty 只能是 "low"、"medium"、"high"、"unknown"
- required_skills、preferred_skills、responsibilities、requirements 必须是字符串数组
- agent_related 和 rag_related 必须是布尔值
- 不要输出 schema 以外的字段

错误信息：
{error_message}

上一次坏输出：
{bad_output}

招聘 JD：
<JD_TEXT>
{jd_text.strip()}
</JD_TEXT>
""".strip()
