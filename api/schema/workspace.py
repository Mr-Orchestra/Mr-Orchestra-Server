"""
Workspace request / response models.
"""
from pydantic import BaseModel, Field


class CreateWorkspaceRequest(BaseModel):
    """
    Request body for creating a workspace.

    Attributes:
        title: Workspace display name.
    """
    title: str = Field(default="Untitled", description="Workspace display name")


class WorkspaceResponse(BaseModel):
    """
    Response body for workspace operations.

    Attributes:
        workspace_id: Unique workspace identifier.
        title: Workspace display name.
        user_id: Owner user identifier.
        created_at: ISO 8601 creation timestamp.
        updated_at: ISO 8601 last update timestamp.
    """
    workspace_id: str = Field(description="Unique workspace identifier")
    title: str = Field(description="Workspace display name")
    user_id: str = Field(description="Owner user identifier")
    created_at: str = Field(description="ISO 8601 creation timestamp")
    updated_at: str = Field(description="ISO 8601 last update timestamp")


class DeleteWorkspaceResponse(BaseModel):
    """
    Response body for workspace deletion.

    Attributes:
        status: Operation result — "deleted".
        workspace_id: Deleted workspace identifier.
    """
    status: str = Field(description='Operation result — "deleted"')
    workspace_id: str = Field(description="Deleted workspace identifier")
