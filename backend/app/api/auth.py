from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_jwt_user
from app.core.db import get_db
from app.models import User
from app.schemas.agent import AgentCodeOut
from app.schemas.auth import (
    AuthOut,
    ChangePasswordIn,
    LoginIn,
    RegisterIn,
    UserOut,
)
from app.services.agent_service import create_agent_code
from app.services.auth_service import change_password, login_user, register_user

router = APIRouter()


@router.post("/register", response_model=AuthOut, status_code=201)
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    return register_user(db, payload)


@router.post("/login", response_model=AuthOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    return login_user(db, payload)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/agent-code", response_model=AgentCodeOut)
def agent_code(
    user: User = Depends(get_jwt_user),
    db: Session = Depends(get_db),
):
    """生成 60 秒一次性授权码，供 Agent 子域换取短期 JWT。"""
    return create_agent_code(db, user)


@router.post("/change-password")
def change_my_password(
    payload: ChangePasswordIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    change_password(db, user, payload)
    return {"message": "密码已修改"}
