"""SQLite persistence for live intake and the alert workflow (server only).

One short-lived connection per call; writes are serialised with a lock so the
module is safe to use from FastAPI's worker threads. Phone numbers are never
stored: only a salted SHA-256 hash (to link repeat complaints) and a masked
form for display.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS complaints (
    seq          INTEGER PRIMARY KEY AUTOINCREMENT,
    id           TEXT UNIQUE,
    received_at  TEXT NOT NULL,
    channel      TEXT NOT NULL,
    text         TEXT NOT NULL,
    phone_hash   TEXT,
    phone_masked TEXT,
    lat          REAL,
    lon          REAL,
    parsed       TEXT NOT NULL,
    locality     TEXT,
    category     TEXT,
    duplicate    INTEGER NOT NULL DEFAULT 0,
    incident     TEXT,
    engine       TEXT
);
CREATE INDEX IF NOT EXISTS complaints_received ON complaints(received_at);
CREATE INDEX IF NOT EXISTS complaints_phone ON complaints(phone_hash, received_at);
CREATE TABLE IF NOT EXISTS alert_actions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_key     TEXT NOT NULL,
    at            TEXT NOT NULL,
    action        TEXT NOT NULL,
    by            TEXT NOT NULL,
    note          TEXT,
    chlorine_mg_l REAL
);
CREATE INDEX IF NOT EXISTS alert_actions_key ON alert_actions(alert_key, id);
CREATE TABLE IF NOT EXISTS health_probe (id INTEGER PRIMARY KEY, at TEXT);
"""

PUBLIC_COMPLAINT_FIELDS = ("id", "received_at", "channel", "text", "phone_masked", "lat", "lon",
                           "locality", "category", "duplicate", "incident", "engine")


def phone_digits(phone: str | None) -> str:
    return re.sub(r"\D", "", phone or "")


def hash_phone(phone: str | None, salt: str) -> str | None:
    d = phone_digits(phone)
    return hashlib.sha256((salt + d).encode()).hexdigest() if d else None


def mask_phone(phone: str | None) -> str | None:
    """Fixed-width mask so the stored form leaks neither the number nor its length."""
    d = phone_digits(phone)
    return "••••••••" + d[-2:] if len(d) >= 2 else None


class Store:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._lock = threading.RLock()
        self._ready = False

    @contextmanager
    def _conn(self):
        if not self._ready:
            self.init()
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init(self) -> None:
        """Create the database file and tables (idempotent; also run lazily on first use)."""
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(self.path, timeout=10)
            try:
                conn.execute("PRAGMA journal_mode=WAL")
                conn.executescript(SCHEMA)
                conn.commit()
            finally:
                conn.close()
            self._ready = True

    def ping(self) -> bool:
        """True if the database can be written."""
        try:
            with self._lock, self._conn() as c:
                c.execute("INSERT OR REPLACE INTO health_probe(id, at) VALUES (1, datetime('now'))")
            return True
        except (sqlite3.Error, OSError):
            return False

    # ---- complaints -------------------------------------------------------

    def insert_complaint(self, rec: dict) -> str:
        """Insert a complaint and return its new id, IMC-LIVE-NNNNN."""
        with self._lock, self._conn() as c:
            cur = c.execute(
                "INSERT INTO complaints (received_at, channel, text, phone_hash, phone_masked, lat, lon, parsed,"
                " locality, category, duplicate, incident, engine) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (rec["received_at"], rec["channel"], rec["text"], rec.get("phone_hash"), rec.get("phone_masked"),
                 rec.get("lat"), rec.get("lon"), json.dumps(rec["parsed"], ensure_ascii=False),
                 rec["parsed"].get("locality"), rec["parsed"].get("category"), int(bool(rec.get("duplicate"))),
                 rec.get("incident"), rec["parsed"].get("engine")))
            cid = f"IMC-LIVE-{cur.lastrowid:05d}"
            c.execute("UPDATE complaints SET id = ? WHERE seq = ?", (cid, cur.lastrowid))
            return cid

    def set_dedup(self, cid: str, duplicate: bool, incident: str) -> None:
        with self._lock, self._conn() as c:
            c.execute("UPDATE complaints SET duplicate = ?, incident = ? WHERE id = ?", (int(duplicate), incident, cid))

    def update_location(self, cid: str, lat: float, lon: float, parsed: dict) -> None:
        with self._lock, self._conn() as c:
            c.execute("UPDATE complaints SET lat = ?, lon = ?, parsed = ?, locality = ?, category = ? WHERE id = ?",
                      (lat, lon, json.dumps(parsed, ensure_ascii=False), parsed.get("locality"),
                       parsed.get("category"), cid))

    @staticmethod
    def _row(r: sqlite3.Row) -> dict:
        d = dict(r)
        d["parsed"] = json.loads(d["parsed"]) if d.get("parsed") else {}
        d["duplicate"] = bool(d.get("duplicate"))
        return d

    def get_complaint(self, cid: str) -> dict | None:
        with self._conn() as c:
            r = c.execute("SELECT * FROM complaints WHERE id = ?", (cid,)).fetchone()
        return self._row(r) if r else None

    def list_complaints(self, limit: int = 50) -> list[dict]:
        """Newest first, without phone hashes."""
        with self._conn() as c:
            rows = c.execute("SELECT * FROM complaints ORDER BY seq DESC LIMIT ?", (limit,)).fetchall()
        out = []
        for r in rows:
            d = self._row(r)
            out.append({**{k: d.get(k) for k in PUBLIC_COMPLAINT_FIELDS}, "parsed": d["parsed"]})
        return out

    def complaints_since(self, since_iso: str) -> list[dict]:
        """Oldest first, including phone hashes (internal use: dedup rebuild)."""
        with self._conn() as c:
            rows = c.execute("SELECT * FROM complaints WHERE received_at >= ? ORDER BY seq", (since_iso,)).fetchall()
        return [self._row(r) for r in rows]

    def last_complaint_for_phone(self, phone_hash: str, since_iso: str) -> dict | None:
        with self._conn() as c:
            r = c.execute("SELECT * FROM complaints WHERE phone_hash = ? AND received_at >= ? "
                          "ORDER BY seq DESC LIMIT 1", (phone_hash, since_iso)).fetchone()
        return self._row(r) if r else None

    # ---- alert actions ----------------------------------------------------

    def add_alert_action(self, alert_key: str, at: str, action: str, by: str,
                         note: str | None, chlorine_mg_l: float | None) -> None:
        with self._lock, self._conn() as c:
            c.execute("INSERT INTO alert_actions (alert_key, at, action, by, note, chlorine_mg_l) VALUES (?,?,?,?,?,?)",
                      (alert_key, at, action, by, note, chlorine_mg_l))

    def alert_actions(self, alert_key: str) -> list[dict]:
        with self._conn() as c:
            rows = c.execute("SELECT at, action, by, note, chlorine_mg_l FROM alert_actions WHERE alert_key = ? "
                             "ORDER BY id", (alert_key,)).fetchall()
        return [dict(r) for r in rows]

    def all_alert_actions(self) -> dict[str, list[dict]]:
        with self._conn() as c:
            rows = c.execute("SELECT alert_key, at, action, by, note, chlorine_mg_l FROM alert_actions "
                             "ORDER BY id").fetchall()
        out: dict[str, list[dict]] = {}
        for r in rows:
            d = dict(r)
            out.setdefault(d.pop("alert_key"), []).append(d)
        return out

    @contextmanager
    def locked(self):
        """Hold the write lock across a read-validate-write sequence."""
        with self._lock:
            yield
