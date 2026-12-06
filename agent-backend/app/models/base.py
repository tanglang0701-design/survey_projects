from enum import StrEnum

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class ConversationStatus(StrEnum):
    active = "active"
    archived = "archived"


class MessageRole(StrEnum):
    user = "user"
    assistant = "assistant"
    tool = "tool"
    system = "system"


class MessageStatus(StrEnum):
    streaming = "streaming"
    completed = "completed"
    interrupted = "interrupted"
    failed = "failed"


class RunStatus(StrEnum):
    running = "running"
    waiting_confirmation = "waiting_confirmation"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class ConfirmationStatus(StrEnum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    answered = "answered"
    expired = "expired"


class MemoryCategory(StrEnum):
    preference = "preference"
    style = "style"
    fact = "fact"
    other = "other"


class ArtifactStorage(StrEnum):
    local = "local"
    oss = "oss"


class KBDocumentStatus(StrEnum):
    pending = "pending"
    indexed = "indexed"
    failed = "failed"
    deleted = "deleted"
