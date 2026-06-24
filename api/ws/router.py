"""
WebSocket router — ws://localhost:8000/ws/{workspace_id}
"""
import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from api.ws.connection import register, unregister, send_json, _enqueue_client_message
from api.ws.protocol import Heartbeat

router = APIRouter()


async def _heartbeat_loop(workspace_id: str) -> None:
    """
    Send a ``{"type":"heartbeat","ts":"..."}`` every 15 s.

    Exits silently when ``send_json`` raises (connection dead).
    """
    while True:
        await asyncio.sleep(15)
        try:
            await send_json(workspace_id, Heartbeat(ts=datetime.now(timezone.utc).isoformat()))
        except Exception:
            break


@router.websocket("/ws/{workspace_id}")
async def ws_endpoint(workspace_id: str, ws: WebSocket):
    """
    Accept a WebSocket connection for *workspace_id*, register it,
    start the heartbeat, and forward every incoming JSON message into
    the workspace queue via :func:`_enqueue_client_message`.

    Cleans up on disconnect.
    """
    await ws.accept()
    await register(workspace_id, ws)

    heartbeat_task = asyncio.create_task(_heartbeat_loop(workspace_id))

    try:
        while True:
            raw = await ws.receive_json()
            _enqueue_client_message(workspace_id, raw)
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        heartbeat_task.cancel()
        await unregister(workspace_id)
