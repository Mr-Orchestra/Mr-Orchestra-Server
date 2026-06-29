"""Health check router."""
from fastapi import APIRouter

from api.schema.health import HealthResponse

router = APIRouter()


@router.get("/api/health", response_model=HealthResponse)
async def health():
    """Basic liveness check for the FastAPI service."""
    return HealthResponse(status="ok", message="Service is running")
