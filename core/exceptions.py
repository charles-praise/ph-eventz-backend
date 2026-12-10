"""
PH EVENTZ — application-wide exceptions and handlers.

Place at: core/exceptions.py

Features
--------
* One base class (`AppError`) with a consistent shape: status, code, message,
  details, headers, title, template and extra template context.
* Ready-made subclasses for every common HTTP error (4xx / 5xx) plus
  domain errors (tickets, payments, wallet, events).
* Content negotiation: API routes get JSON, browser page routes get an HTML
  error page rendered from your Jinja2 templates.
* Template resolution order for HTML errors:
      1. the template passed on the error instance (`template=...`)
      2. the template set on the error class (`template = "..."`)
      3. errors/<status_code>.html        (e.g. errors/404.html)
      4. errors/error.html                (generic fallback)
      5. a built-in minimal HTML page     (if no templates exist at all)
* Also catches FastAPI/Starlette HTTPException, request validation errors,
  SQLAlchemy errors and any unhandled exception (logged, details hidden
  unless debug=True).

Usage
-----
    # main.py
    from core.exceptions import register_exception_handlers
    register_exception_handlers(app, templates, debug=settings.DEBUG)

    # anywhere in your code
    from core.exceptions import NotFoundError, TicketSoldOutError

    raise NotFoundError(resource="Event", identifier=event_id)
    raise TicketSoldOutError(template="errors/sold_out.html",
                             context={"event": event})
"""
from __future__ import annotations

import logging
from enum import StrEnum
from typing import Any, Mapping

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.templating import Jinja2Templates
from jinja2 import TemplateNotFound
from sqlalchemy.exc import (
    IntegrityError,
    NoResultFound,
    OperationalError,
    SQLAlchemyError,
)
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("pheventz.errors")


# ══════════════════════════════════════════════════════════════
# Error codes (machine-readable, stable — safe for frontends)
# ══════════════════════════════════════════════════════════════
class ErrorCode(StrEnum):
    # 4xx — client errors
    BAD_REQUEST = "BAD_REQUEST"
    UNAUTHORIZED = "UNAUTHORIZED"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    TOKEN_EXPIRED = "TOKEN_EXPIRED"
    TOKEN_INVALID = "TOKEN_INVALID"
    PAYMENT_REQUIRED = "PAYMENT_REQUIRED"
    FORBIDDEN = "FORBIDDEN"
    NOT_FOUND = "NOT_FOUND"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    NOT_ACCEPTABLE = "NOT_ACCEPTABLE"
    REQUEST_TIMEOUT = "REQUEST_TIMEOUT"
    CONFLICT = "CONFLICT"
    ALREADY_EXISTS = "ALREADY_EXISTS"
    GONE = "GONE"
    PRECONDITION_FAILED = "PRECONDITION_FAILED"
    PAYLOAD_TOO_LARGE = "PAYLOAD_TOO_LARGE"
    UNSUPPORTED_MEDIA_TYPE = "UNSUPPORTED_MEDIA_TYPE"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    LOCKED = "LOCKED"
    RATE_LIMITED = "RATE_LIMITED"

    # 5xx — server errors
    INTERNAL_ERROR = "INTERNAL_ERROR"
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"
    BAD_GATEWAY = "BAD_GATEWAY"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"
    GATEWAY_TIMEOUT = "GATEWAY_TIMEOUT"
    DATABASE_ERROR = "DATABASE_ERROR"
    EXTERNAL_SERVICE_ERROR = "EXTERNAL_SERVICE_ERROR"

    # Domain — PH EVENTZ
    EVENT_NOT_PUBLISHED = "EVENT_NOT_PUBLISHED"
    EVENT_ENDED = "EVENT_ENDED"
    TICKET_SOLD_OUT = "TICKET_SOLD_OUT"
    TICKET_LIMIT_EXCEEDED = "TICKET_LIMIT_EXCEEDED"
    TICKET_ALREADY_USED = "TICKET_ALREADY_USED"
    PAYMENT_FAILED = "PAYMENT_FAILED"
    INSUFFICIENT_FUNDS = "INSUFFICIENT_FUNDS"
    FEATURE_NOT_AVAILABLE = "FEATURE_NOT_AVAILABLE"


# Default title / code per status, used for Starlette HTTPException and fallbacks
STATUS_DEFAULTS: dict[int, tuple[ErrorCode, str, str]] = {
    400: (ErrorCode.BAD_REQUEST, "Bad request", "The request could not be processed."),
    401: (ErrorCode.UNAUTHORIZED, "Sign in required", "You need to sign in to continue."),
    402: (ErrorCode.PAYMENT_REQUIRED, "Payment required", "Payment is required to continue."),
    403: (ErrorCode.FORBIDDEN, "Access denied", "You don't have permission to do this."),
    404: (ErrorCode.NOT_FOUND, "Page not found", "We couldn't find what you were looking for."),
    405: (ErrorCode.METHOD_NOT_ALLOWED, "Method not allowed", "This action is not allowed here."),
    406: (ErrorCode.NOT_ACCEPTABLE, "Not acceptable", "The requested format is not available."),
    408: (ErrorCode.REQUEST_TIMEOUT, "Request timed out", "The request took too long. Please try again."),
    409: (ErrorCode.CONFLICT, "Conflict", "This conflicts with an existing record."),
    410: (ErrorCode.GONE, "No longer available", "This resource is no longer available."),
    412: (ErrorCode.PRECONDITION_FAILED, "Precondition failed", "A required condition was not met."),
    413: (ErrorCode.PAYLOAD_TOO_LARGE, "File too large", "The upload is larger than allowed."),
    415: (ErrorCode.UNSUPPORTED_MEDIA_TYPE, "Unsupported file type", "This file type is not supported."),
    422: (ErrorCode.VALIDATION_ERROR, "Invalid input", "Some of the information you entered is invalid."),
    423: (ErrorCode.LOCKED, "Locked", "This resource is currently locked."),
    429: (ErrorCode.RATE_LIMITED, "Too many requests", "You're doing that too often. Please slow down."),
    500: (ErrorCode.INTERNAL_ERROR, "Something went wrong", "An unexpected error occurred on our side."),
    501: (ErrorCode.NOT_IMPLEMENTED, "Not implemented", "This feature is not available yet."),
    502: (ErrorCode.BAD_GATEWAY, "Bad gateway", "An upstream service returned an invalid response."),
    503: (ErrorCode.SERVICE_UNAVAILABLE, "Service unavailable", "We're temporarily unavailable. Please try again shortly."),
    504: (ErrorCode.GATEWAY_TIMEOUT, "Gateway timeout", "An upstream service took too long to respond."),
}


# ══════════════════════════════════════════════════════════════
# Base error
# ══════════════════════════════════════════════════════════════
class AppError(Exception):
    """Base class for every error the app raises on purpose.

    Class attributes are defaults; every one can be overridden per instance.
    """

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    code: ErrorCode = ErrorCode.INTERNAL_ERROR
    title: str = "Something went wrong"
    message: str = "An unexpected error occurred."
    template: str | None = None  # e.g. "errors/sold_out.html"
    log_level: int = logging.WARNING  # 5xx subclasses raise this to ERROR

    def __init__(
        self,
        message: str | None = None,
        *,
        code: ErrorCode | str | None = None,
        status_code: int | None = None,
        title: str | None = None,
        details: Any = None,
        headers: Mapping[str, str] | None = None,
        template: str | None = None,
        context: Mapping[str, Any] | None = None,
    ) -> None:
        self.message = message or self.message
        self.code = ErrorCode(code) if code in ErrorCode._value2member_map_ else (code or self.code)
        self.status_code = status_code or self.status_code
        self.title = title or self.title
        self.details = details
        self.headers = dict(headers) if headers else None
        self.template = template or self.template
        self.context = dict(context) if context else {}
        super().__init__(self.message)

    def to_dict(self) -> dict[str, Any]:
        error: dict[str, Any] = {"code": str(self.code), "message": self.message}
        if self.details is not None:
            error["details"] = self.details
        return {"success": False, "error": error}

    def __repr__(self) -> str:
        return f"{type(self).__name__}(status={self.status_code}, code={self.code}, message={self.message!r})"


# ══════════════════════════════════════════════════════════════
# 4xx — client errors
# ══════════════════════════════════════════════════════════════
class ClientError(AppError):
    """Base for all 4xx errors."""
    status_code = 400
    code = ErrorCode.BAD_REQUEST
    title = "Bad request"
    message = "The request could not be processed."


class BadRequestError(ClientError):
    pass


class UnauthorizedError(ClientError):
    status_code = 401
    code = ErrorCode.UNAUTHORIZED
    title = "Sign in required"
    message = "You need to sign in to continue."

    def __init__(self, message: str | None = None, **kwargs: Any) -> None:
        kwargs.setdefault("headers", {"WWW-Authenticate": "Bearer"})
        super().__init__(message, **kwargs)


class InvalidCredentialsError(UnauthorizedError):
    code = ErrorCode.INVALID_CREDENTIALS
    message = "Incorrect email or password."


class TokenExpiredError(UnauthorizedError):
    code = ErrorCode.TOKEN_EXPIRED
    message = "Your session has expired. Please sign in again."


class InvalidTokenError(UnauthorizedError):
    code = ErrorCode.TOKEN_INVALID
    message = "Invalid authentication token."


class PaymentRequiredError(ClientError):
    status_code = 402
    code = ErrorCode.PAYMENT_REQUIRED
    title = "Payment required"
    message = "Payment is required to continue."


class ForbiddenError(ClientError):
    status_code = 403
    code = ErrorCode.FORBIDDEN
    title = "Access denied"
    message = "You don't have permission to do this."


class NotFoundError(ClientError):
    status_code = 404
    code = ErrorCode.NOT_FOUND
    title = "Not found"
    message = "We couldn't find what you were looking for."

    def __init__(
        self,
        message: str | None = None,
        *,
        resource: str | None = None,
        identifier: Any = None,
        **kwargs: Any,
    ) -> None:
        if message is None and resource:
            message = f"{resource} not found." if identifier is None else f"{resource} '{identifier}' not found."
            kwargs.setdefault("title", f"{resource} not found")
        if resource:
            kwargs.setdefault("details", {"resource": resource, "identifier": identifier})
        super().__init__(message, **kwargs)


class MethodNotAllowedError(ClientError):
    status_code = 405
    code = ErrorCode.METHOD_NOT_ALLOWED
    title = "Method not allowed"
    message = "This action is not allowed here."


class NotAcceptableError(ClientError):
    status_code = 406
    code = ErrorCode.NOT_ACCEPTABLE
    title = "Not acceptable"
    message = "The requested format is not available."


class RequestTimeoutError(ClientError):
    status_code = 408
    code = ErrorCode.REQUEST_TIMEOUT
    title = "Request timed out"
    message = "The request took too long. Please try again."


class ConflictError(ClientError):
    status_code = 409
    code = ErrorCode.CONFLICT
    title = "Conflict"
    message = "This conflicts with an existing record."


class AlreadyExistsError(ConflictError):
    code = ErrorCode.ALREADY_EXISTS
    title = "Already exists"

    def __init__(self, message: str | None = None, *, resource: str | None = None,
                 field: str | None = None, value: Any = None, **kwargs: Any) -> None:
        if message is None and resource:
            message = (f"{resource} with {field} '{value}' already exists."
                       if field else f"{resource} already exists.")
        if field:
            kwargs.setdefault("details", {"resource": resource, "field": field, "value": value})
        super().__init__(message, **kwargs)


class GoneError(ClientError):
    status_code = 410
    code = ErrorCode.GONE
    title = "No longer available"
    message = "This resource is no longer available."


class PreconditionFailedError(ClientError):
    status_code = 412
    code = ErrorCode.PRECONDITION_FAILED
    title = "Precondition failed"
    message = "A required condition was not met."


class PayloadTooLargeError(ClientError):
    status_code = 413
    code = ErrorCode.PAYLOAD_TOO_LARGE
    title = "File too large"
    message = "The upload is larger than allowed."

    def __init__(self, message: str | None = None, *, max_bytes: int | None = None, **kwargs: Any) -> None:
        if message is None and max_bytes:
            message = f"The upload is larger than the {max_bytes / 1_048_576:.1f} MB limit."
            kwargs.setdefault("details", {"max_bytes": max_bytes})
        super().__init__(message, **kwargs)


class UnsupportedMediaTypeError(ClientError):
    status_code = 415
    code = ErrorCode.UNSUPPORTED_MEDIA_TYPE
    title = "Unsupported file type"
    message = "This file type is not supported."

    def __init__(self, message: str | None = None, *, allowed: list[str] | None = None, **kwargs: Any) -> None:
        if message is None and allowed:
            message = f"Unsupported file type. Allowed: {', '.join(allowed)}."
            kwargs.setdefault("details", {"allowed": allowed})
        super().__init__(message, **kwargs)


class ValidationFailedError(ClientError):
    """Business-rule validation (422). Pydantic request errors are handled separately."""
    status_code = 422
    code = ErrorCode.VALIDATION_ERROR
    title = "Invalid input"
    message = "Some of the information you entered is invalid."

    def __init__(self, message: str | None = None, *, field: str | None = None,
                 errors: list[dict[str, Any]] | None = None, **kwargs: Any) -> None:
        if errors is None and field:
            errors = [{"field": field, "message": message or self.message}]
        if errors:
            kwargs.setdefault("details", {"errors": errors})
        super().__init__(message, **kwargs)


class LockedError(ClientError):
    status_code = 423
    code = ErrorCode.LOCKED
    title = "Locked"
    message = "This resource is currently locked."


class RateLimitError(ClientError):
    status_code = 429
    code = ErrorCode.RATE_LIMITED
    title = "Too many requests"
    message = "You're doing that too often. Please slow down."

    def __init__(self, message: str | None = None, *, retry_after: int | None = None, **kwargs: Any) -> None:
        if retry_after is not None:
            headers = dict(kwargs.pop("headers", None) or {})
            headers["Retry-After"] = str(retry_after)
            kwargs["headers"] = headers
            kwargs.setdefault("details", {"retry_after": retry_after})
        super().__init__(message, **kwargs)


# ══════════════════════════════════════════════════════════════
# 5xx — server errors
# ══════════════════════════════════════════════════════════════
class ServerError(AppError):
    """Base for all 5xx errors."""
    status_code = 500
    code = ErrorCode.INTERNAL_ERROR
    title = "Something went wrong"
    message = "An unexpected error occurred on our side."
    log_level = logging.ERROR


class InternalServerError(ServerError):
    pass


class NotImplementedYetError(ServerError):
    status_code = 501
    code = ErrorCode.NOT_IMPLEMENTED
    title = "Not implemented"
    message = "This feature is not available yet."
    log_level = logging.INFO


class BadGatewayError(ServerError):
    status_code = 502
    code = ErrorCode.BAD_GATEWAY
    title = "Bad gateway"
    message = "An upstream service returned an invalid response."


class ExternalServiceError(BadGatewayError):
    """A third-party call failed (Paystack, Flutterwave, email, SMS, storage...)."""
    code = ErrorCode.EXTERNAL_SERVICE_ERROR

    def __init__(self, message: str | None = None, *, service: str | None = None, **kwargs: Any) -> None:
        if message is None and service:
            message = f"{service} is not responding correctly. Please try again."
        if service:
            kwargs.setdefault("details", {"service": service})
        super().__init__(message, **kwargs)


class ServiceUnavailableError(ServerError):
    status_code = 503
    code = ErrorCode.SERVICE_UNAVAILABLE
    title = "Service unavailable"
    message = "We're temporarily unavailable. Please try again shortly."

    def __init__(self, message: str | None = None, *, retry_after: int | None = None, **kwargs: Any) -> None:
        if retry_after is not None:
            headers = dict(kwargs.pop("headers", None) or {})
            headers["Retry-After"] = str(retry_after)
            kwargs["headers"] = headers
        super().__init__(message, **kwargs)


class DatabaseError(ServiceUnavailableError):
    code = ErrorCode.DATABASE_ERROR
    message = "We're having trouble reaching our database. Please try again shortly."


class GatewayTimeoutError(ServerError):
    status_code = 504
    code = ErrorCode.GATEWAY_TIMEOUT
    title = "Gateway timeout"
    message = "An upstream service took too long to respond."


# ══════════════════════════════════════════════════════════════
# Domain errors — PH EVENTZ
# ══════════════════════════════════════════════════════════════
class EventNotPublishedError(NotFoundError):
    code = ErrorCode.EVENT_NOT_PUBLISHED
    title = "Event unavailable"
    message = "This event is not published yet."


class EventEndedError(GoneError):
    code = ErrorCode.EVENT_ENDED
    title = "Event has ended"
    message = "This event has already taken place."


class TicketSoldOutError(ConflictError):
    code = ErrorCode.TICKET_SOLD_OUT
    title = "Sold out"
    message = "Tickets for this event are sold out."


class TicketLimitExceededError(ValidationFailedError):
    code = ErrorCode.TICKET_LIMIT_EXCEEDED
    title = "Ticket limit reached"

    def __init__(self, message: str | None = None, *, limit: int | None = None, **kwargs: Any) -> None:
        if message is None and limit is not None:
            message = f"You can buy at most {limit} ticket(s) for this event."
            kwargs.setdefault("details", {"limit": limit})
        super().__init__(message, **kwargs)


class TicketAlreadyUsedError(ConflictError):
    code = ErrorCode.TICKET_ALREADY_USED
    title = "Ticket already used"
    message = "This ticket has already been checked in."


class PaymentFailedError(PaymentRequiredError):
    code = ErrorCode.PAYMENT_FAILED
    title = "Payment failed"
    message = "Your payment could not be completed. You have not been charged."


class InsufficientFundsError(PaymentRequiredError):
    code = ErrorCode.INSUFFICIENT_FUNDS
    title = "Insufficient balance"
    message = "Your wallet balance is too low for this transaction."


class FeatureNotAvailableError(NotImplementedYetError):
    code = ErrorCode.FEATURE_NOT_AVAILABLE
    title = "Coming soon"

    def __init__(self, message: str | None = None, *, feature: str | None = None,
                 milestone: str | None = None, **kwargs: Any) -> None:
        if message is None and feature:
            message = f"{feature} is coming soon" + (f" ({milestone})." if milestone else ".")
        kwargs.setdefault("details", {"feature": feature, "milestone": milestone})
        super().__init__(message, **kwargs)


# ══════════════════════════════════════════════════════════════
# Handlers
# ══════════════════════════════════════════════════════════════
_FALLBACK_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{status} · {title}</title>
<style>body{{font-family:system-ui,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;
background:#0f0f14;color:#eee;text-align:center}}h1{{font-size:4rem;margin:0}}a{{color:#f5a524}}</style>
</head><body><main><h1>{status}</h1><h2>{title}</h2><p>{message}</p>
<p><a href="/">Back to home</a></p></main></body></html>"""


def register_exception_handlers(
    app: FastAPI,
    templates: Jinja2Templates | None = None,
    *,
    debug: bool = False,
    api_prefixes: tuple[str, ...] = ("/api",),
    error_template_dir: str = "errors",
    extra_context: Mapping[str, Any] | None = None,
) -> None:
    """Attach all handlers to the app.

    templates          Your Jinja2Templates instance (None = JSON only + built-in HTML fallback).
    debug              Show real exception messages for 500s. Never True in production.
    api_prefixes       Paths that always get JSON, regardless of the Accept header.
    error_template_dir Folder inside your templates dir that holds error pages.
    extra_context      Values added to every error template (e.g. site name).
    """
    base_context = dict(extra_context or {})

    def wants_html(request: Request) -> bool:
        if request.url.path.startswith(api_prefixes):
            return False
        return "text/html" in request.headers.get("accept", "")

    def render(
        request: Request,
        *,
        status_code: int,
        code: str,
        title: str,
        message: str,
        details: Any = None,
        headers: Mapping[str, str] | None = None,
        template: str | None = None,
        context: Mapping[str, Any] | None = None,
    ) -> Response:
        if not wants_html(request):
            error: dict[str, Any] = {"code": str(code), "message": message}
            if details is not None:
                error["details"] = details
            return JSONResponse(
                status_code=status_code,
                content=jsonable_encoder({"success": False, "error": error}),
                headers=dict(headers) if headers else None,
            )

        ctx = {
            **base_context,
            "request": request,
            "page": "error",
            "status_code": status_code,
            "code": str(code),
            "title": title,
            "message": message,
            "details": details,
            "debug": debug,
            **(context or {}),
        }
        candidates = [
            template,
            f"{error_template_dir}/{status_code}.html",
            f"{error_template_dir}/error.html",
        ]
        if templates is not None:
            for name in filter(None, candidates):
                try:
                    templates.get_template(name)
                except TemplateNotFound:
                    continue
                return templates.TemplateResponse(
                    request=request, name=name, context=ctx,
                    status_code=status_code, headers=dict(headers) if headers else None,
                )

        from html import escape
        return HTMLResponse(
            _FALLBACK_HTML.format(status=status_code, title=escape(title), message=escape(message)),
            status_code=status_code,
            headers=dict(headers) if headers else None,
        )

    # ── AppError and all subclasses ─────────────────────────
    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> Response:
        logger.log(
            exc.log_level, "%s %s -> %r", request.method, request.url.path, exc,
            exc_info=exc.log_level >= logging.ERROR,
        )
        return render(
            request,
            status_code=exc.status_code, code=exc.code, title=exc.title,
            message=exc.message, details=exc.details, headers=exc.headers,
            template=exc.template, context=exc.context,
        )

    # ── raise HTTPException(404) and Starlette's own 404/405 ─
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> Response:
        code, title, default_msg = STATUS_DEFAULTS.get(
            exc.status_code, (ErrorCode.BAD_REQUEST if exc.status_code < 500 else ErrorCode.INTERNAL_ERROR,
                              "Error", "An error occurred."),
        )
        detail = exc.detail
        message = detail if isinstance(detail, str) and detail not in ("Not Found", "Method Not Allowed") else default_msg
        details = detail if not isinstance(detail, str) else None
        return render(
            request, status_code=exc.status_code, code=code, title=title,
            message=message, details=details, headers=getattr(exc, "headers", None),
        )

    # ── Pydantic request body / query / path validation ─────
    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError) -> Response:
        errors = [
            {
                "field": ".".join(str(p) for p in err.get("loc", ()) if p not in ("body", "query", "path")),
                "location": err.get("loc", ("body",))[0],
                "message": err.get("msg"),
                "type": err.get("type"),
            }
            for err in exc.errors()
        ]
        return render(
            request, status_code=422, code=ErrorCode.VALIDATION_ERROR,
            title="Invalid input", message="Some of the information you entered is invalid.",
            details={"errors": errors},
        )

    # ── SQLAlchemy ──────────────────────────────────────────
    @app.exception_handler(NoResultFound)
    async def no_result_handler(request: Request, exc: NoResultFound) -> Response:
        return render(
            request, status_code=404, code=ErrorCode.NOT_FOUND,
            title="Not found", message="We couldn't find what you were looking for.",
        )

    @app.exception_handler(IntegrityError)
    async def integrity_handler(request: Request, exc: IntegrityError) -> Response:
        logger.warning("IntegrityError on %s %s: %s", request.method, request.url.path, exc.orig)
        return render(
            request, status_code=409, code=ErrorCode.CONFLICT,
            title="Conflict", message="This conflicts with an existing record.",
            details={"db_error": str(exc.orig)} if debug else None,
        )

    @app.exception_handler(OperationalError)
    async def operational_handler(request: Request, exc: OperationalError) -> Response:
        logger.error("Database unavailable on %s %s", request.method, request.url.path, exc_info=exc)
        return render(
            request, status_code=503, code=ErrorCode.DATABASE_ERROR,
            title="Service unavailable", message=DatabaseError.message,
            details={"db_error": str(exc.orig)} if debug else None,
            headers={"Retry-After": "30"},
        )

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_handler(request: Request, exc: SQLAlchemyError) -> Response:
        # MultipleResultsFound, DBAPIError and anything else from SQLAlchemy
        logger.error("Database error on %s %s", request.method, request.url.path, exc_info=exc)
        return render(
            request, status_code=500, code=ErrorCode.DATABASE_ERROR,
            title="Something went wrong", message="A database error occurred.",
            details={"error": repr(exc)} if debug else None,
        )

    # ── Everything else ─────────────────────────────────────
    @app.exception_handler(Exception)
    async def unhandled_handler(request: Request, exc: Exception) -> Response:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return render(
            request, status_code=500, code=ErrorCode.INTERNAL_ERROR,
            title="Something went wrong", message="An unexpected error occurred on our side.",
            details={"error": repr(exc), "type": type(exc).__name__} if debug else None,
        )


__all__ = [
    "ErrorCode", "STATUS_DEFAULTS", "register_exception_handlers",
    # base
    "AppError", "ClientError", "ServerError",
    # 4xx
    "BadRequestError", "UnauthorizedError", "InvalidCredentialsError", "TokenExpiredError",
    "InvalidTokenError", "PaymentRequiredError", "ForbiddenError", "NotFoundError",
    "MethodNotAllowedError", "NotAcceptableError", "RequestTimeoutError", "ConflictError",
    "AlreadyExistsError", "GoneError", "PreconditionFailedError", "PayloadTooLargeError",
    "UnsupportedMediaTypeError", "ValidationFailedError", "LockedError", "RateLimitError",
    # 5xx
    "InternalServerError", "NotImplementedYetError", "BadGatewayError", "ExternalServiceError",
    "ServiceUnavailableError", "DatabaseError", "GatewayTimeoutError",
    # domain
    "EventNotPublishedError", "EventEndedError", "TicketSoldOutError", "TicketLimitExceededError",
    "TicketAlreadyUsedError", "PaymentFailedError", "InsufficientFundsError", "FeatureNotAvailableError",
]