from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models import Conversation, Message


async def list_conversations(
    db: AsyncSession, user_id: int, page: int = 1, page_size: int = 20
) -> tuple[list[Conversation], int]:
    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)
    filters = [Conversation.user_id == user_id, Conversation.deleted_at.is_(None)]
    total = (
        await db.scalar(
            select(func.count()).select_from(Conversation).where(*filters)
        )
        or 0
    )
    rows = (
        await db.scalars(
            select(Conversation)
            .where(*filters)
            .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return list(rows), total


async def create_conversation(
    db: AsyncSession, user_id: int, title: str | None = None
) -> Conversation:
    conversation = Conversation(
        user_id=user_id,
        title=(title or "新对话").strip() or "新对话",
    )
    db.add(conversation)
    await db.commit()
    await db.refresh(conversation)
    return conversation


async def get_conversation(
    db: AsyncSession, user_id: int, conversation_id: int
) -> Conversation:
    conversation = await db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
            Conversation.deleted_at.is_(None),
        )
    )
    if not conversation:
        raise AppError(404, "NOT_FOUND", "会话不存在")
    return conversation


async def rename_conversation(
    db: AsyncSession, user_id: int, conversation_id: int, title: str
) -> Conversation:
    conversation = await get_conversation(db, user_id, conversation_id)
    conversation.title = title.strip()
    conversation.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(conversation)
    return conversation


async def delete_conversation(
    db: AsyncSession, user_id: int, conversation_id: int
) -> None:
    conversation = await get_conversation(db, user_id, conversation_id)
    conversation.deleted_at = datetime.now(timezone.utc)
    await db.commit()


async def list_messages(
    db: AsyncSession, conversation_id: int, limit: int = 200
) -> list[Message]:
    rows = (
        await db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc(), Message.id.asc())
            .limit(limit)
        )
    ).all()
    return list(rows)
