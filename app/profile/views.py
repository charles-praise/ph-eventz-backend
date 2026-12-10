from fastapi import HTTPException

from app.profile.schemas import LoginIn, RegisterIn, TokenOut, UserOut
from app.profile.services import get_by_email
from app.profile.services import register as register_service
from core.deps import DB, CurrentUser
from core.security import create_token, verify_password


async def register(payload: RegisterIn, db: DB) -> TokenOut:
    if await get_by_email(db, str(payload.email)):
        raise HTTPException(409, "Email already registered")
    user = await register_service(db, payload)
    token, expires = create_token(user.id, user.role.value)
    return TokenOut(
        access_token=token, expires_in=expires,
        user=UserOut.from_profile(user),
    )


async def login(payload: LoginIn, db: DB) -> TokenOut:
    user = await get_by_email(db, str(payload.email))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(401, "Incorrect email or password")
    if not user.is_active:
        raise HTTPException(403, f"Account is {user.account_status.value}")
    token, expires = create_token(user.id, user.role.value)
    return TokenOut(
        access_token=token, expires_in=expires,
        user=UserOut.from_profile(user),
    )


async def me(user: CurrentUser) -> UserOut:
    return UserOut.from_profile(user)