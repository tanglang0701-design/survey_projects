# SurveyStar MCP Server

把 SurveyStar 的普通问卷、网页和 AI 报告能力暴露给 Claude Code 等 MCP 客户端。

## 架构

```
Claude Code ──MCP/HTTP──▶ survey-mcp ──REST/Bearer──▶ 后端 FastAPI
```

- MCP 服务不连数据库，只透传用户的 API Token。
- 业务规则、权限、统计口径全部由后端执行。
- 工具列表不包含删除问卷。

## 本地运行

```bash
cd mcp
uv sync
SURVEY_API_BASE=http://127.0.0.1:8100 \
  uv run uvicorn survey_mcp.server:app --host 127.0.0.1 --port 8200
```

- MCP 端点：`http://127.0.0.1:8200/mcp`
- 健康检查：`http://127.0.0.1:8200/health`

> 请在 `mcp/` 目录下运行。项目根目录也有一个 `mcp/` 目录，从根目录执行时可能遮蔽 PyPI 的 `mcp` 包。

## 环境变量

| 变量 | 默认 | 说明 |
|---|---|---|
| `SURVEY_API_BASE` | `http://127.0.0.1:8100` | 后端地址 |
| `MCP_HOST` | `0.0.0.0` | 监听地址 |
| `MCP_PORT` | `8200` | 监听端口 |
| `MCP_PATH` | `/mcp` | MCP 端点路径 |
| `MCP_PUBLIC_URL` | 空 | 公网地址，用于文档示例 |
| `MCP_ALLOWED_HOSTS` | `localhost,127.0.0.1,localhost:*,127.0.0.1:*` | Host 白名单；**生产必须加入公网域名**，否则返回 421 |
| `MCP_ALLOWED_ORIGINS` | 空 | 需要浏览器跨域 Origin 时配置 |
| `LOG_LEVEL` | `info` | 日志级别 |
| `SURVEY_API_TOKEN` | 空 | 仅本地 stdio 调试用；远程模式从请求头读取 |

**不要**在 MCP 容器里配置数据库地址、数据库密码或 JWT secret。

## Claude Code 配置

先在平台“API Token”页面生成 Token，然后：

```bash
claude mcp add --transport http surveystar https://<域名>/mcp \
  --header "Authorization: Bearer svt_xxx"
```

验证：

```bash
claude mcp list
```

在对话里说“用 SurveyStar 列一下我的问卷”，应能调用 `list_surveys`。

## 工具

共 20 个工具（含可选的 `get_ai_points`）：

- 通用：`get_me`、`list_surveys`、`get_survey`、`publish_survey`、`close_survey`、`get_usage_guide`、`get_webpage_guide`、`get_report_guide`、`get_ai_points`
- 普通问卷：`create_survey`、`update_survey`、`get_stats`、`cross_tabulate`、`list_text_answers`、`list_responses`、`export_responses`
- 网页：`create_webpage`、`update_webpage`、`get_webpage_html`
- 报告：`get_report_data`

没有 `delete_survey`。

`create_survey` / `update_survey` 的题目支持两种格式：

- `questions`：JSON 数组；
- `questions_jsonl`：JSONL 文本，每行一个题目对象，空行和 `#` 注释会被忽略。

两者二选一，同时提供会报错。

## Docker

```bash
docker build -t survey-mcp .
docker run --rm -p 8200:8200 \
  -e SURVEY_API_BASE=http://host.docker.internal:8100 \
  survey-mcp
```

生产环境只在内网暴露 8200，由 nginx 反向代理 `/mcp`，见 `docker-compose.example.yml` 和 `nginx.conf.example`。

## 版本

依赖锁定 `mcp>=1.2.0,<2`。MCP 2.x 把 `FastMCP` 改名为 `MCPServer`，升级时需要迁移代码。

## 内容同源

`guides/*.md` 与 `../skills/surveystar/references/*.md` 内容一致。修改时两边同步，或使用：

```bash
cp mcp/guides/usage.md mcp/guides/webpage.md mcp/guides/report.md \
   skills/surveystar/references/
```
