from __future__ import annotations

from fastapi import FastAPI

# ── HTML page routers ────────────────────────────────────────────
from app.auth.page_urls import router as auth_pages

# ── JSON API routers ─────────────────────────────────────────────
from app.auth.urls import router as auth_api
from app.events.page_urls import router as event_pages
from app.events.urls import routers as event_api_routers
from app.events.venues.urls import router as venues_api
from app.home.pages_url import router as home_pages
from app.pages.misc.urls import routers as misc_api_routers
from app.pages.urls import router as static_pages  # /about /contact /{slug} last
from app.payment.urls import router as finance_api
from app.profile.event_owner.urls import router as creator_api
from app.profile.page_urls import router as user_pages
from app.profile.urls import router as users_api
from app.profile.venue_owner.urls import router as vendors_api

API_ROUTERS = [
    auth_api,           # /api/auth/*
    users_api,          # /api/profile/*      (empty for now)
    *event_api_routers, # /api/events/*  /api/favourites/*  /api/tickets/*
    creator_api,        # /api/event_owner/*
    venues_api,         # /api/centers/*
    vendors_api,        # /api/venue_owner/*
    finance_api,        # /api/payment/*
    *misc_api_routers,  # /api/notifications/*  /api/admin/*  /api/safety-reports/*
]

PAGE_ROUTERS = [
    home_pages,
    auth_pages,         # /login  /register  /forgot-password  /reset-password  /logout
    user_pages,         # /profile
    event_pages,        # /  /events  /events/{id}  /saved
    static_pages,       # /about  /contact  /{slug}   ← catch-all LAST
]


def register_routers(app: FastAPI) -> None:
    """Attach every API and page router to the app in the right order."""
    for r in API_ROUTERS:
        app.include_router(r)
    for r in PAGE_ROUTERS:
        app.include_router(r)