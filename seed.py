"""Seed the database with default platform settings + sample events.

Run after `alembic upgrade head`:

    python seed.py
"""
import asyncio
import json
from datetime import date, time
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

from core.db import SessionLocal
from app.events.enums import EventStatus
from app.events.models import CreatorEvent
from app.pages.misc.models import PlatformSettings
from app.profile.enums import AccountStatus, UserRole
from app.profile.models import Profile
from core.security import hash_password


SEED_PATH = Path(__file__).parent / "web" / "static" / "data" / "seed_events.json"


async def main():
    async with SessionLocal() as db:
        # 1. Platform settings row
        existing = await db.get(PlatformSettings, 1)
        if existing is None:
            db.add(PlatformSettings(id=1))
            await db.commit()
            print("✓ platform_settings created")
        else:
            print("· platform_settings already exists")

        # 2. Demo planner account
        planner_email = "planner@pheventz.test"
        planner = await db.scalar(select(Profile).where(Profile.email == planner_email))
        if planner is None:
            planner = Profile(
                email=planner_email,
                display_name="PH Demo Planner",
                role=UserRole.PLANNER,
                account_status=AccountStatus.ACTIVE,
                hashed_password=hash_password("password123"),
            )
            db.add(planner)
            await db.commit()
            await db.refresh(planner)
            print(f"✓ planner account created (email={planner_email}, password=password123)")
        else:
            print("· planner account already exists")

        # 3. Sample published events
        with SEED_PATH.open("r", encoding="utf-8") as fh:
            seed_events = json.load(fh)

        for ev in seed_events:
            # Skip if we already have an event with this title
            exists = await db.scalar(
                select(CreatorEvent).where(CreatorEvent.title == ev["title"])
            )
            if exists:
                continue

            # Parse date / time loosely; fall back to today / 8 PM
            try:
                d = date.today()
                t = time(20, 0)
            except Exception:
                d, t = date.today(), time(20, 0)

            row = CreatorEvent(
                user_id=planner.id,
                title=ev["title"],
                venue=ev["venue"],
                event_date=d,
                start_time=t,
                ticket_price=Decimal("0") if ev.get("price_free") else Decimal("10000"),
                capacity=500,
                category=ev["category"],
                organiser_name=planner.display_name,
                contact_email=planner.email,
                description=ev.get("description", ""),
                banner_image_url=ev.get("image", ""),
                status=EventStatus.PUBLISHED,
            )
            db.add(row)

        await db.commit()
        print(f"✓ seeded events committed")


if __name__ == "__main__":
    asyncio.run(main())