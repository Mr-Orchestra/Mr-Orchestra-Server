"""
Workspace CRUD router.
"""
from fastapi import APIRouter, HTTPException

from api.schema.workspace import CreateWorkspaceRequest, WorkspaceResponse, DeleteWorkspaceResponse
from store.db import get_pool

router = APIRouter()

_TEST_USER = "user_test_001"


def _build_response(row) -> WorkspaceResponse:
    return WorkspaceResponse(
        workspace_id=str(row[0]),
        title=row[1],
        user_id=row[2],
        created_at=row[3].isoformat(),
        updated_at=row[4].isoformat(),
    )


@router.post("/api/workspace/create_workspace", response_model=WorkspaceResponse)
async def create_workspace(req: CreateWorkspaceRequest):
    pool = get_pool()
    async with pool.connection() as conn:
        row = await conn.execute(
            """INSERT INTO workspace (title, user_id)
               VALUES (%s, %s)
               RETURNING workspace_id, title, user_id, created_at, updated_at""",
            (req.title, _TEST_USER),
        )
        result = await row.fetchone()
    return _build_response(result)


@router.get("/api/workspace/get_all_workspace", response_model=list[WorkspaceResponse])
async def get_all_workspace():
    pool = get_pool()
    async with pool.connection() as conn:
        rows = await conn.execute(
            """SELECT workspace_id, title, user_id, created_at, updated_at
               FROM workspace WHERE user_id = %s ORDER BY created_at DESC""",
            (_TEST_USER,),
        )
        results = await rows.fetchall()
    return [_build_response(r) for r in results]


@router.get("/api/workspace/{workspace_id}", response_model=WorkspaceResponse)
async def get_workspace(workspace_id: str):
    pool = get_pool()
    async with pool.connection() as conn:
        row = await conn.execute(
            """SELECT workspace_id, title, user_id, created_at, updated_at
               FROM workspace WHERE workspace_id = %s""",
            (workspace_id,),
        )
        result = await row.fetchone()
    if result is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return _build_response(result)


@router.delete("/api/workspace/{workspace_id}", response_model=DeleteWorkspaceResponse)
async def delete_workspace(workspace_id: str):
    pool = get_pool()
    async with pool.connection() as conn:
        row = await conn.execute(
            """DELETE FROM workspace WHERE workspace_id = %s RETURNING workspace_id""",
            (workspace_id,),
        )
        result = await row.fetchone()
    if result is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return DeleteWorkspaceResponse(status="deleted", workspace_id=workspace_id)
