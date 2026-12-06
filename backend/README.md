# SurveyStar 后端

## 本地运行

```bash
cd backend
bash scripts/prepare_local.sh      # 读取服务器配置并生成 .env（默认直连 5432）
uv sync
uv run alembic stamp 0001_initial  # 表已由初始化脚本创建，只标记版本
uv run uvicorn app.main:app --reload --port 8100
```

- API 文档：<http://127.0.0.1:8100/docs>
- 健康检查：<http://127.0.0.1:8100/api/health/ready>
- 测试：`uv run pytest`

默认直连 `<ECS_IP>:5432`。直连意味着 PostgreSQL 对公网可达，建议安全组只放行自己的 IP；如果 5432 未放行，可启动 SSH 隧道并设置 `DB_HOST=127.0.0.1 DB_PORT=15432` 重新生成 `.env`。

## 常用命令

```bash
uv run python -m app.cli create-user
uv run python -m app.cli reset-password --username admin
```

## 目录

- `app/api`：路由
- `app/models`：SQLAlchemy 模型
- `app/schemas`：Pydantic 输入/输出
- `app/services`：业务逻辑
- `app/core`：配置、数据库、安全、日志
- `alembic`：迁移（首版迁移标记现有 schema）
