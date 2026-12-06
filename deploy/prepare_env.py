#!/usr/bin/env python3
"""在服务器上生成生产环境变量文件。

用法：
    python3 prepare_env.py

读取：
    /opt/survey/.env                服务器已有的 survey 密码与 SECRET_KEY
    /opt/survey/.env.backend.local  本地上传的 backend/.env
    /opt/survey/.env.agent.local    本地上传的 agent-backend/.env

生成：
    /opt/survey/.env                主站 API / compose 变量
    /opt/survey/.env.agent          Agent API 变量

脚本不会打印任何密钥。
"""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path("/opt/survey")


def parse(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        data[key.strip()] = value.strip()
    return data


def write(path: Path, data: dict[str, str]) -> None:
    path.write_text(
        "\n".join(f"{key}={value}" for key, value in data.items()) + "\n",
        encoding="utf-8",
    )
    path.chmod(0o600)


def main() -> None:
    server_env = parse(ROOT / ".env")
    local_backend = parse(ROOT / ".env.backend.local")
    local_agent = parse(ROOT / ".env.agent.local")

    public_base_url = (
        os.getenv("PUBLIC_BASE_URL")
        or server_env.get("PUBLIC_BASE_URL")
        or "http://127.0.0.1"
    ).rstrip("/")
    public_agent_url = (
        os.getenv("PUBLIC_AGENT_URL") or f"{public_base_url}/agent"
    ).rstrip("/")
    public_host = urlsplit(public_base_url).hostname or "127.0.0.1"
    mcp_allowed_hosts = (
        os.getenv("MCP_ALLOWED_HOSTS")
        or server_env.get("MCP_ALLOWED_HOSTS")
        or f"{public_host},{public_host}:80,127.0.0.1,localhost"
    )

    agent_db_password = unquote(urlsplit(local_agent["DATABASE_URL"]).password or "")
    if not agent_db_password:
        raise SystemExit("无法从 .env.agent.local 的 DATABASE_URL 读取 survey_agent 密码")

    internal_token = local_backend["INTERNAL_API_TOKEN"]
    if not internal_token:
        raise SystemExit("backend/.env 缺少 INTERNAL_API_TOKEN")

    api_env = {
        "APP_ENV": "production",
        "SURVEY_DB_PASSWORD": server_env["SURVEY_DB_PASSWORD"],
        "SECRET_KEY": server_env["SECRET_KEY"],
        "IP_HASH_SALT": server_env["IP_HASH_SALT"],
        "ALLOW_REGISTRATION": server_env.get("ALLOW_REGISTRATION", "true"),
        "PUBLIC_BASE_URL": public_base_url,
        "PUBLIC_AGENT_URL": public_agent_url,
        "MCP_ALLOWED_HOSTS": mcp_allowed_hosts,
        "SURVEY_AGENT_DB_PASSWORD": agent_db_password,
        "INTERNAL_API_TOKEN": internal_token,
        "JWT_EXPIRE_MINUTES": local_backend.get("JWT_EXPIRE_MINUTES", "480"),
        "BCRYPT_ROUNDS": local_backend.get("BCRYPT_ROUNDS", "12"),
        "ENABLE_DOCS": "false",
        "LOG_LEVEL": local_backend.get("LOG_LEVEL", "INFO"),
        "MAX_QUESTIONS": local_backend.get("MAX_QUESTIONS", "100"),
        "MAX_OPTIONS": local_backend.get("MAX_OPTIONS", "50"),
        "MAX_TEXT_LENGTH": local_backend.get("MAX_TEXT_LENGTH", "5000"),
        "MAX_SURVEYS_PER_USER": local_backend.get("MAX_SURVEYS_PER_USER", "50"),
        "MAX_HTML_SIZE": local_backend.get("MAX_HTML_SIZE", "1048576"),
        "AGENT_SIGNUP_POINTS": local_backend.get("AGENT_SIGNUP_POINTS", "1000"),
    }

    agent_env = dict(local_agent)
    agent_env.update(
        {
            "APP_ENV": "production",
            "DATABASE_URL": (
                "postgresql+psycopg://survey_agent:"
                f"{agent_db_password}@postgres:5432/survey_agent"
            ),
            "SURVEY_API_BASE_URL": "http://api:8000",
            "INTERNAL_API_TOKEN": internal_token,
            "AGENT_PUBLIC_URL": public_agent_url,
            "MAIN_SITE_URL": public_base_url,
            "CORS_ORIGINS": f"{public_base_url},{public_agent_url}",
            "MILVUS_URI": "http://milvus-standalone:19530",
            "HELP_CONTENT_DIR": "/app/content/help",
            "ARTIFACT_ROOT": "/app/data/artifacts",
            "LANGSMITH_AGENT_ENVIRONMENT": "production",
        }
    )

    write(ROOT / ".env", api_env)
    write(ROOT / ".env.agent", agent_env)
    print("已生成 /opt/survey/.env 和 /opt/survey/.env.agent")


if __name__ == "__main__":
    main()
