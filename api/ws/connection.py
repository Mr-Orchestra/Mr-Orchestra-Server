"""
WebSocket connection manager — global pool + agent-facing helpers.

``agent/nodes/*.py`` imports ``send_json`` / ``wait_for_human`` from here
to push streaming chunks and wait for user input without touching raw sockets.
"""
import asyncio
from typing import Any

from fastapi import WebSocket
from pydantic import BaseModel


# ============================================================
# Internal state
# ============================================================
_connections: dict[str, WebSocket] = {}
_queues: dict[str, asyncio.Queue] = {}


# ============================================================
# Internal helpers — called by server.py
# ============================================================
def _enqueue_client_message(workspace_id: str, raw: dict[str, Any]) -> None:
    """
    Push a parsed client message into the workspace queue so that any
    coroutine blocked on ``wait_for_human`` can proceed.
    """
    queue = _queues.get(workspace_id)
    if queue is None:
        return
    queue.put_nowait(raw)


# ============================================================
# Public API — called by server.py
# ============================================================
async def register(workspace_id: str, ws: WebSocket) -> None:
    """
    Register a workspace WS connection and create its inbound message queue.
    """
    _connections[workspace_id] = ws
    _queues[workspace_id] = asyncio.Queue()


async def unregister(workspace_id: str) -> None:
    """
    Remove a workspace connection and its queue.
    """
    _connections.pop(workspace_id, None)
    _queues.pop(workspace_id, None)


# ============================================================
# Public API — called by agent nodes
# ============================================================
async def send_json(workspace_id: str, payload: BaseModel) -> None:
    """
    Serialise a Pydantic model and send it over the workspace WS.
    """
    ws = _connections.get(workspace_id)
    if ws is None:
        raise RuntimeError(f"No connection for workspace {workspace_id}")
    await ws.send_json(payload.model_dump())


async def wait_for_human(workspace_id: str, timeout: float = 300) -> dict[str, Any]:
    """
    Block until the user sends a message over the workspace WS.

    Returns:
        Parsed JSON dict, e.g. ``{"type": "message", "content": "hello"}``.

    Raises:
        TimeoutError: No message received within *timeout* seconds.
    """
    queue = _queues.get(workspace_id)
    if queue is None:
        raise RuntimeError(f"No queue for workspace {workspace_id}")
    return await asyncio.wait_for(queue.get(), timeout=timeout)
