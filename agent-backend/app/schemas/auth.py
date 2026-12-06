from pydantic import BaseModel, ConfigDict, Field


class SSOIn(BaseModel):
    code: str = Field(min_length=16, max_length=128)
    model_config = ConfigDict(extra="forbid")


class UserOut(BaseModel):
    id: int
    username: str
    display_name: str | None = None
    role: str = "user"
    ai_points_balance: int = 0
    model_config = ConfigDict(extra="ignore")


class SSOOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class MeOut(BaseModel):
    user: UserOut
