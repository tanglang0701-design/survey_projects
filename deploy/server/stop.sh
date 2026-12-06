#!/usr/bin/env bash
# 停止 SurveyStar 全部应用容器。
# 使用 stop 而不是 down，保留容器、网络和 Agent 工件卷，便于快速恢复。
set -euo pipefail

cd /opt/survey
docker compose stop
docker compose ps
