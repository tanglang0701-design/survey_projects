from __future__ import annotations

import hashlib
import html
import re
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import delete, func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import AppError
from app.models import MemoryCategory, UserMemory

KEY_RE = re.compile(r"^[a-z][a-z0-9_]{1,63}$")
RESERVED_KEYS = {"system_prompt", "tool_policy", "hard_rules"}
SENSITIVE_PATTERNS = [
    re.compile(r"(?i)(password|passwd|secret|api[_-]?key|token)\s*[=:]"),
    re.compile(r"(?i)bearer\s+[a-z0-9._-]+"),
    re.compile(r"(?i)(sk|svt)[-_][a-z0-9]{8,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _expires() -> datetime:
    return _now() + timedelta(days=settings.memory_ttl_days)


def _validate(key: str, value: str, category: str) -> tuple[str, str]:
    key = key.strip()
    value = value.strip()
    if not KEY_RE.fullmatch(key) or key in RESERVED_KEYS:
        raise AppError(422, "MEMORY_KEY_INVALID", "记忆 key 不合法")
    if not value or len(value) > settings.memory_max_value_chars:
        raise AppError(
            422,
            "MEMORY_VALUE_INVALID",
            f"记忆内容长度需在 1–{settings.memory_max_value_chars} 字之间",
        )
    if CONTROL_RE.search(value):
        raise AppError(422, "MEMORY_VALUE_INVALID", "记忆内容包含控制字符")
    if category not in {item.value for item in MemoryCategory}:
        raise AppError(422, "MEMORY_VALUE_INVALID", "记忆分类不合法")
    if any(pattern.search(value) for pattern in SENSITIVE_PATTERNS):
        raise AppError(
            422,
            "MEMORY_SENSITIVE_CONTENT",
            "记忆内容包含密码/Token/私钥等敏感信息，已拒绝保存",
        )
    return key, value


def _to_out(row: UserMemory) -> dict[str, Any]:
    return {
        "id": row.id,
        "key": row.memory_key,
        "value": row.value,
        "category": row.category,
        "source_conversation_id": row.source_conversation_id,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
        "expires_at": row.expires_at,
    }


async def list_memories(
    db: AsyncSession, user_id: int, *, include_expired: bool = False
) -> list[UserMemory]:
    stmt = select(UserMemory).where(UserMemory.user_id == user_id)
    if not include_expired:
        stmt = stmt.where(UserMemory.expires_at > _now())
    rows = (
        await db.scalars(
            stmt.order_by(UserMemory.updated_at.desc(), UserMemory.id.desc())
        )
    ).all()
    return list(rows)


async def get_memory(
    db: AsyncSession, user_id: int, memory_id: int
) -> UserMemory:
    row = await db.scalar(
        select(UserMemory).where(
            UserMemory.id == memory_id, UserMemory.user_id == user_id
        )
    )
    if not row:
        raise AppError(404, "MEMORY_NOT_FOUND", "记忆不存在")
    return row


async def get_memory_by_key(
    db: AsyncSession, user_id: int, key: str
) -> UserMemory | None:
    return await db.scalar(
        select(UserMemory).where(
            UserMemory.user_id == user_id,
            UserMemory.memory_key == key,
            UserMemory.expires_at > _now(),
        )
    )


async def upsert_memory(
    db: AsyncSession,
    user_id: int,
    *,
    key: str,
    value: str,
    category: str = "preference",
    source_conversation_id: int | None = None,
) -> UserMemory:
    key, value = _validate(key, value, category)
    try:
        await db.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:lock_key))"),
            {"lock_key": f"user_memory:{user_id}"},
        )
        existing = await db.scalar(
            select(UserMemory).where(
                UserMemory.user_id == user_id,
                UserMemory.memory_key == key,
            )
        )
        if existing is None:
            count = (
                await db.scalar(
                    select(func.count())
                    .select_from(UserMemory)
                    .where(UserMemory.user_id == user_id)
                )
                or 0
            )
            if count >= settings.memory_max_items:
                raise AppError(
                    409,
                    "MEMORY_LIMIT_REACHED",
                    f"记忆最多保存 {settings.memory_max_items} 条，请先删除旧记忆",
                )
        stmt = (
            insert(UserMemory)
            .values(
                user_id=user_id,
                memory_key=key,
                value=value,
                category=category,
                source_conversation_id=source_conversation_id,
                created_at=_now(),
                updated_at=_now(),
                expires_at=_expires(),
            )
            .on_conflict_do_update(
                constraint="uq_user_memories_user_key",
                set_={
                    "value": value,
                    "category": category,
                    "source_conversation_id": source_conversation_id,
                    "updated_at": _now(),
                    "expires_at": _expires(),
                },
            )
            .returning(UserMemory)
        )
        row = (await db.execute(stmt)).scalar_one()
        await db.commit()
        return row
    except Exception:
        await db.rollback()
        raise


async def update_memory(
    db: AsyncSession,
    user_id: int,
    memory_id: int,
    *,
    value: str | None = None,
    category: str | None = None,
) -> UserMemory:
    row = await get_memory(db, user_id, memory_id)
    new_value = value.strip() if value is not None else row.value
    new_category = category or row.category
    _, new_value = _validate(row.memory_key, new_value, new_category)
    row.value = new_value
    row.category = new_category
    row.updated_at = _now()
    row.expires_at = _expires()
    await db.commit()
    await db.refresh(row)
    return row


async def delete_memory(db: AsyncSession, user_id: int, memory_id: int) -> None:
    row = await get_memory(db, user_id, memory_id)
    await db.delete(row)
    await db.commit()


async def clear_memories(db: AsyncSession, user_id: int) -> int:
    result = await db.execute(
        delete(UserMemory).where(UserMemory.user_id == user_id)
    )
    await db.commit()
    return int(result.rowcount or 0)


async def build_context(
    db: AsyncSession,
    user_id: int,
    *,
    max_items: int = 20,
    max_chars: int | None = None,
) -> tuple[str, str]:
    limit = max_chars or settings.memory_inject_max_chars
    rows = (
        await db.scalars(
            select(UserMemory)
            .where(UserMemory.user_id == user_id, UserMemory.expires_at > _now())
            .order_by(UserMemory.updated_at.desc(), UserMemory.id.desc())
            .limit(max_items)
        )
    ).all()
    if not rows:
        return "", hashlib.sha256(b"").hexdigest()
    lines = []
    used = 0
    for row in rows:
        value = html.escape(row.value.replace("\n", " "))
        line = f"- [{row.category}] {row.memory_key}: {value}"
        if used + len(line) + 1 > limit:
            break
        lines.append(line)
        used += len(line) + 1
    text_block = "<user_memories>\n" + "\n".join(lines) + "\n</user_memories>"
    return text_block, hashlib.sha256(text_block.encode("utf-8")).hexdigest()


async def cleanup_expired(db: AsyncSession) -> int:
    result = await db.execute(
        delete(UserMemory).where(UserMemory.expires_at <= _now())
    )
    await db.commit()
    return int(result.rowcount or 0)


def memory_out(row: UserMemory) -> dict[str, Any]:
    return _to_out(row)
