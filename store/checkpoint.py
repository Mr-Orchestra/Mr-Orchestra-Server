"""
Initialize persistent storage (checkpointer).
"""
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from config.settings import settings
from store.db import init_pool
from store.tables import init_table


async def init_checkpointer():
    """
    Initialize persistent storage via Postgres.
    Raises ValueError if database_url is not configured.
    """
    if not settings.database_url:
        raise ValueError("database_url not configured, cannot initialize persistent storage")

    pool = await init_pool()
    checkpointer = AsyncPostgresSaver(pool)
    await checkpointer.setup()
    await init_table()
    print("AsyncPostgresSaver ready")
    return checkpointer
