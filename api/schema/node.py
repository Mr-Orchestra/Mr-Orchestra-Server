"""
Node request / response models.
"""
from pydantic import BaseModel, Field


class CreateNodeRequest(BaseModel):
    """
    Request body for creating a node.

    Attributes:
        node_id: Unique node identifier.
        node_type: Node type — "orchestrator" / "subagent" / "knowledge-base" / "plan" / "output".
        label: Frontend display name.
        status: Runtime status — "idle" / "thinking" / "waiting_human" / "done" / "error".
        data: Type-specific payload (phase, model, findings, chat_history, etc.).
        position_x: Horizontal canvas coordinate.
        position_y: Vertical canvas coordinate.
    """

    node_id: str = Field(description="Unique node identifier")
    node_type: str = Field(description='Node type — "orchestrator" / "subagent" / ...')
    label: str = Field(default="", description="Frontend display name")
    status: str = Field(default="idle", description='Runtime status — "idle" / "thinking" / "waiting_human" / "done" / "error"')
    data: dict = Field(default_factory=dict, description="Type-specific payload")
    position_x: float = Field(default=0, description="Horizontal canvas coordinate")
    position_y: float = Field(default=0, description="Vertical canvas coordinate")


class UpdateNodeRequest(BaseModel):
    """
    Request body for updating a node. All fields optional — only sent fields are changed.

    Attributes:
        label: Frontend display name.
        status: Runtime status.
        data: Type-specific payload (merged shallowly).
        position_x: Horizontal canvas coordinate.
        position_y: Vertical canvas coordinate.
    """

    label: str | None = Field(default=None, description="Frontend display name")
    status: str | None = Field(default=None, description="Runtime status")
    data: dict | None = Field(default=None, description="Type-specific payload")
    position_x: float | None = Field(default=None, description="Horizontal canvas coordinate")
    position_y: float | None = Field(default=None, description="Vertical canvas coordinate")


class NodeResponse(BaseModel):
    """
    Response body for node operations.

    Attributes:
        node_id: Unique node identifier.
        workspace_id: Parent workspace identifier.
        node_type: Node type.
        label: Frontend display name.
        status: Runtime status.
        data: Type-specific payload.
        position_x: Horizontal canvas coordinate.
        position_y: Vertical canvas coordinate.
        created_at: ISO 8601 creation timestamp.
        updated_at: ISO 8601 last update timestamp.
    """

    node_id: str = Field(description="Unique node identifier")
    workspace_id: str = Field(description="Parent workspace identifier")
    node_type: str = Field(description="Node type")
    label: str = Field(description="Frontend display name")
    status: str = Field(description="Runtime status")
    data: dict = Field(description="Type-specific payload")
    position_x: float = Field(description="Horizontal canvas coordinate")
    position_y: float = Field(description="Vertical canvas coordinate")
    created_at: str = Field(description="ISO 8601 creation timestamp")
    updated_at: str = Field(description="ISO 8601 last update timestamp")


class DeleteNodeResponse(BaseModel):
    """
    Response body for node deletion.

    Attributes:
        status: Operation result — "deleted".
        node_id: Deleted node identifier.
    """

    status: str = Field(description='Operation result — "deleted"')
    node_id: str = Field(description="Deleted node identifier")
