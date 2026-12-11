from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.home.service import load_events
from core.deps import TEMPLATE

router = APIRouter(tags=["home page"])

from datetime import date

LIVE_EVENTS = [
    {
        "id": "neon-saturdays",
        "title": "Neon Saturdays — Rooftop Pool Party",
        "venue": "Skyline Rooftop Lounge, GRA Phase 2, Port Harcourt",
        "time": "9:00 PM",
        "price": "₦10,000",
        "image": "https://images.pexels.com/photos/7748805/pexels-photo-7748805.jpeg?auto=compress&cs=tinysrgb&h=650&w=940",
    },
    {
        "id": "midnight-bass",
        "title": "Midnight Bass — Afrotech Night",
        "venue": "Warehouse 7, Trans Amadi Industrial, Port Harcourt",
        "time": "10:00 PM",
        "price": "₦12,000",
        "image": "https://images.pexels.com/photos/5192503/pexels-photo-5192503.jpeg?auto=compress&cs=tinysrgb&h=650&w=940",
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
HOLIDAY_GATHERINGS = [
    {
        "title": "Christmas Services & Crusades",
        "desc": "Carol services, midnight masses and gospel crusades across the city.",
        "icon": "⛪",
        "color": "evergreen",       # dark green bg · gold icon
        "href": "/events?q=church",
    },
    {
        "title": "Comedy & Theatre",
        "desc": "Festive stand-up, open mics and holiday stage plays to laugh through the season.",
        "icon": "🎭",
        "color": "coral",           # coral bg · white icon
        "href": "/events?category=Comedy%20%26%20Entertainment",
    },
    {
        "title": "Christmas Parties",
        "desc": "Club nights, rooftop parties and lounge sessions to ring in the new year.",
        "icon": "🎉",
        "color": "gold",            # gold bg · dark green icon
        "href": "/events?category=Nightlife%20%26%20Parties",
    },
    {
        "title": "Tech & Business Hangouts",
        "desc": "Tech meetups, startup mixers, founder breakfasts and workshops across the city.",
        "icon": "💼",
        "color": "navy",            # navy bg · white icon
        "href": "/events?category=Business%20%26%20Networking",
    },
]
QUICK_FILTERS = ["All", "Music", "Food", "Nightlife"]


def days_until_christmas() -> str:
    today = date.today()
    year = today.year if (today.month < 12 or today.day <= 25) else today.year + 1
    christmas = date(year, 12, 25)
    diff = (christmas - today).days
    return f"{diff} days until Christmas" if diff > 0 else "Merry Christmas!"

def _ctx(request, page, **extra):
    return {"request": request, "page": page, **extra}

ORGANISER_IMAGE = (
    "https://images.pexels.com/photos/6405773/pexels-photo-6405773.jpeg"
    "?auto=compress&cs=tinysrgb&h=650&w=940"
)
ORGANISER_BENEFITS = [
    "Reach thousands of event-goers across Port Harcourt",
    "Free to list your event",
    "Highlight your event with featured listings",
]


@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    events = await load_events()
    featured = [e for e in events if not e.get("is_db")][:6]
    return TEMPLATE.TemplateResponse(
        request=request,
        name="pages/home.html",
        context={
            "request": request,
            "page": "home",
            "all_events": events,
            "featured": featured,
            "christmas_greetings":" 🥂 Merry Christmas From Port Harcourt",
            "christmas_counter": days_until_christmas(),
            "live_events": LIVE_EVENTS,  # ◀ add
            "live_ticker": LIVE_TICKER,  # ◀ add
            "vibe_buttons": VIBE_BUTTONS,  # ◀ add
            "quick_filters": QUICK_FILTERS,  # ◀ add
            "holiday_gatherings": HOLIDAY_GATHERINGS,
            "organiser_image": ORGANISER_IMAGE,  # ◀ add
            "organiser_benefits": ORGANISER_BENEFITS,
        },
    )