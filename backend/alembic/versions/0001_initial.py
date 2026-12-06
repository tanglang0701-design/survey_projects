"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-05

表已经由 服务器环境/初始化问卷数据库.sh 在现有数据库中创建。
对现有库执行 `alembic stamp 0001_initial`；对全新库执行 `alembic upgrade head`。
"""

from alembic import op

from app.models import Base

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
