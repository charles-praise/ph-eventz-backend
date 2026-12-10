from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from app.events import pages

router = APIRouter(tags=["event-pages"])

router.add_api_route("/events", pages.events_page, methods=["GET"],
                     response_class=HTMLResponse)
router.add_api_route("/events/{event_id}", pages.event_detail, methods=["GET"],
                     response_class=HTMLResponse)
router.add_api_route("/saved", pages.saved_page, methods=["GET"],
                     response_class=HTMLResponse)