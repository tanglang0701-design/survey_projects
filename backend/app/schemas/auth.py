from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Username = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_]{3,32}$")]
Password = Annotated[str, StringConstraints(min_length=8, max_length=72)]


def check_password_bytes(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("密码过长")
    return value


class RegisterIn(BaseModel):
    username: Username
    password: Password
    display_name: str | None = Field(default=None, max_length=100)
    model_config = ConfigDict(extra="forbid")

    @field_validator("password")
    @classmethod
    def password_bytes(cls, value: str) -> str:
        return check_password_bytes(value)


class LoginIn(BaseModel):
    username: Username
    password: str = Field(min_length=1, max_length=72)
    model_config = ConfigDict(extra="forbid")


class ChangePasswordIn(BaseModel):
    old_password: str = Field(min_length=1, max_length=72)
    new_password: Password
    model_config = ConfigDict(extra="forbid")

    @field_validator("new_password")
    @classmethod
    def password_bytes(cls, value: str) -> str:
        return check_password_bytes(value)


class UserOut(BaseModel):
    id: int
    username: str
    display_name: str | None = None
    role: str = "user"
    ai_points_balance: int = 0
    model_config = ConfigDict(from_attributes=True)


class AuthOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut
