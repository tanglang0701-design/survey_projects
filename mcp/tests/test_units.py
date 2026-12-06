import pytest

from survey_mcp.auth import ToolError
from survey_mcp.sampling import evenly_sample
from survey_mcp.tools_common import summarize_survey
from survey_mcp.tools_survey import (
    convert_question,
    parse_questions_jsonl,
    resolve_questions,
)


def test_evenly_sample_returns_all_when_under_limit():
    items = [1, 2, 3]
    assert evenly_sample(items, 5) == [1, 2, 3]


def test_evenly_sample_is_deterministic_and_limited():
    items = list(range(100))
    first = evenly_sample(items, 10)
    second = evenly_sample(items, 10)
    assert first == second
    assert len(first) == 10
    assert first[0] == 0
    assert first[-1] < 100


def test_convert_single_choice_clears_settings_and_builds_options():
    result = convert_question(
        {
            "type": "single_choice",
            "title": "部门",
            "required": True,
            "options": ["研发", "产品"],
            "max": 5,
        }
    )
    assert result["settings"] == {}
    assert result["options"] == [{"label": "研发"}, {"label": "产品"}]


def test_convert_text_drops_options_and_keeps_settings():
    result = convert_question(
        {
            "type": "text",
            "title": "建议",
            "options": ["不应出现"],
            "multiline": True,
            "max_length": 500,
        }
    )
    assert result["options"] == []
    assert result["settings"] == {"multiline": True, "max_length": 500}


def test_convert_rating_keeps_max():
    result = convert_question(
        {"type": "rating", "title": "满意度", "max": 10}
    )
    assert result["settings"] == {"max": 10}
    assert result["options"] == []


def test_summarize_webpage_hides_html_and_adds_size():
    result = summarize_survey(
        {
            "id": 1,
            "type": "webpage",
            "title": "介绍",
            "html_content": "<html>你好</html>",
        }
    )
    assert "html_content" not in result
    assert result["html_size"] > 0


def test_summarize_normal_adds_question_count():
    result = summarize_survey(
        {
            "id": 1,
            "type": "normal",
            "title": "问卷",
            "html_content": None,
            "questions": [{}, {}],
        }
    )
    assert result["question_count"] == 2


def test_parse_questions_jsonl_ignores_blank_and_comment_lines():
    text = """
    {"type": "single_choice", "title": "部门"}
    # 这是注释
    {"type": "rating", "title": "满意度"}
    """
    questions = parse_questions_jsonl(text)
    assert len(questions) == 2
    assert questions[0]["title"] == "部门"
    assert questions[1]["type"] == "rating"


def test_parse_questions_jsonl_reports_line_number():
    text = '{"type": "text", "title": "建议"}\n{not-json}'
    with pytest.raises(ToolError) as exc:
        parse_questions_jsonl(text)
    assert "第 2 行" in str(exc.value)


def test_parse_questions_jsonl_rejects_non_object_line():
    with pytest.raises(ToolError) as exc:
        parse_questions_jsonl('["not", "an", "object"]')
    assert "JSON 对象" in str(exc.value)


def test_parse_questions_jsonl_rejects_empty_input():
    with pytest.raises(ToolError):
        parse_questions_jsonl("\n# only comment\n")


def test_resolve_questions_accepts_json_array():
    questions = [{"type": "text", "title": "建议"}]
    assert resolve_questions(questions, None, required=True) == questions


def test_resolve_questions_accepts_jsonl():
    result = resolve_questions(
        None, '{"type": "text", "title": "建议"}', required=True
    )
    assert result == [{"type": "text", "title": "建议"}]


def test_resolve_questions_rejects_both_formats():
    with pytest.raises(ToolError) as exc:
        resolve_questions(
            [{"type": "text", "title": "A"}],
            '{"type": "text", "title": "B"}',
            required=True,
        )
    assert "只能选一种" in str(exc.value)


def test_resolve_questions_requires_questions_when_creating():
    with pytest.raises(ToolError):
        resolve_questions(None, None, required=True)


def test_resolve_questions_allows_none_when_updating():
    assert resolve_questions(None, None, required=False) is None
