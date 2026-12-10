from core.app import create_app
from core.config import settings

app = create_app()


if __name__ == "__main__":
    import uvicorn
    if __name__ == "__main__":
        import uvicorn
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=8000,
            reload=settings.DEBUG,
            proxy_headers=True,
        )