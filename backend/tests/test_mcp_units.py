from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace

import jwt
import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.models import QuestionType, SurveyType
from app.services.api_token_service import (
    TOKEN_PREFIX,
    hash_api_token,
    is_token_expired,
)
from app.services.cross_tab_service import build_cross_tab
from app.services.export_link_service import (
    EXPORT_LINK_TTL,
    create_export_link,
    decode_export_token,
)
from app.services.response_service import _answer_payload


def _option(option_id: int, label: str, sort_order: int):
    return SimpleNamespace(id=option_id, label=label, sort_order=sort_order)


def _question(
    question_id: int,
    question_type: str,
    title: str,
    options: list,
):
    return SimpleNamespace(
        id=question_id,
        survey_id=10,
        type=question_type,
        title=title,
        options=options,
    )


def test_api_token_hash_is_stable_and_sha256_sized():
    raw = f"{TOKEN_PREFIX}abc"
    assert hash_api_token(raw) == hash_api_token(raw)
    assert len(hash_api_token(raw)) == 64


def test_is_token_expired_handles_none_past_and_future():
    now = datetime.now(timezone.utc)
    assert is_token_expired(None, now) is False
    assert is_token_expired(now - timedelta(seconds=1), now) is True
    assert is_token_expired(now + timedelta(seconds=1), now) is False


def test_build_cross_tab_percentages_and_missing_values():
    row_question = _question(
        1,
        QuestionType.single_choice,
        "性别",
        [_option(11, "男", 0), _option(12, "女", 1)],
    )
    col_question = _question(
        2,
        QuestionType.single_choice,
        "最喜欢的服务员",
        [_option(21, "小王", 0), _option(22, "小李", 1)],
    )

    result = build_cross_tab(
        row_question,
        col_question,
        base=4,
        counts={(11, 21): 3, (11, 22): 1},
        row_totals={11: 4, 12: 0},
        col_totals={21: 3, 22: 1},
    )

    assert result["base"] == 4
    assert result["rows"][0]["option"]["label"] == "男"
    assert result["rows"][0]["cells"][0]["count"] == 3
    assert result["rows"][0]["cells"][0]["row_percent"] == 75.0
    assert result["rows"][0]["cells"][0]["col_percent"] == 100.0
    # 没有出现的组合补 0，不报错
    assert result["rows"][1]["cells"][0]["count"] == 0
    assert result["rows"][1]["cells"][0]["row_percent"] == 0.0


def test_build_cross_tab_notes_multiple_choice():
    row_question = _question(
        1,
        QuestionType.multiple_choice,
        "参与环节",
        [_option(11, "A", 0)],
    )
    col_question = _question(
        2,
        QuestionType.single_choice,
        "满意度",
        [_option(21, "满意", 0)],
    )
    result = build_cross_tab(
        row_question,
        col_question,
        base=2,
        counts={},
        row_totals={},
        col_totals={},
    )
    assert any("多选题" in note for note in result["notes"])


def test_answer_payload_respects_anonymize_and_text_switch():
    question = _question(1, QuestionType.text, "建议", [])
    answer = SimpleNamespace(
        id=99,
        option_ids=None,
        number_value=None,
        text_value="希望增加夜间场次",
    )

    visible = _answer_payload(question, answer, {}, True, False)
    assert visible["text_value"] == "希望增加夜间场次"
    assert visible["answer_id"] == 99

    hidden = _answer_payload(question, answer, {}, False, True)
    assert hidden["text_length"] == len("希望增加夜间场次")
    assert "text_value" not in hidden
    assert "answer_id" not in hidden


def test_answer_payload_formats_choice_and_rating():
    choice_question = _question(1, QuestionType.multiple_choice, "环节", [])
    choice_answer = SimpleNamespace(
        id=1,
        option_ids=[21, 22],
        number_value=None,
        text_value=None,
    )
    choice = _answer_payload(
        choice_question,
        choice_answer,
        {21: "主题分享", 22: "自由交流"},
        True,
        True,
    )
    assert choice["option_labels"] == ["主题分享", "自由交流"]

    rating_question = _question(2, QuestionType.rating, "满意度", [])
    rating_answer = SimpleNamespace(
        id=2,
        option_ids=None,
        number_value=Decimal("4.00"),
        text_value=None,
    )
    rating = _answer_payload(rating_question, rating_answer, {}, True, True)
    assert rating["number_value"] == 4


def test_export_link_round_trip():
    survey = SimpleNamespace(
        id=12,
        owner_id=7,
        type=SurveyType.normal,
    )
    url, expires_at = create_export_link(survey, "csv")

    assert url.endswith("/api/public/exports/" + url.rsplit("/", 1)[-1])
    assert expires_at - datetime.now(timezone.utc) <= EXPORT_LINK_TTL

    token = url.rsplit("/", 1)[-1]
    payload = decode_export_token(token)
    assert payload["sid"] == 12
    assert payload["uid"] == 7
    assert payload["fmt"] == "csv"


def test_export_link_rejects_webpage():
    survey = SimpleNamespace(id=12, owner_id=7, type=SurveyType.webpage)
    with pytest.raises(HTTPException) as exc:
        create_export_link(survey, "csv")
    assert exc.value.status_code == 409


def test_export_link_rejects_expired_token():
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sid": 1,
            "uid": 1,
            "fmt": "csv",
            "purpose": "export",
            "exp": now - timedelta(seconds=1),
        },
        settings.secret_key,
        algorithm="HS256",
    )
    with pytest.raises(HTTPException) as exc:
        decode_export_token(token)
    assert exc.value.status_code == 401
