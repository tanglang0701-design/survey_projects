from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.core.config import settings
from app.core.db import get_db
from app.core.errors import AppError
from app.schemas.memory import (
    MemoryClearIn,
    MemoryCreateIn,
    MemoryListOut,
    MemoryOut,
    MemoryUpdateIn,
)
from app.services import memory_service

router = APIRouter()


@router.get("", response_model=MemoryListOut)
async def list_my_memories(
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = await memory_service.list_memories(db, user.id)
    items = [MemoryOut(**memory_service.memory_out(row)) for row in rows]
    return MemoryListOut(
        items=items, total=len(items), max_items=settings.memory_max_items
    )


@router.post("", response_model=MemoryOut, status_code=201)
async def create_memory(
    payload: MemoryCreateIn,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    existing = await memory_service.get_memory_by_key(db, user.id, payload.key)
    if existing:
        raise AppError(409, "MEMORY_ALREADY_EXISTS", "该 key 已存在")
    row = await memory_service.upsert_memory(
        db,
        user.id,
        key=payload.key,
        value=payload.value,
        category=payload.category,
    )
    return MemoryOut(**memory_service.memory_out(row))


@router.put("/{memory_id}", response_model=MemoryOut)
async def update_memory(
    memory_id: int,
    payload: MemoryUpdateIn,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = await memory_service.update_memory(
        db,
        user.id,
        memory_id,
        value=payload.value,
        category=payload.category,
    )
    return MemoryOut(**memory_service.memory_out(row))


@router.delete("/{memory_id}", status_code=204)
async def delete_memory(
    memory_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await memory_service.delete_memory(db, user.id, memory_id)
    return Response(status_code=204)


@router.post("/clear")
async def clear_memories(
    payload: MemoryClearIn,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not payload.confirm:
        raise AppError(422, "VALIDATION_ERROR", "请确认清空")
    deleted = await memory_service.clear_memories(db, user.id)
    return {"deleted": deleted}
