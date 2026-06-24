"""
WebSocket protocol message models — Server ↔ Client via WS JSON.

Each message carries a ``type`` field for frontend routing.
Server → Client messages also carry ``agent_id`` to identify the sender.
"""
from typing import Literal

from pydantic import BaseModel, Field


# ============================================================
# Shared sub-models
# ============================================================
class Delta(BaseModel):
    """
    Incremental content chunk — mirrors OpenAI ChatCompletionChunk delta.

    Attributes:
        role:    Speaker role. ``"assistant"`` on the first frame only.
        content: Token-level text increment. Empty on first and last frames.
    """
    role: str | None = Field(default=None, description='Speaker role, "assistant" on first frame')
    content: str | None = Field(default=None, description="Token-level text increment")


class Choice(BaseModel):
    """
    A single streaming choice — mirrors OpenAI ChatCompletionChunk choice.

    Attributes:
        index:         Choice index, always ``0`` for single-response streaming.
        delta:         Incremental content chunk.
        finish_reason: ``None`` during streaming, ``"stop"`` on the final frame.
    """
    index: int = Field(default=0, description="Choice index")
    delta: Delta = Field(description="Incremental content chunk")
    finish_reason: str | None = Field(default=None, description='Completion reason — "stop" on final frame')


class SubAgentInfo(BaseModel):
    """
    Sub-agent dispatch info sent by orchestrator.

    Attributes:
        agent_id:    Unique agent identifier.
        label:       Frontend node display name.
        role:        Domain role (e.g. ``accommodation`` / ``food`` / ``sightseeing``).
        description: One-liner shown in the frontend node.
    """
    agent_id: str = Field(description="Unique agent identifier")
    label: str = Field(description="Frontend node display name")
    role: str = Field(description="Domain role")
    description: str = Field(description="One-liner node description")


# ============================================================
# Server → Client
# ============================================================
class StreamChunk(BaseModel):
    """
    Streaming text chunk pushed by an agent, one frame per token.

    Attributes:
        type:     Discriminator — always ``"message"``.
        agent_id: Sending agent identifier.
        choices:  OpenAI-compatible choice list.
    """
    type: Literal["message"] = "message"
    agent_id: str = Field(description="Sending agent identifier")
    choices: list[Choice] = Field(description="OpenAI-compatible choice list")


class ToolStatus(BaseModel):
    """
    Tool lifecycle event pushed by an agent.

    Attributes:
        type:         Discriminator — always ``"tool_status"``.
        agent_id:     Sending agent identifier.
        action:       ``"executing"`` when starting, ``"done"`` when finished.
        name:         Tool name (e.g. ``web_search``).
        params:       Tool arguments — present only when executing.
        tool_call_id: Call identifier — required when done.
        result:       Tool output string — present only when done.
    """
    type: Literal["tool_status"] = "tool_status"
    agent_id: str = Field(description="Sending agent identifier")
    action: Literal["executing", "done"] = Field(description="executing | done")
    name: str = Field(description="Tool name")
    params: dict | None = Field(default=None, description="Tool arguments")
    tool_call_id: str | None = Field(default=None, description="Call identifier")
    result: str | None = Field(default=None, description="Tool output string")


class AgentChoices(BaseModel):
    """
    Multi-choice question pushed by orchestrator / sub-agent.

    Attributes:
        type:         Discriminator — always ``"choices"``.
        agent_id:     Sending agent identifier.
        question:     Prompt text shown to the user.
        options:      Available options.
        allow_custom: Whether the user can type a custom answer.
    """
    type: Literal["choices"] = "choices"
    agent_id: str = Field(description="Sending agent identifier")
    question: str = Field(description="Prompt text")
    options: list[str] = Field(description="Available options")
    allow_custom: bool = Field(default=True, description="Allow free-text input")


class SubAgents(BaseModel):
    """
    Orchestrator dispatches sub-agent roster.

    Attributes:
        type:     Discriminator — always ``"sub_agents"``.
        agent_id: Orchestrator identifier.
        agents:   Sub-agent dispatch list.
    """
    type: Literal["sub_agents"] = "sub_agents"
    agent_id: str = Field(description="Orchestrator identifier")
    agents: list[SubAgentInfo] = Field(description="Sub-agent dispatch list")


class ErrorMessage(BaseModel):
    """
    Agent-level error notification.

    Attributes:
        type:     Discriminator — always ``"error"``.
        agent_id: Faulting agent identifier.
        message:  Human-readable error description.
    """
    type: Literal["error"] = "error"
    agent_id: str = Field(description="Faulting agent identifier")
    message: str = Field(description="Human-readable error description")


class PhaseChange(BaseModel):
    """
    Global phase transition signal — not bound to a single agent.

    Attributes:
        type:       Discriminator — always ``"phase_change"``.
        from_phase: Current phase.
        to_phase:   Next phase.
    """
    type: Literal["phase_change"] = "phase_change"
    from_phase: str = Field(description="Current phase")
    to_phase: str = Field(description="Next phase")


class Heartbeat(BaseModel):
    """
    Keep-alive ping sent every 15 s — not bound to a single agent.

    Attributes:
        type: Discriminator — always ``"heartbeat"``.
        ts:   ISO 8601 timestamp.
    """
    type: Literal["heartbeat"] = "heartbeat"
    ts: str = Field(description="ISO 8601 timestamp")


# ============================================================
# Client → Server
# ============================================================
class HumanInput(BaseModel):
    """
    Free-text input sent by the user.

    Attributes:
        type:     Discriminator — always ``"message"``.
        agent_id: Target agent identifier. Defaults to orchestrator when omitted.
        content:  User-typed text.
    """
    type: Literal["message"] = "message"
    agent_id: str | None = Field(default=None, description="Target agent — orchestrator when omitted")
    content: str = Field(description="User-typed text")


class ChoiceResult(BaseModel):
    """
    User response to a multi-choice question.

    Attributes:
        type:     Discriminator — always ``"choice"``.
        selected: Chosen option.
        custom:   Custom answer when ``allow_custom`` was true.
    """
    type: Literal["choice"] = "choice"
    selected: str = Field(description="Chosen option")
    custom: str | None = Field(default=None, description="Custom answer")


class Confirm(BaseModel):
    """
    User confirms sub-agent roster.

    Attributes:
        type: Discriminator — always ``"confirm"``.
    """
    type: Literal["confirm"] = "confirm"
