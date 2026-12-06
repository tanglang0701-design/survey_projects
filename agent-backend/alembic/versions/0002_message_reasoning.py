"""add message reasoning

Revision ID: 0002_message_reasoning
Revises: 0001_initial
Create Date: 2026-12-06
"""

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy import inspect

revision = "0002_message_reasoning"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if context.is_offline_mode():
        op.add_column("messages", sa.Column("reasoning", sa.Text(), nullable=True))
        return
    columns = {item["name"] for item in inspect(op.get_bind()).get_columns("messages")}
    if "reasoning" not in columns:
        op.add_column("messages", sa.Column("reasoning", sa.Text(), nullable=True))


def downgrade() -> None:
    if context.is_offline_mode():
        op.drop_column("messages", "reasoning")
        return
    columns = {item["name"] for item in inspect(op.get_bind()).get_columns("messages")}
    if "reasoning" in columns:
        op.drop_column("messages", "reasoning")
