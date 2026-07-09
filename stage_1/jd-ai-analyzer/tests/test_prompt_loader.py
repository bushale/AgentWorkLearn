import pytest

from app.prompt_loader import PromptNotFoundError, available_prompt_versions, load_prompt


def test_prompt_can_load() -> None:
    prompt = load_prompt("v1_basic")

    assert "PROMPT_VERSION: v1_basic" in prompt
    assert "{{JD_TEXT}}" in prompt


def test_prompt_versions_are_available() -> None:
    assert available_prompt_versions() == ["v1_basic", "v2_rules", "v3_few_shot"]


def test_unknown_prompt_version_raises_clear_error() -> None:
    with pytest.raises(PromptNotFoundError, match="Unsupported prompt version"):
        load_prompt("not_exists")
