from __future__ import annotations

import hashlib
import os
import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import jwt
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import AppError
from app.models import Artifact, ArtifactStorage, Conversation

SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9_.\-一-鿿]+")
ALLOWED_TYPES = {
    "text/plain",
    "text/markdown",
    "text/html",
    "application/json",
    "application/octet-stream",
    "image/png",
    "image/jpeg",
    "image/webp",
    "image/svg+xml",
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _expires() -> datetime:
    return _now() + timedelta(days=settings.artifact_ttl_days)


def _secret() -> str:
    return settings.artifact_token_secret or settings.internal_api_token


def _safe_name(name: str) -> str:
    cleaned = SAFE_NAME_RE.sub("_", name.strip())[:120]
    return cleaned or "artifact"


def _root() -> Path:
    settings.artifact_root.mkdir(parents=True, exist_ok=True)
    return settings.artifact_root.resolve()


def _path_for(object_key: str) -> Path:
    root = _root()
    path = (root / object_key).resolve()
    if not path.is_relative_to(root):
        raise AppError(403, "FORBIDDEN", "工件路径不合法")
    return path


def _out(row: Artifact) -> dict[str, Any]:
    return {
        "id": row.id,
        "name": row.name,
        "content_type": row.content_type,
        "size": row.size,
        "survey_id": row.survey_id,
        "storage": row.storage,
        "created_at": row.created_at,
        "expires_at": row.expires_at,
    }


async def _check_conversation(
    db: AsyncSession, user_id: int, conversation_id: int
) -> None:
    exists = await db.scalar(
        select(Conversation.id).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
            Conversation.deleted_at.is_(None),
        )
    )
    if not exists:
        raise AppError(404, "NOT_FOUND", "会话不存在")


async def save_artifact(
    db: AsyncSession,
    user_id: int,
    conversation_id: int,
    *,
    name: str,
    content: bytes,
    content_type: str = "text/plain",
    survey_id: int | None = None,
) -> Artifact:
    await _check_conversation(db, user_id, conversation_id)
    if content_type not in ALLOWED_TYPES:
        raise AppError(422, "VALIDATION_ERROR", "不支持的工件类型")
    max_bytes = settings.artifact_max_file_mb * 1024 * 1024
    if not content or len(content) > max_bytes:
        raise AppError(
            422,
            "VALIDATION_ERROR",
            f"工件大小需在 1 字节到 {settings.artifact_max_file_mb}MB 之间",
        )
    used = (
        await db.scalar(
            select(func.coalesce(func.sum(Artifact.size), 0)).where(
                Artifact.user_id == user_id
            )
        )
        or 0
    )
    quota = settings.artifact_user_quota_mb * 1024 * 1024
    if used + len(content) > quota:
        raise AppError(409, "CONFLICT", "工件空间已满，请先删除旧文件")

    artifact_id = f"art_{uuid.uuid4().hex}"
    object_key = f"{user_id}/{conversation_id}/{artifact_id}"
    path = _path_for(object_key)
    path.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as handle:
        handle.write(content)
    os.chmod(tmp, 0o600)
    tmp.replace(path)

    row = Artifact(
        id=artifact_id,
        user_id=user_id,
        conversation_id=conversation_id,
        survey_id=survey_id,
        name=_safe_name(name),
        content_type=content_type,
        size=len(content),
        storage=ArtifactStorage.local.value,
        object_key=object_key,
        sha256=hashlib.sha256(content).hexdigest(),
        created_at=_now(),
        expires_at=_expires(),
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def get_artifact(
    db: AsyncSession, user_id: int, artifact_id: str
) -> Artifact:
    row = await db.scalar(
        select(Artifact).where(
            Artifact.id == artifact_id, Artifact.user_id == user_id
        )
    )
    if not row:
        raise AppError(404, "NOT_FOUND", "工件不存在")
    return row


async def list_artifacts(
    db: AsyncSession, user_id: int, conversation_id: int
) -> list[Artifact]:
    await _check_conversation(db, user_id, conversation_id)
    rows = (
        await db.scalars(
            select(Artifact)
            .where(
                Artifact.user_id == user_id,
                Artifact.conversation_id == conversation_id,
                Artifact.expires_at > _now(),
            )
            .order_by(Artifact.created_at.desc())
        )
    ).all()
    return list(rows)


def read_artifact(
    row: Artifact, *, offset: int = 0, limit: int | None = None
) -> bytes:
    path = _path_for(row.object_key)
    if not path.exists():
        raise AppError(404, "NOT_FOUND", "工件文件不存在")
    with open(path, "rb") as handle:
        if offset:
            handle.seek(offset)
        return handle.read(limit) if limit is not None else handle.read()


def download_token(user_id: int, artifact_id: str) -> dict[str, Any]:
    expires_at = _now() + timedelta(minutes=5)
    token = jwt.encode(
        {
            "aid": artifact_id,
            "uid": user_id,
            "purpose": "artifact",
            "exp": expires_at,
        },
        _secret(),
        algorithm="HS256",
    )
    return {
        "token": token,
        "url": f"/api/public/artifacts/{token}",
        "expires_at": expires_at,
    }


def decode_download_token(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, _secret(), algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise AppError(401, "UNAUTHORIZED", "下载链接无效或已过期") from exc
    if payload.get("purpose") != "artifact":
        raise AppError(401, "UNAUTHORIZED", "下载链接无效")
    return payload


def artifact_out(row: Artifact) -> dict[str, Any]:
    return _out(row)
