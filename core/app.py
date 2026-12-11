from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.sessions import SessionMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.staticfiles import StaticFiles

from core.config import settings
from core.deps import BASE_DIR
from core.lifespan import lifespan
from core.routers import register_routers
from core.security import (
    CurrentUserMiddleware,
    BotFilterMiddleware,
    RateLimiterMiddleware,
    SecurityHeadersMiddleware,
)

handlers = [logging.StreamHandler()]
if settings.LOG_FILE:
    handlers.append(logging.FileHandler(settings.LOG_FILE, encoding="utf-8", mode="a"))

logging.basicConfig(
    handlers=handlers,
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("Pheventz")


def create_app() -> FastAPI:
    app = FastAPI(
        title="PHEVENTZ",
        description="Discover what's happening in Port Harcourt.",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url=None,
        lifespan=lifespan
    )

    # ── Middleware ────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.SECRET_KEY,
        session_cookie="pheventz_session",
        max_age=60 * 60 * 8,
        same_site="lax",
        https_only=settings.HTTPS_ONLY,
    )
    app.add_middleware(CurrentUserMiddleware)
    app.add_middleware(RateLimiterMiddleware)
    app.add_middleware(GZipMiddleware, minimum_size=500)
    app.add_middleware(BotFilterMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.ALLOWED_HOSTS)

    # ── Static assets ─────────────────────────────────────────
    app.mount(
        "/static",
        StaticFiles(directory=BASE_DIR / "web" / "static"),
        name="static",
    )

    # ── Routers (API first, pages last) ───────────────────────
    register_routers(app)

    # ── Chrome DevTools Workspace (optional) ─────────────────────────
    from fastapi import Response
    @app.get("/.well-known/appspecific/com.chrome.devtools.json", include_in_schema=False)
    async def chrome_devtools_workspace():
        # Return an empty JSON response. Chrome will handle this gracefully
        # and it won't show up as a 404 in your server logs.
        return Response(content="{}", media_type="application/json")

    return app
