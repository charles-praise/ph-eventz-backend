"""Application lifespan — startup / shutdown hooks."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.pages.misc.models import PlatformSettings
from core.db import SessionLocal, engine
from core.config import settings


@asynccontextmanager
async def lifespan(app:FastAPI):
    # ── Startup ───────────────────────────────────────────
    # Production checks
    settings._check
    # Ensure the platform_settings singleton exists
    async with SessionLocal() as db:
        existing = await db.get(PlatformSettings, 1)
        if existing is None:
            db.add(PlatformSettings(id=1))
            await db.commit()

    yield

    # ── Shutdown ──────────────────────────────────────────
    await engine.dispose()