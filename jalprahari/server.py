"""FastAPI server: serves the dashboard, the replay, and live analysis.

    python -m jalprahari.server   # http://localhost:8000
"""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import audit, llm, nlp, pipeline, simulate
from .geo import build_localities

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
WEB = ROOT / "web"
LOCS = build_localities()

app = FastAPI(title="JalPrahari", version="0.1.0")


def ensure_replay() -> Path:
    replay = DATA / "replay.json"
    if not replay.exists():
        if not (DATA / "sim.json").exists():
            simulate.main(str(DATA / "sim.json"))
        pipeline.run(str(DATA / "sim.json"), str(DATA))
    return replay


class AnalyzeIn(BaseModel):
    text: str = Field(min_length=3, max_length=1000)
    gps: list[float] | None = None


class AuditIn(BaseModel):
    complaint: str = Field(min_length=3, max_length=1000)
    action_taken: str = Field(min_length=1, max_length=1000)


@app.get("/api/status")
def status():
    return {"claude": llm.enabled(), "model": llm.MODEL if llm.enabled() else None}


@app.get("/api/replay")
def replay():
    return FileResponse(ensure_replay(), media_type="application/json")


@app.post("/api/analyze")
def analyze(body: AnalyzeIn):
    use = llm.enabled()
    p = nlp.parse(body.text, body.gps, LOCS, use_claude=use)
    loc = LOCS.get(p.locality) if p.locality else None
    return {**p.dict(), "locality_name": loc.name if loc else None,
            "locality_name_hi": loc.name_hi if loc else None, "claude_available": use}


@app.post("/api/audit")
def audit_one(body: AuditIn):
    p = nlp.parse(body.complaint, None, LOCS)
    c = {"text": body.complaint, "parsed": p.dict(), "closure": {"action_taken": body.action_taken}}
    return audit.check(c, {}, use_claude=llm.enabled())


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


app.mount("/", StaticFiles(directory=WEB), name="web")


def main() -> None:
    import uvicorn
    ensure_replay()
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8000")))


if __name__ == "__main__":
    main()
