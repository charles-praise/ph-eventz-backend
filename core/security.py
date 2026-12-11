"""
PH EVENTZ — security: passwords, JWT, and HTTP middleware.

Place at: core/security.py

Requires:  pip install pyjwt bcrypt
           (pyjwt, NOT the package called "jwt"; passlib is no longer needed)

Settings used (add to core/config.py if missing):
    SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, DEBUG (property),
    HTTPS_ONLY, BLOCKED_UA, BOT_BYPASS,
    TRUSTED_PROXIES, RATE_LIMIT_WINDOW, RATE_LIMIT_PUBLIC, RATE_LIMIT_ADMIN
"""
from __future__ import annotations

import json
import logging
import time
from collections import deque
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Any, Callable

import bcrypt
import jwt
from uuid import UUID
from fastapi import Request
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from core.config import settings
from core.exceptions import InvalidTokenError, TokenExpiredError, ValidationFailedError
from core.db import SessionLocal
from app.profile.models import Profile

log = logging.getLogger("pheventz.security")


# ══════════════════════════════════════════════════════════════
# Passwords (bcrypt used directly — passlib is unmaintained and
# crashes with bcrypt >= 4.1 / 5.x)
# ══════════════════════════════════════════════════════════════
BCRYPT_ROUNDS = 12
BCRYPT_MAX_BYTES = 72  # bcrypt ignores (4.x) or rejects (5.x) anything longer

def hash_password(pw: str) -> str:
    raw = pw.encode("utf-8")
    if len(raw) > BCRYPT_MAX_BYTES:
        raise ValidationFailedError(
            "Password is too long (max 72 bytes).", field="password"
        )
    return bcrypt.hashpw(raw, bcrypt.gensalt(rounds=BCRYPT_ROUNDS)).decode("ascii")


@lru_cache(maxsize=1)
def _dummy_hash() -> bytes:
    # Computed once; used so "user not found" takes as long as "wrong password".
    return bcrypt.hashpw(b"pheventz-timing-dummy", bcrypt.gensalt(rounds=BCRYPT_ROUNDS))


def verify_password(pw: str, hashed: str | None) -> bool:
    """Constant-ish time check. Pass hashed=None when the user doesn't exist."""
    raw = pw.encode("utf-8")
    if len(raw) > BCRYPT_MAX_BYTES:
        bcrypt.checkpw(b"x", _dummy_hash())
        return False
    if not hashed:
        bcrypt.checkpw(raw, _dummy_hash())
        return False
    try:
        return bcrypt.checkpw(raw, hashed.encode("ascii"))
    except ValueError:  # malformed hash in the DB
        log.error("Malformed password hash encountered")
        return False


# ══════════════════════════════════════════════════════════════
# JWT
# ══════════════════════════════════════════════════════════════
TOKEN_TYPE_ACCESS = "access"


def create_token(user_id: Any, role: str) -> tuple[str, int]:
    """Returns (token, expires_in_seconds)."""
    minutes = settings.ACCESS_TOKEN_EXPIRE_MINUTES
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,
        "type": TOKEN_TYPE_ACCESS,
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return token, minutes * 60


def decode_token(token: str) -> dict[str, Any]:
    """Decode and validate. Raises TokenExpiredError / InvalidTokenError (401),
    never a raw jwt exception (which would become a 500)."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],  # pinned: blocks alg=none / alg swap
            options={"require": ["exp", "iat", "sub"]},
            leeway=10,
        )
    except jwt.ExpiredSignatureError:
        raise TokenExpiredError() from None
    except jwt.InvalidTokenError:
        raise InvalidTokenError() from None
    if payload.get("type") != TOKEN_TYPE_ACCESS:
        raise InvalidTokenError()
    return payload


# ══════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════
def client_ip(request: Request) -> str:
    """Real client IP. Only trusts X-Forwarded-For when the direct peer is a
    trusted proxy, and reads it right-to-left so a client can't spoof it by
    sending its own X-Forwarded-For header."""
    peer = request.client.host if request.client else "unknown"
    trusted = set(settings.TRUSTED_PROXIES)
    if peer not in trusted:
        return peer
    xff = request.headers.get("x-forwarded-for", "")
    hops = [h.strip() for h in xff.split(",") if h.strip()]
    for hop in reversed(hops):
        if hop not in trusted:
            return hop
    return peer


def _is_api(request: Request) -> bool:
    return request.url.path.startswith("/api")


def _error(request: Request, status: int, code: str, message: str,
           headers: dict[str, str] | None = None) -> Response:
    """Middleware runs outside FastAPI's exception handlers, so we can't raise
    AppError here — build a response in the same shape instead."""
    if _is_api(request):
        return JSONResponse(
            {"success": False, "error": {"code": code, "message": message}},
            status_code=status, headers=headers,
        )
    return PlainTextResponse(message, status_code=status, headers=headers)


# Paths that are cheap and shouldn't count toward limits or bot checks
STATIC_PREFIXES = ("/static/", "/favicon.ico")


# ══════════════════════════════════════════════════════════════
# Bot filter
# ══════════════════════════════════════════════════════════════
class BotFilterMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)
        self.blocked = tuple(ua.lower() for ua in settings.BLOCKED_UA)
        self.bypass = set(settings.BOT_BYPASS)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path
        # Local dev: let curl / python-requests / Postman through
        if settings.DEBUG or path in self.bypass or path.startswith(STATIC_PREFIXES):
            return await call_next(request)

        ua = (request.headers.get("user-agent") or "").lower()
        if not ua or any(bad in ua for bad in self.blocked):
            log.warning("Blocked UA=%r ip=%s path=%s", ua[:80], client_ip(request), path)
            return _error(request, 403, "FORBIDDEN", "Forbidden")
        return await call_next(request)


# ══════════════════════════════════════════════════════════════
# Security headers
# ══════════════════════════════════════════════════════════════
CSP_SITE = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "img-src 'self' data: https:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
)
# Swagger UI (/api/docs) loads its JS/CSS from jsDelivr and an inline script.
CSP_DOCS = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "img-src 'self' data: https://fastapi.tiangolo.com; "
    "frame-ancestors 'none'"
)
NOINDEX_PREFIXES = ("/admin", "/api", "/profile", "/wallet", "/tickets", "/event_owner-dashboard")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        h = response.headers
        path = request.url.path

        h.setdefault("X-Content-Type-Options", "nosniff")
        h.setdefault("X-Frame-Options", "DENY")
        h.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        # The old XSS auditor is removed from browsers and could be abused; "0" is the current advice
        h.setdefault("X-XSS-Protection", "0")
        h.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        h.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        h.setdefault(
            "Content-Security-Policy",
            CSP_DOCS if path.startswith(("/api/docs", "/api/openapi")) else CSP_SITE,
        )
        if settings.HTTPS_ONLY:
            h.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")

        if path.startswith(NOINDEX_PREFIXES):
            h["X-Robots-Tag"] = "noindex, nofollow, noarchive"
        if path.startswith("/api") and "cache-control" not in h:
            h["Cache-Control"] = "no-store"
        return response


# ══════════════════════════════════════════════════════════════
# Rate limiter (in-memory sliding window)
# NOTE: per-process. With several uvicorn workers or servers, each keeps its
# own counts — move to Redis before scaling out.
# ══════════════════════════════════════════════════════════════
class RateLimiterMiddleware(BaseHTTPMiddleware):
    SWEEP_EVERY = 1000  # requests between memory clean-ups

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)
        self.window = settings.RATE_LIMIT_WINDOW
        self.buckets: dict[str, deque[float]] = {}
        self._since_sweep = 0

    def _hit(self, key: str, limit: int, now: float) -> tuple[bool, int, int]:
        """Returns (allowed, remaining, retry_after_seconds)."""
        q = self.buckets.setdefault(key, deque())
        cutoff = now - self.window
        while q and q[0] <= cutoff:
            q.popleft()
        if len(q) >= limit:
            retry = max(1, int(q[0] + self.window - now) + 1)
            return False, 0, retry
        q.append(now)
        return True, limit - len(q), 0

    def _sweep(self, now: float) -> None:
        """Drop idle IPs so the dict doesn't grow forever."""
        cutoff = now - self.window
        stale = [k for k, q in self.buckets.items() if not q or q[-1] <= cutoff]
        for k in stale:
            del self.buckets[k]

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path
        if (path in ("/healthz", "/robots.txt") or path.startswith(STATIC_PREFIXES)
                or request.method == "OPTIONS"):
            return await call_next(request)

        now = time.monotonic()
        self._since_sweep += 1
        if self._since_sweep >= self.SWEEP_EVERY:
            self._since_sweep = 0
            self._sweep(now)

        is_admin = path.startswith("/admin")
        limit = settings.RATE_LIMIT_ADMIN if is_admin else settings.RATE_LIMIT_PUBLIC
        ip = client_ip(request)
        allowed, remaining, retry = self._hit(f"{ip}:{'admin' if is_admin else 'public'}", limit, now)

        if not allowed:
            log.warning("Rate limit hit ip=%s path=%s", ip, path)
            return _error(
                request, 429, "RATE_LIMITED",
                "Too many requests. Please slow down.",
                headers={"Retry-After": str(retry), "X-RateLimit-Limit": str(limit),
                         "X-RateLimit-Remaining": "0"},
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response
    
    
"""Request-scoped middleware for loading the signed-in user."""

class CurrentUserMiddleware(BaseHTTPMiddleware):
    """
    Loads the current user from the access_token cookie (or Bearer header)
    and stores them in `request.state.user`. Sets to None if not signed in.
    """

    async def dispatch(self, request: Request, call_next):
        # Default: not signed in
        request.state.user = None

        # Skip static files — no auth needed, save DB queries
        if request.url.path.startswith("/static"):
            return await call_next(request)

        # Try cookie first (browser), then Bearer header (API/mobile)
        token = request.cookies.get("access_token")
        if not token:
            auth_header = request.headers.get("authorization", "")
            if auth_header.lower().startswith("bearer "):
                token = auth_header[7:]

        if token:
            try:
                payload = decode_token(token)
                user_id = UUID(payload["sub"])
                async with SessionLocal() as db:
                    user = await db.get(Profile, user_id)
                    if user is not None:
                        request.state.user = user
            except Exception:
                # Invalid/expired token → treat as anonymous
                pass

        return await call_next(request)



__all__ = [
    "hash_password", "verify_password", "create_token", "decode_token", "client_ip",
    "BotFilterMiddleware", "SecurityHeadersMiddleware", "RateLimiterMiddleware", "CurrentUserMiddleware"
]


