import uuid

from fastapi import HTTPException

from core.deps import DB, AdminUser, CurrentUser
from app.pages.misc import services
from app.pages.misc.schemas import (
    CommissionIn, NotifOut, SafetyIn, SafetyOut, StatsOut, StatusIn,
)


async def list_notifications(user: CurrentUser, db: DB) -> list[NotifOut]:
    rows = await services.list_notifications(db, user.id)
    return [
        NotifOut(
            id=str(r.id), title=r.title, body=r.body,
            notification_type=r.notification_type.value,
            is_read=r.is_read, created_at=r.created_at.isoformat(),
        )
        for r in rows
    ]


async def mark_read(notif_id: str, user: CurrentUser, db: DB) -> dict:
    try:
        nid = uuid.UUID(notif_id)
    except ValueError:
        raise HTTPException(404)
    ok = await services.mark_read(db, user.id, nid)
    if not ok:
        raise HTTPException(404)
    return {"ok": True}


async def mark_all_read(user: CurrentUser, db: DB) -> dict:
    await services.mark_all_read(db, user.id)
    return {"ok": True}


async def list_reports(user: CurrentUser, db: DB) -> list[SafetyOut]:
    rows = await services.list_reports(db, user.id)
    return [
        SafetyOut(
            id=str(r.id), report_type=r.report_type, target=r.target,
            reason=r.reason, details=r.details,
            status=r.status.value, created_at=r.created_at.isoformat(),
        )
        for r in rows
    ]


async def create_report(payload: SafetyIn, user: CurrentUser, db: DB) -> SafetyOut:
    row = await services.create_report(db, user.id, payload)
    return SafetyOut(
        id=str(row.id), report_type=row.report_type, target=row.target,
        reason=row.reason, details=row.details,
        status=row.status.value, created_at=row.created_at.isoformat(),
    )


# ── Admin ────────────────────────────────────────────────────
async def stats(admin: AdminUser, db: DB) -> StatsOut:
    data = await services.overview_stats(db)
    return StatsOut(**data)


async def set_user_status(user_id: str, payload: StatusIn, admin: AdminUser, db: DB):
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(404)
    ok = await services.set_user_status(db, uid, payload.status)
    if not ok:
        raise HTTPException(400, "Invalid status")
    return {"ok": True}


async def set_user_role(user_id: str, payload: StatusIn, admin: AdminUser, db: DB):
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(404)
    ok = await services.set_user_role(db, uid, payload.status)
    if not ok:
        raise HTTPException(400, "Invalid role")
    return {"ok": True}


async def set_event_status(event_id: str, payload: StatusIn, admin: AdminUser, db: DB):
    try:
        eid = uuid.UUID(event_id)
    except ValueError:
        raise HTTPException(404)
    ok = await services.set_event_status(db, eid, payload.status)
    if not ok:
        raise HTTPException(400, "Invalid status")
    return {"ok": True}


async def set_commission(payload: CommissionIn, admin: AdminUser, db: DB):
    ok = await services.set_commission(db, payload.percentage)
    if not ok:
        raise HTTPException(400, "Commission must be 0–100")
    return {"ok": True}