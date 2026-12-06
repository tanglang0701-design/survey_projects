from datetime import datetime, timedelta

import jwt
from fastapi import HTTPException

from app.core.config import settings
from app.models import Survey, SurveyType
from app.utils.time import now_utc

EXPORT_LINK_TTL = timedelta(minutes=5)
EXPORT_PURPOSE = "export"


def create_export_link(survey: Survey, fmt: str) -> tuple[str, datetime]:
    if survey.type != SurveyType.normal:
        raise HTTPException(409, "网页类型不支持导出")

    now = now_utc()
    expires_at = now + EXPORT_LINK_TTL
    payload = {
        "sid": survey.id,
        "uid": survey.owner_id,
        "fmt": fmt,
        "purpose": EXPORT_PURPOSE,
        "iat": now,
        "exp": expires_at,
    }
    token = jwt.encode(payload, settings.secret_key, algorithm="HS256")
    base = (settings.public_api_base_url or settings.public_base_url).rstrip("/")
    return f"{base}/api/public/exports/{token}", expires_at


def decode_export_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "下载链接已过期或无效")

    if payload.get("purpose") != EXPORT_PURPOSE:
        raise HTTPException(401, "下载链接已过期或无效")
    if payload.get("fmt") not in ("csv", "xlsx"):
        raise HTTPException(401, "下载链接已过期或无效")
    return payload
