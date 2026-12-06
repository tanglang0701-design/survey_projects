from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_env: str = "development"
    database_url: str = "postgresql+psycopg://survey:survey@127.0.0.1:15432/survey"
    secret_key: str = "dev-secret-change-me"
    ip_hash_salt: str = "dev-salt"

    allow_registration: bool = True
    jwt_expire_minutes: int = 480
    bcrypt_rounds: int = 12

    public_base_url: str = "http://127.0.0.1:5173"
    public_api_base_url: str = ""
    enable_docs: bool = True
    log_level: str = "INFO"

    internal_api_token: str = ""
    agent_signup_points: int = 1000

    max_questions: int = 100
    max_options: int = 50
    max_text_length: int = 5000
    max_surveys_per_user: int = 50
    max_html_size: int = 1024 * 1024

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
