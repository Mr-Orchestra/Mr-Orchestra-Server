"""
WebSocket router — ws://localhost:8000/ws/{workspace_id}
"""
import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from langgraph.checkpoint.memory import MemorySaver

from agent.graphs.alignment import create_alignment_graph, AlignmentState
from agent.pipeline import change_phase
from utils.streaming import stream_to_ws
from prompts.phase import PHASE_SYSTEM_PROMPT
from api.ws.connection import register, unregister, send_json
from api.ws.protocol import Heartbeat, ErrorMessage, Delta, Choice, StreamChunk

router = APIRouter()

_graph = create_alignment_graph(
    system_prompt=PHASE_SYSTEM_PROMPT["alignment"],
    checkpointer=MemorySaver(),
)

_running: dict[str, asyncio.Task] = {}
_current_phase: dict[str, str] = {}


async def _heartbeat_loop(workspace_id: str) -> None:
    while True:
        await asyncio.sleep(15)
        try:
            await send_json(workspace_id, Heartbeat(ts=datetime.now(timezone.utc).isoformat()))
        except Exception:
            break


async def _handle_alignment(workspace_id: str, raw: dict):
    agent_id = raw.get("agent_id")
    if not agent_id:
        await send_json(workspace_id, ErrorMessage(
            agent_id="system",
            message="Missing required field: agent_id",
        ))
        return

    try:
        from langchain_core.messages import HumanMessage

        state = AlignmentState(messages=[HumanMessage(content=raw["content"])])
        config = {"configurable": {"thread_id": workspace_id}}

        await stream_to_ws(
            graph=_graph,
            state=state,
            config=config,
            workspace_id=workspace_id,
            agent_id=agent_id,
        )
    except Exception as exc:
        await send_json(workspace_id, ErrorMessage(
            agent_id=agent_id,
            message=str(exc),
        ))


async def _handle_research(workspace_id: str, raw: dict):
    agent_id = raw.get("agent_id")
    if not agent_id:
        await send_json(workspace_id, ErrorMessage(
            agent_id="system",
            message="Missing required field: agent_id",
        ))
        return

    await send_json(workspace_id, StreamChunk(
        agent_id=agent_id,
        choices=[Choice(index=0, delta=Delta(
            role="assistant",
            content="Research phase — not implemented yet."
        ), finish_reason="stop")],
    ))


async def _handle_plan(workspace_id: str, raw: dict):
    agent_id = raw.get("agent_id")
    if not agent_id:
        await send_json(workspace_id, ErrorMessage(
            agent_id="system",
            message="Missing required field: agent_id",
        ))
        return

    await send_json(workspace_id, StreamChunk(
        agent_id=agent_id,
        choices=[Choice(index=0, delta=Delta(
            role="assistant",
            content="Plan phase — not implemented yet."
        ), finish_reason="stop")],
    ))


async def _handle_write(workspace_id: str, raw: dict):
    agent_id = raw.get("agent_id")
    if not agent_id:
        await send_json(workspace_id, ErrorMessage(
            agent_id="system",
            message="Missing required field: agent_id",
        ))
        return

    await send_json(workspace_id, StreamChunk(
        agent_id=agent_id,
        choices=[Choice(index=0, delta=Delta(
            role="assistant",
            content="Write phase — not implemented yet."
        ), finish_reason="stop")],
    ))


async def _dispatch_message(workspace_id: str, raw: dict):
    phase = _current_phase.get(workspace_id, "alignment")

    if phase == "alignment":
        await _handle_alignment(workspace_id, raw)
    elif phase == "research":
        await _handle_research(workspace_id, raw)
    elif phase == "plan":
        await _handle_plan(workspace_id, raw)
    elif phase == "write":
        await _handle_write(workspace_id, raw)


async def _handle_confirm(workspace_id: str):
    current = _current_phase.get(workspace_id, "alignment")

    transitions = {
        "alignment": "research",
        "research":   "plan",
        "plan":       "write",
    }
    next_phase = transitions.get(current)
    if next_phase is None:
        return

    await change_phase(workspace_id, from_phase=current, to_phase=next_phase)
    _current_phase[workspace_id] = next_phase


@router.websocket("/ws/{workspace_id}")
async def ws_endpoint(workspace_id: str, ws: WebSocket):
    await ws.accept()
    await register(workspace_id, ws)

    heartbeat_task = asyncio.create_task(_heartbeat_loop(workspace_id))

    try:
        while True:
            raw = await ws.receive_json()
            msg_type = raw.get("type")

            if msg_type == "message" and raw.get("content"):
                if workspace_id not in _running or _running[workspace_id].done():
                    task = asyncio.create_task(_dispatch_message(workspace_id, raw))
                    _running[workspace_id] = task

            elif msg_type == "confirm":
                if workspace_id not in _running or _running[workspace_id].done():
                    task = asyncio.create_task(_handle_confirm(workspace_id))
                    _running[workspace_id] = task

    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        heartbeat_task.cancel()
        t = _running.pop(workspace_id, None)
        if t and not t.done():
            t.cancel()
        await unregister(workspace_id)
