"""Global exception handlers."""
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(404)
    async def not_found(request: Request, exc):
        # HTML pages get a friendly page; API gets JSON
        if request.url.path.startswith("/api"):
            return JSONResponse({"detail": "Not found"}, status_code=404)
        # Fallback to placeholder template
        from pathlib import Path

        from fastapi.templating import Jinja2Templates
        templates = Jinja2Templates(
            directory=Path(__file__).resolve().parent.parent / "web" / "templates"
        )
        return templates.TemplateResponse(
            request=request, name="pages/placeholder.html",
            context={
                "request": request, "page": "404",
                "title": "Page not found",
                "description": "That page doesn't exist.",
                "mvp": "",
            },
            status_code=404,
        )