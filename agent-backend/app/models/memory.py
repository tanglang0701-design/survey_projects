from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, MemoryCategory


class UserMemory(Base):
    __tablename__ = "user_memories"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    memory_key: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(
        String(32), nullable=False, default=MemoryCategory.preference.value
    )
    source_conversation_id: Mapped[int | None] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        UniqueConstraint("user_id", "memory_key", name="uq_user_memories_user_key"),
        CheckConstraint(
            "category IN ('preference','style','fact','other')",
            name="ck_user_memories_category",
        ),
        CheckConstraint(
            "memory_key ~ '^[a-z][a-z0-9_]{1,63}$'",
            name="ck_user_memories_key",
        ),
        CheckConstraint(
            "char_length(value) BETWEEN 1 AND 1000",
            name="ck_user_memories_value_len",
        ),
        Index("idx_user_memories_user_updated", "user_id", "updated_at"),
        Index("idx_user_memories_expires", "expires_at"),
    )
