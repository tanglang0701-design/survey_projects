import pytest

from app.agent.tools import _normalize_questions, build_survey_tools
from app.api.deps import CurrentUser
from app.core.errors import AppError
from app.kb.pipeline import _split_children, build_chunks
from app.services.artifact_service import _safe_name
from app.services.chat_service import _cost_and_points
from app.services.memory_service import _validate

ALLOWED_TOOLS = {
    "get_me",
    "list_surveys",
    "get_survey",
    "create_survey",
    "update_survey",
    "update_live_survey",
    "publish_survey",
    "close_survey",
    "get_stats",
    "cross_tabulate",
    "list_text_answers",
    "list_responses",
    "export_responses",
    "get_webpage_html",
    "create_webpage",
    "get_report_data",
    "get_guide",
    "search_help",
    "ask_user_questions",
    "save_artifact",
    "read_artifact",
    "list_artifacts",
    "save_memory",
    "list_memories",
    "forget_memory",
}


def test_tool_allowlist():
    user = CurrentUser(
        id=1,
        username="test",
        display_name=None,
        role="user",
        ai_points_balance=100,
        access_token="dummy",
    )
    tools = build_survey_tools(user, 1)
    names = {tool.name for tool in tools}
    assert names == ALLOWED_TOOLS


def test_chunking_metadata():
    body = "## 第一节\n\n发布后不能修改题目结构。\n\n## 第二节\n\n网页可以修改 HTML。"
    chunks = build_chunks(
        "survey-edit",
        {"title": "问卷编辑", "audience": "creator"},
        "问卷编辑",
        body,
        "hash",
    )
    assert chunks
    assert chunks[0].metadata["doc_slug"] == "survey-edit"
    assert chunks[0].metadata["product_area"] == "survey"
    assert "问卷编辑" in chunks[0].page_content
    assert chunks[0].metadata["source_url"].endswith("/help/survey-edit")


def test_child_split_limit():
    chunks = _split_children("段落。" * 300, limit=200)
    assert chunks
    assert all(len(chunk) <= 260 for chunk in chunks)


def test_points_formula():
    cost, points = _cost_and_points(10_000, 2_000)
    assert round(cost, 6) == 0.036
    assert points == 36
    assert _cost_and_points(0, 0) == (0.0, 0)


def test_memory_validation():
    with pytest.raises(AppError):
        _validate("Bad-Key", "value", "preference")
    with pytest.raises(AppError):
        _validate("ok_key", "password=abc", "preference")
    key, value = _validate("report_tone", " 正式、简洁 ", "style")
    assert key == "report_tone"
    assert value == "正式、简洁"


def test_artifact_name_sanitized():
    assert "/" not in _safe_name("../../secret.txt")
    assert _safe_name("") == "artifact"


def test_normalize_questions_options():
    questions = _normalize_questions(
        [
            {
                "type": "single_choice",
                "title": "满意吗",
                "options": ["满意", "不满意"],
            }
        ]
    )
    assert questions is not None
    assert questions[0]["options"] == [{"label": "满意"}, {"label": "不满意"}]

    jsonl = '{"type":"text","title":"建议"}\n{"type":"rating","title":"评分"}'
    parsed = _normalize_questions(jsonl)
    assert parsed is not None and len(parsed) == 2


def test_normalize_questions_aliases_and_settings():
    parsed = _normalize_questions(
        [
            {
                "type": "single",
                "title": "单选题",
                "required": True,
                "options": ["A", "B"],
                "id": 99,
            },
            {
                "type": "multi",
                "title": "多选题",
                "options": [{"label": "A", "extra": "x"}],
                "max_select": 3,
            },
            {
                "type": "rating",
                "title": "评分题",
                "max": 5,
                "min_label": "低",
                "max_label": "高",
            },
        ]
    )
    assert parsed is not None
    assert parsed[0]["type"] == "single_choice"
    assert parsed[0]["settings"] == {}
    assert parsed[0]["options"] == [{"label": "A"}, {"label": "B"}]
    assert "id" not in parsed[0]
    assert parsed[1]["type"] == "multiple_choice"
    assert parsed[1]["settings"]["max_selected"] == 3
    assert parsed[2]["settings"]["min_label"] == "低"
    assert "max" not in parsed[2]
