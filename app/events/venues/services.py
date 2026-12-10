import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.profile.enums import UserRole
from app.events.venues.enums import CenterStatus
from app.events.venues.models import EventCenter
from app.events.venues.schemas import CenterIn, CenterOut


def _to_out(c: EventCenter) -> CenterOut:
    return CenterOut(
        id=str(c.id), name=c.name, description=c.description,
        address=c.address, area=c.area, capacity=c.capacity,
        facilities=c.facilities or [], contact_phone=c.contact_phone,
        contact_email=c.contact_email, status=c.status.value,
        save_count=c.save_count,
    )


async def list_approved(
    db: AsyncSession, area: Optional[str] = None, min_capacity: int = 0,
):
    stmt = (
        select(EventCenter).where(EventCenter.status == CenterStatus.APPROVED)
        .order_by(EventCenter.capacity.desc())
    )
    if area:
        stmt = stmt.where(EventCenter.area == area)
    if min_capacity:
        stmt = stmt.where(EventCenter.capacity >= min_capacity)
    rows = (await db.execute(stmt)).scalars().all()
    return [_to_out(c) for c in rows]


async def get_mine(db: AsyncSession, user_id: uuid.UUID):
    row = await db.scalar(
        select(EventCenter).where(EventCenter.user_id == user_id)
    )
    return _to_out(row) if row else None


async def register(db: AsyncSession, user, payload: CenterIn):
    row = EventCenter(
        user_id=user.id, status=CenterStatus.PENDING, **payload.model_dump(),
    )
    db.add(row)
    if user.role != UserRole.EVENT_CENTER:
        user.role = UserRole.EVENT_CENTER
    await db.commit()
    await db.refresh(row)
    return _to_out(row)


async def update_mine(db: AsyncSession, user_id: uuid.UUID, payload: CenterIn):
    row = await db.scalar(
        select(EventCenter).where(EventCenter.user_id == user_id)
    )
    if row is None:
        return None
    for k, v in payload.model_dump().items():
        setattr(row, k, v)
    await db.commit()
    await db.refresh(row)
    return _to_out(row)