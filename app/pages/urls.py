from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse

from core.deps import TEMPLATE

BASE_DIR = Path(__file__).resolve().parent.parent.parent

router = APIRouter(tags=["static-pages"])

DEFERRED_PAGES = {
    "tickets": ("My Tickets", "Your bookings and QR codes.", "MVP-3"),
    "wallet": ("Wallet", "Balance, transactions, payment methods.", "MVP-3"),
    "notifications": ("Notifications", "Ticket updates and reminders.", "MVP-4"),
    "event-centers": ("Event Centers", "Venues across Port Harcourt.", "MVP-2"),
    "event-planners": ("Event Planners", "Planners for every occasion.", "MVP-2"),
    "venue_owner": ("Vendor Marketplace", "Caterers, DJs, decorators.", "MVP-2"),
    "planner-register": ("Become a Planner", "Register your business.", "MVP-2"),
    "center-register": ("Register a Venue", "List your event center.", "MVP-2"),
    "vendor-register": ("Become a Vendor", "Join the marketplace.", "MVP-2"),
    "event_owner-dashboard": ("Creator Dashboard", "Manage events and sales.", "MVP-3"),
    "admin": ("Admin", "Internal moderation console.", "MVP-4"),
    "discover-cribs": ("Cribs & Rent", "Houses, lodges and apartments across Port Harcourt — no agent wahala.", "MVP-2"),
    "cribs": ("Cribs & Rent", "Houses, lodges and apartments across Port Harcourt — no agent wahala.", "MVP-2"),
}


@router.get("/about", response_class=HTMLResponse)
async def about(request: Request):
    return TEMPLATE.TemplateResponse(
        request=request, name="pages/about.html",
        context={"request": request, "page": "about"},
    )

@router.get("/contact", response_class=HTMLResponse)
async def contact(request: Request):
    return TEMPLATE.TemplateResponse(
        request=request, name="pages/contact.html",
        context={"request": request, "page": "contact"},
    )

# ══════════════════════════════════════════════════════════
# NEW: Dedicated Copyright Page Route
# ══════════════════════════════════════════════════════════
@router.get("/copyright", response_class=HTMLResponse)
async def copyright_page(request: Request):
    return TEMPLATE.TemplateResponse(
        request=request, name="pages/copyright.html",
        context={"request": request, "page": "copyright"},
    )

# ══════════════════════════════════════════════════════════
# Catch-All (Must stay at the bottom)
# ══════════════════════════════════════════════════════════
@router.get("/{slug}", response_class=HTMLResponse)
async def deferred(request: Request, slug: str):
    if slug in DEFERRED_PAGES:
        title, desc, mvp = DEFERRED_PAGES[slug]
        return TEMPLATE.TemplateResponse(
            request=request, name="pages/coming_soon.html",
            context={"request": request, "page": slug, "title": title, "description": desc, "mvp": mvp},
        )
    raise HTTPException(404, detail="Page not found")
