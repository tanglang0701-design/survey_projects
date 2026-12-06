from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models import AIPointTransaction, User
from app.schemas.auth import (
    AuthOut,
    ChangePasswordIn,
    LoginIn,
    RegisterIn,
    UserOut,
)


def _user_out(user: User) -> UserOut:
    return UserOut.model_validate(user)


def _auth_out(user: User) -> AuthOut:
    return AuthOut(
        access_token=create_access_token(user),
        expires_in=settings.jwt_expire_minutes * 60,
        user=_user_out(user),
    )


def register_user(db: Session, payload: RegisterIn) -> AuthOut:
    if not settings.allow_registration:
        raise HTTPException(403, "暂未开放注册")

    username = payload.username.lower()
    if db.scalar(select(User.id).where(User.username == username)):
        raise HTTPException(409, "用户名已存在")

    signup_points = max(settings.agent_signup_points, 0)
    user = User(
        username=username,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name or None,
        ai_points_balance=signup_points,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    try:
        db.flush()
        if signup_points > 0:
            db.add(
                AIPointTransaction(
                    user_id=user.id,
                    points=signup_points,
                    type="grant",
                    reason="注册赠送",
                    balance_after=signup_points,
                )
            )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "用户名已存在")
    db.refresh(user)
    return _auth_out(user)


def login_user(db: Session, payload: LoginIn) -> AuthOut:
    username = payload.username.lower()
    user = db.scalar(select(User).where(User.username == username))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "用户名或密码错误")
    if not user.is_active:
        raise HTTPException(403, "账号已停用，请联系平台维护人员")

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    return _auth_out(user)


def change_password(db: Session, user: User, payload: ChangePasswordIn) -> None:
    if not verify_password(payload.old_password, user.password_hash):
        raise HTTPException(400, "旧密码不正确")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
