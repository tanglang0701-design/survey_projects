# Survey Agent API

平台内 Agent 后端：FastAPI + deepagents + LangGraph checkpoint + Milvus。

## 本地运行

```bash
cd agent-backend
uv sync --group dev
uv run alembic upgrade head

# Windows 必须用 --loop none，避免 psycopg async 走 ProactorEventLoop
uv run uvicorn app.main:app --host 127.0.0.1 --port 8202 --loop none
```

本地 `8200` 被 MCP 占用，所以用 `8202`；生产仍按方案用 `8200`。

## 环境变量

复制 `.env.example` 为 `.env`，填入：

- `DATABASE_URL`：`survey_agent` 库
- `SURVEY_API_BASE_URL`：主站 API
- `INTERNAL_API_TOKEN`：与主站一致
- `DEEPSEEK_API_KEY`
- `AGENT_DASHSCOPE_API_KEY`（不要用 `DASHSCOPE_API_KEY`，本机可能已有旧值）
- `MILVUS_TOKEN`

`.env` 已在 `.gitignore` 中，不要提交。

## 帮助索引

```bash
uv run python - <<'PY'
import asyncio, sys
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
from app.kb.pipeline import rag_service
print(asyncio.run(rag_service.reindex(force=True)))
PY
```

## 测试

```bash
uv run pytest -q
```

## 本地依赖

- 主站 API：`http://127.0.0.1:8100`
- Milvus：`http://<ECS_IP>:19530`（公网直连；安全组仅放行自己的 IP）
- Agent 前端：`http://127.0.0.1:5174`
