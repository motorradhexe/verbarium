"""Health check endpoint."""

from fastapi import APIRouter, Response, status
from pydantic import BaseModel
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import engine

router = APIRouter(tags=["health"])


class DatabaseHealth(BaseModel):
    backend: str
    connected: bool


class HealthResponse(BaseModel):
    status: str
    name: str
    version: str
    environment: str
    database: DatabaseHealth


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Service health check",
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": HealthResponse,
            "description": "The database cannot be reached",
        }
    },
)
def health(response: Response) -> HealthResponse:
    """503 without a database: nothing works then, and container health
    checks and monitoring look at the status code, not at the body."""
    settings = get_settings()

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        connected = True
    except Exception:  # noqa: BLE001 — health must never raise
        connected = False
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return HealthResponse(
        status="ok" if connected else "error",
        name=settings.app_name,
        version=settings.version,
        environment=settings.environment,
        database=DatabaseHealth(backend=settings.db_backend, connected=connected),
    )
