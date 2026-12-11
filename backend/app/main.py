import hmac
import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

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

    @app.post("/api/demo/access")
    def demo_access(payload: dict, request: Request, response: Response):
        from app.services.security import get_owner_id
        get_owner_id(request, response)
        if not settings.demo_access_code:
            return {"access_required": False}
        code = payload.get("code")
        if not isinstance(code, str) or not hmac.compare_digest(code, settings.demo_access_code):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid demo access code.")
        signed_access = hmac.new(
            settings.demo_access_code.encode("utf-8"),
            b"codetrace-demo-access",
            digestmod="sha256",
        ).hexdigest()
        is_secure = request.url.scheme == "https" or settings.environment.lower() == "production"
        response.set_cookie(
            "codetrace_demo_access",
            signed_access,
            httponly=True,
            secure=is_secure,
            samesite="none" if is_secure else "lax",
            max_age=12 * 60 * 60,
            path="/",
        )
        return {"access_required": True, "authenticated": True}

    @app.get("/api/demo/access-status")
    def demo_access_status(request: Request):
        if not settings.demo_access_code:
            return {"access_required": False, "authenticated": True}
        cookie = request.cookies.get("codetrace_demo_access")
        expected = hmac.new(
            settings.demo_access_code.encode("utf-8"),
            b"codetrace-demo-access",
            digestmod="sha256",
        ).hexdigest()
        authenticated = bool(cookie and hmac.compare_digest(cookie, expected))
        return {"access_required": True, "authenticated": authenticated}

    @app.post("/api/demo/logout")
    def demo_logout(response: Response):
        response.delete_cookie("codetrace_demo_access", path="/")
        return {"authenticated": False}

    @app.middleware("http")
    async def demo_access_gate(request: Request, call_next):
        path = request.url.path
        is_public = (
            path in {"/health", "/api/demo/access", "/api/demo/access-status", "/api/demo/logout"}
            or path.startswith(("/openapi", "/docs"))
        )
        if settings.demo_access_code and not is_public:
            cookie = request.cookies.get("codetrace_demo_access")
            expected = hmac.new(
                settings.demo_access_code.encode("utf-8"),
                b"codetrace-demo-access",
                digestmod="sha256",
            ).hexdigest()
            if not cookie or not hmac.compare_digest(cookie, expected):
                return JSONResponse(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    content={"detail": "Demo access required."},
                )
        return await call_next(request)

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
