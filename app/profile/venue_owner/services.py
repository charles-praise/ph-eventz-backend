import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.profile.venue_owner.models import Vendor, VendorApplication, VendorEnquiry
from app.profile.venue_owner.schemas import ApplicationIn, EnquiryIn, VendorOut


def _to_out(v: Vendor) -> VendorOut:
    return VendorOut(
        id=str(v.id), business_name=v.business_name, category=v.category,
        description=v.description, contact_email=v.contact_email,
        phone=v.phone, photo_url=v.photo_url,
        service_areas=v.service_areas or [], verified=v.verified,
    )


async def list_vendors(db: AsyncSession, category: Optional[str] = None):
    stmt = select(Vendor).order_by(Vendor.business_name)
    if category and category != "All":
        stmt = stmt.where(Vendor.category == category)
    rows = (await db.execute(stmt)).scalars().all()
    return [_to_out(v) for v in rows]


async def apply(db: AsyncSession, user_id: uuid.UUID, payload: ApplicationIn):
    row = VendorApplication(user_id=user_id, **payload.model_dump())
    db.add(row)
    await db.commit()
    return row


async def send_enquiry(db: AsyncSession, vendor_id: uuid.UUID, payload: EnquiryIn):
    row = VendorEnquiry(vendor_id=vendor_id, **payload.model_dump())
    db.add(row)
    await db.commit()
    return row