from __future__ import annotations

from fastapi import FastAPI

from norma_search.api.routes.health import router as health_router
from norma_search.settings import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved_settings = settings or get_settings()
    app = FastAPI(title=resolved_settings.app_name)
    app.include_router(health_router, prefix="/api")
    return app


app = create_app()
