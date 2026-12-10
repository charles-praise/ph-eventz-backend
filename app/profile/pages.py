"""User HTML pages — /profile."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from core.deps import TEMPLATE

from core.deps import OptionalUser

BASE_DIR = Path(__file__).resolve().parent.parent
router = APIRouter(tags=["user-pages"])


@router.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request, user: OptionalUser):
    if user is None:
        return RedirectResponse(url="/login", status_code=303)
    return TEMPLATE.TemplateResponse(
        request=request, name="pages/profile.html",
        context={"request": request, "page": "profile", "user": user},
    )