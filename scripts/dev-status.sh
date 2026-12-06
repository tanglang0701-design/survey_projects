#!/usr/bin/env bash
# 查看本地开发服务状态。
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="${LOG_DIR:-$ROOT/logs/dev}"

GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m'

port_pids() {
  local port="$1"
  netstat -ano 2>/dev/null \
    | awk -v p=":${port}" 'tolower($0) ~ /listening/ && index($0, p) { print $NF }' \
    | sort -u
}

check() {
  local name="$1" port="$2" url="$3"
  local pids
  pids="$(port_pids "$port" | tr '\n' ' ')"
  if [ -z "$pids" ]; then
    echo -e "${RED}[down]${NC} ${name}  :${port}"
    return
  fi
  if curl -fsS -m 2 "$url" >/dev/null 2>&1; then
    echo -e "${GREEN}[up]${NC}   ${name}  :${port}  pid=${pids}"
  else
    echo -e "${GREEN}[port]${NC} ${name}  :${port}  pid=${pids}  (HTTP 未响应)"
  fi
}

check_port() {
  local name="$1" port="$2" note="${3:-}"
  local pids
  pids="$(port_pids "$port" | tr '\n' ' ')"
  if [ -z "$pids" ]; then
    echo -e "${RED}[down]${NC} ${name}  :${port}"
  else
    echo -e "${GREEN}[up]${NC}   ${name}  :${port}  pid=${pids}  ${note}"
  fi
}

echo "== 本地开发服务状态 =="
check survey-api       8100 http://127.0.0.1:8100/api/health
check survey-web       5173 http://127.0.0.1:5173/
check survey-agent-api 8202 http://127.0.0.1:8202/api/health
check survey-agent-web 5174 http://127.0.0.1:5174/
check survey-mcp       8200 http://127.0.0.1:8200/health
if [ -n "$(port_pids 19530)" ]; then
  check_port milvus-tunnel 19530 "(gRPC，不响应 HTTP)"
else
  echo -e "${GREEN}[info]${NC} Milvus 直连模式（配置见 agent-backend/.env）"
fi

echo
echo "日志目录：$LOG_DIR"
