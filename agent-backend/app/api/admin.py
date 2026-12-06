from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.core.db import get_db
from app.core.errors import AppError
from app.kb.pipeline import rag_service
from app.models import KBDocument

router = APIRouter()


def _require_admin(user: CurrentUser) -> None:
    if user.role != "admin":
        raise AppError(403, "FORBIDDEN", "需要管理员权限")


@router.post("/kb/reindex")
async def reindex_kb(user: CurrentUser = Depends(get_current_user)):
    _require_admin(user)
    return await rag_service.reindex(force=True)


@router.get("/kb/status")
async def kb_status(
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_admin(user)
    rows = (await db.scalars(select(KBDocument).order_by(KBDocument.slug))).all()
    return {
        "items": [
            {
                "slug": row.slug,
                "title": row.title,
                "doc_type": row.doc_type,
                "product_area": row.product_area,
                "chunk_count": row.chunk_count,
                "status": row.status,
                "indexed_at": row.indexed_at,
            }
            for row in rows
        ]
    }
