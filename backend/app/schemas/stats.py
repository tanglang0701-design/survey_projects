from datetime import datetime

from pydantic import BaseModel


class TextAnswerOut(BaseModel):
    answer_id: int
    response_id: int
    text_value: str
    submitted_at: datetime


class TextAnswerPage(BaseModel):
    items: list[TextAnswerOut]
    total: int
    page: int
    page_size: int
