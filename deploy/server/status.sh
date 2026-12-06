#!/usr/bin/env bash
# 查看 SurveyStar 应用容器、健康检查和公网入口状态。
set -uo pipefail

cd /opt/survey

HOST_HEADER="${HOST_HEADER:-localhost}"

echo "== 容器状态 =="
docker compose ps

echo
echo "== 健康检查 =="
printf '主站 API      : '
curl -fsS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8080/api/health/ready || echo FAIL
printf 'Agent API     : '
curl -fsS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8081/api/health || echo FAIL
printf 'MCP health    : '
curl -fsS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8200/health || echo FAIL
printf '主站入口 /    : '
curl -fsS -o /dev/null -w '%{http_code}\n' -H "Host: ${HOST_HEADER}" http://127.0.0.1/ || echo FAIL
printf 'Agent 入口    : '
curl -fsS -o /dev/null -w '%{http_code}\n' -H "Host: ${HOST_HEADER}" http://127.0.0.1/agent/ || echo FAIL

echo
echo "== nginx =="
systemctl is-active nginx
nginx -t 2>&1 | tail -2

echo
echo "== 基础设施（不属于本项目编排）=="
docker ps --format 'table {{.Names}}\t{{.Status}}' | grep -E 'postgres|milvus|etcd|attu' || true
