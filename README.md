# SurveyStar

多用户轻量问卷与网页托管平台：注册用户创建普通问卷或网页，发布后匿名访问，普通问卷支持统计和导出。

项目同时作为 Agent、RAG、MCP 和云服务器部署的综合实践，覆盖 FastAPI、Vue 3、React 19、PostgreSQL、Milvus、Docker Compose 与 nginx。

---

## 示例地址：http://8.166.135.135/

## 目录

- [1. 项目定位与取舍](#1-项目定位与取舍)
- [2. 线上环境](#2-线上环境)
- [3. 总体架构](#3-总体架构)
- [4. 技术栈](#4-技术栈)
- [5. 主站架构](#5-主站架构)
- [6. Agent 架构](#6-agent-架构)
- [7. MCP 架构](#7-mcp-架构)
- [8. 帮助手册同源](#8-帮助手册同源)
- [9. 项目亮点](#9-项目亮点)
- [10. 目录结构](#10-目录结构)
- [11. 本地启动](#11-本地启动)
- [12. 数据库](#12-数据库)
- [13. 主要路由](#13-主要路由)
- [14. 帮助手册使用与截图](#14-帮助手册使用与截图)
- [15. MCP 与 Skill（Claude Code）](#15-mcp-与-skillclaude-code)
- [16. 生产部署与运维](#16-生产部署与运维)
- [17. 安全提醒](#17-安全提醒)

---

## 1. 项目定位与取舍

本项目的主要目的是**实践学习**：在一个真实可用的问卷产品中串联 FastAPI、Vue/React、PostgreSQL、MCP、Agent、RAG 向量检索和 Docker/nginx 部署等能力。因此部分技术选型优先考虑“覆盖完整技术路径”，而不是按最小可用产品来裁剪。

| 取舍点 | 常规做法 | 本项目的做法 | 目的 |
|---|---|---|---|
| 帮助手册的检索 | 文档量只有十几篇时，直接用关键词搜索或数据库 `LIKE` 即可 | 仍然接入 Milvus 向量库，做切片、Embedding、索引重建和来源引用 | 练习 RAG 的完整链路：切分、向量化、召回、重排与引用 |
| Agent 前端的归属 | 直接写进现有 Vue 主站，复用同一套组件和构建 | 独立成 `agent-frontend/`，使用 React 19 + Vite，通过 SSO 与主站衔接 | 练习跨项目单点登录、独立部署，以及 React 与 Vue 两套技术栈 |
| Agent 后端的形态 | 在主站后端里加几个 LLM 调用接口 | 独立成 `agent-backend/`，使用 deepagents、LangGraph checkpoint 和工具确认机制 | 练习 Agent 编排、工具调用、人工确认和会话持久化 |
| 对外集成方式 | 直接调用主站 REST API | 额外实现独立的 `mcp/` 服务，并通过 API Token 鉴权 | 练习 MCP 协议、Token 权限模型和外部 AI 工具接入 |

这些选择会让项目比“够用就好”的版本更重，例如小型帮助手册使用 Milvus 属于明显的过度设计。如果用于生产或课程演示，可以按上表降级为更简单的方案，主站的问卷、网页、统计和导出功能不受影响。

其他已知局限：

| 取舍 | 说明 |
|---|---|
| 单机部署 | 没有高可用与横向扩展；PostgreSQL/Milvus 与现有服务共用一台 ECS |
| 同步与异步 SQLAlchemy 并存 | 主站保持同步简单模型，Agent 侧使用异步以适配 LangGraph 与流式 IO |
| 未使用 Redis/消息队列 | 当前规模不需要，项目约束也明确本期不引入 |

---

## 2. 线上环境

| 入口 | 地址 |
|---|---|
| 主站 | `http://8.166.135.135/` |
| AI 助手 | `http://8.166.135.135/agent/` |
| MCP | `http://8.166.135.135/mcp` |
| MCP 健康检查 | `http://8.166.135.135/mcp/health` |

- 部署过程：[服务器环境/生产部署过程.md](服务器环境/生产部署过程.md)
- 服务器运维：登录服务器后在 `/opt/survey` 执行 `./start.sh`、`./stop.sh`、`./restart.sh`、`./status.sh`

---

## 3. 总体架构

```text
┌────────────────────────────── 浏览器 ──────────────────────────────┐
│  主站 SPA（Vue 3）          Agent SPA（React 19）                  │
│  /                          /agent/                                │
└───────────────┬───────────────────────┬───────────────────────────┘
                │ HTTP :80              │ HTTP :80
                ▼                       ▼
┌────────────────────────────────────────────────────────────────────┐
│ 宿主机 nginx                                                       │
│  /        → 127.0.0.1:8080  survey-web                             │
│  /agent/  → 127.0.0.1:8081  survey-agent-web                       │
│  /mcp     → 127.0.0.1:8200  survey-mcp                             │
│  /api/internal/ → deny all                                         │
└───────┬───────────────────────┬──────────────────────┬─────────────┘
        │                       │                      │
        ▼                       ▼                      ▼
┌───────────────┐      ┌──────────────────┐     ┌──────────────────┐
│ survey-web    │      │ survey-agent-web │     │ survey-mcp       │
│ nginx 静态站  │      │ nginx 静态站     │     │ MCP Server       │
│ /api → api    │      │ /api → agent-api │     │ Bearer Token     │
└───────┬───────┘      └────────┬─────────┘     └────────┬─────────┘
        ▼                       ▼                        │
┌───────────────┐      ┌──────────────────┐             │
│ survey-api    │◀─────│ survey-agent-api │             │
│ FastAPI       │ 内部 │ FastAPI          │             │
│ 同步 SQLAlchemy│ 令牌 │ 异步 SQLAlchemy  │             │
└───┬───────┬───┘      └───┬────────┬─────┘             │
    │       │              │        │                   │
    ▼       ▼              ▼        ▼                   ▼
┌────────┐ ┌─────────┐ ┌────────┐ ┌────────┐     调用 survey-api
│survey  │ │ DeepSeek│ │survey_ │ │ Milvus │     REST/Bearer
│Postgres│ │DashScope│ │agent   │ │survey_ │
│        │ │  API    │ │Postgres│ │help    │
└────────┘ └─────────┘ └────────┘ └────────┘
```

要点：

- 主站与 Agent 是两套独立构建、独立部署的前端，通过一次性 SSO 授权码衔接。
- 主站 API 与 Agent API 都不直接暴露公网，只由各自的 Web 容器反向代理。
- MCP 不连接数据库，只透传用户的 API Token 调用主站 REST API。
- PostgreSQL 与 Milvus 是共享基础设施，由 `/opt/infra` 单独管理。

---

## 4. 技术栈

| 层 | 技术 |
|---|---|
| 主站前端 | Vue 3、Vite、TypeScript、Element Plus、ECharts、Pinia、Vue Router |
| 主站后端 | Python 3.12、FastAPI、SQLAlchemy 2.0（同步）、Alembic、PostgreSQL 16 |
| Agent 前端 | React 19、Vite、TypeScript、React Router、react-markdown |
| Agent 后端 | FastAPI、deepagents、LangGraph、LangChain、异步 SQLAlchemy、psycopg |
| RAG | Milvus 2.5.10、DashScope Embedding、BM25 稀疏索引、DashScope Rerank |
| 模型 | DeepSeek（对话与报告）、DashScope（Embedding/Rerank） |
| MCP | Python MCP SDK、Streamable HTTP、Bearer Token |
| 部署 | Docker Compose、nginx、阿里云 ECS、PostgreSQL/Milvus 复用 |
| 观测 | 结构化日志、请求 ID、LangSmith（Agent 链路追踪） |

---

## 5. 主站架构

### 5.1 后端分层

```text
backend/app/
├── main.py          # FastAPI 入口、路由注册、CORS、异常处理
├── api/             # auth / surveys / public / tokens / ai_points / internal / health
├── models/          # SQLAlchemy 2.0 ORM
├── schemas/         # Pydantic 输入输出与校验
├── services/        # 业务规则：发布、提交、统计、导出、交叉分析等
├── core/            # 配置、数据库、安全、日志、错误
└── utils/           # slug、时间、CSV 安全等
```

设计原则：

- 路由层只做参数接收与权限依赖，业务规则集中在 `services/`。
- 所有查询限定当前用户，访问他人内容统一返回 404，避免泄露资源存在性。
- 数据库迁移由 Alembic 管理，容器启动时自动执行 `alembic upgrade head`。

### 5.2 数据模型

主站 `survey` 库：

| 表 | 作用 | 关键约束 |
|---|---|---|
| `users` | 账号、展示名、AI 点数余额 | 用户名唯一，`role` 仅 user/admin |
| `surveys` | 问卷/网页主表 | `type` 为 normal/webpage；`status` 为 draft/published/closed |
| `questions` | 题目 | 四种题型：单选、多选、填空、评分 |
| `question_options` | 选项 | 按 `sort_order` 排序 |
| `responses` | 一份答卷 | `(survey_id, submission_token)` 唯一，防重复提交 |
| `answers` | 单题答案 | `(response_id, question_id)` 唯一；单选/多选/文本/评分只能有一个值 |
| `api_tokens` | MCP/API Token | 只存 SHA-256 哈希与前缀，不存明文 |
| `ai_point_transactions` | AI 点数流水 | 赠送/消费两类；幂等键唯一索引 |
| `agent_sso_codes` | 主站到 Agent 的一次性授权码 | 短期有效、一次性消费 |

关系：`users → surveys → questions → question_options`，`surveys → responses → answers`；删除问卷时级联删除题目、答卷和答案。

### 5.3 内容生命周期

```text
新建草稿（draft）
   │ 可编辑题目、选项、设置
   ├── 删除（单份仅草稿可删）
   │
   ▼ 发布
进行中（published）
   │ 普通问卷题目结构锁定，只能改标题/说明/截止时间/感谢语
   │ 网页仍可修改 HTML
   ├── 关闭（closed，单向）
   └── 列表页「清空所有」：删除账号下全部内容，公开链接立即失效
```

发布前会做完整校验：至少一道题、题干非空、单选/多选至少两个选项、选项不重复、评分范围、文本长度等。发布后锁定题目结构，避免已提交答卷与新题目错位。

### 5.4 认证与安全

| 机制 | 实现 |
|---|---|
| 密码 | bcrypt 哈希，默认 cost 12 |
| 登录态 | JWT HS256，默认 480 分钟 |
| API Token | `svt_` 前缀 + 32 字节随机值；数据库只存 SHA-256；最多 10 个有效 Token |
| Token 审计 | 记录前缀、过期时间、最后使用时间，最后使用时间有更新节流 |
| Agent SSO | 主站生成一次性授权码 → Agent 后端用内部令牌兑换用户与 Token |
| 内部接口 | `X-Internal-Token` 与配置比对，生产 nginx 拒绝公网访问 `/api/internal/` |
| 匿名答卷 | 不收集答题者账号；IP 只存加盐哈希 |
| 限流 | nginx 对注册、登录、答卷提交、MCP 分别限流 |

### 5.5 统计与导出

- 单选题：每个选项的计数与占比。
- 多选题：分母是“该题作答人数”，因此各选项占比合计可能超过 100%，接口会返回明确提示。
- 评分题：平均值 + 分值分布。
- 填空题：分页查看原文，导出时保留完整文本。
- 交叉分析：同时作答两道题的答卷数为基数，输出行内占比与列内占比，并说明多选题口径。
- 导出：CSV（UTF-8 BOM，兼容 Excel/WPS）与 XLSX（openpyxl），最多 10 万份答卷。
- CSV 注入防护：以 `= + - @` 开头的单元格做转义。
- 分享下载：JWT 签名导出链接，5 分钟有效，不暴露原始数据接口。

### 5.6 网页类型与沙箱

网页类型只保存单个完整 HTML，用于展示和跳转，不收集答卷。

| 措施 | 作用 |
|---|---|
| 独立 raw 端点返回 HTML | 与 SPA 主文档隔离 |
| `Content-Security-Policy: sandbox` | 禁止同源、Cookie、localStorage、父页面访问 |
| 不授予 `allow-same-origin` | 即使 HTML 含脚本也无法读取主站会话 |
| `X-Frame-Options: SAMEORIGIN` | 只允许同源 iframe 展示 |
| 注入 `<base target="_blank">` | 外部链接在新标签页打开，避免 iframe 被导航走 |
| 大小限制 1 MB | 防止超大 HTML 拖垮页面 |

### 5.7 主站前端

- Vue 3 `<script setup>` + TypeScript，按 `views/`、`components/`、`api/`、`stores/` 分层。
- API 请求集中在 `src/api/`，axios 拦截器统一加 Token、处理 401。
- 统计页使用 ECharts，问卷编辑器与答题页共用题型渲染组件。
- 帮助手册从 `content/help/*.md` 构建时打包，Markdown 关闭原始 HTML 渲染，避免注入。
- 公开作答页会把浏览器页签标题设置为问卷/网页标题，便于分享与浏览器历史识别。

---

## 6. Agent 架构

### 6.1 入口与 SSO

```text
主站顶栏「AI 助手」
  → GET /agent-entry
  → POST /api/auth/agent-code（主站 JWT）
  → 302 http://<host>/agent/sso?code=...
  → Agent SPA 调用 /agent/api/auth/sso
  → Agent 后端携带内部令牌调用主站 /api/internal/agent/exchange
  → 返回 Agent JWT，写入 sessionStorage
```

特点：

- 用户不需要在 Agent 侧再次登录。
- 授权码一次性、短期有效。
- Agent 前端部署在 `/agent/` 子路径：Vite `base`、React Router `basename`、API 前缀统一适配。
- Agent 与主站前端技术栈独立（React vs Vue），通过清晰的协议边界衔接。

### 6.2 对话运行时

| 能力 | 实现 |
|---|---|
| Agent 编排 | deepagents + LangGraph |
| 会话持久化 | LangGraph `AsyncPostgresSaver`，checkpoint 存 `survey_agent` |
| 流式输出 | SSE，包含 `content_delta`、`reasoning_delta`、`tool_start`、`tool_end`、`usage`、`error` 等事件 |
| 心跳 | 每 15 秒 SSE 心跳，避免 nginx/浏览器断开 |
| 工具调用 | LangChain `@tool`，统一错误转换为 ToolError |
| 人工确认 | 发布、关闭、修改已发布内容等写入类操作先返回确认卡片 |
| 选择题卡片 | `ask_user_questions` 工具，让用户在 UI 中选择而不是在正文罗列选项 |
| 点数 | 按实际 token 消耗扣点，消费调用主站内部接口，带幂等键 |
| 记忆 | 用户明确要求保存的偏好写入 `user_memories`，可查看、删除、过期 |
| 工件 | 报告/表格写入 `agent_artifacts`，按用户隔离，下载走鉴权接口 |

### 6.3 Agent 工具

Agent 可调用 25 个工具，主要分组：

| 分组 | 工具 |
|---|---|
| 平台信息 | `get_me`、`get_guide`、`search_help` |
| 问卷 | `list_surveys`、`get_survey`、`create_survey`、`update_survey`、`update_live_survey`、`publish_survey`、`close_survey` |
| 数据 | `get_stats`、`cross_tabulate`、`list_text_answers`、`list_responses`、`export_responses`、`get_report_data` |
| 网页 | `create_webpage`、`get_webpage_html` |
| 交互 | `ask_user_questions` |
| 产出 | `save_artifact`、`read_artifact`、`list_artifacts` |
| 记忆 | `save_memory`、`list_memories`、`forget_memory` |

写入类工具不会直接执行，而是进入 pending confirmation，由前端确认卡片驱动 `resume`。

### 6.4 RAG 帮助检索

```text
content/help/*.md
  → frontmatter 解析（title/slug/audience/keywords…）
  → 按 H2 切分章节
  → 章节内按段落切 child chunk（约 380 字）
  → DashScope text-embedding-v3（1024 维）
  → Milvus Collection：help_chunks
       · HNSW + COSINE（稠密向量）
       · SPARSE_INVERTED_INDEX + BM25（稀疏关键词）
  → 混合召回
  → DashScope gte-rerank-v2 重排
  → 返回命中切片、标题路径、来源链接
```

元数据包含 `doc_slug`、`title`、`heading_path`、`parent_content`、`source_url`、`product_area`、`audience`、`content_hash` 等，既支持引用来源，也支持按产品区域过滤。

当前索引：13 篇文档、116 个切片。

### 6.5 点数与成本

- 注册赠送 1000 点。
- 按 DeepSeek 输入/输出 token 单价换算点数。
- 每次消费调用主站 `/api/internal/ai-points/consume`，携带幂等键，避免重试重复扣点。
- 余额不足时在发送前拦截。
- 余额与流水在主站「AI 点数」页面只读展示。

---

## 7. MCP 架构

```text
Claude Code / 其他 MCP 客户端
  → HTTP /mcp（Bearer API Token）
  → survey-mcp（不连数据库）
  → survey-api REST API
```

特点：

- Streamable HTTP，nginx 关闭缓冲，超时 300 秒。
- Host 白名单校验，生产必须包含公网域名或 IP。
- Token 由主站签发，MCP 只透传，不保存用户密码。
- 共 20 个工具，覆盖问卷、网页、统计、导出和报告取数。
- 不提供删除工具；删除操作引导回主站。
- 与平台内 Agent 的区别：MCP 面向外部 AI 工具，需要 Token 配置；平台内 Agent 使用主站 SSO，开箱即用。

---

## 8. 帮助手册同源

- 唯一内容源：`content/help/*.md`。
- 主站：Vite 构建时通过 `import.meta.glob` 打包 Markdown，支持目录、搜索、图文和上一篇/下一篇。
- Agent：同一目录被复制进 Agent 镜像，RAG 管线直接读取并重建索引。
- 截图：`frontend/public/help/images/`，由 Playwright 脚本生成。
- 好处：改一处文档，主站与 Agent 同时生效；索引重建后 Agent 回答可引用同一来源。

---

## 9. 项目亮点

1. **完整问卷闭环**：创建、发布、匿名填写、统计、交叉分析、文本查看、CSV/XLSX 导出全部打通。
2. **发布后题目锁定**：发布后锁定题目结构，避免已收答卷与新题错位；标题、说明、截止时间仍可调整。
3. **幂等与防重复提交**：答卷使用提交 Token 唯一约束，AI 点数消费使用幂等键，重试不会重复入账。
4. **统计口径透明**：多选题明确提示“占比合计可能超过 100%”，交叉分析同时给出行内/列内占比和口径说明。
5. **安全导出**：CSV 使用 UTF-8 BOM 兼容 Excel，防 CSV 注入，支持 5 分钟签名下载链接。
6. **HTML 沙箱**：网页类型使用 CSP sandbox + 同源 iframe，禁用同源权限，兼顾展示能力与主站安全。
7. **双前端 SSO**：Vue 主站与 React Agent 独立构建、独立部署，通过一次性授权码无缝衔接。
8. **Agent 人工确认**：发布、关闭、修改已发布内容等高风险操作必须经过确认卡片，工具调用过程可观察。
9. **混合检索 RAG**：Milvus 稠密向量 + BM25 稀疏检索 + Rerank，返回可引用的帮助文档来源。
10. **MCP 对外能力**：同一套后端能力通过 20 个 MCP 工具暴露给 Claude Code，Token 权限与主站账号一致。
11. **帮助文档同源**：主站展示与 Agent RAG 共用 `content/help`，避免两套文档漂移。
12. **可运维部署**：单机 80 端口路径分流、健康检查、启停脚本、动态 DNS 反代，适合小规模长期运行。

---

## 10. 目录结构

```text
survey_projects/
├── backend/            # 主站 FastAPI
├── frontend/           # 主站 Vue 3
├── agent-backend/      # Agent FastAPI + deepagents
├── agent-frontend/     # Agent React 19
├── mcp/                # MCP Server
├── content/help/       # 帮助手册唯一内容源
├── deploy/             # nginx 配置、环境生成、服务器脚本
├── docker-compose.yml  # 生产编排
├── skills/             # Claude Code Skill
├── 方案与计划/         # 方案文档
└── 服务器环境/         # 环境搭建与部署记录
```

---

## 11. 本地启动

### 11.1 环境变量与密钥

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

### 11.2 一键启动

```bash
bash scripts/dev-start.sh    # 主站前后端 + Agent 前后端 + MCP（Milvus 默认直连）
bash scripts/dev-status.sh   # 查看状态
bash scripts/dev-stop.sh     # 停止本项目占用的端口
```

日志在 `logs/dev/`，PID 在 `.run/`（均已忽略提交）。

### 11.3 后端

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

第一次需要安装 uv：

```bash
# Windows PowerShell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 11.4 前端

```bash
cd frontend
npm install
npm run dev
```

打开 <http://127.0.0.1:5173>。

- Vite 会把 `/api` 代理到 `127.0.0.1:8100`。
- 构建：`npm run build`
- 测试：`npm run test`（前端）、`uv run pytest`（后端）

### 11.5 Agent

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

主站登录后打开 <http://127.0.0.1:5173/agent-entry>，会跳转到 Agent 子路径完成 SSO。

Agent 设计见 [方案与计划/7. Agent方案.md](方案与计划/7.%20Agent方案.md)。

---

## 12. 数据库

数据库已经由 `服务器环境/初始化问卷数据库.sh` 创建：

- 数据库：`survey`
- 角色：`survey`
- 表：`users`、`surveys`、`questions`、`question_options`、`responses`、`answers`

Agent 使用独立的 `survey_agent` 库，存放会话、消息、确认、记忆、工件和 LangGraph checkpoint。

密码在服务器 `/opt/survey/.env`，本地脚本会把它写入 `backend/.env`（不会打印）。

默认直连 `<ECS_IP>:5432`。直连意味着 PostgreSQL 对公网可达，建议在阿里云安全组**只放行自己的公网 IP**；如果安全组没有放行 5432，再改用 SSH 隧道并把 `DB_HOST`/`DB_PORT` 指到本地转发端口。

---

## 13. 主要路由

| 路由 | 说明 |
|---|---|
| `/register`、`/login` | 注册、登录 |
| `/surveys` | 我的问卷 |
| `/surveys/new` | 新建（普通问卷/网页） |
| `/surveys/:id/edit` | 普通问卷编辑 |
| `/surveys/:id/webpage` | 网页编辑 |
| `/surveys/:id/stats` | 统计与导出 |
| `/agent-entry` | 生成授权码并跳转 AI 助手 |
| `/agent/*` | Agent SPA（生产环境） |
| `/s/:slug` | 公开答题/网页 |
| `/help`、`/help/:slug` | 帮助手册（公开） |
| `/tokens` | API Token 管理 |
| `/ai-points` | AI 点数余额与流水 |

---

## 14. 帮助手册使用与截图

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

---

## 15. MCP 与 Skill（Claude Code）

让其他人通过 Claude Code 直接创建问卷、发布网页、查看统计和生成 AI 报告。

### 15.1 生成 API Token

登录网页端，进入 `/tokens`，创建 Token。**明文只显示一次**，请立即保存。

### 15.2 配置 MCP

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

### 15.3 安装 Skill（可选，但推荐）

```bash
mkdir -p ~/.claude/skills
cp -r skills/surveystar ~/.claude/skills/
```

Windows 对应 `C:\Users\<用户名>\.claude\skills`。

只配置 MCP、不安装 Skill 也能使用；Skill 会让流程和输出更稳定。

### 15.4 使用

在 Claude Code 里直接说：

- “用 SurveyStar 创建一份员工满意度问卷并发布”
- “做一个产品介绍页，带一张销量柱状图”
- “给这份问卷生成一份分析报告”

### 15.5 部署要求

见 [mcp/README.md](mcp/README.md) 和 [mcp/docker-compose.example.yml](mcp/docker-compose.example.yml)。

生产环境必须：

- 执行 `cd backend && uv run alembic upgrade head` 创建 `api_tokens` 表；
- 在 MCP 环境变量中设置 `MCP_ALLOWED_HOSTS=<域名>,<域名>:*`；
- 通过 nginx HTTPS 暴露 `/mcp`。

---

## 16. 生产部署与运维

完整步骤见 [服务器环境/生产部署过程.md](服务器环境/生产部署过程.md)。生产目录为 `/opt/survey`，包含源码、`.env`、`.env.agent`、`docker-compose.yml` 和运维脚本。

```bash
cd /opt/survey
./status.sh     # 查看容器、健康检查、nginx、基础设施
./start.sh      # 启动全部应用并等待 healthy
./stop.sh       # 停止全部应用（保留容器与数据卷）
./restart.sh    # 重启全部应用并等待 healthy
```

更新代码：

```bash
docker compose up -d --build --wait --wait-timeout 180
```

帮助文档更新后重建索引：

```bash
docker compose exec -T agent-api uv run python -c \
  "import asyncio; from app.kb.pipeline import rag_service; print(asyncio.run(rag_service.reindex(force=True)))"
```

---

## 17. 安全提醒

- 网页 HTML 通过 iframe + CSP sandbox 展示，**不要**加 `allow-same-origin`，也不要用 `v-html` 注入。
- 管理端 token 存在 `localStorage`；生产环境必须用 HTTPS。
- 生产环境关闭 `/docs`（`ENABLE_DOCS=false`）。
- 不把 `.env`、私钥、Token、数据库密码提交到 Git；仓库只保留 `.env.example`。
- `/api/internal/*` 由宿主机 nginx 拒绝公网访问，只允许 Docker 容器网络。
- 怀疑 Token 泄露时，立即在 `/tokens` 页面吊销并重新创建。
