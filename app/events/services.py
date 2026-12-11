import uuid
import secrets
from pathlib import Path
from decimal import Decimal
from datetime import date, datetime, time, timezone
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.profile.models import Profile
from app.payment.models import EventTicket
from app.events.models import CreatorEvent, Transaction
from app.events.enums import EventStatus, TicketRowStatus, PaymentStatus
from app.pages.misc.models import PlatformSettings

# ── EVENT CREATION ──────────────────────────────────────────────
def _parse_date(value: str | date | None) -> date | None:
    """Accept 'YYYY-MM-DD' string or date object. Returns date or None."""
    if value is None or value == "":
        return None
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except ValueError:
        return None


def _parse_time(value: str | time | None) -> time | None:
    """Accept 'HH:MM' or 'HH:MM:SS' string or time object. Returns time or None."""
    if value is None or value == "":
        return None
    if isinstance(value, time):
        return value
    s = str(value).strip()
    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            return datetime.strptime(s, fmt).time()
        except ValueError:
            continue
    return None


# ── Event creation ──────────────────────────────────────────────
async def create_event(
    db: AsyncSession,
    user: Profile,
    form_data: dict,
    image_file: UploadFile | None = None,
) -> CreatorEvent:
    image_url = ""

    if image_file and image_file.filename:
        upload_dir = Path(__file__).resolve().parent.parent.parent / "web" / "static" / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)

        ext = image_file.filename.rsplit(".", 1)[-1].lower()
        filename = f"event_{uuid.uuid4().hex[:8]}.{ext}"
        filepath = upload_dir / filename

        with open(filepath, "wb") as f:
            f.write(await image_file.read())

        image_url = f"/static/uploads/{filename}"

    # ── Convert types properly ─────────────────────────────────
    event_date = _parse_date(form_data.get("event_date"))
    start_time = _parse_time(form_data.get("start_time"))

    if event_date is None:
        raise ValueError("A valid event date is required")

    event = CreatorEvent(
        user_id=user.id,
        title=form_data.get("title"),
        venue=form_data.get("venue"),
        event_date=event_date,                                    # ← real date
        start_time=start_time,                                    # ← real time or None
        ticket_price=Decimal(str(form_data.get("ticket_price", 0))),
        capacity=int(form_data.get("capacity", 100)),
        category=form_data.get("category", "Other"),
        organiser_name=user.display_name or user.email.split("@")[0],
        contact_email=user.email,
        description=form_data.get("description", ""),
        banner_image_url=image_url,
        status=EventStatus.PUBLISHED,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event

# ── EVENT BOOKING (MOCK PAYMENT) ────────────────────────────────
def _gen_ref() -> str:
    return "PH-" + secrets.token_hex(4).upper()

async def book_event(db: AsyncSession, user: Profile, event_id: uuid.UUID, quantity: int) -> EventTicket:
    """Create transaction and ticket (Mock payment success)."""
    event = await db.get(CreatorEvent, event_id)
    if not event:
        raise ValueError("Event not found")
        
    settings = await db.get(PlatformSettings, 1)
    rate = settings.commission_percentage if settings else Decimal("5")
    
    base_price = event.ticket_price * quantity
    commission = (base_price * rate / Decimal("100")).quantize(Decimal("0.01"))
    total_paid = base_price + commission
    ref = _gen_ref()

    # 1. Create Transaction (Mark as successful for MVP)
    txn = Transaction(
        user_id=user.id,
        buyer_email=user.email,
        event_id=event.id,
        event_title=event.title,
        quantity=quantity,
        base_price=base_price,
        commission_rate=rate,
        commission_amount=commission,
        total_paid=total_paid,
        planner_payout=base_price,
        payment_status=PaymentStatus.SUCCESSFUL, # Bypassing real gateway
        booking_reference=ref,
    )
    db.add(txn)

    # 2. Create the actual Ticket
    ticket = EventTicket(
        user_id=user.id,
        booking_email=user.email,
        booking_reference=ref,
        event_title=event.title,
        event_date=str(event.event_date),
        event_time=str(event.start_time or "TBA"),
        venue=event.venue,
        quantity=quantity,
        status=TicketRowStatus.UPCOMING,
        qr_payload=ref, # The string encoded in the QR
    )
    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)
    return ticket


# import secrets
# import uuid
# from decimal import Decimal
# from typing import Optional

# from sqlalchemy import func, or_, select
# from sqlalchemy.ext.asyncio import AsyncSession

# from app.events.enums import EventStatus, PaymentStatus
# from app.events.models import CreatorEvent, EventFavourite, TicketType, Transaction
# from app.events.schemas import EventIn, PurchaseIn
# from app.pages.misc.models import PlatformSettings


# def _to_out(e: CreatorEvent):
#     from events.schemas import EventOut
#     return EventOut(
#         id=str(e.id), title=e.title, venue=e.venue,
#         event_date=e.event_date.isoformat(),
#         start_time=e.start_time.strftime("%H:%M") if e.start_time else None,
#         end_time=e.end_time.strftime("%H:%M") if e.end_time else None,
#         ticket_price=float(e.ticket_price), capacity=e.capacity,
#         category=e.category, organiser_name=e.organiser_name,
#         contact_email=e.contact_email, description=e.description,
#         banner_image_url=e.banner_image_url, performer_name=e.performer_name,
#         location_area=e.location_area, save_count=e.save_count, status=e.status,
#     )


# async def list_published(
#     db: AsyncSession,
#     category: Optional[str] = None,
#     free_only: bool = False,
#     q: Optional[str] = None,
#     limit: int = 100,
# ):
#     stmt = (
#         select(CreatorEvent)
#         .where(CreatorEvent.status == EventStatus.PUBLISHED)
#         .order_by(CreatorEvent.event_date.asc())
#         .limit(limit)
#     )
#     if category:
#         stmt = stmt.where(CreatorEvent.category == category)
#     if free_only:
#         stmt = stmt.where(CreatorEvent.ticket_price == 0)
#     if q:
#         like = f"%{q.lower()}%"
#         stmt = stmt.where(or_(
#             CreatorEvent.title.ilike(like),
#             CreatorEvent.venue.ilike(like),
#         ))
#     rows = (await db.execute(stmt)).scalars().all()
#     return [_to_out(e) for e in rows]


# async def get_by_id(db: AsyncSession, event_id: str):
#     try:
#         uid = uuid.UUID(event_id)
#     except ValueError:
#         return None
#     e = await db.get(CreatorEvent, uid)
#     return _to_out(e) if e else None


# async def create(db: AsyncSession, user, payload: EventIn):
#     from datetime import time as _t
#     def _p(s):
#         if not s:
#             return None
#         try:
#             h, m = s.split(":")
#             return _t(int(h), int(m))
#         except Exception:
#             return None
#     event = CreatorEvent(
#         user_id=user.id, title=payload.title, venue=payload.venue,
#         event_date=payload.event_date,
#         start_time=_p(payload.start_time), end_time=_p(payload.end_time),
#         ticket_price=Decimal(str(payload.ticket_price)),
#         capacity=payload.capacity, category=payload.category,
#         organiser_name=payload.organiser_name or user.display_name,
#         contact_email=payload.contact_email or user.email,
#         description=payload.description,
#         banner_image_url=payload.banner_image_url,
#         status=EventStatus.DRAFT,
#     )
#     db.add(event)
#     await db.commit()
#     await db.refresh(event)
#     return _to_out(event)


# async def toggle_favourite(
#     db: AsyncSession, event_id: str, visitor_id: uuid.UUID,
#     user_id: Optional[uuid.UUID] = None,
# ):
#     existing = await db.scalar(
#         select(EventFavourite).where(
#             EventFavourite.event_id == event_id,
#             EventFavourite.visitor_id == visitor_id,
#         )
#     )
#     if existing is not None:
#         await db.delete(existing)
#         await db.commit()
#         saved = False
#     else:
#         db.add(EventFavourite(
#             event_id=event_id, visitor_id=visitor_id, user_id=user_id,
#         ))
#         await db.commit()
#         saved = True
#     count = await db.scalar(
#         select(func.count()).select_from(EventFavourite)
#         .where(EventFavourite.event_id == event_id)
#     )
#     return saved, int(count or 0)


# async def purchase(db: AsyncSession, payload: PurchaseIn, user_id: Optional[uuid.UUID]):
#     event = await db.get(CreatorEvent, uuid.UUID(payload.event_id))
#     if event is None or event.status not in (EventStatus.PUBLISHED, EventStatus.APPROVED):
#         raise ValueError("Event not available")
#     if payload.quantity < 1 or payload.quantity > 100:
#         raise ValueError("Invalid quantity")
#     tt = None
#     if payload.ticket_type_id:
#         tt = await db.get(TicketType, uuid.UUID(payload.ticket_type_id))
#         if tt is None or tt.event_id != event.id:
#             raise ValueError("Ticket type not found")
#         if tt.quantity_sold + payload.quantity > tt.quantity_available:
#             raise ValueError("Not enough tickets")
#         base_price = tt.price * payload.quantity
#         ticket_name = tt.name
#     else:
#         base_price = event.ticket_price * payload.quantity
#         ticket_name = "General Admission"
#     settings = await db.get(PlatformSettings, 1)
#     rate = settings.commission_percentage if settings else Decimal("5")
#     commission = (base_price * rate / Decimal("100")).quantize(Decimal("0.01"))
#     total = base_price + commission
#     ref = "PH-" + secrets.token_hex(4).upper()
#     db.add(Transaction(
#         user_id=user_id, buyer_email=str(payload.buyer_email),
#         event_id=event.id, event_title=event.title,
#         ticket_type_id=tt.id if tt else None,
#         ticket_type_name=ticket_name, quantity=payload.quantity,
#         base_price=base_price, commission_rate=rate,
#         commission_amount=commission, total_paid=total,
#         planner_payout=base_price, payment_status=PaymentStatus.PENDING,
#         booking_reference=ref,
#     ))
#     if tt is not None:
#         tt.quantity_sold += payload.quantity
#     await db.commit()
#     return ref, float(total), float(commission)