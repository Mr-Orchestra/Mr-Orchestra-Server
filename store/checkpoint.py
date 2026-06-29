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
    When database_url is absent, skip persistent storage so local alignment
    development can still start.
    """
    if not settings.database_url:
        print("database_url not configured; skipping persistent storage setup")
        return None

    pool = await init_pool()
    checkpointer = AsyncPostgresSaver(pool)
    await checkpointer.setup()
    await init_table()
    print("AsyncPostgresSaver ready")
    return checkpointer
