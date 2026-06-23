"""
Node CRUD router.
"""
import json

from fastapi import APIRouter, HTTPException

from api.schema.node import CreateNodeRequest, UpdateNodeRequest, NodeResponse, DeleteNodeResponse
from store.db import get_pool

router = APIRouter()

_DEFAULT_ORCHESTRATOR = {
    "node_type": "orchestrator",
    "label": "Orchestrator",
    "status": "idle",
    "data": {"phase": "alignment", "model": "", "temperature": 0.3, "max_tokens": 4096},
    "position_x": 300,
    "position_y": 100,
}


def _build_response(row) -> NodeResponse:
    return NodeResponse(
        node_id=row[0],
        workspace_id=str(row[1]),
        node_type=row[2],
        label=row[3],
        status=row[4],
        data=row[5] if isinstance(row[5], dict) else json.loads(row[5]),
        position_x=row[6],
        position_y=row[7],
        created_at=row[8].isoformat(),
        updated_at=row[9].isoformat(),
    )


@router.get("/api/workspace/{workspace_id}/get_all_nodes", response_model=list[NodeResponse])
async def get_all_nodes(workspace_id: str):
    pool = get_pool()
    async with pool.connection() as conn:
        rows = await conn.execute(
            """SELECT node_id, workspace_id, node_type, label, status, data,
                      position_x, position_y, created_at, updated_at
               FROM node WHERE workspace_id = %s ORDER BY created_at""",
            (workspace_id,),
        )
        results = await rows.fetchall()

    if results:
        return [_build_response(r) for r in results]

    # Empty → auto-create default Orchestrator node
    async with pool.connection() as conn:
        row = await conn.execute(
            """INSERT INTO node (node_id, workspace_id, node_type, label, status, data, position_x, position_y)
               VALUES (gen_random_uuid()::text, %s, %s, %s, %s, %s::jsonb, %s, %s)
               RETURNING node_id, workspace_id, node_type, label, status, data,
                         position_x, position_y, created_at, updated_at""",
            (
                workspace_id,
                _DEFAULT_ORCHESTRATOR["node_type"],
                _DEFAULT_ORCHESTRATOR["label"],
                _DEFAULT_ORCHESTRATOR["status"],
                json.dumps(_DEFAULT_ORCHESTRATOR["data"]),
                _DEFAULT_ORCHESTRATOR["position_x"],
                _DEFAULT_ORCHESTRATOR["position_y"],
            ),
        )
        result = await row.fetchone()
    return [_build_response(result)]


@router.get("/api/workspace/{workspace_id}/nodes/{node_id}", response_model=NodeResponse)
async def get_node(workspace_id: str, node_id: str):
    pool = get_pool()
    async with pool.connection() as conn:
        row = await conn.execute(
            """SELECT node_id, workspace_id, node_type, label, status, data,
                      position_x, position_y, created_at, updated_at
               FROM node WHERE workspace_id = %s AND node_id = %s""",
            (workspace_id, node_id),
        )
        result = await row.fetchone()
    if result is None:
        raise HTTPException(status_code=404, detail="Node not found")
    return _build_response(result)


@router.post("/api/workspace/{workspace_id}/create_nodes", response_model=list[NodeResponse])
async def create_nodes(workspace_id: str, nodes: list[CreateNodeRequest]):
    pool = get_pool()
    created = []
    async with pool.connection() as conn:
        for n in nodes:
            row = await conn.execute(
                """INSERT INTO node (node_id, workspace_id, node_type, label, status, data, position_x, position_y)
                   VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s, %s)
                   ON CONFLICT (node_id) DO UPDATE SET
                       node_type = EXCLUDED.node_type,
                       label = EXCLUDED.label,
                       status = EXCLUDED.status,
                       data = EXCLUDED.data,
                       position_x = EXCLUDED.position_x,
                       position_y = EXCLUDED.position_y,
                       updated_at = NOW()
                   RETURNING node_id, workspace_id, node_type, label, status, data,
                             position_x, position_y, created_at, updated_at""",
                (
                    n.node_id,
                    workspace_id,
                    n.node_type,
                    n.label,
                    n.status,
                    json.dumps(n.data),
                    n.position_x,
                    n.position_y,
                ),
            )
            result = await row.fetchone()
            created.append(_build_response(result))
    return created


@router.put("/api/workspace/{workspace_id}/nodes/{node_id}", response_model=NodeResponse)
async def update_node(workspace_id: str, node_id: str, req: UpdateNodeRequest):
    updates = req.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    set_clauses = []
    params = []
    for k in ("label", "status", "position_x", "position_y"):
        if k in updates:
            set_clauses.append(f"{k} = %s")
            params.append(updates[k])
    if "data" in updates:
        set_clauses.append("data = %s::jsonb")
        params.append(json.dumps(updates["data"]))

    set_clauses.append("updated_at = NOW()")
    params.extend([workspace_id, node_id])

    pool = get_pool()
    async with pool.connection() as conn:
        row = await conn.execute(
            f"""UPDATE node
                SET {", ".join(set_clauses)}
                WHERE workspace_id = %s AND node_id = %s
                RETURNING node_id, workspace_id, node_type, label, status, data,
                          position_x, position_y, created_at, updated_at""",
            params,
        )
        result = await row.fetchone()

    if result is None:
        raise HTTPException(status_code=404, detail="Node not found")
    return _build_response(result)


@router.delete("/api/workspace/{workspace_id}/nodes/{node_id}", response_model=DeleteNodeResponse)
async def delete_node(workspace_id: str, node_id: str):
    pool = get_pool()
    async with pool.connection() as conn:
        row = await conn.execute(
            """DELETE FROM node WHERE workspace_id = %s AND node_id = %s RETURNING node_id""",
            (workspace_id, node_id),
        )
        result = await row.fetchone()
    if result is None:
        raise HTTPException(status_code=404, detail="Node not found")
    return DeleteNodeResponse(status="deleted", node_id=node_id)
