import uuid

from fastapi import HTTPException

from core.deps import DB, CurrentUser
from app.profile.venue_owner import services
from app.profile.venue_owner.schemas import ApplicationIn, EnquiryIn


async def list_vendors(db: DB, category: str | None = None):
    return await services.list_vendors(db, category)


async def apply_vendor(payload: ApplicationIn, user: CurrentUser, db: DB):
    await services.apply(db, user.id, payload)
    return {"ok": True, "message": "Application submitted for review"}


async def send_enquiry(vendor_id: str, payload: EnquiryIn, db: DB):
    try:
        vuid = uuid.UUID(vendor_id)
    except ValueError:
        raise HTTPException(404, "Vendor not found")
    await services.send_enquiry(db, vuid, payload)
    return {"ok": True}