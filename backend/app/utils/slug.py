import secrets

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Survey


def generate_slug(db: Session) -> str:
    for _ in range(5):
        slug = secrets.token_urlsafe(6)
        if not db.scalar(select(Survey.id).where(Survey.slug == slug)):
            return slug
    raise HTTPException(500, "生成公开链接失败，请重试")
