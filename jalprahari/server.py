"""FastAPI server: the dashboard, the replay, live analysis, complaint intake,
the alert workflow, CSV exports and the WhatsApp Cloud API webhook.

    python -m jalprahari.server   # http://localhost:8000  (API docs at /docs)

Settings come from environment variables (see jalprahari/config.py and
docs/DEPLOYMENT.md). Run one process per database: the dedup index and the
rate limiter live in memory.
"""
from __future__ import annotations

import hmac
import json
import logging
import math
import re
import threading
import time
import uuid
from collections import deque
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator, model_validator

from . import api_core, exports, llm, logs, pipeline, replies, simulate, whatsapp, workflow
from .config import Settings
from .intake import CHANNELS, Intake, now_iso
from .store import Store, hash_phone

VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
WEB = ROOT / "web"
log = logging.getLogger("jalprahari.server")

RATE_LIMITED_PATHS = {"/api/analyze", "/api/audit", "/api/v1/analyze", "/api/v1/audit", "/api/v1/complaints"}
REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "microphone=(self), geolocation=(self), camera=()",
}
PENDING_GPS_SECONDS = 30 * 60


def ensure_replay() -> Path:
    replay = DATA / "replay.json"
    if not replay.exists():
        if not (DATA / "sim.json").exists():
            simulate.main(str(DATA / "sim.json"))
        pipeline.run(str(DATA / "sim.json"), str(DATA))
    return replay


class ReplayCache:
    """The parsed replay, reloaded when the file changes."""

    def __init__(self):
        self._data, self._mtime = None, None
        self._lock = threading.Lock()

    def get(self) -> dict:
        path = ensure_replay()
        mtime = path.stat().st_mtime
        with self._lock:
            if self._data is None or mtime != self._mtime:
                self._data, self._mtime = json.loads(path.read_text(encoding="utf-8")), mtime
            return self._data


class RateLimiter:
    """In-memory sliding window: at most `limit` hits per `window` seconds per key."""

    def __init__(self, limit: int, window: float = 60.0):
        self.limit, self.window = limit, window
        self._hits: dict[str, deque] = {}
        self._lock = threading.Lock()

    def hit(self, key: str) -> int | None:
        """Record a hit; return None if allowed, else seconds to wait."""
        if self.limit <= 0:
            return None
        now = time.monotonic()
        with self._lock:
            q = self._hits.setdefault(key, deque())
            while q and now - q[0] >= self.window:
                q.popleft()
            if len(q) >= self.limit:
                return max(1, math.ceil(self.window - (now - q[0])))
            q.append(now)
            if len(self._hits) > 10_000:  # drop idle clients
                for k in [k for k, v in self._hits.items() if not v or now - v[-1] >= self.window]:
                    self._hits.pop(k, None)
            return None

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


# ---- request / response models ----------------------------------------------

class AnalyzeIn(BaseModel):
    text: str = Field(min_length=3, max_length=1000)
    gps: list[float] | None = None


class AuditIn(BaseModel):
    complaint: str = Field(min_length=3, max_length=1000)
    action_taken: str = Field(min_length=1, max_length=1000)


def _check_gps(v):
    if v is None:
        return v
    if len(v) != 2 or not (-90 <= v[0] <= 90 and -180 <= v[1] <= 180):
        raise ValueError("gps must be [lat, lon]")
    return v


class ComplaintIn(BaseModel):
    text: str = Field(min_length=3, max_length=1000, description="Complaint text in Hindi, Hinglish or English")
    channel: Literal[CHANNELS] = Field(description="Where the complaint came from")  # type: ignore[valid-type]
    phone: str | None = Field(default=None, max_length=20, pattern=r"^\+?[0-9 ()-]{6,20}$",
                              description="Citizen phone; stored only as a salted hash and a masked form")
    gps: list[float] | None = Field(default=None, description="[lat, lon]")

    _gps = field_validator("gps")(_check_gps)


class AlertActionIn(BaseModel):
    action: Literal[workflow.ACTIONS]  # type: ignore[valid-type]
    by: str = Field(min_length=1, max_length=60)
    note: str | None = Field(default=None, max_length=500)
    chlorine_mg_l: float | None = Field(default=None, ge=0, le=10)

    @model_validator(mode="after")
    def _needs_chlorine(self):
        if self.action == "field_test" and self.chlorine_mg_l is None:
            raise ValueError("chlorine_mg_l is required for field_test")
        return self


DESCRIPTION = """
**JalPrahari (जल प्रहरी)**: AI early warning for drinking-water contamination, built for Indore.

* **Live analysis**: classify a Hindi / Hinglish / English complaint (Claude when configured, offline rules otherwise).
* **Intake**: store complaints from WhatsApp, 311, CM Helpline 181, voice and web, de-duplicated into incidents.
* **Alert workflow**: acknowledge, assign, record chlorine field tests, resolve or mark false alarm.
* **Exports**: alert episodes and suspect closures as Excel-friendly CSV.
* **WhatsApp**: Meta Cloud API webhook that files complaints and replies in Hindi.

Phone numbers are never stored: only a salted hash and a masked form. See docs/PRIVACY.md.
"""
TAGS = [
    {"name": "status", "description": "Health, readiness and server capabilities"},
    {"name": "analysis", "description": "Classify a complaint or audit a closure note (nothing is stored)"},
    {"name": "replay", "description": "The simulated 8-week Indore replay the dashboard plays back"},
    {"name": "intake", "description": "Store live complaints"},
    {"name": "alerts", "description": "What the water department did about each alert"},
    {"name": "exports", "description": "CSV downloads for officers"},
    {"name": "whatsapp", "description": "WhatsApp Cloud API webhook"},
    {"name": "legacy", "description": "Unversioned endpoints kept for the existing dashboard"},
]


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.load()
    store = Store(settings.db_path)
    intake = Intake(store, settings.salt)
    limiter = RateLimiter(settings.rate_limit)
    replay_cache = ReplayCache()
    seen = whatsapp.SeenIds()
    pending_gps: dict[str, tuple[list[float], float]] = {}
    pending_lock = threading.Lock()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if settings.using_dev_salt:
            log.warning("JALPRAHARI_SALT is not set: using a development salt for phone hashing. "
                        "Set a long random JALPRAHARI_SALT in production.")
        store.init()
        n = intake.rebuild()
        log.info("startup", extra={"db": str(settings.db_path), "dedup_rebuilt": n, "claude": llm.enabled(),
                                   "whatsapp": settings.whatsapp_configured, "rate_limit": settings.rate_limit})
        yield

    app = FastAPI(title="JalPrahari API", version=VERSION, description=DESCRIPTION, openapi_tags=TAGS,
                  lifespan=lifespan)
    app.state.settings, app.state.store, app.state.intake, app.state.limiter = settings, store, intake, limiter

    # Inner middleware first; the request middleware below is outermost.
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    if settings.cors_origins:
        app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                           allow_methods=["GET", "POST"], allow_headers=["Content-Type", "X-Request-ID"],
                           expose_headers=["X-Request-ID", "Retry-After"])

    def client_ip(request: Request) -> str:
        if settings.trust_proxy:
            ip = request.headers.get("fly-client-ip") or request.headers.get("x-forwarded-for", "").split(",")[0]
            if ip.strip():
                return ip.strip()
        return request.client.host if request.client else "unknown"

    @app.middleware("http")
    async def request_middleware(request: Request, call_next):
        start = time.perf_counter()
        rid = request.headers.get("x-request-id", "")
        rid = rid if REQUEST_ID_RE.match(rid) else uuid.uuid4().hex
        request.state.request_id = rid
        retry = None
        if request.method == "POST" and request.url.path in RATE_LIMITED_PATHS:
            retry = limiter.hit(client_ip(request))
        if retry is not None:
            response = JSONResponse({"detail": f"Too many requests: limit is {limiter.limit} per minute. "
                                               f"Try again in {retry} s."},
                                    status_code=429, headers={"Retry-After": str(retry)})
        else:
            try:
                response = await call_next(request)
            except Exception:
                log.exception("unhandled_error", extra={"request_id": rid, "path": request.url.path})
                response = JSONResponse({"detail": "Internal server error", "request_id": rid}, status_code=500)
        response.headers["X-Request-ID"] = rid
        for k, v in SECURITY_HEADERS.items():
            response.headers.setdefault(k, v)
        # Path only: query strings can carry tokens (e.g. hub.verify_token).
        log.info("request", extra={"method": request.method, "path": request.url.path,
                                   "status": response.status_code,
                                   "ms": round((time.perf_counter() - start) * 1000, 1), "request_id": rid})
        return response

    # ---- status ---------------------------------------------------------------

    @app.get("/healthz", tags=["status"], summary="Liveness probe")
    def healthz():
        return {"status": "ok"}

    @app.get("/readyz", tags=["status"], summary="Readiness: replay present and database writable")
    def readyz():
        checks = {"replay": (DATA / "replay.json").exists(), "database": store.ping()}
        ok = all(checks.values())
        return JSONResponse({"status": "ok" if ok else "unavailable", "checks": checks}, status_code=200 if ok else 503)

    @app.get("/api/status", tags=["legacy"], summary="Claude availability (legacy shape)")
    def status_legacy():
        return {"claude": llm.enabled(), "model": llm.MODEL if llm.enabled() else None}

    @app.get("/api/v1/status", tags=["status"], summary="Server capabilities")
    def status_v1():
        return {"claude": llm.enabled(), "model": llm.MODEL if llm.enabled() else None, "version": VERSION,
                "mode": "server", "features": {"intake": True, "alert_actions": True, "exports": True,
                                               "whatsapp": settings.whatsapp_configured}}

    # ---- replay + analysis (served at /api and /api/v1) -----------------------

    def add_shared_routes(router: APIRouter, legacy: bool) -> None:
        t = ["legacy"] if legacy else None

        @router.get("/replay", tags=t or ["replay"], summary="The full simulated replay (about 2.4 MB, gzipped)")
        def replay():
            return FileResponse(ensure_replay(), media_type="application/json")

        @router.post("/analyze", tags=t or ["analysis"], summary="Classify one complaint and draft the citizen reply")
        def analyze(body: AnalyzeIn):
            return api_core.analyze(body.text, body.gps)

        @router.post("/audit", tags=t or ["analysis"], summary="Check whether a closure note shows real work")
        def audit_one(body: AuditIn):
            return api_core.audit_closure(body.complaint, body.action_taken)

    legacy_router, v1_router = APIRouter(prefix="/api"), APIRouter(prefix="/api/v1")
    add_shared_routes(legacy_router, legacy=True)
    add_shared_routes(v1_router, legacy=False)
    app.include_router(legacy_router)
    app.include_router(v1_router)

    # ---- intake ---------------------------------------------------------------

    @app.post("/api/v1/complaints", tags=["intake"], status_code=201, summary="File a complaint")
    def create_complaint(body: ComplaintIn):
        return intake.submit(body.text, body.channel, phone=body.phone, gps=body.gps)

    @app.get("/api/v1/complaints", tags=["intake"], summary="Recent complaints, newest first")
    def list_complaints(limit: int = Query(50, ge=1, le=200)):
        return {"complaints": store.list_complaints(limit)}

    # ---- alert workflow -------------------------------------------------------

    def valid_key(alert_key: str) -> str:
        parsed = workflow.parse_key(alert_key)
        if not parsed:
            raise HTTPException(422, "alert key must look like {locality_key}:{YYYY-MM-DD}, "
                                     "e.g. bhagirathpura:2025-12-14")
        if parsed[0] not in api_core.LOCS:
            raise HTTPException(404, f"unknown locality '{parsed[0]}'")
        return alert_key

    @app.get("/api/v1/alerts/state", tags=["alerts"], summary="Workflow state of every alert with actions")
    def alerts_state():
        return {k: workflow.build(k, evs) for k, evs in store.all_alert_actions().items()}

    @app.get("/api/v1/alerts/{alert_key}", tags=["alerts"], summary="Workflow state of one alert")
    def alert_state(alert_key: str):
        valid_key(alert_key)
        return workflow.build(alert_key, store.alert_actions(alert_key))

    @app.post("/api/v1/alerts/{alert_key}/actions", tags=["alerts"], summary="Record an action on an alert")
    def alert_action(alert_key: str, body: AlertActionIn):
        valid_key(alert_key)
        ev = {"at": now_iso(), "action": body.action, "by": body.by.strip(), "note": body.note,
              "chlorine_mg_l": body.chlorine_mg_l}
        with store.locked():
            events = store.alert_actions(alert_key)
            state = workflow.build(alert_key, events)
            try:
                workflow.check(state["status"], body.action)
            except workflow.TransitionError as e:
                raise HTTPException(409, str(e)) from None
            store.add_alert_action(alert_key, ev["at"], ev["action"], ev["by"], ev["note"], ev["chlorine_mg_l"])
        return workflow.build(alert_key, [*events, ev])

    # ---- exports --------------------------------------------------------------

    def csv_response(text: str, filename: str) -> Response:
        return Response(text.encode("utf-8"), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="{filename}"'})

    @app.get("/api/v1/export/alerts.csv", tags=["exports"], summary="Alert episodes up to a date, with status")
    def export_alerts(date_: str | None = Query(None, alias="date", pattern=r"^\d{4}-\d{2}-\d{2}$")):
        replay = replay_cache.get()
        upto = date_ or replay["days"][-1]["date"]
        try:
            date.fromisoformat(upto)
        except ValueError:
            raise HTTPException(422, "date must be a valid YYYY-MM-DD") from None
        text = exports.alerts_csv(replay, upto, store.all_alert_actions())
        return csv_response(text, f"jalprahari-alerts-{upto}.csv")

    @app.get("/api/v1/export/closures.csv", tags=["exports"], summary="Closures flagged by the audit")
    def export_closures():
        return csv_response(exports.closures_csv(replay_cache.get()), "jalprahari-flagged-closures.csv")

    # ---- WhatsApp Cloud API webhook ------------------------------------------

    @app.get("/webhooks/whatsapp", tags=["whatsapp"], summary="Meta webhook verification")
    def whatsapp_verify(mode: str | None = Query(None, alias="hub.mode"),
                        token: str | None = Query(None, alias="hub.verify_token"),
                        challenge: str | None = Query(None, alias="hub.challenge")):
        expected = settings.whatsapp_verify_token
        if mode == "subscribe" and expected and token and hmac.compare_digest(token, expected):
            return PlainTextResponse(challenge or "")
        raise HTTPException(403, "verification failed")

    def send(to: str, text: str) -> None:
        whatsapp.send_text(settings.whatsapp_token, settings.whatsapp_phone_number_id, to, text)

    def process_messages(msgs: list[dict]) -> None:
        now = time.time()
        for m in msgs:
            if seen.check_and_add(m.get("id")):
                continue
            sender = m["from"]
            key = hash_phone(sender, settings.salt) or sender
            try:
                if m["type"] == "location":
                    placed = intake.attach_location(sender, m["gps"])
                    if placed:
                        send(sender, placed["reply"])
                    else:
                        with pending_lock:
                            for k in [k for k, (_, t) in pending_gps.items() if now - t > PENDING_GPS_SECONDS]:
                                pending_gps.pop(k, None)
                            pending_gps[key] = (m["gps"], now)
                        send(sender, replies.location_received())
                    continue
                text = m["text"]
                if len(text) < 3:
                    send(sender, replies.help_text())
                    continue
                with pending_lock:
                    gps, t = pending_gps.pop(key, (None, 0.0))
                gps = gps if now - t <= PENDING_GPS_SECONDS else None
                res = intake.submit(text[:1000], "whatsapp", phone=sender, gps=gps)
                send(sender, res["reply"])
            except Exception:
                log.exception("whatsapp_message_failed", extra={"type": m.get("type")})

    @app.post("/webhooks/whatsapp", tags=["whatsapp"], summary="Incoming WhatsApp messages")
    async def whatsapp_incoming(request: Request, background: BackgroundTasks):
        raw = await request.body()
        if settings.whatsapp_app_secret and not whatsapp.verify_signature(
                settings.whatsapp_app_secret, raw, request.headers.get("x-hub-signature-256")):
            raise HTTPException(401, "invalid signature")
        try:
            payload = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise HTTPException(400, "body must be JSON") from None
        if not isinstance(payload, dict):
            raise HTTPException(400, "body must be a JSON object")
        msgs = whatsapp.extract_messages(payload)
        if msgs:
            background.add_task(process_messages, msgs)
        return {"status": "ok"}

    # ---- evaluation + static dashboard ----------------------------------------

    @app.get("/eval-results.json", tags=["legacy"], summary="Messy-complaint evaluation results")
    def eval_results():
        f = ROOT / "eval" / "results.json"
        if not f.exists():
            raise HTTPException(404, "run python -m jalprahari.eval_messy first")
        return FileResponse(f, media_type="application/json")

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(WEB / "index.html")

    app.mount("/", StaticFiles(directory=WEB), name="web")
    return app


app = create_app()


def main() -> None:
    import uvicorn
    settings: Settings = app.state.settings
    logs.setup(settings.log_level)
    ensure_replay()
    uvicorn.run(app, host=settings.host, port=settings.port, access_log=False, log_config=None,
                proxy_headers=settings.trust_proxy)


if __name__ == "__main__":
    main()
