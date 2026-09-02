"""FastAPI application factory."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from financing_intelligence.api.routers import (
    alerts,
    digests,
    documents,
    duplicates,
    entities,
    events,
    health,
    review,
    sources,
)
from financing_intelligence.config import get_settings
from financing_intelligence.errors import AppError
from financing_intelligence.observability import set_correlation_id


def _mount_frontend(app: FastAPI) -> None:
    """Serve the built Vite frontend when it is present.

    The API stays authoritative under ``/api/v1`` and ``/mcp``; every other
    route falls back to ``index.html`` so the single-page application's client
    router can take over. If the frontend has not been built the API simply
    starts without it.
    """
    dist_dir = Path(__file__).resolve().parents[3] / "apps" / "web" / "dist"
    index_file = dist_dir / "index.html"
    if not index_file.is_file():
        return

    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str) -> Response:
        if full_path.startswith(("api/", "mcp/")):
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        return FileResponse(str(index_file))


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=(
            "Evidence-first intelligence system for discovering, structuring, "
            "validating, and distributing public information about humanitarian "
            "and refugee financing."
        ),
    )

    @app.middleware("http")
    async def correlation_id_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
        correlation_id = request.headers.get("x-correlation-id") or str(uuid.uuid4())
        set_correlation_id(correlation_id)
        response = await call_next(request)
        response.headers["x-correlation-id"] = correlation_id
        return response

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:  # type: ignore[no-untyped-def]
        from financing_intelligence.observability import get_correlation_id

        return JSONResponse(
            status_code=exc.status_code,
            content={
                "type": "about:blank",
                "title": exc.code,
                "status": exc.status_code,
                "detail": exc.detail,
                "correlation_id": get_correlation_id(),
                **exc.extra,
            },
        )

    for router in (
        health.router,
        sources.router,
        documents.router,
        events.router,
        review.router,
        duplicates.router,
        entities.router,
        alerts.router,
        digests.router,
    ):
        app.include_router(router, prefix="/api/v1")

    # The MCP tools reuse the same authenticated application surface.
    from financing_intelligence.mcp.server import mcp_router

    app.include_router(mcp_router, prefix="/mcp")

    _mount_frontend(app)

    return app


app = create_app()
