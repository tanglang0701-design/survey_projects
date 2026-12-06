#!/usr/bin/env bash
# 启动 SurveyStar 全部应用容器（不包含 PostgreSQL / Milvus 基础设施）。
set -euo pipefail

cd /opt/survey
docker compose up -d --wait --wait-timeout 180
docker compose ps
