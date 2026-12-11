import secrets
import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.profile.event_owner.enums import PayoutStatus, SponsorshipStatus
from app.profile.event_owner.models import (
    AffiliateLink, ArtistProfile, CreatorCheckIn, CreatorSettings, Livestream,
    PayoutRequest, SponsorshipRequest,
)
from app.profile.event_owner.schemas import ArtistIn, PayoutIn, SponsorIn, StreamIn
from app.events.enums import PaymentStatus
from app.events.models import CreatorEvent, Transaction


async def get_settings(db: AsyncSession, user_id: uuid.UUID) -> CreatorSettings | None:
    return await db.scalar(
        select(CreatorSettings).where(CreatorSettings.user_id == user_id)
    )


async def save_settings(db: AsyncSession, user_id: uuid.UUID, payload) -> CreatorSettings:
    row = await get_settings(db, user_id)
    if row is None:
        row = CreatorSettings(user_id=user_id)
        db.add(row)
    row.public_creator_profile = payload.public_creator_profile
    row.email_notifications = payload.email_notifications
    row.automatic_payouts = payload.automatic_payouts
    await db.commit()
    return row


async def list_payouts(db: AsyncSession, user_id: uuid.UUID):
    stmt = (
        select(PayoutRequest).where(PayoutRequest.user_id == user_id)
        .order_by(PayoutRequest.created_at.desc())
    )
    return (await db.execute(stmt)).scalars().all()


async def request_payout(db: AsyncSession, user_id: uuid.UUID, payload: PayoutIn):
    row = PayoutRequest(
        user_id=user_id, amount=Decimal(str(payload.amount)),
        bank_name=payload.bank_name, account_number=payload.account_number,
        account_name=payload.account_name, status=PayoutStatus.PENDING,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def check_in(
    db: AsyncSession, user_id: uuid.UUID, booking_code: str
):
    code = booking_code.strip().upper()
    txn = await db.scalar(
        select(Transaction).where(
            func.upper(Transaction.booking_reference) == code,
            Transaction.payment_status == PaymentStatus.SUCCESSFUL,
        )
    )
    if txn is None:
        return False, "Ticket not found for one of your paid events", None
    event = await db.get(CreatorEvent, txn.event_id) if txn.event_id else None
    if event is None or event.user_id != user_id:
        return False, "Ticket not found for one of your paid events", None
    existing = await db.scalar(
        select(CreatorCheckIn).where(
            CreatorCheckIn.user_id == user_id,
            func.upper(CreatorCheckIn.booking_code) == code,
        )
    )
    if existing is not None:
        return False, "This ticket has already been checked in", txn
    db.add(CreatorCheckIn(
        user_id=user_id, booking_code=code, event_title=txn.event_title,
    ))
    await db.commit()
    return True, "Ticket checked in successfully", txn


async def get_artist(db: AsyncSession, user_id: uuid.UUID):
    return await db.scalar(
        select(ArtistProfile).where(ArtistProfile.user_id == user_id)
    )


async def save_artist(db: AsyncSession, user_id: uuid.UUID, payload: ArtistIn):
    row = await get_artist(db, user_id)
    if row is None:
        row = ArtistProfile(user_id=user_id, **payload.model_dump())
        db.add(row)
    else:
        for k, v in payload.model_dump().items():
            setattr(row, k, v)
    await db.commit()
    return row


async def list_streams(db: AsyncSession, user_id: uuid.UUID):
    stmt = (
        select(Livestream).where(Livestream.user_id == user_id)
        .order_by(Livestream.created_at.desc())
    )
    return (await db.execute(stmt)).scalars().all()


async def add_stream(db: AsyncSession, user_id: uuid.UUID, payload: StreamIn):
    row = Livestream(user_id=user_id, **payload.model_dump())
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def delete_stream(db: AsyncSession, user_id: uuid.UUID, stream_id: str):
    try:
        uid = uuid.UUID(stream_id)
    except ValueError:
        return False
    row = await db.get(Livestream, uid)
    if row is None or row.user_id != user_id:
        return False
    await db.delete(row)
    await db.commit()
    return True


async def list_sponsorships(db: AsyncSession, user_id: uuid.UUID):
    stmt = (
        select(SponsorshipRequest).where(SponsorshipRequest.user_id == user_id)
        .order_by(SponsorshipRequest.created_at.desc())
    )
    return (await db.execute(stmt)).scalars().all()


async def create_sponsorship(
    db: AsyncSession, user_id: uuid.UUID, payload: SponsorIn
):
    if payload.placement not in ("Homepage Banner", "Push Notification"):
        raise ValueError("Invalid placement")
    amount = Decimal("20000") if payload.placement == "Homepage Banner" else Decimal("50000")
    row = SponsorshipRequest(
        user_id=user_id, placement=payload.placement, amount=amount,
        artwork_name=payload.artwork_name, event_title=payload.event_title,
        status=SponsorshipStatus.PENDING,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def list_affiliate(db: AsyncSession, user_id: uuid.UUID):
    stmt = (
        select(AffiliateLink).where(AffiliateLink.user_id == user_id)
        .order_by(AffiliateLink.created_at.desc())
    )
    return (await db.execute(stmt)).scalars().all()


async def create_affiliate(
    db: AsyncSession, user_id: uuid.UUID, name: str
):
    slug = name.lower().replace(" ", "-").replace("/", "-").replace("_", "-")
    ref = f"{slug}-{secrets.token_hex(4)}"[:80]
    row = AffiliateLink(user_id=user_id, name=name, ref_code=ref)
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row