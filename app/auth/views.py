"""Auth JSON endpoints — /api/auth/*"""
from __future__ import annotations

from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.security import HTTPBearer

from app.auth import services
from app.auth.schemas import (
    ForgotPasswordIn,
    LoginIn,
    RegisterIn,
    ResetPasswordIn,
    TokenOut,
)
from app.profile.schemas import UserOut
from core.deps import DB, CurrentUser

router = APIRouter(prefix="/api/auth", tags=["auth"])
bearer = HTTPBearer(auto_error=False)


@router.post("/register", response_model=TokenOut, status_code=201)
async def register_api(payload: RegisterIn, db: DB) -> TokenOut:
    from app.profile.services import get_by_email
    if await get_by_email(db, str(payload.email)):
        raise HTTPException(409, "Email already registered")

    user = await services.register(db, payload)
    token, expires = services.create_token(user.id, user.role.value)

    return TokenOut(
        access_token=token,
        expires_in=expires,
        user=UserOut.from_profile(user),
    )


@router.post("/login", response_model=TokenOut)
async def login_api(payload: LoginIn, db: DB) -> TokenOut:
    try:
        user, token, expires = await services.authenticate(
            db, str(payload.email), payload.password
        )
    except services.AuthError as exc:
        status_code = (
            status.HTTP_403_FORBIDDEN
            if exc.code == "account_inactive"
            else status.HTTP_401_UNAUTHORIZED
        )
        raise HTTPException(status_code, str(exc))

    return TokenOut(
        access_token=token,
        expires_in=expires,
        user=UserOut.from_profile(user),
    )


@router.get("/me", response_model=UserOut)
async def me_api(user: CurrentUser) -> UserOut:
    return UserOut.from_profile(user)


@router.post("/forgot-password", status_code=202)
async def forgot_password_api(
    payload: ForgotPasswordIn, request: Request, db: DB
):
    raw = await services.issue_reset_token(db, str(payload.email))
    if raw:
        base = str(request.base_url).rstrip("/")
        link = f"{base}/reset-password?token={quote(raw)}"
        services.send_reset_email(str(payload.email), link)
    # Always 202 — no email enumeration
    return {"ok": True, "message": "If an account exists, a reset link was sent."}


@router.post("/reset-password", status_code=200)
async def reset_password_api(payload: ResetPasswordIn, db: DB):
    ok = await services.reset_password(db, payload.token, payload.password)
    if not ok:
        raise HTTPException(400, "Invalid or expired reset token")
    return {"ok": True}