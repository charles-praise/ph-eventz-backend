from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from core.deps import TEMPLATE,BASE_DIR

router = APIRouter(tags=["static-pages"])

DEFERRED_PAGES = {
    "tickets": ("My Tickets", "Your bookings and QR codes.", "MVP-3"),
    "wallet": ("Wallet", "Balance, transactions, payment methods.", "MVP-3"),
    "notifications": ("Notifications", "Ticket updates and reminders.", "MVP-4"),
    "event-centers": ("Event Centers", "Venues across Port Harcourt.", "MVP-2"),
    "event-planners": ("Event Planners", "Planners for every occasion.", "MVP-2"),
    "vendors": ("Vendor Marketplace", "Caterers, DJs, decorators.", "MVP-2"),
    "planner-register": ("Become a Planner", "Register your business.", "MVP-2"),
    "center-register": ("Register a Venue", "List your event center.", "MVP-2"),
    "vendor-register": ("Become a Vendor", "Join the marketplace.", "MVP-2"),
    "creator-dashboard": ("Creator Dashboard", "Manage events and sales.", "MVP-3"),
    "admin": ("Admin", "Internal moderation console.", "MVP-4"),
    "discover-cribs": ("Cribs & Rent", "Houses, lodges and apartments across Port Harcourt — no agent wahala.", "MVP-2"),
    "cribs": ("Cribs & Rent", "Houses, lodges and apartments across Port Harcourt — no agent wahala.", "MVP-2"),
}


from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
templates = Jinja2Templates(directory=BASE_DIR / "web" / "templates")
router = APIRouter(tags=["static-pages"])

# ... (your existing DEFERRED_PAGES dict and helper functions) ...

@router.get("/about", response_class=HTMLResponse)
async def about(request: Request):
    return templates.TemplateResponse(
        request=request, name="pages/about.html",
        context={"request": request, "page": "about"},
    )

@router.get("/contact", response_class=HTMLResponse)
async def contact(request: Request):
    return templates.TemplateResponse(
        request=request, name="pages/contact.html",
        context={"request": request, "page": "contact"},
    )

# ══════════════════════════════════════════════════════════
# NEW: Dedicated Copyright Page Route
# ══════════════════════════════════════════════════════════
@router.get("/copyright", response_class=HTMLResponse)
async def copyright_page(request: Request):
    return templates.TemplateResponse(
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
        return templates.TemplateResponse(
            request=request, name="pages/coming_soon.html",
            context={"request": request, "page": slug, "title": title, "description": desc, "mvp": mvp},
        )
    raise HTTPException(404, detail="Page not found")