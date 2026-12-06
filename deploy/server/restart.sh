#!/usr/bin/env bash
# 重启 SurveyStar 全部应用容器（不重新构建镜像）。
# 需要更新代码后重建时执行：docker compose up -d --build
set -euo pipefail

cd /opt/survey
docker compose restart
docker compose up -d --wait --wait-timeout 180
docker compose ps
