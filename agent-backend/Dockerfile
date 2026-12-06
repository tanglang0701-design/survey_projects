FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_DEFAULT_INDEX=https://mirrors.aliyun.com/pypi/simple

WORKDIR /app

# 构建上下文是仓库根目录，便于同时复制帮助文档。
COPY agent-backend/pyproject.toml agent-backend/uv.lock ./
# 服务器直连 files.pythonhosted.org 很慢；构建时改用阿里云镜像（哈希不变）。
RUN sed -i \
      -e 's#https://files.pythonhosted.org/packages/#https://mirrors.aliyun.com/pypi/packages/#g' \
      -e 's#https://pypi.org/simple#https://mirrors.aliyun.com/pypi/simple#g' \
      uv.lock \
    && uv sync --frozen --no-dev

COPY agent-backend/app ./app
COPY agent-backend/alembic ./alembic
COPY agent-backend/alembic.ini ./
COPY content/help ./content/help

RUN useradd -m app \
    && mkdir -p /app/data/artifacts \
    && chown -R app:app /app
USER app

EXPOSE 8200

CMD ["sh", "-c", "uv run alembic upgrade head && uv run uvicorn app.main:app --host 0.0.0.0 --port 8200"]
