import os

from mcp.server.fastmcp import Context

try:
    from mcp.server.fastmcp.exceptions import ToolError
except ImportError:  # pragma: no cover - 兼容旧版 SDK
    class ToolError(RuntimeError):
        pass


def resolve_authorization(ctx: Context) -> str:
    """从当前 MCP 请求读取 Authorization，并原样透传给平台 REST API。"""
    request = getattr(getattr(ctx, "request_context", None), "request", None)
    if request is not None:
        header = request.headers.get("authorization")
        if header:
            return header

    token = os.getenv("SURVEY_API_TOKEN", "").strip()
    if token:
        return token if token.lower().startswith("bearer ") else f"Bearer {token}"

    raise ToolError("缺少 Authorization。请在 MCP 客户端配置 Bearer Token。")
