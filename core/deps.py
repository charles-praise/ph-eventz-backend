from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.templating import Jinja2Templates
from jwt import InvalidTokenError
from sqlalchemy.ext.asyncio import AsyncSession

from app.profile.models import Profile
from core.db import get_db
from core.security import decode_token

bearer = HTTPBearer(auto_error=False)

_cred_exc = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid or missing credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


def _extract_token(
    creds: HTTPAuthorizationCredentials | None,
    cookie_token: str | None,
) -> str | None:
    if creds is not None:
        return creds.credentials
    return cookie_token


async def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Annotated[AsyncSession, Depends(get_db)],
    access_token_cookie: Annotated[str | None, Cookie(alias="access_token")] = None,
) -> type[Profile] | None:
    token = _extract_token(creds, access_token_cookie)
    if token is None:
        raise _cred_exc
    try:
        payload = decode_token(token)
        user_id = UUID(payload["sub"])
    except (InvalidTokenError, KeyError, ValueError):
        raise _cred_exc
    user = await db.get(Profile, user_id)
    if user is None:
        raise _cred_exc
    return user


async def get_optional_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Annotated[AsyncSession, Depends(get_db)],
    access_token_cookie: Annotated[str | None, Cookie(alias="access_token")] = None,
) -> type[Profile] | None:
    """For HTML pages: returns None instead of 401 when unauthenticated."""
    token = _extract_token(creds, access_token_cookie)
    if not token:
        return None
    try:
        payload = decode_token(token)
        user_id = UUID(payload["sub"])
    except (InvalidTokenError, KeyError, ValueError):
        return None
    return await db.get(Profile, user_id)


async def get_active_user(
    user: Annotated[Profile, Depends(get_current_user)],
) -> Profile:
    if not user.is_active:
        raise HTTPException(403, "Account is not active")
    return user


async def get_admin(user: Annotated[Profile, Depends(get_active_user)]) -> Profile:
    if not user.is_admin:
        raise HTTPException(403, "Admin privileges required")
    return user


async def get_planner(user: Annotated[Profile, Depends(get_active_user)]) -> Profile:
    if not (user.is_planner or user.is_admin):
        raise HTTPException(403, "Planner role required")
    return user


# Type aliases
BASE_DIR = Path(__file__).parent.parent
TEMPLATE = Jinja2Templates(directory=BASE_DIR / "web" / "templates")
DB = Annotated[AsyncSession, Depends(get_db)]
CurrentUser = Annotated[Profile, Depends(get_active_user)]
AdminUser = Annotated[Profile, Depends(get_admin)]
PlannerUser = Annotated[Profile, Depends(get_planner)]
OptionalUser = Annotated[Profile | None, Depends(get_optional_user)]