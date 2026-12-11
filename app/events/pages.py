from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.events.enums import EventStatus, TicketRowStatus
from app.events.models import CreatorEvent
from app.payment.models import EventTicket
from core.db import SessionLocal, get_db


import qrcode
import io
import base64
from app.events import services
from core.deps import CurrentUser

BASE_DIR = Path(__file__).resolve().parent.parent.parent
templates = Jinja2Templates(directory=BASE_DIR / "web" / "templates")
router = APIRouter(tags=["event-pages"])

# ── Seed data ─────────────────────────────────────────────────
SEED_PATH = BASE_DIR / "web" / "static" / "data" / "seed_events.json"
with SEED_PATH.open("r", encoding="utf-8") as fh:
    SEED_EVENTS = json.load(fh)


# ── Static content for the home page ──────────────────────────
LIVE_EVENTS = [
    {
        "id": "neon-saturdays",
        "title": "Neon Saturdays — Rooftop Pool Party",
        "venue": "Skyline Rooftop Lounge, GRA Phase 2, Port Harcourt",
        "time": "9:00 PM",
        "price": "₦10,000",
        "image": "https://images.pexels.com/photos/7748805/pexels-photo-7748805.jpeg"
                 "?auto=compress&cs=tinysrgb&h=650&w=940",
    },
    {
        "id": "midnight-bass",
        "title": "Midnight Bass — Afrotech Night",
        "venue": "Warehouse 7, Trans Amadi Industrial, Port Harcourt",
        "time": "10:00 PM",
        "price": "₦12,000",
        "image": "https://images.pexels.com/photos/5192503/pexels-photo-5192503.jpeg"
                 "?auto=compress&cs=tinysrgb&h=650&w=940",
    },
]

LIVE_TICKER = (
    "Garden City Live — Afrobeats All-Nighter (120 inside)  ·  "
    "Neon Saturdays — Rooftop Pool Party (80 inside)  ·  "
    "PH Street Food Fiesta (64 inside)"
)

VIBE_BUTTONS = [
    {"label": "Turn Up", "emoji": "🔥", "category": "Nightlife & Parties"},
    {"label": "Chill",   "emoji": "🥂", "category": "Comedy & Entertainment"},
    {"label": "Hangout", "emoji": "🍻", "category": "Food & Lifestyle"},
    {"label": "Network", "emoji": "💼", "category": "Business & Networking"},
    {"label": "Food",    "emoji": "🍽️", "category": "Food & Lifestyle"},
]

QUICK_FILTERS = ["All", "Music", "Food", "Nightlife"]

HOLIDAY_GATHERINGS = [
    {
        "title": "Christmas Services & Crusades",
        "desc": "Carol services, midnight masses and gospel crusades across the city.",
        "icon": "⛪",
        "color": "evergreen",
        "href": "/events?q=church",
    },
    {
        "title": "Comedy & Theatre",
        "desc": "Festive stand-up, open mics and holiday stage plays to laugh through the season.",
        "icon": "🎭",
        "color": "coral",
        "href": "/events?category=Comedy%20%26%20Entertainment",
    },
    {
        "title": "Christmas Parties",
        "desc": "Club nights, rooftop parties and lounge sessions to ring in the new year.",
        "icon": "🎉",
        "color": "gold",
        "href": "/events?category=Nightlife%20%26%20Parties",
    },
    {
        "title": "Tech & Business Hangouts",
        "desc": "Tech meetups, startup mixers, founder breakfasts and workshops across the city.",
        "icon": "💼",
        "color": "navy",
        "href": "/events?category=Business%20%26%20Networking",
    },
]

DISCOVER_CATEGORIES = [
    {
        "title": "Parties & Nightlife",
        "icon": "🎉",
        "desc": "Parties, concerts and nightlife across Port Harcourt.",
        "href": "/events?category=Nightlife+%26+Parties",
        "is_new": False,
    },
    {
        "title": "Church & Crusades",
        "icon": "⛪",
        "desc": "Church programmes, crusades, worship and religious gatherings.",
        "href": "/events?category=Arts+%26+Culture",
        "is_new": False,
    },
    {
        "title": "Comedy & Theatre",
        "icon": "🎭",
        "desc": "Comedy shows, live performances, theatre productions.",
        "href": "/events?category=Comedy+%26+Entertainment",
        "is_new": False,
    },
    {
        "title": "Tech & Business",
        "icon": "💼",
        "desc": "Tech meetups, startup mixers, business conferences.",
        "href": "/events?category=Business+%26+Networking",
        "is_new": False,
    },
    {
        "title": "Cribs & Rent",
        "icon": "🏠",
        "desc": "Houses for rent, lodges, apartments — no agent wahala.",
        "href": "/discover-cribs",
        "is_new": True,
    },
]

ORGANISER_IMAGE = (
    "https://images.pexels.com/photos/6405773/pexels-photo-6405773.jpeg"
    "?auto=compress&cs=tinysrgb&h=650&w=940"
)

ORGANISER_BENEFITS = [
    "Reach thousands of event-goers across Port Harcourt",
    "Free to list your event",
    "Highlight your event with featured listings",
]

CATEGORY_SHORT = {
    "Music & Concerts": "Concerts",
    "Nightlife & Parties": "Nightlife",
    "Comedy & Entertainment": "Comedy",
    "Business & Networking": "Business",
    "Arts & Culture": "Arts",
    "Food & Lifestyle": "Food",
    "Education & Workshops": "Education",
    "Sports & Fitness": "Sports",
}


# ── Helpers ───────────────────────────────────────────────────
def _ctx(request, page, **extra):
    return {"request": request, "page": page, **extra}


def _short_category(cat: str) -> str:
    """Precompute the short label used on event card badges."""
    return CATEGORY_SHORT.get(cat, cat)


def days_until_christmas() -> str:
    today = date.today()
    year = today.year if (today.month < 12 or today.day <= 25) else today.year + 1
    christmas = date(year, 12, 25)
    diff = (christmas - today).days
    return f"{diff} days until Christmas" if diff > 0 else "Merry Christmas!"


async def _load_events() -> list[dict]:
    """Return published DB events + seed events as one normalized list."""
    async with SessionLocal() as db:
        stmt = (
            select(CreatorEvent)
            .where(CreatorEvent.status == EventStatus.PUBLISHED)
            .order_by(CreatorEvent.event_date)
        )
        rows = (await db.execute(stmt)).scalars().all()

    db_events = []
    for e in rows:
        price = float(e.ticket_price)
        db_events.append({
            "id": str(e.id),
            "title": e.title,
            "category": e.category,
            "short_category": _short_category(e.category),
            "date": e.event_date.isoformat(),
            "time": e.start_time.strftime("%H:%M") if e.start_time else "TBA",
            "venue": e.venue,
            "price": "Free Entry" if price == 0 else f"₦{int(price):,}",
            "price_free": price == 0,
            "image": e.banner_image_url or
                "https://images.pexels.com/photos/1671016/pexels-photo-1671016.jpeg",
            "description": e.description,
            "is_db": True,
        })

    # Enrich seed events too — copy so we don't mutate the module-level list
    seed_enriched = []
    for s in SEED_EVENTS:
        item = dict(s)
        item["short_category"] = _short_category(item.get("category", ""))
        seed_enriched.append(item)

    return db_events + seed_enriched


# ── Routes ────────────────────────────────────────────────────
# @router.get("/", response_class=HTMLResponse)
# async def home(request: Request):
#     events = await _load_events()
#     featured = [e for e in events if not e.get("is_db")][:6]
#     return templates.TemplateResponse(
#         request=request,
#         name="pages/home.html",
#         context=_ctx(
#             request,
#             "home",
#             all_events=events,
#             featured=featured,
#             christmas_counter=days_until_christmas(),
#             live_events=LIVE_EVENTS,
#             live_ticker=LIVE_TICKER,
#             vibe_buttons=VIBE_BUTTONS,
#             quick_filters=QUICK_FILTERS,
#             holiday_gatherings=HOLIDAY_GATHERINGS,
#             discover_categories=DISCOVER_CATEGORIES,
#             organiser_image=ORGANISER_IMAGE,
#             organiser_benefits=ORGANISER_BENEFITS,
#         ),
#     )


@router.get("/events", response_class=HTMLResponse)
async def events_page(request: Request):
    events = await _load_events()
    return templates.TemplateResponse(
        request=request,
        name="pages/events.html",
        context=_ctx(request, "events", all_events=events),
    )


@router.get("/events/{event_id}", response_class=HTMLResponse)
async def event_detail(request: Request, event_id: str):
    events = await _load_events()
    event = next((e for e in events if e["id"] == event_id), None)
    if not event:
        raise HTTPException(404)
    return templates.TemplateResponse(
        request=request,
        name="pages/event_detail.html",
        context=_ctx(request, "event-detail", event=event),
    )


@router.get("/saved", response_class=HTMLResponse)
async def saved_page(request: Request):
    events = await _load_events()
    return templates.TemplateResponse(
        request=request,
        name="pages/saved.html",
        context=_ctx(request, "saved", all_events=events),
    )
    

# ── CREATE EVENT ────────────────────────────────────────────────
@router.get("/events/create", response_class=HTMLResponse)
async def create_event_page(request: Request, user: CurrentUser):
    if not user.is_planner:
        return RedirectResponse(url="/profile?error=Only+planners+can+create+events", status_code=303)
    return templates.TemplateResponse(request=request, name="pages/create_event.html", context=_ctx(request, "create"))

@router.post("/events/create")
async def create_event_submit(
    request: Request,
    title: Annotated[str, Form()],
    venue: Annotated[str, Form()],
    event_date: Annotated[str, Form()],
    ticket_price: Annotated[float, Form()],
    capacity: Annotated[int, Form()],
    description: Annotated[str, Form()] = "",
    category: Annotated[str, Form()] = "Other",
    start_time: Annotated[str, Form()] = "",
    image: Annotated[UploadFile | None, File()] = None,
    user: CurrentUser = None,
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    form_data = {
        "title": title,
        "venue": venue,
        "event_date": event_date,
        "start_time": start_time,
        "ticket_price": ticket_price,
        "capacity": capacity,
        "category": category,
        "description": description,
    }
    event = await services.create_event(db, user, form_data, image)
    return RedirectResponse(
        url=f"/events/{event.id}?message=Event+created",
        status_code=303,
    )

# ── BOOK EVENT ──────────────────────────────────────────────────
@router.post("/events/{event_id}/book")
async def book_event_submit(
    event_id: str,
    request: Request,
    quantity: Annotated[int, Form()],
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    try:
        ticket = await services.book_event(db, user, uuid.UUID(event_id), quantity)
        return RedirectResponse(url=f"/tickets?highlight={ticket.booking_reference}", status_code=303)
    except ValueError as e:
        return RedirectResponse(url=f"/events/{event_id}?error={e}", status_code=303)

# ── MY TICKETS (QR GENERATION) ──────────────────────────────────
@router.get("/tickets", response_class=HTMLResponse)
async def my_tickets_page(request: Request, user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    if not user:
        return RedirectResponse(url="/login", status_code=303)
        
    stmt = select(EventTicket).where(EventTicket.user_id == user.id).order_by(EventTicket.created_at.desc())
    tickets = (await db.execute(stmt)).scalars().all()
    
    # Generate Base64 QR codes for the template
    for t in tickets:
        img = qrcode.make(t.qr_payload)
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        t.qr_base64 = base64.b64encode(buffer.getvalue()).decode()
        
    return templates.TemplateResponse(
        request=request, name="pages/tickets.html", 
        context=_ctx(request, "tickets", tickets=tickets)
    )

# ── SCANNER ─────────────────────────────────────────────────────
@router.get("/scanner", response_class=HTMLResponse)
async def scanner_page(request: Request, user: CurrentUser):
    if not user.is_planner:
        return RedirectResponse(url="/profile", status_code=303)
    return templates.TemplateResponse(request=request, name="pages/scanner.html", context=_ctx(request, "scanner"))

@router.post("/api/verify-ticket")
async def verify_ticket(payload: dict, user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    ref = payload.get("booking_reference")
    if not ref:
        return {"success": False, "message": "No reference provided"}
        
    # Find ticket
    stmt = select(EventTicket).where(EventTicket.booking_reference == ref)
    ticket = (await db.execute(stmt)).scalar_one_or_none()
    
    if not ticket:
        return {"success": False, "message": "Invalid Ticket"}
    if ticket.status == TicketRowStatus.PAST:
        return {"success": False, "message": "Ticket already used"}
        
    # Mark as used
    ticket.status = TicketRowStatus.PAST
    await db.commit()
    
    return {
        "success": True, 
        "message": f"Valid Ticket: {ticket.event_title} (Qty: {ticket.quantity})",
        "buyer": ticket.booking_email
    }