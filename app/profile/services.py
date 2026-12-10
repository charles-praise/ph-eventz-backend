"""User data access — no password hashing here (that's auth's job)."""
from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.profile.enums import AccountStatus, UserRole
from app.profile.models import Profile
from core.security import hash_password


async def get_by_id(db: AsyncSession, user_id: uuid.UUID) -> Profile | None:
    return await db.get(Profile, user_id)


async def get_by_email(db: AsyncSession, email: str) -> Profile | None:
    stmt = select(Profile).where(func.lower(Profile.email) == email.lower())
    return (await db.execute(stmt)).scalar_one_or_none()


async def create_user(
    db: AsyncSession,
    *,
    email: str,
    password: str,
    display_name: str = "",
    phone: str = "",
    role: UserRole = UserRole.VISITOR,
) -> Profile:

    account_status = (
        AccountStatus.ACTIVE
        if role == UserRole.VISITOR
        else AccountStatus.PENDING
    )
    user = Profile(
        email=email,
        display_name=display_name,
        phone=phone,
        role=role,
        account_status=account_status,
        hashed_password=hash_password(password),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def update_profile(
    db: AsyncSession,
    user: Profile,
    *,
    display_name: str | None = None,
    phone: str | None = None,
    bio: str | None = None,
) -> Profile:
    if display_name is not None:
        user.display_name = display_name
    if phone is not None:
        user.phone = phone
    if bio is not None:
        user.bio = bio
    await db.commit()
    await db.refresh(user)
    return user