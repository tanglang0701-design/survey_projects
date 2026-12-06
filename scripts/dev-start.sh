#!/usr/bin/env bash
# 启动本地开发环境：主站前后端、Agent 前后端、MCP、Milvus SSH 隧道。
# 用法：
#   bash scripts/dev-start.sh
#   LOG_DIR=... bash scripts/dev-start.sh
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="${LOG_DIR:-$ROOT/logs/dev}"
RUN_DIR="$ROOT/.run"
mkdir -p "$LOG_DIR" "$RUN_DIR"

GREEN='\033[0;32m'
YELLOW='\033[0;33m'
RED='\033[0;31m'
NC='\033[0m'

port_pids() {
  local port="$1"
  netstat -ano 2>/dev/null \
    | awk -v p=":${port}" 'tolower($0) ~ /listening/ && index($0, p) { print $NF }' \
    | sort -u
}

is_listening() {
  [ -n "$(port_pids "$1")" ]
}

start_service() {
  local name="$1" port="$2" workdir="$3"
  shift 3
  local cmd="$*"

  if is_listening "$port"; then
    echo -e "${YELLOW}[skip]${NC} ${name} 已在 ${port} 运行"
    return 0
  fi

  echo -e "${GREEN}[start]${NC} ${name} -> ${port}"
  (
    cd "$ROOT/$workdir" || exit 1
    nohup bash -c "$cmd" >"$LOG_DIR/$name.log" 2>&1 &
    echo $! >"$RUN_DIR/$name.pid"
  )
}

wait_http() {
  local name="$1" url="$2" tries="${3:-30}"
  local i
  for i in $(seq 1 "$tries"); do
    if curl -fsS -m 2 "$url" >/dev/null 2>&1; then
      echo -e "${GREEN}[ok]${NC} ${name}  ${url}"
      return 0
    fi
    sleep 1
  done
  echo -e "${RED}[fail]${NC} ${name}  ${url}（查看 ${LOG_DIR}/${name}.log）"
  return 1
}

echo "== 本地开发环境 =="
echo "仓库：$ROOT"
echo "日志：$LOG_DIR"
echo

# 1. Milvus：默认直连；需要隧道时显式 USE_MILVUS_TUNNEL=1
MILVUS_KEY="${MILVUS_SSH_KEY:-}"
MILVUS_HOST="${MILVUS_SSH_HOST:-}"
if [ "${USE_MILVUS_TUNNEL:-0}" != "1" ]; then
  echo -e "${GREEN}[info]${NC} Milvus 直连模式（配置见 agent-backend/.env）"
elif is_listening 19530; then
  echo -e "${YELLOW}[skip]${NC} Milvus 隧道已在 19530 运行"
elif [ -f "$MILVUS_KEY" ]; then
  echo -e "${GREEN}[start]${NC} Milvus SSH 隧道 -> 19530"
  if command -v powershell >/dev/null 2>&1; then
    # Windows 下用 Start-Process，避免 nohup 子进程随当前 shell 退出。
    WIN_KEY="$(cygpath -w "$MILVUS_KEY" 2>/dev/null || echo "$MILVUS_KEY")"
    powershell -NoProfile -Command \
      "Start-Process -FilePath 'ssh.exe' -WindowStyle Hidden -ArgumentList @('-i','$WIN_KEY','-o','ExitOnForwardFailure=yes','-o','BatchMode=yes','-o','ServerAliveInterval=30','-o','ServerAliveCountMax=3','-N','-L','19530:127.0.0.1:19530','$MILVUS_HOST')" \
      >/dev/null 2>&1 || true
  else
    nohup ssh -i "$MILVUS_KEY" -o ExitOnForwardFailure=yes -o BatchMode=yes \
      -o ServerAliveInterval=30 -o ServerAliveCountMax=3 \
      -N -L 19530:127.0.0.1:19530 "$MILVUS_HOST" \
      >"$LOG_DIR/milvus-tunnel.log" 2>&1 &
    echo $! >"$RUN_DIR/milvus-tunnel.pid"
  fi
else
  echo -e "${YELLOW}[warn]${NC} 未找到 $MILVUS_KEY，跳过 Milvus 隧道；Agent RAG 可能不可用"
fi

# 2. 主站
start_service survey-api 8100 backend \
  'uv run uvicorn app.main:app --host 127.0.0.1 --port 8100 --reload'

start_service survey-web 5173 frontend \
  'npm run dev -- --port 5173'

# 3. Agent
start_service survey-agent-api 8202 agent-backend \
  'uv run uvicorn app.main:app --host 127.0.0.1 --port 8202 --loop none'

start_service survey-agent-web 5174 agent-frontend \
  'npm run dev -- --port 5174'

# 4. MCP
start_service survey-mcp 8200 mcp \
  'SURVEY_API_BASE=http://127.0.0.1:8100 MCP_HOST=127.0.0.1 uv run uvicorn survey_mcp.server:app --host 127.0.0.1 --port 8200'

echo
echo "== 健康检查 =="
wait_http survey-api  http://127.0.0.1:8100/api/health
wait_http survey-web  http://127.0.0.1:5173/
wait_http survey-agent-api http://127.0.0.1:8202/api/health
wait_http survey-agent-web http://127.0.0.1:5174/
wait_http survey-mcp  http://127.0.0.1:8200/health
if [ "${USE_MILVUS_TUNNEL:-0}" = "1" ]; then
  if is_listening 19530; then
    echo -e "${GREEN}[ok]${NC} milvus-tunnel  :19530（gRPC）"
  else
    echo -e "${RED}[fail]${NC} milvus-tunnel  :19530（查看 ${LOG_DIR}/milvus-tunnel.log）"
  fi
else
  MILVUS_URI_VALUE="$(grep '^MILVUS_URI=' "$ROOT/agent-backend/.env" 2>/dev/null | cut -d= -f2- || true)"
  echo -e "${GREEN}[info]${NC} Milvus 直连：${MILVUS_URI_VALUE:-见 agent-backend/.env}"
fi

echo
echo "主站：      http://127.0.0.1:5173"
echo "Agent：     http://127.0.0.1:5174"
echo "主站 API：  http://127.0.0.1:8100/docs"
echo "Agent API： http://127.0.0.1:8202/docs"
echo "MCP：       http://127.0.0.1:8200/health"
echo
echo "查看状态：bash scripts/dev-status.sh"
echo "停止服务：bash scripts/dev-stop.sh"
