"""add agent sso codes and ai point metadata

Revision ID: 0004_agent
Revises: 0003_api_tokens
Create Date: 2026-12-06
"""

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy import inspect

revision = "0004_agent"
down_revision = "0003_api_tokens"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = None if context.is_offline_mode() else inspect(op.get_bind())

    if inspector is None or not inspector.has_table("agent_sso_codes"):
        op.create_table(
            "agent_sso_codes",
            sa.Column("id", sa.BigInteger(), nullable=False),
            sa.Column("code_hash", sa.String(length=64), nullable=False),
            sa.Column("user_id", sa.BigInteger(), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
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
            sa.UniqueConstraint("code_hash"),
        )
        op.create_index(
            "idx_agent_sso_user_created",
            "agent_sso_codes",
            ["user_id", "created_at"],
            unique=False,
        )
        op.create_index(
            "idx_agent_sso_expires",
            "agent_sso_codes",
            ["expires_at"],
            unique=False,
        )

    if inspector is not None and inspector.has_table("ai_point_transactions"):
        columns = {
            column["name"]
            for column in inspector.get_columns("ai_point_transactions")
        }
        if "type" not in columns:
            op.add_column(
                "ai_point_transactions",
                sa.Column(
                    "type",
                    sa.String(length=16),
                    nullable=False,
                    server_default="consume",
                ),
            )
        if "idempotency_key" not in columns:
            op.add_column(
                "ai_point_transactions",
                sa.Column("idempotency_key", sa.String(length=64), nullable=True),
            )
        if "balance_after" not in columns:
            op.add_column(
                "ai_point_transactions",
                sa.Column("balance_after", sa.Integer(), nullable=True),
            )

        constraints = {
            item["name"]
            for item in inspector.get_check_constraints("ai_point_transactions")
        }
        if "ck_ai_point_transactions_type" not in constraints:
            op.create_check_constraint(
                "ck_ai_point_transactions_type",
                "ai_point_transactions",
                "type IN ('grant','consume')",
            )

        indexes = {
            item["name"] for item in inspector.get_indexes("ai_point_transactions")
        }
        if "uq_ai_point_idempotency" not in indexes:
            op.create_index(
                "uq_ai_point_idempotency",
                "ai_point_transactions",
                ["idempotency_key"],
                unique=True,
                postgresql_where=sa.text("idempotency_key IS NOT NULL"),
            )


def downgrade() -> None:
    inspector = None if context.is_offline_mode() else inspect(op.get_bind())
    if inspector is None:
        return

    if inspector.has_table("ai_point_transactions"):
        indexes = {
            item["name"] for item in inspector.get_indexes("ai_point_transactions")
        }
        if "uq_ai_point_idempotency" in indexes:
            op.drop_index(
                "uq_ai_point_idempotency", table_name="ai_point_transactions"
            )
        constraints = {
            item["name"]
            for item in inspector.get_check_constraints("ai_point_transactions")
        }
        if "ck_ai_point_transactions_type" in constraints:
            op.drop_constraint(
                "ck_ai_point_transactions_type",
                "ai_point_transactions",
                type_="check",
            )
        columns = {
            column["name"]
            for column in inspector.get_columns("ai_point_transactions")
        }
        for name in ("balance_after", "idempotency_key", "type"):
            if name in columns:
                op.drop_column("ai_point_transactions", name)

    if inspector.has_table("agent_sso_codes"):
        indexes = {
            item["name"] for item in inspector.get_indexes("agent_sso_codes")
        }
        for name in ("idx_agent_sso_expires", "idx_agent_sso_user_created"):
            if name in indexes:
                op.drop_index(name, table_name="agent_sso_codes")
        op.drop_table("agent_sso_codes")
