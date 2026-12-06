from urllib.parse import quote

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.core.db import get_db
from app.schemas.artifact import ArtifactListOut, ArtifactOut, DownloadTokenOut
from app.services import artifact_service

router = APIRouter()


@router.get("/conversations/{conversation_id}/artifacts", response_model=ArtifactListOut)
async def list_conversation_artifacts(
    conversation_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = await artifact_service.list_artifacts(db, user.id, conversation_id)
    return ArtifactListOut(
        items=[ArtifactOut(**artifact_service.artifact_out(row)) for row in rows],
        total=len(rows),
    )


@router.get("/artifacts/{artifact_id}", response_model=ArtifactOut)
async def get_artifact_meta(
    artifact_id: str,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = await artifact_service.get_artifact(db, user.id, artifact_id)
    return ArtifactOut(**artifact_service.artifact_out(row))


@router.get("/artifacts/{artifact_id}/download")
async def download_artifact(
    artifact_id: str,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = await artifact_service.get_artifact(db, user.id, artifact_id)
    content = artifact_service.read_artifact(row)
    filename = quote(row.name)
    return Response(
        content=content,
        media_type=row.content_type,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{filename}",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post(
    "/artifacts/{artifact_id}/download-token",
    response_model=DownloadTokenOut,
)
async def create_download_token(
    artifact_id: str,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await artifact_service.get_artifact(db, user.id, artifact_id)
    return DownloadTokenOut(**artifact_service.download_token(user.id, artifact_id))


@router.get("/public/artifacts/{token}")
async def download_by_token(
    token: str,
    db: AsyncSession = Depends(get_db),
):
    payload = artifact_service.decode_download_token(token)
    artifact_id = payload.get("aid")
    user_id = payload.get("uid")
    row = await artifact_service.get_artifact(db, int(user_id), str(artifact_id))
    content = artifact_service.read_artifact(row)
    filename = quote(row.name)
    return Response(
        content=content,
        media_type=row.content_type,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{filename}",
            "X-Content-Type-Options": "nosniff",
        },
    )
