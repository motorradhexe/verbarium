"""Verbarium backend — application entrypoint."""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm.exc import StaleDataError

from app.api.router import api_router
from app.api.routes import health
from app.core.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        summary="Terminology Management for People Who Care About Words",
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(StaleDataError)
    def _simultaneous_write(_request: Request, _error: StaleDataError) -> JSONResponse:
        """Two writes passed the version check at the same moment; the
        database let only the first through. A conflict, not a crash. → D4"""
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": "Someone else changed this at the same moment. Reload first."},
        )

    # Health lives at the root so orchestrators can probe it without knowing
    # about the API versioning scheme.
    app.include_router(health.router)
    app.include_router(api_router, prefix=settings.api_prefix)

    return app


app = create_app()
