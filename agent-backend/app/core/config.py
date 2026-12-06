from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

AGENT_BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = AGENT_BACKEND_DIR.parent


class Settings(BaseSettings):
    app_env: str = "development"
    app_name: str = "Survey Agent API"
    database_url: str = (
        "postgresql+psycopg://survey_agent:survey_agent@127.0.0.1:5432/survey_agent"
    )
    survey_api_base_url: str = "http://127.0.0.1:8100"
    internal_api_token: str = ""
    agent_public_url: str = "http://127.0.0.1:5174"
    main_site_url: str = "http://127.0.0.1:5173"
    cors_origins: str = (
        "http://127.0.0.1:5174,http://localhost:5174,"
        "http://127.0.0.1:5173,http://localhost:5173"
    )

    # Optional local JWT verification. Default is calling main /api/auth/me.
    survey_jwt_secret: str = ""
    survey_jwt_algorithm: str = "HS256"

    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    # 使用 AGENT_ 前缀，避免被本机已有的 DASHSCOPE_API_KEY 覆盖。
    agent_dashscope_api_key: str = ""
    embedding_model: str = "text-embedding-v3"
    embedding_dim: int = 1024
    rerank_model: str = "gte-rerank-v2"

    milvus_uri: str = "http://127.0.0.1:19530"
    milvus_token: str = ""
    milvus_db: str = "survey_help"
    milvus_collection: str = "help_chunks"

    help_content_dir: Path = REPO_ROOT / "content" / "help"
    artifact_root: Path = AGENT_BACKEND_DIR / "data" / "artifacts"
    artifact_token_secret: str = ""
    artifact_max_file_mb: int = 10
    artifact_user_quota_mb: int = 100
    artifact_ttl_days: int = 7

    points_per_cny: int = 1000
    deepseek_input_price_cny_per_1m: float = 2.0
    deepseek_output_price_cny_per_1m: float = 8.0
    rag_query_fee_points: int = 0

    memory_max_items: int = 50
    memory_max_value_chars: int = 1000
    memory_ttl_days: int = 180
    memory_inject_max_chars: int = 2000

    max_tool_iterations: int = 8
    max_context_tokens: int = 32000
    max_output_tokens: int = 16384
    request_timeout_seconds: float = 60.0
    sse_heartbeat_seconds: int = 15

    langsmith_tracing: bool = False
    langsmith_api_key: str = ""
    langsmith_endpoint: str = "https://api.smith.langchain.com"
    langsmith_project: str = "surveystar-agent"
    langsmith_agent_id: str = "surveystar-agent"
    langsmith_agent_environment: str = "local"
    langsmith_tracing_sampling_rate: float = 1.0
    langsmith_hide_inputs: bool = False
    langsmith_hide_outputs: bool = False

    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=AGENT_BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("help_content_dir", "artifact_root", mode="before")
    @classmethod
    def _resolve_path(cls, value: str | Path) -> Path:
        path = Path(value)
        if not path.is_absolute():
            path = AGENT_BACKEND_DIR / path
        return path.resolve()

    @property
    def dashscope_api_key(self) -> str:
        return self.agent_dashscope_api_key

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

# LangSmith 通过环境变量启用；仅当显式开启时才写入，避免误传数据。
os.environ["LANGSMITH_TRACING"] = "true" if settings.langsmith_tracing else "false"
if settings.langsmith_api_key:
    os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key
os.environ["LANGSMITH_ENDPOINT"] = settings.langsmith_endpoint
if settings.langsmith_agent_id:
    # LangSmith 会按 agent id + environment 路由到 <agent>-<environment> 项目。
    # 此时不能再同时设置 LANGSMITH_PROJECT，否则 SDK 会拒绝追踪。
    os.environ["LANGSMITH_AGENT_ID"] = settings.langsmith_agent_id
    os.environ["LANGSMITH_AGENT_ENVIRONMENT"] = settings.langsmith_agent_environment
    os.environ.pop("LANGSMITH_PROJECT", None)
else:
    os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project
os.environ["LANGSMITH_TRACING_SAMPLING_RATE"] = str(
    settings.langsmith_tracing_sampling_rate
)
os.environ["LANGSMITH_HIDE_INPUTS"] = (
    "true" if settings.langsmith_hide_inputs else "false"
)
os.environ["LANGSMITH_HIDE_OUTPUTS"] = (
    "true" if settings.langsmith_hide_outputs else "false"
)
