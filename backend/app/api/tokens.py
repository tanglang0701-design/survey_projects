from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import get_jwt_user
from app.core.db import get_db
from app.models import User
from app.schemas.api_token import (
    ApiTokenCreateIn,
    ApiTokenCreatedOut,
    ApiTokenListOut,
    ApiTokenOut,
)
from app.services.api_token_service import (
    create_api_token,
    list_api_tokens,
    revoke_api_token,
)

router = APIRouter()


@router.get("", response_model=ApiTokenListOut)
def list_mine(
    user: User = Depends(get_jwt_user),
    db: Session = Depends(get_db),
):
    return ApiTokenListOut(
        items=[ApiTokenOut.model_validate(token) for token in list_api_tokens(db, user)]
    )


@router.post("", response_model=ApiTokenCreatedOut, status_code=201)
def create(
    payload: ApiTokenCreateIn,
    user: User = Depends(get_jwt_user),
    db: Session = Depends(get_db),
):
    token, raw = create_api_token(db, user, payload)
    data = ApiTokenOut.model_validate(token).model_dump()
    return ApiTokenCreatedOut(**data, token=raw)


@router.delete("/{token_id}", status_code=204)
def revoke(
    token_id: int,
    user: User = Depends(get_jwt_user),
    db: Session = Depends(get_db),
):
    revoke_api_token(db, user, token_id)
    return Response(status_code=204)
