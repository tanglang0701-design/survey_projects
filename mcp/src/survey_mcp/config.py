import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

SURVEY_API_BASE = os.getenv("SURVEY_API_BASE", "http://127.0.0.1:8100")
MCP_HOST = os.getenv("MCP_HOST", "0.0.0.0")
MCP_PORT = int(os.getenv("MCP_PORT", "8200"))
MCP_PATH = os.getenv("MCP_PATH", "/mcp")
MCP_PUBLIC_URL = os.getenv("MCP_PUBLIC_URL", "")
LOG_LEVEL = os.getenv("LOG_LEVEL", "info")
GUIDES_DIR = BASE_DIR / "guides"


def _csv_env(name: str, default: str) -> list[str]:
    value = os.getenv(name, default)
    return [item.strip() for item in value.split(",") if item.strip()]


# 生产环境必须把公网域名加进来，否则 Streamable HTTP 会返回 421。
MCP_ALLOWED_HOSTS = _csv_env(
    "MCP_ALLOWED_HOSTS",
    "localhost,127.0.0.1,localhost:*,127.0.0.1:*",
)
MCP_ALLOWED_ORIGINS = _csv_env("MCP_ALLOWED_ORIGINS", "")

