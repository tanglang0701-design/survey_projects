# SurveyStar

多用户轻量问卷与网页托管平台：注册用户创建普通问卷或网页，发布后匿名访问，普通问卷支持统计和导出。

## 项目定位与取舍说明

本项目的主要目的是**实践学习**：在一个真实可用的问卷产品中串联 FastAPI、Vue/React、PostgreSQL、MCP、Agent、RAG 向量检索和 Docker/nginx 部署等能力。因此部分技术选型优先考虑“覆盖完整技术路径”，而不是按最小可用产品来裁剪。以下是有意为之、但并不常规的做法：

| 取舍点 | 常规做法 | 本项目的做法 | 目的 |
|---|---|---|---|
| 帮助手册的检索 | 文档量只有十几篇时，直接用关键词搜索或数据库 `LIKE` 即可 | 仍然接入 Milvus 向量库，做切片、Embedding、索引重建和来源引用 | 练习 RAG 的完整链路：切分、向量化、召回、重排与引用 |
| Agent 前端的归属 | 直接写进现有 Vue 主站，复用同一套组件和构建 | 独立成 `agent-frontend/`，使用 React 19 + Vite，通过 SSO 与主站衔接 | 练习跨项目单点登录、独立部署，以及 React 与 Vue 两套技术栈 |
| Agent 后端的形态 | 在主站后端里加几个 LLM 调用接口 | 独立成 `agent-backend/`，使用 deepagents、LangGraph checkpoint 和工具确认机制 | 练习 Agent 编排、工具调用、人工确认和会话持久化 |
| 对外集成方式 | 直接调用主站 REST API | 额外实现独立的 `mcp/` 服务，并通过 API Token 鉴权 | 练习 MCP 协议、Token 权限模型和外部 AI 工具接入 |

这些选择会让项目比“够用就好”的版本更重，例如小型帮助手册使用 Milvus 属于明显的过度设计。如果用于生产或课程演示，可以按上表降级为更简单的方案，主站的问卷、网页、统计和导出功能不受影响。

## 线上环境

| 入口 | 地址 |
|---|---|
| 主站 | `http://<ECS_IP>/` |
| AI 助手 | `http://<ECS_IP>/agent/` |
| MCP | `http://<ECS_IP>/mcp` |

- 部署过程：[服务器环境/生产部署过程.md](服务器环境/生产部署过程.md)
- 技术架构与亮点：[项目技术架构与亮点.md](项目技术架构与亮点.md)
- 服务器运维：登录服务器后在 `/opt/survey` 执行 `./start.sh`、`./stop.sh`、`./restart.sh`、`./status.sh`

## 目录

- `backend/`：FastAPI + SQLAlchemy + PostgreSQL
- `frontend/`：Vue 3 + Vite + Element Plus + ECharts
- `agent-backend/`：平台内 Agent API（FastAPI + deepagents + Milvus）
- `agent-frontend/`：Agent Web（React 19 + Vite）
- `content/help/`：帮助手册唯一内容源（主站与 Agent RAG 共用）
- `mcp/`：SurveyStar MCP Server（Claude Code 等客户端接入）
- `skills/`：Claude Code Skill（可选增强）
- `方案与计划/`：总方案、功能清单、前后端方案、MCP 与 Skill 方案、Agent 方案
- `服务器环境/`：ECS 环境与数据库初始化脚本

## 本地启动

### 环境变量与密钥

真实 `.env`、私钥、Token、数据库密码都**不进入 Git**。仓库只保留模板：

| 文件 | 用途 |
|---|---|
| `backend/.env.example` | 主站数据库、JWT、内部令牌 |
| `agent-backend/.env.example` | Agent 数据库、DeepSeek、DashScope、Milvus、LangSmith |
| `frontend/.env.example` | 主站构建时的 Agent 地址 |
| `agent-frontend/.env.example` | Agent 构建时的主站地址与子路径 |
| `deploy/env.example` | 生产 Compose 变量 |

新机器初始化：

```bash
bash scripts/init-local-env.sh
```

脚本只在文件不存在时复制模板，并为空的 `SECRET_KEY`、`IP_HASH_SALT`、`INTERNAL_API_TOKEN` 生成随机值；不会覆盖已有配置，也不会打印密钥。随后按模板提示填写数据库密码和外部 API Key。

服务器真实凭据统一放在 `/opt/survey/.env` 与 `/opt/survey/.env.agent`，权限 600，不要复制回仓库。

### 一键启动

```bash
bash scripts/dev-start.sh    # 主站前后端 + Agent 前后端 + MCP（Milvus 默认直连）
bash scripts/dev-status.sh   # 查看状态
bash scripts/dev-stop.sh     # 停止本项目占用的端口
```

日志在 `logs/dev/`，PID 在 `.run/`（均已忽略提交）。

### 1. 后端

```bash
cd backend
bash scripts/prepare_local.sh      # 读取服务器配置并生成 .env（默认直连 5432）
uv sync
uv run alembic upgrade head        # 表已存在时会跳过建表并登记版本
uv run uvicorn app.main:app --reload --port 8100
```

- API：<http://127.0.0.1:8100>
- 文档：<http://127.0.0.1:8100/docs>
- 健康检查：<http://127.0.0.1:8100/api/health/ready>

第一次需要安装 uv（如果还没装）：

```bash
# Windows PowerShell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. 前端

```bash
cd frontend
npm install
npm run dev
```

打开 <http://127.0.0.1:5173>。

- Vite 会把 `/api` 代理到 `127.0.0.1:8100`。
- 构建：`npm run build`
- 测试：`npm run test`（前端）、`uv run pytest`（后端）

### 3. Agent

Agent 后端依赖主站 API、`survey_agent` 库和 Milvus；本地 8200 被 MCP 占用，使用 8202。Milvus 默认走 `.env` 里的公网直连，不再依赖 SSH 隧道；如需隧道可执行 `USE_MILVUS_TUNNEL=1 bash scripts/dev-start.sh`。

```bash
cd agent-backend
cp .env.example .env   # 填入数据库、主站内部令牌、DeepSeek/DashScope/Milvus
uv sync --group dev
uv run alembic upgrade head
uv run uvicorn app.main:app --host 127.0.0.1 --port 8202 --loop none
```

```bash
cd agent-frontend
npm install
npm run dev -- --port 5174
```

主站登录后打开 <http://127.0.0.1:5173/agent-entry>，会跳转到 Agent 子域完成 SSO。

Agent 设计见 [方案与计划/7. Agent方案.md](方案与计划/7.%20Agent方案.md)。

## 数据库

数据库已经由 `服务器环境/初始化问卷数据库.sh` 创建：

- 数据库：`survey`
- 角色：`survey`
- 表：`users`、`surveys`、`questions`、`question_options`、`responses`、`answers`

密码在服务器 `/opt/survey/.env`，本地脚本会把它写入 `backend/.env`（不会打印）。

默认直连 `<ECS_IP>:5432`。直连意味着 PostgreSQL 对公网可达，建议在阿里云安全组**只放行自己的公网 IP**；如果安全组没有放行 5432，再改用 SSH 隧道并把 `DB_HOST`/`DB_PORT` 指到本地转发端口。

## 主要路由

| 路由 | 说明 |
|---|---|
| `/register`、`/login` | 注册、登录 |
| `/surveys` | 我的问卷 |
| `/surveys/new` | 新建（普通问卷/网页） |
| `/surveys/:id/edit` | 普通问卷编辑 |
| `/surveys/:id/webpage` | 网页编辑 |
| `/surveys/:id/stats` | 统计与导出 |
| `/agent-entry` | 生成授权码并跳转 AI 助手 |
| `/s/:slug` | 公开答题/网页 |
| `/help`、`/help/:slug` | 帮助手册（公开） |

## 帮助手册

- 内容源：`content/help/*.md`，主站帮助页和 Agent RAG 共用；修改后重新构建主站、并重建 Agent 知识库索引。
- 页面：`/help`，公开访问，支持目录、搜索和图文展示。
- 截图：放在 `frontend/public/help/images/`，Markdown 中使用 `/help/images/xxx.png`。
- 生成截图：

  ```bash
  cd frontend

  # 首次或需要重建演示数据时（会向数据库写入 help_demo 账号和示例内容）
  node scripts/seed-help-demo.mjs

  # 只生成占位图，不依赖前后端
  HELP_PLACEHOLDER=1 npm run capture-help

  # 生成真实截图，需要后端 8100、前端 5173 和演示账号
  HELP_USERNAME=help_demo HELP_PASSWORD=*** npm run capture-help
  ```

  也可以直接使用 `HELP_TOKEN=***`，跳过用户名密码登录。

- 详细设计见 [方案与计划/5. 帮助手册方案.md](方案与计划/5.%20帮助手册方案.md)。

## MCP 与 Skill（Claude Code）

让其他人通过 Claude Code 直接创建问卷、发布网页、查看统计和生成 AI 报告。

### 1. 生成 API Token

登录网页端，进入 `/tokens`，创建 Token。**明文只显示一次**，请立即保存。

### 2. 配置 MCP

```bash
claude mcp add --transport http surveystar https://<域名>/mcp \
  --header "Authorization: Bearer svt_xxx"
```

本地调试：

```bash
cd mcp
uv sync
SURVEY_API_BASE=http://127.0.0.1:8100 \
  uv run uvicorn survey_mcp.server:app --host 127.0.0.1 --port 8200
```

### 3. 安装 Skill（可选，但推荐）

```bash
mkdir -p ~/.claude/skills
cp -r skills/surveystar ~/.claude/skills/
```

Windows 对应 `C:\Users\<用户名>\.claude\skills`。

只配置 MCP、不安装 Skill 也能使用；Skill 会让流程和输出更稳定。

### 4. 使用

在 Claude Code 里直接说：

- “用 SurveyStar 创建一份员工满意度问卷并发布”
- “做一个产品介绍页，带一张销量柱状图”
- “给这份问卷生成一份分析报告”

### 5. 部署

见 [mcp/README.md](mcp/README.md) 和 [mcp/docker-compose.example.yml](mcp/docker-compose.example.yml)。

生产环境必须：

- 执行 `cd backend && uv run alembic upgrade head` 创建 `api_tokens` 表；
- 在 MCP 环境变量中设置 `MCP_ALLOWED_HOSTS=<域名>,<域名>:*`；
- 通过 nginx HTTPS 暴露 `/mcp`。

## 安全提醒

- 网页 HTML 通过 iframe + CSP sandbox 展示，**不要**加 `allow-same-origin`，也不要用 `v-html` 注入。
- 管理端 token 存在 `localStorage`；生产环境必须用 HTTPS。
- 生产环境关闭 `/docs`（`ENABLE_DOCS=false`）。
