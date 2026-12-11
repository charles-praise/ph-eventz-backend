"""Auth HTML pages — server-rendered forms + POST redirect handlers."""
from __future__ import annotations

from pathlib import Path
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import services
from core.config import settings
from core.deps import TEMPLATE, BASE_DIR
from app.auth.schemas import RegisterIn
from app.profile.enums import AccountStatus, UserRole
from app.profile.services import get_by_email
from core.db import get_db
from core.deps import TEMPLATE


router = APIRouter(tags=["auth-pages"])


def _ctx(request: Request, page: str, **extra):
    return {"request": request, "page": page, **extra}


# ── Login ─────────────────────────────────────────────────────
@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, error: str = "", message: str = ""):
    return TEMPLATE.TemplateResponse(
        request=request, name="pages/login.html",
        context=_ctx(request, "login", error=error, message=message),
    )


@router.post("/login")
async def login_submit(
    request: Request,
    email: Annotated[str, Form()],
    password: Annotated[str, Form()],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    try:
        user, token, expires = await services.authenticate(db, email, password)
    except services.AuthError as exc:
        return RedirectResponse(
            url=f"/login?error={quote(str(exc))}", status_code=303
        )
        
    if request.state.user:
        return  RedirectResponse(url="/profile", status_code=303)

    if user.account_status == AccountStatus.ACTIVE:
        response = RedirectResponse(url="/profile", status_code=303)
        response.set_cookie(
            "access_token",
            token,
            max_age=expires,
            httponly=True,
            samesite="lax",
            secure=settings.HTTPS_ONLY,
        )
        return response
    
    raw = await services.issue_verification_token(db, user)
    base = str(request.base_url).rstrip("/")
    verify_url = f"{base}/verify-email?token={quote(raw)}"
    await services.send_verification_email(user.email,user.display_name,verify_url)
    
    return RedirectResponse(
        url=f"/verify-email-sent?email={quote(email)}", 
        status_code=303
    )


# ── Register ──────────────────────────────────────────────────
@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request, error: str = ""):
    return TEMPLATE.TemplateResponse(
        request=request, name="pages/register.html",
        context=_ctx(request, "register", error=error),
    )


@router.post("/register")
async def register_submit(
    request: Request,
    email: Annotated[str, Form()],
    password: Annotated[str, Form()],
    display_name: Annotated[str, Form()] = "",
    role: Annotated[str, Form()] = "visitor",
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    if await get_by_email(db, email):
        return RedirectResponse(
            url=f"/register?error={quote('Email is already registered.')}",
            status_code=303,
        )

    try:
        parsed_role = UserRole(role)
    except ValueError:
        parsed_role = UserRole.VISITOR
        
    if request.state.user:
        return RedirectResponse(url="/profile", status_code=303)

    payload = RegisterIn(
        email=email, password=password,
        display_name=display_name, role=parsed_role,
    )
    
    user = await services.register(db, payload)

    raw = await services.issue_verification_token(db, user)
    base = str(request.base_url).rstrip("/")
    verify_url = f"{base}/verify-email?token={quote(raw)}"
    await services.send_verification_email(user.email,user.display_name,verify_url)

    if user.account_status == AccountStatus.ACTIVE:
        token, expires = services.create_token(user.id, user.role.value)
        response = RedirectResponse(url="/profile", status_code=303)
        response.set_cookie(
            "access_token", token,
            max_age=expires, httponly=settings.ENV, samesite="lax", secure=settings.HTTPS_ONLY,
        )
        return response
    
    return RedirectResponse(
        url=f"/verify-email-sent?email={quote(email)}", 
        status_code=303
    )

# ── Forgot password ───────────────────────────────────────────
@router.get("/forgot-password", response_class=HTMLResponse)
async def forgot_password_page(request: Request, message: str = ""):
    return TEMPLATE.TemplateResponse(
        request=request, name="pages/forgot_password.html",
        context=_ctx(request, "forgot-password", message=message),
    )


@router.post("/forgot-password")
async def forgot_password_submit(
    request: Request,
    email: Annotated[str, Form()],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    raw = await services.issue_reset_token(db, email)
    if raw:
        base = str(request.base_url).rstrip("/")
        link = f"{base}/reset-password?token={quote(raw)}"
        services.send_reset_email(email, link)

    generic = (
        "If an account exists for that email, we've sent a reset link."
    )
    return RedirectResponse(
        url=f"/forgot-password?message={quote(generic)}", status_code=303
    )


# ── Reset password ────────────────────────────────────────────
@router.get("/reset-password", response_class=HTMLResponse)
async def reset_password_page(
    request: Request, token: str = "", error: str = ""
):
    return TEMPLATE.TemplateResponse(
        request=request, name="pages/reset_password.html",
        context=_ctx(request, "reset-password", token=token, error=error),
    )


@router.post("/reset-password")
async def reset_password_submit(
    token: Annotated[str, Form()],
    password: Annotated[str, Form()],
    confirm: Annotated[str, Form()],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if password != confirm:
        return RedirectResponse(
            url=f"/reset-password?token={quote(token)}&error={quote('Passwords do not match')}",
            status_code=303,
        )

    ok = await services.reset_password(db, token, password)
    if not ok:
        return RedirectResponse(
            url=f"/reset-password?token={quote(token)}&error={quote('Reset link is invalid or expired. Request a new one.')}",
            status_code=303,
        )

    msg = "Password updated. You can now sign in."
    return RedirectResponse(url=f"/login?message={quote(msg)}", status_code=303)


# ── Logout ────────────────────────────────────────────────────
@router.post("/logout")
async def logout_submit():
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("access_token", samesite="lax")
    return response


from fastapi import Form, Query
from fastapi.responses import RedirectResponse
from urllib.parse import quote


# ── Verify email (page + handler) ───────────────────────────
@router.get("/verify-email", response_class=HTMLResponse)
async def verify_email_page(
    request: Request,
    token: str = Query("", alias="token"),
    db: Annotated[AsyncSession, Depends(get_db)] = None,  # type: ignore
):
    if not token:
        return TEMPLATE.TemplateResponse(
            request=request, name="pages/email_verify_failed.html",
            context=_ctx(
                request, "verify-failed",
                message="No verification token was provided.",
            ),
        )

    success, reason = await services.verify_email_token(db, token)

    if success:
        return TEMPLATE.TemplateResponse(
            request=request, name="pages/email_verified.html",
            context=_ctx(request, "email-verified"),
        )

    return TEMPLATE.TemplateResponse(
        request=request, name="pages/email_verify_failed.html",
        context=_ctx(request, "verify-failed", message=reason),
    )


# ── Resend verification ─────────────────────────────────────
@router.post("/resend-verification")
async def resend_verification(
    request: Request,
    email: Annotated[str, Form()],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    from app.profile.services import get_by_email
    user = await get_by_email(db, email)

    # Always respond the same — no account enumeration
    generic = (
        "If an unverified account exists for that email, "
        "we've sent a fresh verification link."
    )

    if user is not None and not user.email_verified:
        raw = await services.issue_verification_token(db, user)
        base = str(request.base_url).rstrip("/")
        verify_url = f"{base}/verify-email?token={quote(raw)}"
        html_body = services.render_verification_email(
            display_name=user.display_name,
            email=user.email,
            verify_url=verify_url,
        )
        services.send_verification_email(user.email, html_body)

    return RedirectResponse(
        url=f"/verify-email?token=invalid&resent=1",  # lands on failed page with context
        status_code=303,
    )
    
    

@router.get("/verify-email-sent", response_class=HTMLResponse)
async def verification_sent_page(request: Request, email: str = ""):
    return TEMPLATE.TemplateResponse(
        request=request,
        name="pages/email_verification_sent.html",
        context={"request": request, "page": "verify-sent", "email": email},
    )