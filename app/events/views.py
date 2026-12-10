from typing import Annotated, Optional
from uuid import UUID

from fastapi import Depends, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from core.deps import DB, CurrentUser, PlannerUser
from core.security import decode_token
from app.events import services
from app.events.schemas import (
    EventIn, EventOut, FavouriteRow, PurchaseIn, PurchaseOut,
    TicketTypeIn, TicketTypeOut, TicketTypeOut, ToggleOut,
)

bearer = HTTPBearer(auto_error=False)


async def list_events(
    db: DB, category: str | None,
    free_only: bool = False, q: Optional[str] = None,
    limit: int = Query(100, ge=1, le=500),
) -> list[EventOut]:
    return await services.list_published(db, category, free_only, q, limit)


async def get_event(event_id: str, db: DB) -> EventOut:
    e = await services.get_by_id(db, event_id)
    if e is None:
        raise HTTPException(404, "Event not found")
    return e


async def list_ticket_types(event_id: str, db: DB) -> list[TicketTypeOut]:
    import uuid as _u
    from sqlalchemy import select
    from events.models import TicketType
    try:
        uid = _u.UUID(event_id)
    except ValueError:
        raise HTTPException(404, "Event not found")
    stmt = select(TicketType).where(TicketType.event_id == uid).order_by(TicketType.price)
    rows = (await db.execute(stmt)).scalars().all()
    return [
        TicketTypeOut(
            id=str(t.id), name=t.name, price=float(t.price),
            quantity_available=t.quantity_available,
            quantity_sold=t.quantity_sold,
        )
        for t in rows
    ]


async def my_events(user: PlannerUser, db: DB) -> list[EventOut]:
    from sqlalchemy import select
    from events.models import CreatorEvent
    stmt = (
        select(CreatorEvent).where(CreatorEvent.user_id == user.id)
        .order_by(CreatorEvent.event_date.desc())
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [services._to_out(e) for e in rows]


async def create_event(payload: EventIn, user: PlannerUser, db: DB) -> EventOut:
    return await services.create(db, user, payload)


async def delete_event(event_id: str, user: PlannerUser, db: DB) -> None:
    import uuid as _u
    from events.models import CreatorEvent
    e = await db.get(CreatorEvent, _u.UUID(event_id))
    if e is None or e.user_id != user.id:
        raise HTTPException(404, "Event not found")
    await db.delete(e)
    await db.commit()


async def create_ticket_type(
    event_id: str, payload: TicketTypeIn, user: PlannerUser, db: DB
) -> TicketTypeOut:
    import uuid as _u
    from decimal import Decimal
    from events.models import CreatorEvent, TicketType
    e = await db.get(CreatorEvent, _u.UUID(event_id))
    if e is None or e.user_id != user.id:
        raise HTTPException(404, "Event not found")
    t = TicketType(
        event_id=e.id, name=payload.name,
        price=Decimal(str(payload.price)),
        quantity_available=payload.quantity_available,
    )
    db.add(t)
    await db.commit()
    await db.refresh(t)
    return TicketTypeOut(
        id=str(t.id), name=t.name, price=float(t.price),
        quantity_available=t.quantity_available, quantity_sold=t.quantity_sold,
    )


async def list_all_favourites(db: DB) -> list[FavouriteRow]:
    from sqlalchemy import select
    from app.events.models import EventFavourite
    stmt = select(EventFavourite.event_id, EventFavourite.visitor_id)
    rows = (await db.execute(stmt)).all()
    return [FavouriteRow(event_id=r[0], visitor_id=str(r[1])) for r in rows]


async def toggle_favourite(
    event_id: str,
    visitor_id: str,
    db: DB,
    creds: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer)] = None,
) -> ToggleOut:
    import uuid as _u
    try:
        vid = _u.UUID(visitor_id)
    except ValueError:
        raise HTTPException(400, "Invalid visitor_id")
    user_id = None
    if creds is not None:
        try:
            user_id = _u.UUID(decode_token(creds.credentials)["sub"])
        except Exception:
            user_id = None
    saved, count = await services.toggle_favourite(db, event_id, vid, user_id)
    return ToggleOut(saved=saved, count=count)


async def purchase_ticket(
    payload: PurchaseIn,
    db: DB,
    creds: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer)] = None,
) -> PurchaseOut:
    user_id = None
    if creds is not None:
        try:
            user_id = UUID(decode_token(creds.credentials)["sub"])
        except Exception:
            user_id = None
    try:
        ref, total, commission = await services.purchase(db, payload, user_id)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return PurchaseOut(
        booking_reference=ref, total_paid=total,
        commission_amount=commission, payment_status="pending",
    )