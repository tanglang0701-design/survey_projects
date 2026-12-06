#!/usr/bin/env bash
# 在阿里云 ECS 服务器上执行：
#   bash 初始化问卷数据库.sh
#
# 作用：
#   1. 在现有 postgres 容器中创建/更新 survey 角色和 survey 数据库
#   2. 创建 users/surveys/questions/question_options/responses/answers 表及索引
#   3. 把数据库密码等写入 /opt/survey/.env（权限 600）
#
# 不会修改已有的 appdb，也不会删除任何数据。
# 如果 survey.users 已存在，会跳过建表，避免重复执行报错。

set -euo pipefail

PG_CONTAINER="${PG_CONTAINER:-postgres}"
DB_NAME="${DB_NAME:-survey}"
DB_USER="${DB_USER:-survey}"
ENV_DIR="${ENV_DIR:-/opt/survey}"
ENV_FILE="${ENV_DIR}/.env"
ECS_IP="${ECS_IP:-127.0.0.1}"

echo "== 1. 检查 postgres 容器 =="
if ! docker ps --format '{{.Names}}' | grep -qx "$PG_CONTAINER"; then
  echo "ERROR: 容器 ${PG_CONTAINER} 没有运行" >&2
  exit 1
fi
docker exec -i "$PG_CONTAINER" psql -U postgres -tAc "select version();" | head -1

echo "== 2. 准备 /opt/survey/.env =="
mkdir -p "$ENV_DIR"
chmod 700 "$ENV_DIR"

if [ -f "$ENV_FILE" ]; then
  # shellcheck disable=SC1090
  set -a
  . "$ENV_FILE"
  set +a
fi

SURVEY_DB_PASSWORD="${SURVEY_DB_PASSWORD:-$(openssl rand -hex 16)}"
SECRET_KEY="${SECRET_KEY:-$(openssl rand -hex 32)}"
IP_HASH_SALT="${IP_HASH_SALT:-$(openssl rand -hex 16)}"
ALLOW_REGISTRATION="${ALLOW_REGISTRATION:-true}"
PUBLIC_BASE_URL="${PUBLIC_BASE_URL:-http://${ECS_IP}:8088}"

umask 077
cat > "$ENV_FILE" <<EOF
APP_ENV=production
SURVEY_DB_PASSWORD=${SURVEY_DB_PASSWORD}
SECRET_KEY=${SECRET_KEY}
IP_HASH_SALT=${IP_HASH_SALT}
ALLOW_REGISTRATION=${ALLOW_REGISTRATION}
PUBLIC_BASE_URL=${PUBLIC_BASE_URL}
EOF
chmod 600 "$ENV_FILE"

echo "== 3. 创建/更新 survey 角色 =="
ROLE_EXISTS="$(docker exec -i "$PG_CONTAINER" psql -U postgres -tAc \
  "SELECT 1 FROM pg_roles WHERE rolname='${DB_USER}'" | tr -d '[:space:]')"

if [ "$ROLE_EXISTS" = "1" ]; then
  docker exec -i "$PG_CONTAINER" psql -U postgres -v ON_ERROR_STOP=1 <<SQL
ALTER ROLE ${DB_USER} WITH LOGIN PASSWORD '${SURVEY_DB_PASSWORD}';
SQL
else
  docker exec -i "$PG_CONTAINER" psql -U postgres -v ON_ERROR_STOP=1 <<SQL
CREATE ROLE ${DB_USER} LOGIN PASSWORD '${SURVEY_DB_PASSWORD}';
SQL
fi

echo "== 4. 创建 survey 数据库 =="
DB_EXISTS="$(docker exec -i "$PG_CONTAINER" psql -U postgres -tAc \
  "SELECT 1 FROM pg_database WHERE datname='${DB_NAME}'" | tr -d '[:space:]')"

if [ "$DB_EXISTS" != "1" ]; then
  docker exec -i "$PG_CONTAINER" createdb -U postgres -O "$DB_USER" "$DB_NAME"
fi

# 确保 owner 和 public schema 权限正确（可重复执行）
docker exec -i "$PG_CONTAINER" psql -U postgres -v ON_ERROR_STOP=1 -d "$DB_NAME" <<SQL
ALTER DATABASE ${DB_NAME} OWNER TO ${DB_USER};
GRANT CREATE, USAGE ON SCHEMA public TO ${DB_USER};
SQL

echo "== 5. 建表 =="
TABLE_EXISTS="$(docker exec -i -e PGPASSWORD="$SURVEY_DB_PASSWORD" "$PG_CONTAINER" \
  psql -h 127.0.0.1 -U "$DB_USER" -d "$DB_NAME" -tAc \
  "SELECT to_regclass('public.users') IS NOT NULL" | tr -d '[:space:]')"

if [ "$TABLE_EXISTS" = "t" ]; then
  echo "已存在 survey.users，跳过建表（如需重建请先备份并手动删除表）"
else
  docker exec -i -e PGPASSWORD="$SURVEY_DB_PASSWORD" "$PG_CONTAINER" \
    psql -h 127.0.0.1 -U "$DB_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 <<'SQL'
CREATE TABLE users (
    id            BIGSERIAL PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    display_name  VARCHAR(100),
    role          VARCHAR(16)  NOT NULL DEFAULT 'user'
                  CHECK (role IN ('user', 'admin')),
    is_active     BOOLEAN      NOT NULL DEFAULT true,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now(),
    last_login_at TIMESTAMPTZ
);

CREATE TABLE surveys (
    id           BIGSERIAL PRIMARY KEY,
    owner_id     BIGINT       NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    type         VARCHAR(16)  NOT NULL DEFAULT 'normal'
                 CHECK (type IN ('normal', 'webpage')),
    slug         VARCHAR(16)  NOT NULL UNIQUE,
    title        VARCHAR(200) NOT NULL,
    description  TEXT         NOT NULL DEFAULT '',
    status       VARCHAR(16)  NOT NULL DEFAULT 'draft'
                 CHECK (status IN ('draft', 'published', 'closed')),
    html_content TEXT,
    view_count   INTEGER      NOT NULL DEFAULT 0,
    settings     JSONB        NOT NULL DEFAULT '{}'::jsonb,
    published_at TIMESTAMPTZ,
    closes_at    TIMESTAMPTZ,
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CHECK (
        (type = 'normal'  AND html_content IS NULL) OR
        (type = 'webpage' AND html_content IS NOT NULL)
    )
);

CREATE TABLE questions (
    id          BIGSERIAL PRIMARY KEY,
    survey_id   BIGINT      NOT NULL REFERENCES surveys(id) ON DELETE CASCADE,
    type        VARCHAR(20) NOT NULL
                CHECK (type IN ('single_choice', 'multiple_choice', 'text', 'rating')),
    title       TEXT        NOT NULL,
    description TEXT        NOT NULL DEFAULT '',
    required    BOOLEAN     NOT NULL DEFAULT false,
    sort_order  INTEGER     NOT NULL DEFAULT 0,
    settings    JSONB       NOT NULL DEFAULT '{}'::jsonb,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE question_options (
    id          BIGSERIAL PRIMARY KEY,
    question_id BIGINT       NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    label       VARCHAR(200) NOT NULL,
    sort_order  INTEGER      NOT NULL DEFAULT 0
);

CREATE TABLE responses (
    id               BIGSERIAL PRIMARY KEY,
    survey_id        BIGINT      NOT NULL REFERENCES surveys(id) ON DELETE CASCADE,
    submission_token UUID,
    ip_hash          CHAR(64),
    user_agent       TEXT,
    duration_seconds INTEGER,
    submitted_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (survey_id, submission_token)
);

CREATE TABLE answers (
    id           BIGSERIAL PRIMARY KEY,
    response_id  BIGINT  NOT NULL REFERENCES responses(id) ON DELETE CASCADE,
    question_id  BIGINT  NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    option_ids   INTEGER[],
    text_value   TEXT,
    number_value NUMERIC(10,2),
    UNIQUE (response_id, question_id)
);

CREATE INDEX idx_surveys_owner_status ON surveys(owner_id, status, created_at DESC);
CREATE INDEX idx_surveys_type_status ON surveys(type, status);
CREATE INDEX idx_questions_survey_order ON questions(survey_id, sort_order);
CREATE INDEX idx_options_question_order ON question_options(question_id, sort_order);
CREATE INDEX idx_responses_survey_time ON responses(survey_id, submitted_at DESC);
CREATE INDEX idx_answers_response ON answers(response_id);
CREATE INDEX idx_answers_question ON answers(question_id);

ALTER TABLE answers ADD CONSTRAINT chk_answer_one_value CHECK (
    (option_ids IS NOT NULL)::int
  + (text_value IS NOT NULL)::int
  + (number_value IS NOT NULL)::int = 1
);
SQL
fi

echo "== 6. 验证连接和表 =="
docker exec -i -e PGPASSWORD="$SURVEY_DB_PASSWORD" "$PG_CONTAINER" \
  psql -h 127.0.0.1 -U "$DB_USER" -d "$DB_NAME" \
  -c "select current_database(), current_user;"

docker exec -i -e PGPASSWORD="$SURVEY_DB_PASSWORD" "$PG_CONTAINER" \
  psql -h 127.0.0.1 -U "$DB_USER" -d "$DB_NAME" -c "\dt"

echo
echo "完成。"
echo "数据库：${DB_NAME}，角色：${DB_USER}"
echo "密码等配置在：${ENV_FILE}（权限 600，不会打印）"
echo "应用连接串示例：postgresql+psycopg://${DB_USER}:<密码>@postgres:5432/${DB_NAME}"
