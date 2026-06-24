"""Phase pipeline — individual phase runners + phase transition helper.

Each phase owns its own execution (ReAct graph, AutoGen chat, etc.).
The pipeline only calls them in sequence.
"""
from langchain_core.messages import HumanMessage

from agent.graphs.alignment import AlignmentState
from api.ws.connection import send_json
from api.ws.protocol import PhaseChange


async def change_phase(workspace_id: str, from_phase: str, to_phase: str):
    """
    Transition from *from_phase* to *to_phase*, notifying the frontend.

    Callers:
        - Router (human ``confirm`` message)
        - Orchestrator (as a tool, after outputting sub_agents JSON)
    """
    await send_json(workspace_id, PhaseChange(from_phase=from_phase, to_phase=to_phase))


async def run_alignment(graph, workspace_id: str, user_query: str):
    """
    Phase 0 — orchestrator ↔ human, ReAct graph.

    Args:
        graph:         Compiled alignment StateGraph.
        workspace_id:  WS workspace identifier, used as LangGraph ``thread_id``.
        user_query:    First human message content.

    Returns:
        Graph state dict with ``messages`` key.
    """
    state = AlignmentState(messages=[HumanMessage(content=user_query)])
    config = {"configurable": {"thread_id": workspace_id}}
    return await graph.ainvoke(state, config)


async def run_research(workspace_id: str):
    """
    Phase 1 — N parallel sub-agent ReAct graphs (stub).

    Args:
        workspace_id: WS workspace identifier.

    Returns:
        ``{"phase": "research", "status": "not_implemented"}``.
    """
    return {"phase": "research", "status": "not_implemented"}


async def run_plan(workspace_id: str):
    """
    Phase 2 — AutoGen group chat (stub).

    Args:
        workspace_id: WS workspace identifier.

    Returns:
        ``{"phase": "plan", "status": "not_implemented"}``.
    """
    return {"phase": "plan", "status": "not_implemented"}


async def run_write(workspace_id: str):
    """
    Phase 3 — N parallel section writers (stub).

    Args:
        workspace_id: WS workspace identifier.

    Returns:
        ``{"phase": "write", "status": "not_implemented"}``.
    """
    return {"phase": "write", "status": "not_implemented"}
