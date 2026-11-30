"""The two live operations, shared by the FastAPI server and the in-browser
(Pyodide) build of the static demo, so both give identical answers."""
from __future__ import annotations

from . import audit, llm, nlp
from .geo import build_localities

LOCS = build_localities()


def analyze(text: str, gps=None, use_claude: bool | None = None) -> dict:
    use = llm.enabled() if use_claude is None else use_claude
    p = nlp.parse(text, gps, LOCS, use_claude=use)
    loc = LOCS.get(p.locality) if p.locality else None
    return {**p.dict(), "locality_name": loc.name if loc else None,
            "locality_name_hi": loc.name_hi if loc else None,
            "lat": loc.lat if loc else None, "lon": loc.lon if loc else None,
            "claude_available": use}


def audit_closure(complaint: str, action_taken: str, use_claude: bool | None = None) -> dict:
    use = llm.enabled() if use_claude is None else use_claude
    p = nlp.parse(complaint, None, LOCS)
    c = {"text": complaint, "parsed": p.dict(), "closure": {"action_taken": action_taken}}
    return audit.check(c, {}, use_claude=use)
