from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.auth import UserOut


class AgentCodeOut(BaseModel):
    code: str
    expires_at: datetime


class AgentExchangeIn(BaseModel):
    code: str = Field(min_length=16, max_length=128)
    model_config = ConfigDict(extra="forbid")


class AgentExchangeOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class AIPointsConsumeIn(BaseModel):
    user_id: int
    points: int = Field(gt=0, le=1_000_000)
    reason: str = Field(min_length=1, max_length=200)
    idempotency_key: str = Field(min_length=8, max_length=64)
    model_config = ConfigDict(extra="forbid")


class AIPointsConsumeOut(BaseModel):
    balance: int
    deducted: int
    unpaid_points: int


class AIPointsBalanceOut(BaseModel):
    balance: int
