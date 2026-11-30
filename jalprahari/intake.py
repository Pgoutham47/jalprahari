"""Live complaint intake (server only): parse, de-duplicate, store, reply.

Deduplication uses the same online `dedup.IncidentIndex` as the replay. The
index lives in memory and is rebuilt from the last 48 hours of stored
complaints when the server starts, so run a single server process (one
uvicorn worker) per database.
"""
from __future__ import annotations

import threading
from datetime import UTC, datetime, timedelta

from . import api_core, replies
from .dedup import IncidentIndex
from .store import Store, hash_phone, mask_phone

CHANNELS = ("whatsapp", "311", "181", "voice", "web")
WINDOW_HOURS = 48
LOCATION_ATTACH_HOURS = 2  # a shared location updates the sender's complaint from the last 2 h


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _round_gps(gps) -> list[float] | None:
    """Keep about 100 m of precision: enough to place a complaint, not a front door."""
    if not gps or len(gps) != 2:
        return None
    return [round(float(gps[0]), 3), round(float(gps[1]), 3)]


class Intake:
    def __init__(self, store: Store, salt: str):
        self.store = store
        self.salt = salt
        self.index = IncidentIndex(window_hours=WINDOW_HOURS)
        self._lock = threading.Lock()

    @staticmethod
    def _citizen(rec: dict) -> str:
        # Complaints without a phone never match on "same citizen", only on text.
        return rec.get("phone_hash") or f"anon:{rec['id']}"

    def rebuild(self) -> int:
        """Reload recent complaints into a fresh dedup index; returns how many."""
        since = (datetime.now(UTC) - timedelta(hours=WINDOW_HOURS)).isoformat(timespec="seconds")
        rows = self.store.complaints_since(since)
        with self._lock:
            self.index = IncidentIndex(window_hours=WINDOW_HOURS)
            for r in rows:
                c = {"id": r["id"], "ts": r["received_at"], "text": r["text"], "parsed": r["parsed"],
                     "citizen": self._citizen(r)}
                inc = self.index.add(c)
                if not c["duplicate"] and r.get("incident"):
                    inc["id"] = r["incident"]  # keep the ids already handed out
        return len(rows)

    def submit(self, text: str, channel: str, phone: str | None = None, gps=None) -> dict:
        text = text.strip()
        gps = _round_gps(gps)
        a = api_core.analyze(text, gps, ticket_id="pending")
        parsed = {k: a[k] for k in ("category", "water_related", "contamination_signal", "illness", "severity",
                                    "locality", "locality_source", "says_unresolved", "engine")}
        lat, lon = (gps if gps else (a["lat"], a["lon"]))
        rec = {"received_at": now_iso(), "channel": channel, "text": text,
               "phone_hash": hash_phone(phone, self.salt), "phone_masked": mask_phone(phone),
               "lat": lat, "lon": lon, "parsed": parsed}
        with self._lock:
            cid = self.store.insert_complaint(rec)
            rec["id"] = cid
            c = {"id": cid, "ts": rec["received_at"], "text": text, "parsed": parsed, "citizen": self._citizen(rec)}
            inc = self.index.add(c)
            if not c["duplicate"]:
                inc["id"] = "INC-" + cid.removeprefix("IMC-")  # unique across restarts
                c["incident"] = inc["id"]
            self.store.set_dedup(cid, c["duplicate"], c["incident"])
        loc = api_core.LOCS.get(parsed["locality"]) if parsed["locality"] else None
        return {
            "id": cid, "received_at": rec["received_at"], "channel": channel, **parsed,
            "locality_name": a["locality_name"], "locality_name_hi": a["locality_name_hi"],
            "lat": lat, "lon": lon, "phone_masked": rec["phone_masked"],
            "duplicate": c["duplicate"], "incident": c["incident"],
            "reply": replies.citizen_ack(parsed, loc, cid),
        }

    def attach_location(self, phone: str, gps) -> dict | None:
        """A sender shared a location: if their last complaint (within 2 h) could not
        be placed, place it now. Returns the updated complaint, or None."""
        ph = hash_phone(phone, self.salt)
        if not ph:
            return None
        since = (datetime.now(UTC) - timedelta(hours=LOCATION_ATTACH_HOURS)).isoformat(timespec="seconds")
        last = self.store.last_complaint_for_phone(ph, since)
        if not last or last["parsed"].get("locality"):
            return None
        gps = _round_gps(gps)
        a = api_core.analyze(last["text"], gps, use_claude=False, ticket_id=last["id"])
        parsed = {**last["parsed"], "locality": a["locality"], "locality_source": a["locality_source"]}
        self.store.update_location(last["id"], gps[0], gps[1], parsed)
        loc = api_core.LOCS.get(parsed["locality"]) if parsed["locality"] else None
        return {"id": last["id"], **parsed, "lat": gps[0], "lon": gps[1],
                "reply": replies.citizen_ack(parsed, loc, last["id"])}
