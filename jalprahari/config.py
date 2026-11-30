"""Server settings, read from environment variables (with safe defaults).

Server-side only: not imported by api_core, so it never ships to the browser.
`llm` loads a local, git-ignored .env into the environment on import, so the
same file can hold these settings during development.
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEV_SALT = "jalprahari-dev-salt-change-me"
log = logging.getLogger("jalprahari.config")


def _get(name: str, default: str | None = None) -> str | None:
    v = os.environ.get(name)
    if v is None or v.strip() == "":
        return default
    return v.strip()


def _int(name: str, default: int) -> int:
    v = _get(name)
    try:
        return int(v) if v is not None else default
    except ValueError:
        log.warning("invalid integer for %s=%r, using %s", name, v, default)
        return default


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 8000
    db_path: Path = ROOT / "data" / "jalprahari.db"
    salt: str = DEV_SALT
    rate_limit: int = 30  # POST requests per minute per IP on live endpoints; 0 disables
    cors_origins: tuple[str, ...] = field(default_factory=tuple)
    trust_proxy: bool = False  # take the client IP from Fly-Client-IP / X-Forwarded-For
    whatsapp_verify_token: str | None = None
    whatsapp_app_secret: str | None = None
    whatsapp_token: str | None = None
    whatsapp_phone_number_id: str | None = None
    log_level: str = "INFO"

    @property
    def using_dev_salt(self) -> bool:
        return self.salt == DEV_SALT

    @property
    def whatsapp_send_enabled(self) -> bool:
        return bool(self.whatsapp_token and self.whatsapp_phone_number_id)

    @property
    def whatsapp_configured(self) -> bool:
        return bool(self.whatsapp_verify_token)

    @classmethod
    def load(cls) -> Settings:
        db = Path(_get("JALPRAHARI_DB", str(ROOT / "data" / "jalprahari.db")))
        if not db.is_absolute():
            db = ROOT / db
        salt = _get("JALPRAHARI_SALT") or DEV_SALT  # the server logs a warning at startup if unset
        origins = tuple(o.strip() for o in (_get("JALPRAHARI_CORS_ORIGINS") or "").split(",") if o.strip())
        return cls(
            host=_get("HOST", "127.0.0.1"),
            port=_int("PORT", 8000),
            db_path=db,
            salt=salt,
            rate_limit=max(_int("JALPRAHARI_RATE_LIMIT", 30), 0),
            cors_origins=origins,
            trust_proxy=_get("JALPRAHARI_TRUST_PROXY", "0") in ("1", "true", "yes"),
            whatsapp_verify_token=_get("WHATSAPP_VERIFY_TOKEN"),
            whatsapp_app_secret=_get("WHATSAPP_APP_SECRET"),
            whatsapp_token=_get("WHATSAPP_TOKEN"),
            whatsapp_phone_number_id=_get("WHATSAPP_PHONE_NUMBER_ID"),
            log_level=(_get("LOG_LEVEL", "INFO") or "INFO").upper(),
        )
