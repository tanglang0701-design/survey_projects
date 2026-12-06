import os
import sys
from pathlib import Path

# 支持在 VSCode 中直接右键运行本文件：
# 直接执行时 sys.path[0] 是 backend/app，导致 import app 失败。
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import ai_points, auth, health, internal, public, surveys, tokens
from app.core.config import settings
from app.core.errors import RequestIDMiddleware, unhandled_exception_handler
from app.core.logging import setup_logging


def create_app() -> FastAPI:
    setup_logging()

    app = FastAPI(
        title="SurveyStar API",
        version="0.1.0",
        docs_url="/docs" if settings.enable_docs else None,
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://127.0.0.1:5173",
            "http://localhost:5173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestIDMiddleware)
    app.add_exception_handler(Exception, unhandled_exception_handler)

    app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
    app.include_router(tokens.router, prefix="/api/tokens", tags=["tokens"])
    app.include_router(ai_points.router, prefix="/api/ai-points", tags=["ai-points"])
    app.include_router(surveys.router, prefix="/api/surveys", tags=["surveys"])
    app.include_router(public.router, prefix="/api/public", tags=["public"])
    app.include_router(internal.router, prefix="/api/internal", tags=["internal"])
    app.include_router(health.router, prefix="/api", tags=["health"])
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8100"))
    reload = os.getenv("UVICORN_RELOAD", "1") == "1"
    uvicorn.run("app.main:app", host=host, port=port, reload=reload)
