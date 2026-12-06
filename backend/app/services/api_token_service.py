import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import ApiToken, User
from app.schemas.api_token import ApiTokenCreateIn

TOKEN_PREFIX = "svt_"
TOKEN_BYTES = 32
MAX_ACTIVE_TOKENS = 10
LAST_USED_THROTTLE_SECONDS = 60


def hash_api_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def is_token_expired(expires_at: datetime | None, now: datetime | None = None) -> bool:
    if expires_at is None:
        return False
    return _ensure_aware(expires_at) <= (now or _now())


def create_api_token(
    db: Session,
    user: User,
    payload: ApiTokenCreateIn,
) -> tuple[ApiToken, str]:
    active_count = (
        db.scalar(
            select(func.count())
            .select_from(ApiToken)
            .where(
                ApiToken.user_id == user.id,
                ApiToken.revoked_at.is_(None),
            )
        )
        or 0
    )
    if active_count >= MAX_ACTIVE_TOKENS:
        raise HTTPException(409, "有效 Token 数量已达上限，请先吊销不用的 Token")

    raw = TOKEN_PREFIX + secrets.token_urlsafe(TOKEN_BYTES)
    now = _now()
    expires_at = (
        None
        if payload.expires_in_days is None
        else now + timedelta(days=payload.expires_in_days)
    )

    token = ApiToken(
        user_id=user.id,
        name=payload.name,
        token_hash=hash_api_token(raw),
        token_prefix=raw[:12],
        expires_at=expires_at,
    )
    db.add(token)
    db.commit()
    db.refresh(token)
    return token, raw


def list_api_tokens(db: Session, user: User) -> list[ApiToken]:
    return list(
        db.scalars(
            select(ApiToken)
            .where(ApiToken.user_id == user.id)
            .order_by(ApiToken.created_at.desc(), ApiToken.id.desc())
            .limit(100)
        ).all()
    )


def revoke_api_token(db: Session, user: User, token_id: int) -> None:
    token = db.scalar(
        select(ApiToken).where(
            ApiToken.id == token_id,
            ApiToken.user_id == user.id,
        )
    )
    if not token:
        raise HTTPException(404, "Token 不存在")
    if token.revoked_at is None:
        token.revoked_at = _now()
        db.commit()


def authenticate_api_token(db: Session, raw: str) -> User | None:
    if not raw.startswith(TOKEN_PREFIX):
        return None

    token = db.scalar(
        select(ApiToken).where(ApiToken.token_hash == hash_api_token(raw))
    )
    if not token or token.revoked_at is not None:
        return None
    if is_token_expired(token.expires_at):
        return None

    user = db.get(User, token.user_id)
    if not user or not user.is_active:
        return None

    now = _now()
    if (
        token.last_used_at is None
        or (now - _ensure_aware(token.last_used_at)).total_seconds()
        > LAST_USED_THROTTLE_SECONDS
    ):
        token.last_used_at = now
        db.commit()

    return user
