"""
Initialize business tables (user, workspace, node).
"""
from store.db import get_pool


async def init_table():
    """
    Create business tables if not exist.
    """
    pool = get_pool()
    if pool is None:
        return

    async with pool.connection() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS "user" (
                user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE,
                password_hash TEXT NOT NULL,
                gender TEXT,
                avatar_url TEXT DEFAULT '',
                last_login_at TIMESTAMPTZ,
                created_at TIMESTAMPTZ DEFAULT NOW(),
                updated_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS workspace (
                workspace_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                title TEXT NOT NULL DEFAULT 'Untitled',
                user_id TEXT NOT NULL DEFAULT 'user_test_001',
                created_at TIMESTAMPTZ DEFAULT NOW(),
                updated_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS node (
                node_id TEXT PRIMARY KEY,
                workspace_id UUID NOT NULL REFERENCES workspace(workspace_id) ON DELETE CASCADE,
                node_type TEXT NOT NULL,
                label TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'idle',
                data JSONB NOT NULL DEFAULT '{}',
                position_x FLOAT NOT NULL DEFAULT 0,
                position_y FLOAT NOT NULL DEFAULT 0,
                created_at TIMESTAMPTZ DEFAULT NOW(),
                updated_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)
