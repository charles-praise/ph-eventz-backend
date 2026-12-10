from fastapi import APIRouter

from app.auth.views import router as auth_router

router = auth_router  # re-export for symmetry with other apps