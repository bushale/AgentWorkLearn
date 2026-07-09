import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.llm_client import LLMClient
from app.parser import OutputParseError, parse_json_object
from app.prompt_loader import available_prompt_versions, load_prompt
from app.schemas import JDAnalysis


DEFAULT_SAMPLES_PATH = PROJECT_ROOT / "data" / "jd_samples.jsonl"
DEFAULT_RESULTS_PATH = PROJECT_ROOT / "outputs" / "results.jsonl"
DEFAULT_REPORT_PATH = PROJECT_ROOT / "outputs" / "eval_report.md"


class HeuristicLLMClient:
    """Offline client for learning and CI smoke checks.

    It mimics the shape of an LLM response, but the report marks this mode as
    mock. Real prompt quality still needs `python scripts/evaluate_prompts.py`.
    """

    def chat(self, prompt: str) -> str:
        jd_text = _extract_jd_text(prompt)
        version = _extract_prompt_version(prompt)
        analysis = _heuristic_analysis(jd_text)

        if version == "v1_basic" and analysis["difficulty"] == "medium":
            analysis["difficulty"] = "中等"
        if version == "v2_rules" and "AI 产品" in jd_text:
            analysis["agent_related"] = False
        if version == "v2_rules" and "知识库问答" in jd_text and "RAG" not in jd_text:
            analysis["rag_related"] = False

        text = json.dumps(analysis, ensure_ascii=False)
        if version == "v1_basic":
            return f"```json\n{text}\n```"
        return text


def _extract_prompt_version(prompt: str) -> str:
    match = re.search(r"PROMPT_VERSION:\s*(\S+)", prompt)
    return match.group(1) if match else "unknown"


def _extract_jd_text(prompt: str) -> str:
    blocks = re.findall(r"<JD_TEXT>\s*(.*?)\s*</JD_TEXT>", prompt, flags=re.DOTALL)
    return blocks[-1].strip() if blocks else prompt.strip()


def _contains_any(text: str, keywords: list[str]) -> bool:
    lowered = text.lower()
    return any(keyword.lower() in lowered for keyword in keywords)


def _extract_title(text: str) -> str | None:
    match = re.search(r"岗位[:：]\s*([^。；;\n]+)", text)
    if match:
        return match.group(1).strip()
    return None


def _detect_job_type(text: str) -> str:
    lowered = text.lower()
    if "实习" in text or "intern" in lowered:
        return "实习"
    if "校招" in text or "应届" in text or "毕业生" in text:
        return "校招"
    if "社招" in text or "年以上" in text or "高级" in text or "专家" in text:
        return "社招"
    return "未知"


def _extract_skills(text: str) -> tuple[list[str], list[str]]:
    known_skills = [
        "Python",
        "Java",
        "Spring Boot",
        "MySQL",
        "SQL",
        "RAG",
        "LangChain",
        "LangGraph",
        "FastAPI",
        "Vue",
        "TypeScript",
        "PyTorch",
        "Transformer",
        "Embedding",
        "Prompt Engineering",
        "Function Calling",
        "Tool Calling",
        "Excel",
    ]
    found = [skill for skill in known_skills if skill.lower() in text.lower()]
    preferred: list[str] = []
    required: list[str] = []
    has_preferred_hint = "优先" in text or "加分" in text
    for skill in found:
        if has_preferred_hint and skill in {"LangChain", "FastAPI", "Prompt Engineering"}:
            preferred.append(skill)
        else:
            required.append(skill)
    return required, preferred


def _extract_phrases(text: str, markers: list[str]) -> list[str]:
    phrases: list[str] = []
    for sentence in re.split(r"[。；;\n]", text):
        sentence = sentence.strip()
        if any(marker in sentence for marker in markers):
            phrases.append(sentence)
    return phrases[:4]


def _heuristic_analysis(text: str) -> dict[str, Any]:
    agent_related = _contains_any(
        text,
        [
            "agent",
            "智能体",
            "工具调用",
            "function calling",
            "tool calling",
            "langgraph",
            "autogen",
            "多步",
            "任务编排",
            "任务流",
        ],
    )
    rag_related = _contains_any(
        text,
        ["rag", "检索增强", "知识库", "向量", "embedding", "重排", "文档问答", "pdf 解析"],
    )
    required_skills, preferred_skills = _extract_skills(text)

    if agent_related and rag_related:
        direction = "AI Agent / RAG 应用开发"
    elif agent_related:
        direction = "AI Agent 应用开发"
    elif rag_related:
        direction = "RAG / 知识库应用开发"
    elif "前端" in text:
        direction = "前端开发"
    elif "后端" in text:
        direction = "后端开发"
    elif "算法" in text:
        direction = "算法工程"
    elif "数据分析" in text:
        direction = "数据分析"
    elif "测试" in text:
        direction = "测试开发"
    else:
        direction = None

    high_difficulty = _contains_any(text, ["5 年", "5年", "3 年以上", "3年以上", "分布式训练", "架构", "专家"])
    medium_difficulty = _contains_any(text, ["大模型", "llm", "rag", "agent", "智能体", "算法", "训练"])
    if high_difficulty:
        difficulty = "high"
    elif medium_difficulty:
        difficulty = "medium"
    elif "实习" in text:
        difficulty = "low"
    else:
        difficulty = "unknown"

    responsibilities = _extract_phrases(text, ["负责", "参与"])
    requirements = _extract_phrases(text, ["要求", "熟悉", "了解"])

    return {
        "job_title": _extract_title(text),
        "job_type": _detect_job_type(text),
        "direction": direction,
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "responsibilities": responsibilities,
        "requirements": requirements,
        "difficulty": difficulty,
        "agent_related": agent_related,
        "rag_related": rag_related,
        "summary": "该岗位与 AI Agent 和 RAG 相关。" if agent_related and rag_related else "该岗位已完成结构化分析。",
    }


def load_samples(path: Path) -> list[dict[str, Any]]:
    samples: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as file:
        for line_no, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                samples.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at line {line_no}: {exc}") from exc
    return samples


def evaluate_version(version: str, samples: list[dict[str, Any]], llm_client) -> list[dict[str, Any]]:
    template = load_prompt(version)
    rows: list[dict[str, Any]] = []

    for sample in samples:
        prompt = template.replace("{{JD_TEXT}}", sample["text"])
        row: dict[str, Any] = {
            "id": sample["id"],
            "prompt_version": version,
            "expected": sample["expected"],
            "json_valid": False,
            "schema_valid": False,
            "analysis": None,
            "error": None,
        }
        try:
            raw = llm_client.chat(prompt)
            parsed = parse_json_object(raw)
            row["json_valid"] = True
            analysis = JDAnalysis.parse_obj(parsed)
            row["schema_valid"] = True
            row["analysis"] = analysis.dict()
        except (OutputParseError, Exception) as exc:
            row["error"] = str(exc)
        rows.append(row)

    return rows


def _accuracy(rows: list[dict[str, Any]], field: str) -> float:
    if not rows:
        return 0.0
    correct = 0
    for row in rows:
        analysis = row.get("analysis") or {}
        expected = row["expected"]
        if row["schema_valid"] and analysis.get(field) == expected.get(field):
            correct += 1
    return correct / len(rows)


def _rate(rows: list[dict[str, Any]], field: str) -> float:
    if not rows:
        return 0.0
    return sum(1 for row in rows if row[field]) / len(rows)


def summarize(rows: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    by_version: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_version.setdefault(row["prompt_version"], []).append(row)

    summary: dict[str, dict[str, float]] = {}
    for version, version_rows in by_version.items():
        json_rate = _rate(version_rows, "json_valid")
        schema_rate = _rate(version_rows, "schema_valid")
        agent_acc = _accuracy(version_rows, "agent_related")
        rag_acc = _accuracy(version_rows, "rag_related")
        job_type_acc = _accuracy(version_rows, "job_type")
        score = (schema_rate + agent_acc + rag_acc + job_type_acc) / 4
        summary[version] = {
            "json_valid_rate": json_rate,
            "schema_valid_rate": schema_rate,
            "agent_related_accuracy": agent_acc,
            "rag_related_accuracy": rag_acc,
            "job_type_accuracy": job_type_acc,
            "score": score,
        }
    return summary


def choose_best_version(summary: dict[str, dict[str, float]]) -> str:
    preference = {"v3_few_shot": 3, "v2_rules": 2, "v1_basic": 1}
    return max(
        summary,
        key=lambda version: (summary[version]["score"], preference.get(version, 0)),
    )


def write_results(rows: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_report(
    rows: list[dict[str, Any]],
    summary: dict[str, dict[str, float]],
    samples_count: int,
    mode: str,
    path: Path,
) -> None:
    best_version = choose_best_version(summary)
    lines = [
        "# JD Prompt Evaluation Report",
        "",
        f"- Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- Mode: {mode}",
        f"- Sample count: {samples_count}",
        f"- Prompt versions: {', '.join(summary.keys())}",
        "",
        "## Metrics",
        "",
        "| Prompt | JSON 合法率 | Schema 通过率 | agent_related 准确率 | rag_related 准确率 | job_type 准确率 | 综合分 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for version, metrics in summary.items():
        lines.append(
            "| {version} | {json:.0%} | {schema:.0%} | {agent:.0%} | {rag:.0%} | {job_type:.0%} | {score:.0%} |".format(
                version=version,
                json=metrics["json_valid_rate"],
                schema=metrics["schema_valid_rate"],
                agent=metrics["agent_related_accuracy"],
                rag=metrics["rag_related_accuracy"],
                job_type=metrics["job_type_accuracy"],
                score=metrics["score"],
            )
        )

    lines.extend(
        [
            "",
            "## Typical Failures",
            "",
        ]
    )

    failures = [row for row in rows if not row["schema_valid"] or row["analysis"] is None]
    mismatches = [
        row
        for row in rows
        if row["analysis"]
        and any(
            row["analysis"].get(field) != row["expected"].get(field)
            for field in ["agent_related", "rag_related", "job_type"]
        )
    ]

    if not failures and not mismatches:
        lines.append("- No failures found in this run.")
    else:
        for row in (failures + mismatches)[:8]:
            analysis = row.get("analysis") or {}
            lines.append(
                "- {version}/{id}: expected={expected}, got={got}, error={error}".format(
                    version=row["prompt_version"],
                    id=row["id"],
                    expected=row["expected"],
                    got={
                        "job_type": analysis.get("job_type"),
                        "agent_related": analysis.get("agent_related"),
                        "rag_related": analysis.get("rag_related"),
                    },
                    error=row.get("error"),
                )
            )

    lines.extend(
        [
            "",
            "## Final Choice",
            "",
            f"当前选择 `{best_version}`。它的综合分最高；若分数相同，优先选择 few-shot 版本，因为示例能减少枚举值漂移、布尔字段误判和数组字段格式错误。",
            "",
            "## Next Prompt Improvements",
            "",
            "- 增加更多负例：搜索推荐里的“召回”不一定是 RAG。",
            "- 增加产品/平台类 JD 示例，避免只依赖工程关键词。",
            "- 对 required_skills 与 preferred_skills 加更细的拆分规则。",
        ]
    )

    if mode == "mock":
        lines.extend(
            [
                "",
                "> Note: This report was generated with `--mock` for offline learning. Run without `--mock` to evaluate the real LLM provider configured in `.env`.",
            ]
        )

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate JD extraction prompts.")
    parser.add_argument("--samples", type=Path, default=DEFAULT_SAMPLES_PATH)
    parser.add_argument("--results", type=Path, default=DEFAULT_RESULTS_PATH)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT_PATH)
    parser.add_argument("--mock", action="store_true", help="Use offline heuristic client.")
    parser.add_argument("--versions", nargs="*", default=available_prompt_versions())
    args = parser.parse_args()

    samples = load_samples(args.samples)
    llm_client = HeuristicLLMClient() if args.mock else LLMClient()

    all_rows: list[dict[str, Any]] = []
    for version in args.versions:
        all_rows.extend(evaluate_version(version, samples, llm_client))

    metrics = summarize(all_rows)
    write_results(all_rows, args.results)
    write_report(
        rows=all_rows,
        summary=metrics,
        samples_count=len(samples),
        mode="mock" if args.mock else "real-llm",
        path=args.report,
    )
    print(f"Wrote {args.results}")
    print(f"Wrote {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
