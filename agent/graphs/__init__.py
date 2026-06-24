"""
Independent phase graphs — 4 loosely-coupled pipelines.

alignment  — single LangGraph ReAct (orchestrator ↔ human)
research   — N parallel LangGraph sub-agent ReActs
plan       — AutoGen group chat (no LangGraph)
write      — N parallel LangGraph section writers
"""
