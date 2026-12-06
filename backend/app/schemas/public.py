from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.base import QuestionType, SurveyType


class AnswerIn(BaseModel):
    question_id: int
    option_ids: list[int] | None = None
    text_value: str | None = None
    number_value: float | None = None
    model_config = ConfigDict(extra="forbid")


class SubmissionIn(BaseModel):
    submission_token: UUID | None = None
    duration_seconds: int | None = Field(default=None, ge=0, le=86400)
    answers: list[AnswerIn] = Field(default_factory=list)
    model_config = ConfigDict(extra="forbid")


class SubmitOut(BaseModel):
    response_id: int
    message: str = "提交成功"


class PublicConfigOut(BaseModel):
    allow_registration: bool
    max_html_size: int


class PublicQuestionOut(BaseModel):
    id: int
    type: QuestionType
    title: str
    description: str
    required: bool
    settings: dict
    options: list[dict]


class PublicNormalOut(BaseModel):
    type: SurveyType
    title: str
    description: str
    status: str
    closes_at: datetime | None = None
    settings: dict
    questions: list[PublicQuestionOut]


class PublicWebpageOut(BaseModel):
    type: SurveyType
    title: str
    description: str
    status: str
    raw_url: str


class PublicClosedOut(BaseModel):
    type: SurveyType
    title: str
    description: str
    status: str
