import secrets

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.schemas.agent import (
    AgentExchangeIn,
    AgentExchangeOut,
    AIPointsBalanceOut,
    AIPointsConsumeIn,
    AIPointsConsumeOut,
)
from app.services.agent_service import (
    consume_ai_points,
    exchange_agent_code,
    get_ai_points_balance,
)

router = APIRouter()


def require_internal_token(x_internal_token: str = Header(default="")) -> None:
    if not settings.internal_api_token:
        raise HTTPException(503, "内部接口未配置")
    if not secrets.compare_digest(x_internal_token, settings.internal_api_token):
        raise HTTPException(401, "内部令牌无效")


@router.post(
    "/agent/exchange",
    response_model=AgentExchangeOut,
    dependencies=[Depends(require_internal_token)],
)
def exchange_agent_code_endpoint(
    payload: AgentExchangeIn,
    db: Session = Depends(get_db),
):
    return exchange_agent_code(db, payload.code)


@router.post(
    "/ai-points/consume",
    response_model=AIPointsConsumeOut,
    dependencies=[Depends(require_internal_token)],
)
def consume_ai_points_endpoint(
    payload: AIPointsConsumeIn,
    db: Session = Depends(get_db),
):
    return consume_ai_points(db, payload)


@router.get(
    "/ai-points/{user_id}",
    response_model=AIPointsBalanceOut,
    dependencies=[Depends(require_internal_token)],
)
def get_ai_points_balance_endpoint(
    user_id: int,
    db: Session = Depends(get_db),
):
    return AIPointsBalanceOut(balance=get_ai_points_balance(db, user_id))
