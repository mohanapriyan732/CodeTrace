import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.deps import get_ai_provider_manager, get_db
from app.routers import code, documents, replay, sessions, viva


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    settings.ensure_dirs()
    get_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    settings.validate_security()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    app.include_router(sessions.router)
    app.include_router(documents.router)
    app.include_router(code.router)
    app.include_router(viva.router)
    app.include_router(replay.router)

    @app.get("/health")
    def health_check():
        db_ready = False
        try:
            with get_db().connect() as conn:
                conn.execute("SELECT 1").fetchone()
            db_ready = True
        except sqlite3.Error:
            db_ready = False
        provider_status = get_ai_provider_manager().get_status()
        return {
            "status": "ok",
            "service": settings.app_name,
            "gemini_configured": bool(settings.gemini_api_key.strip()),
            "ai_providers": provider_status,
            "database_ready": db_ready,
            "environment": settings.environment,
        }

    return app


app = create_app()
