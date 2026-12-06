#!/usr/bin/env bash
# 数据库表已经由 服务器环境/初始化问卷数据库.sh 创建。
# 把现有 schema 标记为已应用首版迁移，之后再正常使用 alembic upgrade head。
set -euo pipefail
cd "$(dirname "$0")/.."
uv run alembic stamp 0001_initial
