from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreateIn(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    model_config = ConfigDict(extra="forbid")


class ConversationUpdateIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    model_config = ConfigDict(extra="forbid")


class ConversationOut(BaseModel):
    id: int
    title: str
    status: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ConversationListOut(BaseModel):
    items: list[ConversationOut]
    total: int
    page: int
    page_size: int


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    reasoning: str | None = None
    tool_calls: list[dict[str, Any]] | None = None
    tool_call_id: str | None = None
    status: str
    model: str | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    points: int = 0
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ConversationDetailOut(ConversationOut):
    messages: list[MessageOut] = Field(default_factory=list)


class ChatIn(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    model_config = ConfigDict(extra="forbid")


class ResumeDecisionIn(BaseModel):
    confirmation_id: str = Field(min_length=8, max_length=64)
    decision: str = Field(pattern=r"^(approve|reject|respond)$")
    note: str | None = Field(default=None, max_length=500)
    message: str | None = Field(default=None, max_length=4000)
    model_config = ConfigDict(extra="forbid")


class ResumeIn(BaseModel):
    confirmation_id: str | None = Field(default=None, min_length=8, max_length=64)
    decision: str | None = Field(
        default=None, pattern=r"^(approve|reject|respond)$"
    )
    note: str | None = Field(default=None, max_length=500)
    message: str | None = Field(default=None, max_length=4000)
    decisions: list[ResumeDecisionIn] | None = None
    model_config = ConfigDict(extra="forbid")


class PendingConfirmationOut(BaseModel):
    id: str
    run_id: str
    action_index: int = 0
    tool_name: str
    arguments: dict[str, Any]
    preview: dict[str, Any]
    status: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class PendingListOut(BaseModel):
    items: list[PendingConfirmationOut]
