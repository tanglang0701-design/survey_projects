#!/usr/bin/env bash
# 初始化本地开发环境变量文件。
#
# - 只在目标文件不存在时从 .env.example 复制，不覆盖已有配置。
# - 为 backend/.env 的空 SECRET_KEY、IP_HASH_SALT、INTERNAL_API_TOKEN 生成随机值。
# - 把 INTERNAL_API_TOKEN 同步到 agent-backend/.env。
# - 不打印任何密钥。
#
# 用法：bash scripts/init-local-env.sh
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

copy_env() {
  local target="$1"
  local example="$2"
  if [ -f "$target" ]; then
    echo "[skip] $target 已存在"
    return
  fi
  cp "$example" "$target"
  chmod 600 "$target"
  echo "[create] $target"
}

copy_env backend/.env backend/.env.example
copy_env agent-backend/.env agent-backend/.env.example
copy_env frontend/.env frontend/.env.example
copy_env agent-frontend/.env agent-frontend/.env.example

python3 - <<'PY'
from pathlib import Path
import secrets

backend = Path('backend/.env')
agent = Path('agent-backend/.env')

def parse(path):
    data = {}
    for raw in path.read_text(encoding='utf-8').splitlines():
        if '=' in raw and not raw.strip().startswith('#'):
            key, value = raw.split('=', 1)
            data[key.strip()] = value.strip()
    return data

def write(path, data):
    path.write_text('\n'.join(f'{k}={v}' for k, v in data.items()) + '\n', encoding='utf-8')
    path.chmod(0o600)

values = parse(backend)
for key, size in (
    ('SECRET_KEY', 32),
    ('IP_HASH_SALT', 16),
    ('INTERNAL_API_TOKEN', 32),
):
    current = values.get(key, '')
    if not current or current.startswith('replace-') or current == 'CHANGE_ME':
        values[key] = secrets.token_hex(size)

write(backend, values)

agent_values = parse(agent)
agent_values['INTERNAL_API_TOKEN'] = values['INTERNAL_API_TOKEN']
write(agent, agent_values)
print('已填充 backend/.env 的随机密钥，并同步 INTERNAL_API_TOKEN 到 agent-backend/.env')
PY

cat <<'EOF'

下一步：
1. 在 backend/.env 填写 DATABASE_URL 中的数据库密码。
2. 在 agent-backend/.env 填写 DATABASE_URL、DeepSeek、DashScope、Milvus、LangSmith 等真实值。
3. 启动：bash scripts/dev-start.sh
EOF
