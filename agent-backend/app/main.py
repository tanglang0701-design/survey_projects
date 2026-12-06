from __future__ import annotations

import asyncio
import sys
from contextlib import asynccontextmanager

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agent.checkpointer import close_checkpointer, init_checkpointer
from app.api import admin, artifacts, auth, conversations, health, memories
from app.core.config import settings
from app.core.db import check_database, close_database
from app.core.errors import install_exception_handlers
from app.core.logging import get_logger, setup_logging


@asynccontextmanager
async def lifespan(_: FastAPI):
    setup_logging()
    logger = get_logger(__name__)
    logger.info("agent api starting")
    await check_database()
    await init_checkpointer()
    try:
        yield
    finally:
        await close_checkpointer()
        await close_database()
        logger.info("agent api stopped")


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
install_exception_handlers(app)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(conversations.router, prefix="/api/conversations", tags=["conversations"])
app.include_router(memories.router, prefix="/api/memories", tags=["memories"])
app.include_router(artifacts.router, prefix="/api", tags=["artifacts"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
app.include_router(health.router, prefix="/api", tags=["health"])
