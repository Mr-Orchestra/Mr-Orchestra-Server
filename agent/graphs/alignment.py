import asyncio
import os

os.environ.setdefault("LANGGRAPH_STRICT_MSGPACK", "false")

from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langgraph.graph.message import add_messages
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from pydantic import BaseModel, Field
from typing import Annotated

from config.model import init_model
from tools import BUILTIN_TOOLS
from prompts.phase import PHASE_SYSTEM_PROMPT


class AlignmentState(BaseModel):
    messages: Annotated[list, add_messages] = Field(default_factory=list)


def _should_continue(state: AlignmentState) -> str:
    last = state.messages[-1]
    if isinstance(last, AIMessage) and last.tool_calls:
        return "tools"
    return END


def _make_think_node(model_bound, system_prompt: str):
    async def think_node(state: AlignmentState) -> dict:
        messages = list(state.messages)
        if not any(isinstance(m, SystemMessage) for m in messages):
            messages.insert(0, SystemMessage(content=system_prompt))
        resp = await model_bound.ainvoke(messages)
        return {"messages": [resp]}
    return think_node


def create_alignment_graph(model=None, system_prompt="", checkpointer=None):
    if model is None:
        model = init_model(streaming=True)
    model_bound = model.bind_tools(BUILTIN_TOOLS)

    builder = StateGraph(AlignmentState)

    builder.add_node("think", _make_think_node(model_bound, system_prompt))
    builder.add_node("tools", ToolNode(BUILTIN_TOOLS))

    builder.add_conditional_edges(
        "think", _should_continue,
        {"tools": "tools", END: END},
    )
    builder.add_edge("tools", "think")

    builder.set_entry_point("think")

    return builder.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    def visualize_graph():
        graph = create_alignment_graph(
            system_prompt=PHASE_SYSTEM_PROMPT["alignment"],
        )
        print(graph.get_graph().draw_ascii())

    async def test_graph_execution():
        graph = create_alignment_graph(
            system_prompt=PHASE_SYSTEM_PROMPT["alignment"],
        )
        state = AlignmentState(messages=[HumanMessage(content="五一去重庆玩")])
        result = await graph.ainvoke(state, config={"configurable": {"thread_id": "t1"}})
        print(result["messages"][-1].content)

    async def test_tool_execution():
        graph = create_alignment_graph(
            system_prompt=PHASE_SYSTEM_PROMPT["alignment"],
        )
        state = AlignmentState(messages=[HumanMessage(content="查看当前目录的 requirements.txt 文件内容")])
        result = await graph.ainvoke(state, config={"configurable": {"thread_id": "t2"}})
        print(result["messages"][-1].content)

    visualize_graph()
    asyncio.run(test_graph_execution())
    asyncio.run(test_tool_execution())
