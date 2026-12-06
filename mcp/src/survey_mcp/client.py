from typing import Any

import httpx
from mcp.server.fastmcp import Context

from survey_mcp.auth import ToolError, resolve_authorization
from survey_mcp.config import SURVEY_API_BASE


def _detail_text(payload: Any) -> str:
    if isinstance(payload, dict):
        detail = payload.get("detail", payload)
    else:
        detail = payload

    if isinstance(detail, list):
        parts = []
        for item in detail:
            if isinstance(item, dict):
                parts.append(str(item.get("msg", item)))
            else:
                parts.append(str(item))
        return "；".join(parts)
    return str(detail)


async def api_request(
    ctx: Context,
    method: str,
    path: str,
    *,
    params: dict[str, Any] | None = None,
    json: dict[str, Any] | None = None,
) -> Any:
    headers = {"Authorization": resolve_authorization(ctx)}
    url = f"{SURVEY_API_BASE.rstrip('/')}{path}"

    async with httpx.AsyncClient(timeout=60.0, trust_env=False) as client:
        response = await client.request(
            method,
            url,
            params=params,
            json=json,
            headers=headers,
        )

    if response.status_code >= 400:
        try:
            payload = response.json()
        except ValueError:
            payload = response.text
        message = _detail_text(payload)
        if response.status_code == 401:
            message = "Token 无效或已过期，请重新生成"
        elif response.status_code == 403:
            message = "账号已停用或没有权限"
        elif response.status_code == 404:
            message = message or "内容不存在或不属于当前用户"
        raise ToolError(f"平台返回 {response.status_code}：{message}")

    if response.status_code == 204 or not response.content:
        return None
    return response.json()
