"""add ai points balance and transactions

Revision ID: 0002_ai_points
Revises: 0001_initial
Create Date: 2026-12-05
"""

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy import inspect

revision = "0002_ai_points"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 0001 使用 Base.metadata.create_all，对全新库会一并建出当前所有模型字段/表。
    # 这里先检查，避免全新库重复添加列或重复建表。
    if context.is_offline_mode():
        inspector = None
        user_columns: set[str] = set()
    else:
        inspector = inspect(op.get_bind())
        user_columns = {column["name"] for column in inspector.get_columns("users")}
    if "ai_points_balance" not in user_columns:
        op.add_column(
            "users",
            sa.Column(
                "ai_points_balance",
                sa.Integer(),
                nullable=False,
                server_default="0",
            ),
        )

    if inspector is not None and inspector.has_table("ai_point_transactions"):
        return

    op.create_table(
        "ai_point_transactions",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=200), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "points > 0", name="ck_ai_point_transactions_points"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "idx_ai_point_user_time",
        "ai_point_transactions",
        ["user_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "idx_ai_point_user_time", table_name="ai_point_transactions"
    )
    op.drop_table("ai_point_transactions")
    op.drop_column("users", "ai_points_balance")
