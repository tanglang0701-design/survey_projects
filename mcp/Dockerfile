FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_DEFAULT_INDEX=https://mirrors.aliyun.com/pypi/simple

WORKDIR /app

COPY pyproject.toml uv.lock ./
COPY src ./src
# 服务器直连 files.pythonhosted.org 很慢；构建时改用阿里云镜像（哈希不变）。
RUN sed -i \
      -e 's#https://files.pythonhosted.org/packages/#https://mirrors.aliyun.com/pypi/packages/#g' \
      -e 's#https://pypi.org/simple#https://mirrors.aliyun.com/pypi/simple#g' \
      uv.lock \
    && uv sync --frozen --no-dev

COPY guides ./guides

RUN useradd -m app && chown -R app:app /app
USER app

EXPOSE 8200

CMD ["uv", "run", "uvicorn", "survey_mcp.server:app", "--host", "0.0.0.0", "--port", "8200"]
