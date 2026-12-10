"""Auth HTML page routes."""
from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from app.auth import pages

router = APIRouter(tags=["auth-pages"])

# ── Login ────────────────────────────────────────────────────
router.add_api_route(
    "/login", 
    pages.login_page, 
    methods=["GET"], 
    response_class=HTMLResponse
)
router.add_api_route(
    "/login", 
    pages.login_submit, 
    methods=["POST"]
)

# ── Register ─────────────────────────────────────────────────
router.add_api_route(
    "/register", 
    pages.register_page, 
    methods=["GET"], 
    response_class=HTMLResponse
)
router.add_api_route(
    "/register", 
    pages.register_submit, 
    methods=["POST"]
)

# ── Verify Email (Click link from inbox) ─────────────────────
router.add_api_route(
    "/verify-email", 
    pages.verify_email_page, 
    methods=["GET"], 
    response_class=HTMLResponse
)

# ── Verification Sent (Check your email page) ────────────────
router.add_api_route(
    "/verify-email-sent", 
    pages.verification_sent_page, 
    methods=["GET"], 
    response_class=HTMLResponse
)

# ── Resend Verification ──────────────────────────────────────
router.add_api_route(
    "/resend-verification", 
    pages.resend_verification, 
    methods=["POST"]
)

# ── Forgot Password ──────────────────────────────────────────
router.add_api_route(
    "/forgot-password", 
    pages.forgot_password_page, 
    methods=["GET"], 
    response_class=HTMLResponse
)
router.add_api_route(
    "/forgot-password", 
    pages.forgot_password_submit, 
    methods=["POST"]
)

# ── Reset Password ───────────────────────────────────────────
router.add_api_route(
    "/reset-password", 
    pages.reset_password_page, 
    methods=["GET"], 
    response_class=HTMLResponse
)
router.add_api_route(
    "/reset-password", 
    pages.reset_password_submit, 
    methods=["POST"]
)

# ── Logout ───────────────────────────────────────────────────
router.add_api_route(
    "/logout", 
    pages.logout_submit, 
    methods=["POST"]
)