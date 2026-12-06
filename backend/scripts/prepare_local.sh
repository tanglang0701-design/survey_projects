#!/usr/bin/env bash
# 准备本地后端开发环境：
#   1. 从 ECS 的 /opt/survey/.env 读取数据库密码和密钥（只读一次 SSH 配置）
#   2. 写入 backend/.env（权限 600），数据库默认直连 ECS 的 5432
#
# 用法：bash backend/scripts/prepare_local.sh
#
# 注意：直连 5432 意味着 PostgreSQL 对公网可达。建议在阿里云安全组
# 只放行自己的公网 IP；如果 5432 被封，可改回 SSH 隧道并设置：
#   DB_HOST=127.0.0.1 DB_PORT=15432
set -euo pipefail

: "${SSH_KEY:?请设置 SSH_KEY=<私钥路径>}"
: "${SSH_TARGET:?请设置 SSH_TARGET=root@<ECS_IP>}"
DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-5432}"
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
ENV_FILE="$ROOT_DIR/.env"

REMOTE_ENV="$(ssh -i "$SSH_KEY" "$SSH_TARGET" "cat /opt/survey/.env")"
DB_PW="$(printf '%s\n' "$REMOTE_ENV" | sed -n 's/^SURVEY_DB_PASSWORD=//p')"
SECRET="$(printf '%s\n' "$REMOTE_ENV" | sed -n 's/^SECRET_KEY=//p')"
SALT="$(printf '%s\n' "$REMOTE_ENV" | sed -n 's/^IP_HASH_SALT=//p')"

if [ -z "$DB_PW" ]; then
  echo "ERROR: 无法从服务器读取 SURVEY_DB_PASSWORD" >&2
  exit 1
fi

umask 077
cat > "$ENV_FILE" <<EOF
APP_ENV=development
DATABASE_URL=postgresql+psycopg://survey:${DB_PW}@${DB_HOST}:${DB_PORT}/survey
SECRET_KEY=${SECRET:-$(openssl rand -hex 32)}
IP_HASH_SALT=${SALT:-$(openssl rand -hex 16)}
ALLOW_REGISTRATION=true
JWT_EXPIRE_MINUTES=480
BCRYPT_ROUNDS=12
PUBLIC_BASE_URL=http://127.0.0.1:5173
ENABLE_DOCS=true
LOG_LEVEL=INFO
MAX_QUESTIONS=100
MAX_OPTIONS=50
MAX_TEXT_LENGTH=5000
MAX_SURVEYS_PER_USER=50
MAX_HTML_SIZE=1048576
EOF
chmod 600 "$ENV_FILE"
echo "wrote $ENV_FILE (600)"
echo "database: ${DB_HOST}:${DB_PORT}/survey"
