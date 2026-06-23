"""
Database connection pool management.
"""
from psycopg_pool import AsyncConnectionPool

from config.settings import settings

_pool = None


async def init_pool():
    """
    Initialize the database connection pool (idempotent).
    """
    global _pool
    if _pool is not None:
        return _pool
    _pool = AsyncConnectionPool(
        settings.database_url,
        kwargs={"autocommit": True, "prepare_threshold": 0},
        open=False,
    )
    await _pool.open()
    return _pool


def get_pool():
    """
    Get the database connection pool.
    """
    return _pool
