from mcp.server.fastmcp import Context, FastMCP

from survey_mcp.client import api_request
from survey_mcp.tools_common import summarize_survey

WEBPAGE_FIELDS = (
    "title",
    "description",
    "closes_at",
    "html_content",
)


def _webpage_payload(kwargs: dict) -> dict:
    return {key: kwargs[key] for key in WEBPAGE_FIELDS if kwargs.get(key) is not None}


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    async def create_webpage(
        ctx: Context,
        title: str,
        html_content: str,
        description: str = "",
        closes_at: str | None = None,
    ) -> dict:
        """创建网页草稿。

        html_content 必须是完整、可直接运行的单个 HTML 文件，大小不超过 1MB。
        生成前先调用 get_webpage_guide，遵守阿里云 CDN 和沙箱规范。
        closes_at 必须是带时区的 ISO 8601 时间。
        """
        payload = {
            "type": "webpage",
            "title": title,
            "description": description,
            "html_content": html_content,
        }
        if closes_at:
            payload["closes_at"] = closes_at
        detail = await api_request(ctx, "POST", "/api/surveys", json=payload)
        return summarize_survey(detail)

    @mcp.tool()
    async def update_webpage(
        ctx: Context,
        survey_id: int,
        title: str | None = None,
        description: str | None = None,
        closes_at: str | None = None,
        html_content: str | None = None,
    ) -> dict:
        """修改网页。网页发布后仍可以继续修改 HTML。

        只传需要修改的字段；html_content 必须是完整 HTML，不超过 1MB。
        """
        payload = _webpage_payload(
            {
                "title": title,
                "description": description,
                "closes_at": closes_at,
                "html_content": html_content,
            }
        )
        if not payload:
            return {"message": "没有需要修改的字段"}
        detail = await api_request(
            ctx, "PUT", f"/api/surveys/{survey_id}", json=payload
        )
        return summarize_survey(detail)

    @mcp.tool()
    async def get_webpage_html(ctx: Context, survey_id: int) -> dict:
        """读取网页 HTML 正文。

        返回的 HTML 可能很大。不要整段复述给用户，只说明修改了哪些部分。
        """
        detail = await api_request(ctx, "GET", f"/api/surveys/{survey_id}")
        if detail.get("type") != "webpage":
            return {"message": "该内容不是网页类型"}
        html = detail.get("html_content") or ""
        return {
            "survey_id": survey_id,
            "html_content": html,
            "size": len(html.encode("utf-8")),
        }
