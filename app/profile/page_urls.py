from fastapi import APIRouter
from app.profile import pages

router = APIRouter(tags=["auth-pages"])
router.add_api_route("/profile", pages.profile_page, methods=["GET"],
                     response_class=pages.HTMLResponse)