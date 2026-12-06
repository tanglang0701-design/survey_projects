from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.errors import AppError
from app.schemas.auth import UserOut
from app.services.main_api import main_api

bearer = HTTPBearer(auto_error=False)

_CACHE_TTL_SECONDS = 60.0
_user_cache: dict[str, tuple[float, "CurrentUser"]] = {}


@dataclass(frozen=True)
class CurrentUser:
    id: int
    username: str
    display_name: str | None
    role: str
    ai_points_balance: int
    access_token: str


def _cache_key(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> CurrentUser:
    if not credentials or not credentials.credentials:
        raise AppError(401, "sso_required", "请从主站重新进入 AI 助手")

    token = credentials.credentials
    key = _cache_key(token)
    now = time.monotonic()
    cached = _user_cache.get(key)
    if cached and cached[0] > now:
        return cached[1]

    try:
        data = await main_api.get_me(token)
    except AppError as exc:
        if exc.status_code == 401:
            _user_cache.pop(key, None)
            raise AppError(401, "sso_required", "登录已过期，请从主站重新进入") from exc
        raise

    user = UserOut.model_validate(data)
    current = CurrentUser(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        role=user.role,
        ai_points_balance=user.ai_points_balance,
        access_token=token,
    )
    _user_cache[key] = (now + _CACHE_TTL_SECONDS, current)
    return current


def clear_user_cache(token: str) -> None:
    _user_cache.pop(_cache_key(token), None)
