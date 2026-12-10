from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from app.home import pages

router = APIRouter(tags=['home pages'])
router.add_api_route("/", pages.home, methods=["GET"], response_class=HTMLResponse)
