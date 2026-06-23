"""
Health check response models.
"""
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """
    Response body for health check endpoint.

    Attributes:
        status: Service status — "ok" or "error".
        message: Human-readable status message.
    """
    status: str = Field(description='Service status — "ok" or "error"')
    message: str = Field(description="Human-readable status message")
