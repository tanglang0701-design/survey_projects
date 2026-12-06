#!/usr/bin/env bash
# 停止本地开发服务：只停止本项目使用的端口，不动 Docker/远程服务。
# 用法：
#   bash scripts/dev-stop.sh
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_DIR="$ROOT/.run"

YELLOW='\033[0;33m'
RED='\033[0;31m'
NC='\033[0m'

port_pids() {
  local port="$1"
  netstat -ano 2>/dev/null \
    | awk -v p=":${port}" 'tolower($0) ~ /listening/ && index($0, p) { print $NF }' \
    | sort -u
}

stop_port() {
  local name="$1" port="$2"
  local pids
  pids="$(port_pids "$port")"
  if [ -z "$pids" ]; then
    echo "[skip] ${name} :${port} 未运行"
    return
  fi

  echo -e "${YELLOW}[stop]${NC} ${name} :${port} pid=$(echo "$pids" | tr '\n' ' ')"
  for pid in $pids; do
    if command -v taskkill >/dev/null 2>&1; then
      # Windows：连同 reload 子进程一起结束
      taskkill //F //T //PID "$pid" >/dev/null 2>&1 || true
    else
      kill "$pid" >/dev/null 2>&1 || true
    fi
  done
}

echo "== 停止本地开发服务 =="
stop_port survey-agent-web 5174
stop_port survey-agent-api 8202
stop_port survey-web       5173
stop_port survey-api       8100
stop_port survey-mcp       8200

if [ "${STOP_MILVUS_TUNNEL:-1}" = "1" ]; then
  stop_port milvus-tunnel 19530
else
  echo -e "${YELLOW}[skip]${NC} Milvus 隧道保留（STOP_MILVUS_TUNNEL=0）"
fi

rm -f "$RUN_DIR"/*.pid 2>/dev/null || true
echo "完成；可用 bash scripts/dev-status.sh 复查。"
