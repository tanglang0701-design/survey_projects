from fastapi import APIRouter, Depends, Response

from app.api.deps import CurrentUser, clear_user_cache, get_current_user
from app.schemas.auth import MeOut, SSOIn, SSOOut, UserOut
from app.services.main_api import main_api

router = APIRouter()


@router.post("/sso", response_model=SSOOut)
async def sso(payload: SSOIn) -> SSOOut:
    data = await main_api.exchange_code(payload.code)
    user = UserOut.model_validate(data["user"])
    return SSOOut(
        access_token=data["access_token"],
        expires_in=data["expires_in"],
        user=user,
    )


@router.get("/me", response_model=MeOut)
async def me(user: CurrentUser = Depends(get_current_user)) -> MeOut:
    return MeOut(
        user=UserOut(
            id=user.id,
            username=user.username,
            display_name=user.display_name,
            role=user.role,
            ai_points_balance=user.ai_points_balance,
        )
    )


@router.post("/logout", status_code=204)
async def logout(
    user: CurrentUser = Depends(get_current_user),
) -> Response:
    clear_user_cache(user.access_token)
    return Response(status_code=204)
