"""Reserved for future user-facing JSON endpoints (e.g. /api/profile/{id}).
For now, all auth endpoints live in auth.urls."""
from fastapi import APIRouter

router = APIRouter(prefix="/api/profile", tags=["profile"])
# No routes yet