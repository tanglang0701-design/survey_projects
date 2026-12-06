from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token
from app.models import AgentSSOCode, AIPointTransaction, User
from app.schemas.agent import (
    AgentCodeOut,
    AgentExchangeOut,
    AIPointsConsumeIn,
    AIPointsConsumeOut,
)
from app.schemas.auth import UserOut

CODE_TTL_SECONDS = 60


def _hash_code(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def create_agent_code(db: Session, user: User) -> AgentCodeOut:
    code = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=CODE_TTL_SECONDS)
    row = AgentSSOCode(
        code_hash=_hash_code(code),
        user_id=user.id,
        expires_at=expires_at,
    )
    db.add(row)
    db.commit()
    return AgentCodeOut(code=code, expires_at=expires_at)


def exchange_agent_code(db: Session, code: str) -> AgentExchangeOut:
    now = datetime.now(timezone.utc)
    row = db.scalar(
        select(AgentSSOCode)
        .where(
            AgentSSOCode.code_hash == _hash_code(code),
            AgentSSOCode.used_at.is_(None),
            AgentSSOCode.expires_at > now,
        )
        .with_for_update()
    )
    if not row:
        raise HTTPException(401, "授权码无效或已过期")

    user = db.get(User, row.user_id)
    if not user:
        raise HTTPException(401, "用户不存在")
    if not user.is_active:
        raise HTTPException(403, "账号已停用")

    row.used_at = now
    db.commit()

    return AgentExchangeOut(
        access_token=create_access_token(user),
        expires_in=settings.jwt_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )


def get_ai_points_balance(db: Session, user_id: int) -> int:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(404, "用户不存在")
    return user.ai_points_balance


def consume_ai_points(db: Session, payload: AIPointsConsumeIn) -> AIPointsConsumeOut:
    existing = db.scalar(
        select(AIPointTransaction).where(
            AIPointTransaction.idempotency_key == payload.idempotency_key
        )
    )
    if existing:
        user = db.get(User, existing.user_id)
        return AIPointsConsumeOut(
            balance=user.ai_points_balance if user else 0,
            deducted=existing.points,
            unpaid_points=0,
        )

    user = db.scalar(
        select(User).where(User.id == payload.user_id).with_for_update()
    )
    if not user:
        raise HTTPException(404, "用户不存在")

    balance = max(user.ai_points_balance, 0)
    deducted = min(payload.points, balance)
    unpaid = payload.points - deducted
    if deducted > 0:
        user.ai_points_balance = balance - deducted
        tx = AIPointTransaction(
            user_id=user.id,
            points=deducted,
            type="consume",
            reason=payload.reason,
            idempotency_key=payload.idempotency_key,
            balance_after=user.ai_points_balance,
        )
        db.add(tx)

    try:
        db.commit()
    except IntegrityError:
        # 并发重复请求：回滚后按已存在的流水返回。
        db.rollback()
        existing = db.scalar(
            select(AIPointTransaction).where(
                AIPointTransaction.idempotency_key == payload.idempotency_key
            )
        )
        user = db.get(User, payload.user_id)
        return AIPointsConsumeOut(
            balance=user.ai_points_balance if user else 0,
            deducted=existing.points if existing else 0,
            unpaid_points=0,
        )

    db.refresh(user)
    return AIPointsConsumeOut(
        balance=user.ai_points_balance,
        deducted=deducted,
        unpaid_points=unpaid,
    )
