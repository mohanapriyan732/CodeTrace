import json
import logging
import os
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db_backend import begin_db_metrics, end_db_metrics
from app.deps import get_ai_provider_manager, get_db, get_storage_service
from app.routers import code, documents, replay, reviews, sessions, study, viva

request_logger = logging.getLogger("noevanta.requests")


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    settings.ensure_dirs()
    try:
        get_db()
    except Exception:  # noqa: BLE001 - a temporary database outage must not kill the process
        request_logger.exception("Database unavailable during startup; the API will retry on demand.")
    yield


def _csp_for_backend() -> str:
    # API-only backend CSP (safe to enforce; does not affect frontend rendering).
    # Allows Swagger/ReDoc docs assets from cdn.jsdelivr.net when docs are enabled.
    return (
        "default-src 'none'; "
        "base-uri 'none'; "
        "frame-ancestors 'none'; "
        "form-action 'none'; "
        "img-src 'self' data: https://fastapi.tiangolo.com; "
        "script-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'; "
        "style-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'; "
        "connect-src 'self'; "
        "object-src 'none'"
    )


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
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.middleware("http")
    async def request_context(request, call_next):
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
        request.state.request_id = request_id
        started = time.perf_counter()
        metrics_token = begin_db_metrics()
        try:
            response = await call_next(request)
        except Exception:
            db_metrics = end_db_metrics(metrics_token)
            request_logger.exception(
                json.dumps(
                    {
                        "event": "request_failed",
                        "request_id": request_id,
                        "method": request.method,
                        "path": request.url.path,
                        "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                        "db_queries": int(db_metrics["queries"]),
                        "db_ms": round(db_metrics["db_ms"], 1),
                        "pool_ms": round(db_metrics["pool_ms"], 1),
                    }
                )
            )
            raise
        db_metrics = end_db_metrics(metrics_token)
        response.headers["X-Request-ID"] = request_id
        request_logger.info(
            json.dumps(
                {
                    "event": "request",
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                    "db_queries": int(db_metrics["queries"]),
                    "db_ms": round(db_metrics["db_ms"], 1),
                    "pool_ms": round(db_metrics["pool_ms"], 1),
                }
            )
        )
        return response

    @app.middleware("http")
    async def add_security_headers(request, call_next):
        response = await call_next(request)
        # Do not override Vercel/frontend headers; these apply to backend API responses only.
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=(), usb=()")
        response.headers.setdefault("Cross-Origin-Resource-Policy", "cross-origin")
        if request.url.scheme == "https" or os.getenv("RENDER"):
            response.headers.setdefault("Strict-Transport-Security", "max-age=63072000; includeSubDomains; preload")
        response.headers.setdefault("Content-Security-Policy", _csp_for_backend())
        return response

    app.include_router(sessions.router)
    app.include_router(documents.router)
    app.include_router(code.router)
    app.include_router(viva.router)
    app.include_router(study.router)
    app.include_router(reviews.router)
    app.include_router(replay.router)

    @app.get("/health")
    def health_check():
        try:
            database = get_db()
            db_ready = database.health()
        except Exception:  # noqa: BLE001 - health must never crash the process
            db_ready = False
        try:
            storage_ready = get_storage_service().health()
        except Exception:  # noqa: BLE001 - health must never crash the process
            storage_ready = False
        provider_status = get_ai_provider_manager().get_status()
        return {
            "status": "ok",
            "service": settings.app_name,
            "gemini_configured": bool(settings.gemini_api_key.strip()),
            "ai_providers": provider_status,
            "database_ready": db_ready,
            "database_backend": "postgresql" if settings.database_url.strip() else "sqlite",
            "storage_ready": storage_ready,
            "storage_backend": settings.storage_backend,
            "environment": settings.environment,
        }

    return app


app = create_app()
