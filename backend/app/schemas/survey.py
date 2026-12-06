from datetime import datetime
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from app.core.config import settings as app_settings
from app.models.base import QuestionType, SurveyStatus, SurveyType


class SurveySettings(BaseModel):
    thank_you_text: str = Field(default="感谢您的参与！", max_length=500)
    footer_text: str = Field(default="", max_length=500)
    model_config = ConfigDict(extra="forbid")


class TextSettings(BaseModel):
    multiline: bool = False
    max_length: int = Field(default=200, ge=1, le=5000)
    placeholder: str = Field(default="", max_length=200)
    model_config = ConfigDict(extra="forbid")


class MultipleChoiceSettings(BaseModel):
    min_selected: int = Field(default=1, ge=0, le=50)
    max_selected: int | None = Field(default=None, ge=1, le=50)
    model_config = ConfigDict(extra="forbid")


class RatingSettings(BaseModel):
    max: int = Field(default=5, ge=2, le=10)
    min_label: str = Field(default="", max_length=50)
    max_label: str = Field(default="", max_length=50)
    model_config = ConfigDict(extra="forbid")


class OptionIn(BaseModel):
    label: str = Field(default="", max_length=200)
    model_config = ConfigDict(extra="forbid")


class QuestionIn(BaseModel):
    type: QuestionType
    title: str = Field(default="", max_length=500)
    description: str = Field(default="", max_length=1000)
    required: bool = False
    settings: dict[str, Any] = Field(default_factory=dict)
    options: list[OptionIn] = Field(default_factory=list)
    model_config = ConfigDict(extra="forbid")


class SurveyCreateIn(BaseModel):
    type: SurveyType
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    closes_at: datetime | None = None
    html_content: str | None = None
    model_config = ConfigDict(extra="forbid")

    @field_validator("closes_at")
    @classmethod
    def closes_at_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("closes_at 必须带时区")
        return value


class SurveyUpdateIn(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    closes_at: datetime | None = None
    settings: dict[str, Any] | None = None
    questions: list[QuestionIn] | None = None
    html_content: str | None = None
    model_config = ConfigDict(extra="forbid")

    @field_validator("closes_at")
    @classmethod
    def closes_at_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("closes_at 必须带时区")
        return value


class OptionOut(BaseModel):
    id: int
    label: str
    sort_order: int
    model_config = ConfigDict(from_attributes=True)


class QuestionOut(BaseModel):
    id: int
    type: QuestionType
    title: str
    description: str
    required: bool
    sort_order: int
    settings: dict[str, Any]
    options: list[OptionOut]
    model_config = ConfigDict(from_attributes=True)


class SurveyListItemOut(BaseModel):
    id: int
    type: SurveyType
    slug: str
    title: str
    status: SurveyStatus
    response_count: int
    view_count: int
    public_url: str
    created_at: datetime
    closes_at: datetime | None


class SurveyDetailOut(BaseModel):
    id: int
    type: SurveyType
    slug: str
    title: str
    description: str
    status: SurveyStatus
    settings: dict[str, Any]
    closes_at: datetime | None
    published_at: datetime | None
    public_url: str
    view_count: int
    response_count: int = 0
    html_content: str | None
    questions: list[QuestionOut]


def _settings_error(exc: ValidationError, label: str) -> HTTPException:
    first = exc.errors()[0] if exc.errors() else {}
    return HTTPException(422, f"{label}不合法：{first.get('msg', '请检查设置')}")


def normalize_survey_settings(settings: dict[str, Any]) -> dict[str, Any]:
    try:
        return SurveySettings(**settings).model_dump()
    except ValidationError as exc:
        raise _settings_error(exc, "问卷设置")


def normalize_question_settings(question: QuestionIn) -> dict[str, Any]:
    if question.type == QuestionType.single_choice:
        if question.settings:
            raise HTTPException(422, "单选题不需要设置项")
        return {}

    if question.type == QuestionType.multiple_choice:
        try:
            config = MultipleChoiceSettings(**question.settings)
        except ValidationError as exc:
            raise _settings_error(exc, "多选题设置")
        if config.max_selected is not None and config.max_selected < config.min_selected:
            raise HTTPException(422, "多选最大数量不能小于最小数量")
        if question.required and config.min_selected < 1:
            raise HTTPException(422, "必填多选至少选择 1 项")
        return config.model_dump()

    if question.type == QuestionType.text:
        if question.options:
            raise HTTPException(422, "填空题不支持选项")
        try:
            config = TextSettings(**question.settings)
        except ValidationError as exc:
            raise _settings_error(exc, "填空题设置")
        if config.max_length > app_settings.max_text_length:
            raise HTTPException(422, "填空长度超过上限")
        return config.model_dump()

    if question.type == QuestionType.rating:
        if question.options:
            raise HTTPException(422, "评分题不支持选项")
        try:
            return RatingSettings(**question.settings).model_dump()
        except ValidationError as exc:
            raise _settings_error(exc, "评分题设置")

    raise HTTPException(422, "未知题型")
