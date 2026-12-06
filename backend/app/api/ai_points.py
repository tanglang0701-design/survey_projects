from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.db import get_db
from app.models import AIPointTransaction, User
from app.schemas.ai_points import AIPointTransactionOut, AIPointsOut

router = APIRouter()


@router.get("", response_model=AIPointsOut)
def list_my_ai_points(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total = (
        db.scalar(
            select(func.count())
            .select_from(AIPointTransaction)
            .where(AIPointTransaction.user_id == user.id)
        )
        or 0
    )
    rows = db.scalars(
        select(AIPointTransaction)
        .where(AIPointTransaction.user_id == user.id)
        .order_by(
            AIPointTransaction.created_at.desc(),
            AIPointTransaction.id.desc(),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return AIPointsOut(
        balance=user.ai_points_balance,
        items=[AIPointTransactionOut.model_validate(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
    )
