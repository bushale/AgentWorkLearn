import pytest

from app.parser import OutputParseError, parse_json_object


def test_parse_pure_json() -> None:
    data = parse_json_object('{"job_type":"实习","agent_related":true}')

    assert data["job_type"] == "实习"
    assert data["agent_related"] is True


def test_parse_markdown_json_code_block() -> None:
    data = parse_json_object('```json\n{"rag_related": false}\n```')

    assert data == {"rag_related": False}


def test_parse_json_surrounded_by_text() -> None:
    data = parse_json_object('结果如下：{"difficulty":"medium"} 请查收')

    assert data["difficulty"] == "medium"


def test_bad_json_raises_clear_error() -> None:
    with pytest.raises(OutputParseError, match="Invalid JSON"):
        parse_json_object('{"job_type": "实习",')
