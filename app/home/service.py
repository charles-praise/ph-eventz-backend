import json
from pathlib import Path

from sqlalchemy import select

from app.events.enums import EventStatus
from app.events.models import CreatorEvent
from core.db import SessionLocal

BASE_DIR = Path(__file__).resolve().parent.parent.parent


SEED_PATH = BASE_DIR / "web" / "static" / "data" / "seed_events.json"
with SEED_PATH.open("r", encoding="utf-8") as fh:
    SEED_EVENTS = json.load(fh)

async def load_events() -> list[dict]:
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
    return db_events + SEED_EVENTS