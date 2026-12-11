from fastapi import HTTPException

from core.deps import DB, CurrentUser, PlannerUser
from app.profile.event_owner import services
from app.profile.event_owner.schemas import (
    AffiliateIn, AffiliateOut, ArtistIn, CheckInIn, CheckInOut,
    PayoutIn, PayoutOut, SettingsIn, SponsorIn, SponsorOut,
    StreamIn, StreamOut,
)


# ── Settings ─────────────────────────────────────────────────
async def get_settings(user: CurrentUser, db: DB) -> SettingsIn:
    row = await services.get_settings(db, user.id)
    if row is None:
        return SettingsIn()
    return SettingsIn(
        public_creator_profile=row.public_creator_profile,
        email_notifications=row.email_notifications,
        automatic_payouts=row.automatic_payouts,
    )


async def save_settings(payload: SettingsIn, user: CurrentUser, db: DB) -> SettingsIn:
    await services.save_settings(db, user.id, payload)
    return payload


# ── Payouts ──────────────────────────────────────────────────
async def list_payouts(user: CurrentUser, db: DB) -> list[PayoutOut]:
    rows = await services.list_payouts(db, user.id)
    return [
        PayoutOut(
            id=str(r.id), amount=float(r.amount), bank_name=r.bank_name,
            account_number=r.account_number, account_name=r.account_name,
            status=r.status.value, created_at=r.created_at.isoformat(),
        )
        for r in rows
    ]


async def request_payout(payload: PayoutIn, user: CurrentUser, db: DB) -> PayoutOut:
    row = await services.request_payout(db, user.id, payload)
    return PayoutOut(
        id=str(row.id), amount=float(row.amount), bank_name=row.bank_name,
        account_number=row.account_number, account_name=row.account_name,
        status=row.status.value, created_at=row.created_at.isoformat(),
    )


# ── Check-in ─────────────────────────────────────────────────
async def check_in(payload: CheckInIn, user: PlannerUser, db: DB) -> CheckInOut:
    success, message, txn = await services.check_in(db, user.id, payload.booking_code)
    return CheckInOut(
        success=success, message=message,
        booking_reference=txn.booking_reference if txn else None,
        event_title=txn.event_title if txn else None,
        quantity=txn.quantity if txn else None,
    )


async def checkin_count(user: CurrentUser, db: DB) -> dict:
    from sqlalchemy import func, select
    from creator.models import CreatorCheckIn
    n = await db.scalar(
        select(func.count()).select_from(CreatorCheckIn)
        .where(CreatorCheckIn.user_id == user.id)
    )
    return {"count": int(n or 0)}


# ── Artist ───────────────────────────────────────────────────
async def get_artist(user: CurrentUser, db: DB) -> ArtistIn:
    row = await services.get_artist(db, user.id)
    if row is None:
        return ArtistIn(stage_name="", genre="", city="Port Harcourt")
    return ArtistIn(
        stage_name=row.stage_name, genre=row.genre, city=row.city,
        bio=row.bio, instagram=row.instagram, website=row.website,
    )


async def save_artist(payload: ArtistIn, user: CurrentUser, db: DB) -> ArtistIn:
    await services.save_artist(db, user.id, payload)
    return payload


# ── Livestreams ──────────────────────────────────────────────
async def list_streams(user: CurrentUser, db: DB) -> list[StreamOut]:
    rows = await services.list_streams(db, user.id)
    return [
        StreamOut(
            id=str(r.id), title=r.title, stream_link=r.stream_link,
            start_time=r.start_time, status=r.status.value,
        )
        for r in rows
    ]


async def add_stream(payload: StreamIn, user: CurrentUser, db: DB) -> StreamOut:
    row = await services.add_stream(db, user.id, payload)
    return StreamOut(
        id=str(row.id), title=row.title, stream_link=row.stream_link,
        start_time=row.start_time, status=row.status.value,
    )


async def delete_stream(stream_id: str, user: CurrentUser, db: DB) -> None:
    ok = await services.delete_stream(db, user.id, stream_id)
    if not ok:
        raise HTTPException(404, "Stream not found")


# ── Sponsorships ─────────────────────────────────────────────
async def list_sponsorships(user: CurrentUser, db: DB) -> list[SponsorOut]:
    rows = await services.list_sponsorships(db, user.id)
    return [
        SponsorOut(
            id=str(r.id), placement=r.placement, amount=float(r.amount),
            artwork_name=r.artwork_name, event_title=r.event_title,
            status=r.status.value,
        )
        for r in rows
    ]


async def create_sponsorship(payload: SponsorIn, user: CurrentUser, db: DB) -> SponsorOut:
    try:
        row = await services.create_sponsorship(db, user.id, payload)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return SponsorOut(
        id=str(row.id), placement=row.placement, amount=float(row.amount),
        artwork_name=row.artwork_name, event_title=row.event_title,
        status=row.status.value,
    )


# ── Affiliate ────────────────────────────────────────────────
async def list_affiliate(user: CurrentUser, db: DB) -> list[AffiliateOut]:
    rows = await services.list_affiliate(db, user.id)
    return [
        AffiliateOut(
            id=str(r.id), name=r.name, ref_code=r.ref_code, visits=r.visits,
        )
        for r in rows
    ]


async def create_affiliate(payload: AffiliateIn, user: CurrentUser, db: DB) -> AffiliateOut:
    row = await services.create_affiliate(db, user.id, payload.name)
    return AffiliateOut(
        id=str(row.id), name=row.name, ref_code=row.ref_code, visits=row.visits,
    )