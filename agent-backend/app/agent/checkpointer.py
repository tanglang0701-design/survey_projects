from __future__ import annotations

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.core.config import settings

_pool: AsyncConnectionPool | None = None
_saver: AsyncPostgresSaver | None = None


def _conninfo() -> str:
    return settings.database_url.replace(
        "postgresql+psycopg://", "postgresql://", 1
    )


async def init_checkpointer() -> AsyncPostgresSaver:
    global _pool, _saver
    if _saver is not None:
        return _saver
    _pool = AsyncConnectionPool(
        conninfo=_conninfo(),
        min_size=1,
        max_size=5,
        max_idle=30,
        max_lifetime=300,
        reconnect_timeout=10,
        check=AsyncConnectionPool.check_connection,
        kwargs={
            "autocommit": True,
            "prepare_threshold": 0,
            "row_factory": dict_row,
            "keepalives": 1,
            "keepalives_idle": 30,
            "keepalives_interval": 10,
            "keepalives_count": 3,
        },
        open=False,
    )
    await _pool.open()
    await _pool.wait()
    _saver = AsyncPostgresSaver(_pool)
    await _saver.setup()
    return _saver


def get_checkpointer() -> AsyncPostgresSaver:
    if _saver is None:
        raise RuntimeError("checkpointer 尚未初始化")
    return _saver


async def close_checkpointer() -> None:
    global _pool, _saver
    if _pool is not None:
        await _pool.close()
    _pool = None
    _saver = None
