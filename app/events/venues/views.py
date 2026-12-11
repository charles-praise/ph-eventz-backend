from fastapi import HTTPException

from app.events.venues import services
from app.events.venues.schemas import CenterIn, CenterOut
from core.deps import DB, CurrentUser


async def list_centers(db: DB, area: str | None = None, min_capacity: int = 0):
    return await services.list_approved(db, area, min_capacity)


async def my_center(user: CurrentUser, db: DB):
    return await services.get_mine(db, user.id)


async def register_center(payload: CenterIn, user: CurrentUser, db: DB) -> CenterOut:
    return await services.register(db, user, payload)


async def update_my_center(payload: CenterIn, user: CurrentUser, db: DB) -> CenterOut:
    out = await services.update_mine(db, user.id, payload)
    if out is None:
        raise HTTPException(404, "Center not found")
    return out