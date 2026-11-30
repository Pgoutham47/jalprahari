"""The two live operations, shared by the FastAPI server and the in-browser
(Pyodide) build of the static demo, so both give identical answers.

Keep this module (and everything it imports) pure standard library plus the
package's own modules: it runs in the browser. Every module it needs must be
listed in build_static.PY_FILES.
"""
from __future__ import annotations

import time

from . import audit, llm, nlp, replies
from .geo import build_localities

LOCS = build_localities()


def live_ticket_id() -> str:
    """A display ticket id for one-off analyses (not persisted)."""
    return "IMC-LIVE-" + str(int(time.time() * 1000))[-5:]


def analyze(text: str, gps=None, use_claude: bool | None = None, ticket_id: str | None = None) -> dict:
    use = llm.enabled() if use_claude is None else use_claude
    p = nlp.parse(text, gps, LOCS, use_claude=use)
    loc = LOCS.get(p.locality) if p.locality else None
    parsed = p.dict()
    return {**parsed, "locality_name": loc.name if loc else None,
            "locality_name_hi": loc.name_hi if loc else None,
            "lat": loc.lat if loc else None, "lon": loc.lon if loc else None,
            "claude_available": use,
            "reply": replies.citizen_ack(parsed, loc, ticket_id or live_ticket_id())}


def audit_closure(complaint: str, action_taken: str, use_claude: bool | None = None) -> dict:
    use = llm.enabled() if use_claude is None else use_claude
    p = nlp.parse(complaint, None, LOCS)
    c = {"text": complaint, "parsed": p.dict(), "closure": {"action_taken": action_taken}}
    return audit.check(c, {}, use_claude=use)
