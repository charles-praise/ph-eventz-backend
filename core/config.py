import json
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent  # project root

# A list that can be written in .env as  a,b,c   or   ["a","b","c"]
CSV = Annotated[list[str], NoDecode]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── Environment ──────────────────────────────────────
    ENV: str = "debug"  # debug | production
    HTTPS_ONLY: bool = False

    # ── Database ─────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://postgres:0000@localhost:5432/pheventz"
    SQL_ECHO: bool = False
    AUTO_CREATE_TABLES: bool = False

    # ── Auth ─────────────────────────────────────────────
    SECRET_KEY: str = "dev-insecure-key-change-me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    RESEND_API_KEY:str = ""
    EMAIL_FROM:str ="PH EVENTZ <hello@pheventz.com>"

    # ── Paths ────────────────────────────────────────────
    STATIC_DIR: Path = BASE_DIR / "web" / "static"
    TEMPLATE_DIR: Path = BASE_DIR / "web" / "templates"
    SEED_PATH: Path = BASE_DIR / "web" / "static" / "data" / "seed_events.json"
    LOG_DIR: Path = BASE_DIR / "log"

    # ── HTTP ─────────────────────────────────────────────
    ALLOWED_HOSTS: CSV=["localhost","127.0.0.1","0.0.0.0"]
    CORS_ORIGINS: CSV =["http://localhost:8000","http://127.0.0.1:8000","http://0.0.0.0:8000"]
    TRUSTED_PROXIES: CSV = []

    # ── Rate limiting ────────────────────────────────────
    RATE_LIMIT_WINDOW: int = 60
    RATE_LIMIT_PUBLIC: int = 120
    RATE_LIMIT_ADMIN: int = 30

    # ── Bot filter ───────────────────────────────────────
    BLOCKED_UA: CSV = [
        "ahrefsbot", "semrushbot", "mj12bot", "dotbot", "blexbot", "petalbot",
        "bytespider", "ccbot", "gptbot", "chatgpt-user", "claude-web",
        "anthropic-ai", "cohere-ai", "omgili", "omgilibot", "diffbot",
        "scrapy", "python-requests", "python-urllib", "go-http-client",
        "libwww-perl", "wget", "curl", "dataforseobot", "serpstatbot",
    ]
    BOT_BYPASS: CSV = ["/healthz", "/robots.txt", "/sitemap.xml", "/trap"]

    # ── Parse list values from .env / environment ────────
    @field_validator(
        "CORS_ORIGINS", "ALLOWED_HOSTS", "TRUSTED_PROXIES", "BLOCKED_UA", "BOT_BYPASS",
        mode="before",
    )
    @classmethod
    def _split_csv(cls, v: Any) -> Any:
        if isinstance(v, str):
            v = v.strip()
            if not v:
                return []
            if v.startswith("["):
                return json.loads(v)
            return [item.strip() for item in v.split(",") if item.strip()]
        return v

    # ── Derived values (computed after .env is loaded) ───
    @property
    def DEBUG(self) -> bool:
        return self.ENV.lower() == "debug"

    @property
    def LOG_FILE(self) -> Path | None:
        return self.LOG_DIR / "pheventz_logs.log" if self.DEBUG else None

    # ── Safety checks ────────────────────────────────────
    @model_validator(mode="after")
    def _check(self) -> "Settings":
        if not self.DEBUG and (not self.SECRET_KEY or self.SECRET_KEY.startswith("dev-")):
            raise ValueError("SECRET_KEY must be set to a real value in production")
        if self.LOG_FILE:
            self.LOG_DIR.mkdir(parents=True, exist_ok=True)
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()