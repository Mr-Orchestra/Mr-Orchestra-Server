"""Interactive terminal demo: full 4-phase pipeline with async Postgres checkpointer."""
import asyncio

from langgraph.types import Command

from agent.graph import create_graph
from agent.state import AgenticWorkflowState
from store.checkpoint import init_checkpointer


async def main():
    checkpointer = await init_checkpointer()
    graph = create_graph(checkpointer=checkpointer)
    config = {"configurable": {"thread_id": "demo-run-006"}}
    initial_state = AgenticWorkflowState(user_query="五一去重庆玩")

    print("=" * 50)
    print(f"Initial phase: {initial_state.current_phase}")
    print("=" * 50)

    # alignment — multi-turn conversation inside node
    state = await graph.ainvoke(initial_state, config)
    print(f"\nOK alignment -> research (sub_agents: {len(state['sub_agents'])} agents)")

    # research
    human = input("\nHuman: approve Research? (yes/no): ").strip().lower()
    if human != "yes":
        print("Aborted")
        return
    state = await graph.ainvoke(Command(resume=human), config)
    print(f"OK research -> {state['current_phase']}")

    # plan
    human = input("\nHuman: approve Plan? (yes/no): ").strip().lower()
    if human != "yes":
        print("Aborted")
        return
    state = await graph.ainvoke(Command(resume=human), config)
    print(f"OK plan -> {state['current_phase']}")

    # write
    human = input("\nHuman: approve Write? (yes/no): ").strip().lower()
    if human != "yes":
        print("Aborted")
        return
    state = await graph.ainvoke(Command(resume=human), config)
    print(f"OK write -> {state['current_phase']}")

    print("\n" + "=" * 50)
    print("All 4 phases complete!")
    print(f"   task_type: {state['alignment'].task_type}")
    print(f"   summary:   {state['research'].research_summary}")
    print(f"   plan:      {state['planning'].content_summary}")
    print(f"   output:    {state['output'].final_output}")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
