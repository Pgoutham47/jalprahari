"""WhatsApp Cloud API (Meta) webhook helpers (server only).

* `verify_signature` checks X-Hub-Signature-256 (HMAC-SHA256 of the raw body
  with the app secret).
* `extract_messages` pulls text and location messages out of Meta's
  `entry[].changes[].value.messages[]` envelope.
* `send_text` posts a reply through the Graph API with urllib.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import urllib.error
import urllib.request
from collections import OrderedDict

GRAPH_URL = "https://graph.facebook.com/v21.0/{phone_number_id}/messages"
log = logging.getLogger("jalprahari.whatsapp")


def verify_signature(app_secret: str, body: bytes, header: str | None) -> bool:
    if not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header.removeprefix("sha256="))


def extract_messages(payload: dict) -> list[dict]:
    """Flatten a webhook payload into [{id, from, type, text?, gps?}] in order.
    Message types other than text and location are skipped."""
    out = []
    for entry in payload.get("entry") or []:
        for change in entry.get("changes") or []:
            value = change.get("value") or {}
            for m in value.get("messages") or []:
                sender, kind = m.get("from"), m.get("type")
                if not sender:
                    continue
                if kind == "text":
                    body = ((m.get("text") or {}).get("body") or "").strip()
                    if body:
                        out.append({"id": m.get("id"), "from": sender, "type": "text", "text": body})
                elif kind == "location":
                    loc = m.get("location") or {}
                    try:
                        gps = [float(loc["latitude"]), float(loc["longitude"])]
                    except (KeyError, TypeError, ValueError):
                        continue
                    out.append({"id": m.get("id"), "from": sender, "type": "location", "gps": gps})
    return out


class SeenIds:
    """Remember recent message ids so Meta's retries are not processed twice."""

    def __init__(self, size: int = 2000):
        self.size = size
        self._ids: OrderedDict[str, None] = OrderedDict()

    def check_and_add(self, mid: str | None) -> bool:
        """True if `mid` was already seen."""
        if not mid:
            return False
        if mid in self._ids:
            return True
        self._ids[mid] = None
        if len(self._ids) > self.size:
            self._ids.popitem(last=False)
        return False


def send_text(token: str | None, phone_number_id: str | None, to: str, text: str, timeout: float = 10) -> bool:
    """Send a WhatsApp text. Without credentials, log a dry-run line instead."""
    if not (token and phone_number_id):
        log.info("whatsapp_dry_run", extra={"to": "••••••••" + to[-2:], "chars": len(text)})
        return False
    req = urllib.request.Request(
        GRAPH_URL.format(phone_number_id=phone_number_id),
        data=json.dumps({"messaging_product": "whatsapp", "to": to, "type": "text",
                         "text": {"preview_url": False, "body": text[:4096]}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ok = 200 <= resp.status < 300
    except (urllib.error.URLError, TimeoutError) as e:
        log.warning("whatsapp_send_failed", extra={"error": type(e).__name__, "status": getattr(e, "code", None)})
        return False
    log.info("whatsapp_sent", extra={"to": "••••••••" + to[-2:], "ok": ok})
    return ok
