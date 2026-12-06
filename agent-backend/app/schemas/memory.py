from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MemoryCreateIn(BaseModel):
    key: str = Field(min_length=2, max_length=64)
    value: str = Field(min_length=1, max_length=1000)
    category: str = "preference"
    model_config = ConfigDict(extra="forbid")


class MemoryUpdateIn(BaseModel):
    value: str | None = Field(default=None, min_length=1, max_length=1000)
    category: str | None = None
    model_config = ConfigDict(extra="forbid")


class MemoryClearIn(BaseModel):
    confirm: bool = False
    model_config = ConfigDict(extra="forbid")


class MemoryOut(BaseModel):
    id: int
    key: str
    value: str
    category: str
    source_conversation_id: int | None = None
    created_at: datetime
    updated_at: datetime
    expires_at: datetime


class MemoryListOut(BaseModel):
    items: list[MemoryOut]
    total: int
    max_items: int
