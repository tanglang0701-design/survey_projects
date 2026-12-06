from mcp.server.fastmcp import Context, FastMCP

from survey_mcp.client import api_request
from survey_mcp.config import GUIDES_DIR


def read_guide(name: str) -> str:
    path = GUIDES_DIR / f"{name}.md"
    if not path.exists():
        return f"指南文件缺失：{name}.md"
    return path.read_text(encoding="utf-8")


def summarize_survey(data: dict) -> dict:
    result = {key: value for key, value in data.items() if key != "html_content"}
    if data.get("type") == "webpage":
        result["html_size"] = len((data.get("html_content") or "").encode("utf-8"))
    else:
        result["question_count"] = len(data.get("questions") or [])
    return result


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    async def get_me(ctx: Context) -> dict:
        """获取当前 Token 对应的用户信息，用于验证 Token 是否有效。"""
        return await api_request(ctx, "GET", "/api/auth/me")

    @mcp.tool()
    async def list_surveys(
        ctx: Context,
        page: int = 1,
        page_size: int = 20,
        keyword: str | None = None,
        survey_type: str | None = None,
        status: str | None = None,
    ) -> dict:
        """列出当前用户的问卷和网页。

        survey_type 可选 normal（普通问卷）或 webpage（网页）；
        status 可选 draft、published、closed。
        """
        params = {"page": page, "page_size": page_size}
        if keyword:
            params["keyword"] = keyword
        if survey_type:
            params["type"] = survey_type
        if status:
            params["status"] = status
        return await api_request(ctx, "GET", "/api/surveys", params=params)

    @mcp.tool()
    async def get_survey(ctx: Context, survey_id: int) -> dict:
        """获取问卷或网页的元信息。网页不返回 HTML 正文，请用 get_webpage_html。"""
        detail = await api_request(ctx, "GET", f"/api/surveys/{survey_id}")
        return summarize_survey(detail)

    @mcp.tool()
    async def publish_survey(ctx: Context, survey_id: int) -> dict:
        """发布问卷或网页。发布前必须让用户确认；普通问卷发布后题目不可修改。"""
        detail = await api_request(
            ctx, "POST", f"/api/surveys/{survey_id}/publish"
        )
        return summarize_survey(detail)

    @mcp.tool()
    async def close_survey(ctx: Context, survey_id: int) -> dict:
        """关闭问卷或网页。关闭后公开链接不可访问，关闭前必须让用户确认。"""
        detail = await api_request(ctx, "POST", f"/api/surveys/{survey_id}/close")
        return summarize_survey(detail)

    @mcp.tool()
    async def get_usage_guide() -> str:
        """获取平台操作手册。处理问卷任务前先调用。"""
        return read_guide("usage")

    @mcp.tool()
    async def get_webpage_guide() -> str:
        """获取网页生成规范。生成网页前先调用。"""
        return read_guide("webpage")

    @mcp.tool()
    async def get_report_guide() -> str:
        """获取 AI 报告的结构、口径和模板。生成报告前先调用。"""
        return read_guide("report")

    @mcp.tool()
    async def get_ai_points(
        ctx: Context,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        """查看当前用户的 AI 点数余额和消费记录（只读）。"""
        return await api_request(
            ctx,
            "GET",
            "/api/ai-points",
            params={"page": page, "page_size": page_size},
        )
