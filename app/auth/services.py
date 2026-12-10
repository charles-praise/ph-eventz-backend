"""Auth business logic — registration, authentication, password reset, verification."""
from __future__ import annotations

import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import resend
from fastapi.concurrency import run_in_threadpool
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import EmailVerificationToken, PasswordResetToken
from app.auth.schemas import RegisterIn
from app.profile.enums import AccountStatus
from app.profile.models import Profile
from app.profile.services import create_user, get_by_email
from core.security import create_token, hash_password, verify_password
from core.config import settings

BASE_DIR = Path(__file__).resolve().parent.parent.parent
_email_templates = Jinja2Templates(directory=BASE_DIR / "web" / "templates")


# ═══════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════

def _hash_token(raw: str) -> str:
    """Hash a raw token string using SHA-256."""
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


# ═══════════════════════════════════════════════════════════════
# REGISTRATION
# ═══════════════════════════════════════════════════════════════

async def register(db: AsyncSession, payload: RegisterIn) -> Profile:
    """Create a new account. Visitors are active immediately; other roles
    start pending (admin approval required)."""
    return await create_user(
        db,
        email=str(payload.email),
        password=payload.password,
        display_name=payload.display_name,
        phone=payload.phone,
        role=payload.role,
    )


# ═══════════════════════════════════════════════════════════════
# AUTHENTICATION (LOGIN)
# ═══════════════════════════════════════════════════════════════

class AuthError(Exception):
    """Raised when authentication fails. `code` is a machine-readable reason."""
    def __init__(self, message: str, code: str = "invalid_credentials"):
        super().__init__(message)
        self.code = code


async def authenticate(
    db: AsyncSession, email: str, password: str
) -> tuple[Profile, str, int]:
    """Verify credentials and return (user, access_token, expires_in_seconds)."""
    user = await get_by_email(db, email)
    if user is None or not verify_password(password, user.hashed_password):
        raise AuthError("Invalid email or password", "invalid_credentials")
    
    
    token, expires = create_token(user.id, user.role.value)
    return user, token, expires


# ═══════════════════════════════════════════════════════════════
# PASSWORD RESET
# ═══════════════════════════════════════════════════════════════

async def issue_reset_token(db: AsyncSession, email: str) -> Optional[str]:
    """Generate a single-use reset token. Returns raw token or None if user doesn't exist."""
    user = await get_by_email(db, email)
    if user is None:
        return None

    # Invalidate any previous unused tokens for this user
    await db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=datetime.now(timezone.utc))
    )

    raw = secrets.token_urlsafe(32)
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=_hash_token(raw),
            expires_at=PasswordResetToken.default_expiry(),
        )
    )
    await db.commit()
    return raw


async def consume_reset_token(db: AsyncSession, raw_token: str) -> bool:
    """Validate and single-use-consume a reset token. Returns True if valid."""
    h = _hash_token(raw_token)
    row = await db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == h))
    
    if row is None or not row.is_valid:
        return False
        
    row.used_at = datetime.now(timezone.utc)
    await db.commit()
    return True


async def reset_password(db: AsyncSession, raw_token: str, new_password: str) -> bool:
    """Consume the token and update the user's password atomically."""
    h = _hash_token(raw_token)
    row = await db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == h))
    
    if row is None or not row.is_valid:
        return False

    user = await db.get(Profile, row.user_id)
    if user is None:
        return False

    user.hashed_password = hash_password(new_password)
    row.used_at = datetime.now(timezone.utc)
    await db.commit()
    return True


# ═══════════════════════════════════════════════════════════════
# EMAIL VERIFICATION
# ═══════════════════════════════════════════════════════════════

VERIFICATION_EXPIRY_HOURS = 24


async def issue_verification_token(db: AsyncSession, user: Profile) -> str:
    """Generate a single-use 24-hour verification token. Returns the raw token."""
    # Invalidate previous unused tokens
    await db.execute(
        update(EmailVerificationToken)
        .where(
            EmailVerificationToken.user_id == user.id,
            EmailVerificationToken.used_at.is_(None),
        )
        .values(used_at=datetime.now(timezone.utc))
    )

    raw = secrets.token_urlsafe(32)
    db.add(
        EmailVerificationToken(
            user_id=user.id,
            token_hash=_hash_token(raw),
            expires_at=datetime.now(timezone.utc) + timedelta(hours=VERIFICATION_EXPIRY_HOURS),
        )
    )
    await db.commit()
    return raw


async def verify_email_token(db: AsyncSession, raw_token: str) -> tuple[bool, str]:
    """Consume a verification token and mark the user's email as verified."""
    h = _hash_token(raw_token)
    row = await db.scalar(select(EmailVerificationToken).where(EmailVerificationToken.token_hash == h))
    
    if row is None:
        return False, "This verification link is invalid."
    if row.used_at is not None:
        return False, "This verification link has already been used."
    if row.expires_at <= datetime.now(timezone.utc):
        return False, "This verification link has expired."

    user = await db.get(Profile, row.user_id)
    if user is None:
        return False, "Account not found."

    user.email_verified = True
    user.account_status = AccountStatus.ACTIVE
    user.email_verified_at = datetime.now(timezone.utc)
    row.used_at = datetime.now(timezone.utc)
    await db.commit()
    return True, "Email verified."


# ═══════════════════════════════════════════════════════════════
# EMAIL DELIVERY (RESEND)
# ═══════════════════════════════════════════════════════════════

def _send_resend_email(to_email: str, subject: str, html_body: str) -> None:
    """Synchronous helper to send email via Resend (run in threadpool)."""
    if not settings.RESEND_API_KEY:
        print(f"WARNING: RESEND_API_KEY not set. Would have sent '{subject}' to {to_email}")
        return

    try:
        resend.Emails.send({
            "from": settings.EMAIL_FROM,
            "to": [to_email],
            "subject": subject,
            "html": html_body,
        })
    except Exception as exc:
        print(f"ERROR sending email to {to_email}: {exc}")


async def send_reset_email(email: str, reset_link: str) -> None:
    """Send the password reset email using Resend."""
    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; background-color: #faf7ee; border-radius: 8px;">
        <h2 style="color: #0a2e22;">Password Reset</h2>
        <p style="color: #333; line-height: 1.6;">
            We received a request to reset your password for your PH EVENTZ account.
            Click the button below to choose a new password. This link expires in 15 minutes.
        </p>
        <div style="text-align: center; margin: 30px 0;">
            <a href="{reset_link}" style="background-color: #d9b569; color: #070b24; padding: 12px 24px; text-decoration: none; border-radius: 4px; font-weight: bold;">
                Reset Password
            </a>
        </div>
        <p style="color: #777; font-size: 12px;">
            If you didn't request this, you can safely ignore this email.
        </p>
    </div>
    """
    await run_in_threadpool(_send_resend_email, email, "Reset your PH EVENTZ password", html_body)


async def send_verification_email(email: str, display_name: str, verify_url: str) -> None:
    """Render and send the verification email using Resend."""
    template = _email_templates.env.get_template("pages/verify_email.html")
    html_body = template.render(
        display_name=display_name,
        email=email,
        verify_url=verify_url,
        expiry_hours=VERIFICATION_EXPIRY_HOURS,
    )
    await run_in_threadpool(_send_resend_email, email, "Verify your PH EVENTZ account", html_body)