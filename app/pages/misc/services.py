import uuid

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.events.enums import EventStatus, PaymentStatus
from app.events.models import CreatorEvent, Transaction
from app.pages.misc.enums import SafetyStatus
from app.pages.misc.models import PlatformSettings, SafetyReport, UserNotification
from app.profile.enums import AccountStatus, UserRole
from app.profile.models import Profile


# ── Notifications ────────────────────────────────────────────
async def list_notifications(db: AsyncSession, user_id: uuid.UUID):
    stmt = (
        select(UserNotification).where(UserNotification.user_id == user_id)
        .order_by(UserNotification.created_at.desc())
    )
    return (await db.execute(stmt)).scalars().all()


async def mark_read(db: AsyncSession, user_id: uuid.UUID, notif_id: uuid.UUID):
    row = await db.get(UserNotification, notif_id)
    if row is None or row.user_id != user_id:
        return False
    row.is_read = True
    await db.commit()
    return True


async def mark_all_read(db: AsyncSession, user_id: uuid.UUID):
    await db.execute(
        update(UserNotification)
        .where(UserNotification.user_id == user_id, UserNotification.is_read == False)  # noqa: E712
        .values(is_read=True)
    )
    await db.commit()


# ── Safety reports ───────────────────────────────────────────
async def list_reports(db: AsyncSession, user_id: uuid.UUID):
    stmt = (
        select(SafetyReport).where(SafetyReport.user_id == user_id)
        .order_by(SafetyReport.created_at.desc())
    )
    return (await db.execute(stmt)).scalars().all()


async def create_report(db: AsyncSession, user_id: uuid.UUID, payload):
    row = SafetyReport(
        user_id=user_id, status=SafetyStatus.NEW, **payload.model_dump(),
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


# ── Admin stats ──────────────────────────────────────────────
async def overview_stats(db: AsyncSession):
    planners = await db.scalar(
        select(func.count()).select_from(Profile).where(Profile.role == UserRole.PLANNER)
    )
    centers = await db.scalar(
        select(func.count()).select_from(Profile).where(Profile.role == UserRole.EVENT_CENTER)
    )
    total_events = await db.scalar(select(func.count()).select_from(CreatorEvent))
    published = await db.scalar(
        select(func.count()).select_from(CreatorEvent)
        .where(CreatorEvent.status == EventStatus.PUBLISHED)
    )
    pending = await db.scalar(
        select(func.count()).select_from(CreatorEvent)
        .where(CreatorEvent.status == EventStatus.PENDING)
    )
    sold = await db.scalar(
        select(func.coalesce(func.sum(Transaction.quantity), 0))
        .where(Transaction.payment_status == PaymentStatus.SUCCESSFUL)
    )
    revenue = await db.scalar(
        select(func.coalesce(func.sum(Transaction.total_paid), 0))
        .where(Transaction.payment_status == PaymentStatus.SUCCESSFUL)
    )
    commission = await db.scalar(
        select(func.coalesce(func.sum(Transaction.commission_amount), 0))
        .where(Transaction.payment_status == PaymentStatus.SUCCESSFUL)
    )
    return dict(
        total_planners=int(planners or 0),
        total_centers=int(centers or 0),
        total_events=int(total_events or 0),
        published_events=int(published or 0),
        pending_events=int(pending or 0),
        total_tickets_sold=int(sold or 0),
        total_revenue=float(revenue or 0),
        total_commission=float(commission or 0),
    )


async def set_user_status(db: AsyncSession, user_id: uuid.UUID, status: str):
    user = await db.get(Profile, user_id)
    if user is None:
        return False
    try:
        user.account_status = AccountStatus(status)
    except ValueError:
        return False
    await db.commit()
    return True


async def set_user_role(db: AsyncSession, user_id: uuid.UUID, role: str):
    user = await db.get(Profile, user_id)
    if user is None:
        return False
    try:
        user.role = UserRole(role)
    except ValueError:
        return False
    await db.commit()
    return True


async def set_event_status(db: AsyncSession, event_id: uuid.UUID, status: str):
    e = await db.get(CreatorEvent, event_id)
    if e is None:
        return False
    try:
        e.status = EventStatus(status)
    except ValueError:
        return False
    await db.commit()
    return True


async def set_commission(db: AsyncSession, percentage: float):
    if not 0 <= percentage <= 100:
        return False
    s = await db.get(PlatformSettings, 1)
    if s is None:
        s = PlatformSettings(id=1)
        db.add(s)
    s.commission_percentage = percentage
    await db.commit()
    return True