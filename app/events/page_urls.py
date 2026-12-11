from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from app.events import pages

router = APIRouter(tags=["event-pages"])

# ── Static-ish routes BEFORE dynamic {event_id} ─────────────
router.add_api_route(
    "/events/create",
    pages.create_event_page,
    methods=["GET"],
    response_class=HTMLResponse,
)
router.add_api_route(
    "/events/create",
    pages.create_event_submit,
    methods=["POST"],
)

# ── Dynamic routes ──────────────────────────────────────────
router.add_api_route(
    "/events/{event_id}/book",
    pages.book_event_submit,
    methods=["POST"],
)
router.add_api_route(
    "/events/{event_id}",
    pages.event_detail,
    methods=["GET"],
    response_class=HTMLResponse,
)

# ── Simple top-level routes ─────────────────────────────────
router.add_api_route(
    "/events",
    pages.events_page,
    methods=["GET"],
    response_class=HTMLResponse,
)
router.add_api_route(
    "/saved",
    pages.saved_page,
    methods=["GET"],
    response_class=HTMLResponse,
)
router.add_api_route(
    "/tickets",
    pages.my_tickets_page,
    methods=["GET"],
    response_class=HTMLResponse,
)
router.add_api_route(
    "/scanner",
    pages.scanner_page,
    methods=["GET"],
    response_class=HTMLResponse,
)
router.add_api_route(
    "/api/verify-ticket",
    pages.verify_ticket,
    methods=["POST"],
)