"""initial agent database

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-06
"""

from alembic import op

from app.models import Base

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 新库初始化：按模型定义建表，后续变更用显式迁移。
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
