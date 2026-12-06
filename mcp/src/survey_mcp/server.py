import uvicorn
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from survey_mcp import tools_common, tools_report, tools_survey, tools_webpage
from survey_mcp.config import (
    LOG_LEVEL,
    MCP_ALLOWED_HOSTS,
    MCP_ALLOWED_ORIGINS,
    MCP_HOST,
    MCP_PATH,
    MCP_PORT,
)

INSTRUCTIONS = """你是 SurveyStar 问卷平台的助手，支持普通问卷、网页和 AI 报告。

普通问卷：
1. 处理问卷任务前，先调用 get_usage_guide。
2. 创建或修改前，先向用户确认标题和题目。
3. 发布前必须让用户明确确认；发布后题目不可修改。
4. 关闭前必须让用户确认；关闭后不能再提交。

网页：
5. 生成网页前，先调用 get_webpage_guide，并确认用途、风格和内容。
6. 网页必须是单个完整 HTML，可直接运行，不依赖构建工具。
7. JS/CSS 优先使用阿里云 CDN（g.alicdn.com）+ 固定版本，禁止 @latest 和 http。
8. 网页在无 same-origin 的沙箱中运行：禁止依赖 Cookie、localStorage、父页面访问。
9. 网页只做展示/跳转，不包含提交到平台的数据表单。
10. 发布前让用户预览；发布后仍可修改 HTML。

AI 报告：
11. 先调用 get_report_guide，再按“概览 → 统计 → 交叉分析 → 抽样文本”取数。
12. 优先用 get_report_data 一次取数，不要逐页拉全量原始答卷。
13. 报告必须写明样本量、时间范围、抽样方式和局限性。
14. 报告发布为网页前必须让用户确认，避免公开敏感文本。

通用：
15. 本平台不提供删除工具；用户需要删除时引导其到网页端。
16. 只操作当前用户自己的内容；遇到 404/403 如实告知。
"""


def create_mcp() -> FastMCP:
    server = FastMCP(
        "surveystar",
        instructions=INSTRUCTIONS,
        streamable_http_path=MCP_PATH,
        transport_security=TransportSecuritySettings(
            allowed_hosts=MCP_ALLOWED_HOSTS,
            allowed_origins=MCP_ALLOWED_ORIGINS,
        ),
    )
    tools_common.register(server)
    tools_survey.register(server)
    tools_webpage.register(server)
    tools_report.register(server)
    return server


mcp = create_mcp()


async def health(request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok"})


def create_app():
    application = mcp.streamable_http_app()
    application.routes.insert(0, Route("/health", health))
    return application


app = create_app()


def main() -> None:
    uvicorn.run(app, host=MCP_HOST, port=MCP_PORT, log_level=LOG_LEVEL)


if __name__ == "__main__":
    main()
