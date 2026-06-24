"""
Stream LangGraph output to WebSocket — token-level text + tool events.
"""
import asyncio
import traceback

from langgraph.graph.state import CompiledStateGraph

from api.ws.connection import send_json
from api.ws.protocol import Delta, Choice, StreamChunk, ToolStatus


async def stream_to_ws(
    graph: CompiledStateGraph,
    state: dict | object,
    config: dict,
    workspace_id: str,
    agent_id: str,
):
    """
    Run *graph* with ``astream(stream_mode=["messages", "updates"])`` and
    push every token / tool event to the workspace WebSocket.

    Events:
        - Token text: ``StreamChunk(delta=Delta(content=t))``
        - Tool executing: ``ToolStatus(action="executing", ...)``
        - Tool done:      ``ToolStatus(action="done", ...)``
        - Stream end:     ``StreamChunk(finish_reason="stop")``
    """
    queue: asyncio.Queue = asyncio.Queue()

    async def _produce():
        try:
            async for mode, data in graph.astream(
                state, config,
                stream_mode=["messages", "updates"],
            ):
                if mode == "messages":
                    await queue.put(("messages", data))
                elif mode == "updates":
                    await queue.put(("updates", data))
        except Exception as exc:
            await queue.put(("error", exc))
        finally:
            await queue.put(("done",))

    graph_task = asyncio.create_task(_produce())
    seen_tool_outputs: set[str] = set()
    first_token = True

    try:
        while True:
            item = await queue.get()

            if item[0] == "done":
                break
            if item[0] == "error":
                tb = traceback.format_exc()
                print(f"[streaming] graph error:\n{tb}")
                raise item[1]

            # ── updates mode — tool lifecycle ──────────────────────
            if item[0] == "updates":
                for node_name, node_state in item[1].items():
                    if node_name == "think" and "messages" in node_state:
                        last_msg = node_state["messages"][-1]
                        tcs = getattr(last_msg, "tool_calls", None)
                        if tcs:
                            for tc in tcs:
                                name = tc.get("name") if isinstance(tc, dict) else tc.name
                                args = tc.get("args") if isinstance(tc, dict) else tc.args
                                tc_id = tc.get("id") if isinstance(tc, dict) else tc.id
                                await send_json(workspace_id, ToolStatus(
                                    agent_id=agent_id,
                                    action="executing",
                                    name=name,
                                    params=args,
                                    tool_call_id=tc_id,
                                ))
                continue

            # ── messages mode — text tokens / tool outputs ──────────
            if item[0] == "messages":
                msg_obj, metadata = item[1]
                content = getattr(msg_obj, "content", None)
                node = metadata.get("langgraph_node", "")

                if content and node == "think":
                    if first_token:
                        await send_json(workspace_id, StreamChunk(
                            agent_id=agent_id,
                            choices=[Choice(index=0, delta=Delta(role="assistant"))],
                        ))
                        first_token = False

                    await send_json(workspace_id, StreamChunk(
                        agent_id=agent_id,
                        choices=[Choice(index=0, delta=Delta(content=content))],
                    ))

                elif content and node == "tools":
                    if content in seen_tool_outputs:
                        continue
                    seen_tool_outputs.add(content)
                    name = getattr(msg_obj, "name", "?")
                    tc_id = getattr(msg_obj, "tool_call_id", None)

                    await send_json(workspace_id, ToolStatus(
                        agent_id=agent_id,
                        action="done",
                        name=name,
                        tool_call_id=tc_id,
                        result=content,
                    ))
                continue

        await send_json(workspace_id, StreamChunk(
            agent_id=agent_id,
            choices=[Choice(index=0, delta=Delta(), finish_reason="stop")],
        ))

    except Exception:
        tb = traceback.format_exc()
        print(f"[streaming] error:\n{tb}")
        await send_json(workspace_id, StreamChunk(
            agent_id=agent_id,
            choices=[Choice(
                delta=Delta(content="[Error: Internal error]"),
                finish_reason="stop",
            )],
        ))

    finally:
        graph_task.cancel()
