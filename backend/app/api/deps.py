import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.db import get_db
from app.core.security import decode_token
from app.models import Question, Survey, User
from app.services.api_token_service import TOKEN_PREFIX, authenticate_api_token

bearer = HTTPBearer(auto_error=False)


def _load_jwt_user(
    credentials: HTTPAuthorizationCredentials,
    db: Session,
) -> User:
    try:
        payload = decode_token(credentials.credentials)
    except jwt.PyJWTError:
        raise HTTPException(401, "登录已过期，请重新登录")

    user = db.get(User, payload.get("uid"))
    if not user:
        raise HTTPException(401, "用户不存在")
    if not user.is_active:
        raise HTTPException(403, "账号已停用，请联系平台维护人员")
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if not credentials:
        raise HTTPException(401, "未登录")

    if credentials.credentials.startswith(TOKEN_PREFIX):
        user = authenticate_api_token(db, credentials.credentials)
        if not user:
            raise HTTPException(401, "Token 无效或已过期")
        return user

    return _load_jwt_user(credentials, db)


def get_jwt_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    """只接受登录 JWT，用于 Token 管理接口，避免 API Token 自举。"""
    if not credentials or credentials.credentials.startswith(TOKEN_PREFIX):
        raise HTTPException(401, "请先登录后再管理 Token")
    return _load_jwt_user(credentials, db)


def get_owned_survey(
    db: Session,
    survey_id: int,
    user: User,
    with_questions: bool = False,
) -> Survey:
    stmt = select(Survey).where(
        Survey.id == survey_id,
        Survey.owner_id == user.id,
    )
    if with_questions:
        stmt = stmt.options(
            selectinload(Survey.questions).selectinload(Question.options)
        )
    survey = db.scalar(stmt)
    if not survey:
        raise HTTPException(404, "问卷不存在")
    return survey
