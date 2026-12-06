from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException

from app.schemas.survey import QuestionIn, normalize_question_settings
from app.utils.csv_safe import csv_safe
from app.utils.time import is_expired


def test_csv_safe_prefixes_formula_characters():
    assert csv_safe("=1+1") == "'=1+1"
    assert csv_safe("+42") == "'+42"
    assert csv_safe("-42") == "'-42"
    assert csv_safe("@SUM(A1)") == "'@SUM(A1)"
    assert csv_safe("普通文本") == "普通文本"


def test_is_expired():
    past = datetime.now(timezone.utc) - timedelta(minutes=1)
    future = datetime.now(timezone.utc) + timedelta(minutes=1)
    assert is_expired(past) is True
    assert is_expired(future) is False
    assert is_expired(None) is False


def test_single_choice_settings_must_be_empty():
    question = QuestionIn(type="single_choice", settings={}, options=[])
    assert normalize_question_settings(question) == {}


def test_text_settings_are_normalized():
    question = QuestionIn(type="text", settings={"max_length": 100})
    settings = normalize_question_settings(question)
    assert settings["max_length"] == 100
    assert settings["multiline"] is False


def test_multiple_choice_rejects_invalid_range():
    question = QuestionIn(
        type="multiple_choice",
        required=False,
        settings={"min_selected": 3, "max_selected": 2},
        options=[],
    )
    with pytest.raises(HTTPException):
        normalize_question_settings(question)
