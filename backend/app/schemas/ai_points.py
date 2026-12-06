from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AIPointTransactionOut(BaseModel):
    id: int
    points: int
    type: str
    reason: str
    balance_after: int | None = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AIPointsOut(BaseModel):
    balance: int
    items: list[AIPointTransactionOut]
    total: int
    page: int
    page_size: int
