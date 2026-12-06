"""add confirmation action index

Revision ID: 0003_confirmation_action_index
Revises: 0002_message_reasoning
Create Date: 2026-12-06
"""

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy import inspect

revision = "0003_confirmation_action_index"
down_revision = "0002_message_reasoning"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if context.is_offline_mode():
        op.add_column(
            "confirmations",
            sa.Column("action_index", sa.Integer(), nullable=False, server_default="0"),
        )
        return
    columns = {
        item["name"] for item in inspect(op.get_bind()).get_columns("confirmations")
    }
    if "action_index" not in columns:
        op.add_column(
            "confirmations",
            sa.Column("action_index", sa.Integer(), nullable=False, server_default="0"),
        )


def downgrade() -> None:
    if context.is_offline_mode():
        op.drop_column("confirmations", "action_index")
        return
    columns = {
        item["name"] for item in inspect(op.get_bind()).get_columns("confirmations")
    }
    if "action_index" in columns:
        op.drop_column("confirmations", "action_index")
