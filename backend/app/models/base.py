from enum import StrEnum

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class Role(StrEnum):
    user = "user"
    admin = "admin"


class SurveyType(StrEnum):
    normal = "normal"
    webpage = "webpage"


class SurveyStatus(StrEnum):
    draft = "draft"
    published = "published"
    closed = "closed"


class QuestionType(StrEnum):
    single_choice = "single_choice"
    multiple_choice = "multiple_choice"
    text = "text"
    rating = "rating"
