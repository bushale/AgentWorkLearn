from pathlib import Path

from app.schemas import PromptVersion


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROMPTS_DIR = PROJECT_ROOT / "prompts"

PROMPT_FILES: dict[str, str] = {
    "v1_basic": "jd_extract_v1_basic.txt",
    "v2_rules": "jd_extract_v2_rules.txt",
    "v3_few_shot": "jd_extract_v3_few_shot.txt",
}


class PromptNotFoundError(ValueError):
    """Raised when a prompt version is unknown or the file is missing."""


def available_prompt_versions() -> list[str]:
    return list(PROMPT_FILES.keys())


def get_prompt_path(prompt_version: PromptVersion | str) -> Path:
    filename = PROMPT_FILES.get(str(prompt_version))
    if filename is None:
        raise PromptNotFoundError(f"Unsupported prompt version: {prompt_version}")

    path = PROMPTS_DIR / filename
    if not path.exists():
        raise PromptNotFoundError(f"Prompt file not found: {path}")
    return path


def load_prompt(prompt_version: PromptVersion | str) -> str:
    path = get_prompt_path(prompt_version)
    return path.read_text(encoding="utf-8")
