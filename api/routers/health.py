"""
Health check router.
"""
from fastapi import APIRouter

import api
from api.schema.health import HealthResponse

router = APIRouter()


@router.get("/api/health", response_model=HealthResponse)
async def health():
    """Health check endpoint."""
    if api.graph is None:
        return HealthResponse(status="error", message="Graph not initialized")
    return HealthResponse(status="ok", message="Graph ready")
