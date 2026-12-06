"""add api tokens

Revision ID: 0003_api_tokens
Revises: 0002_ai_points
Create Date: 2026-12-05
"""

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy import inspect

revision = "0003_api_tokens"
down_revision = "0002_ai_points"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 0001 使用 Base.metadata.create_all，对全新库会一并建出当前所有模型表。
    # 这里先检查，避免全新库重复建表。
    if not context.is_offline_mode() and inspect(op.get_bind()).has_table(
        "api_tokens"
    ):
        return

    op.create_table(
        "api_tokens",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("token_prefix", sa.String(length=16), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_api_tokens_token_hash",
        "api_tokens",
        ["token_hash"],
        unique=True,
    )
    op.create_index(
        "idx_api_tokens_user_revoked",
        "api_tokens",
        ["user_id", "revoked_at"],
        unique=False,
    )


def downgrade() -> None:
    if context.is_offline_mode() or not inspect(op.get_bind()).has_table(
        "api_tokens"
    ):
        return
    op.drop_index("idx_api_tokens_user_revoked", table_name="api_tokens")
    op.drop_index("ix_api_tokens_token_hash", table_name="api_tokens")
    op.drop_table("api_tokens")
