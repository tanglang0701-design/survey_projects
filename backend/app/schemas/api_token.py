from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ApiTokenCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    expires_in_days: int | None = Field(default=90, ge=1, le=365)
    model_config = ConfigDict(extra="forbid")

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("名称不能为空")
        return value


class ApiTokenOut(BaseModel):
    id: int
    name: str
    token_prefix: str
    expires_at: datetime | None
    last_used_at: datetime | None
    revoked_at: datetime | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ApiTokenCreatedOut(ApiTokenOut):
    token: str


class ApiTokenListOut(BaseModel):
    items: list[ApiTokenOut]
