"""CSV exports for officers (server only): alert episodes and flagged closures.

Files are UTF-8 with a byte-order mark so Excel shows Hindi correctly.
"""
from __future__ import annotations

import csv
import io

from . import workflow
from .detect import LEVELS

BOM = "﻿"


def alert_episodes(replay: dict, upto: str) -> list[dict]:
    """One entry per alert episode (locality + open_since) issued on or before `upto`."""
    names = {loc["key"]: loc for loc in replay["localities"]}
    days = [d for d in replay["days"] if d["date"] <= upto]
    eps: dict[str, dict] = {}
    for d in days:
        for al in d["alerts"]:
            key = f"{al['locality']}:{al['open_since']}"
            ep = eps.setdefault(key, {"key": key, "locality": al["locality"], "opened": al["open_since"],
                                      "highest_level": "NORMAL", "closed": None})
            if LEVELS.index(al["level"]) > LEVELS.index(ep["highest_level"]):
                ep["highest_level"] = al["level"]
    # Current level and whether the episode is still running on `upto`.
    for ep in eps.values():
        loc = ep["locality"]
        last = None
        for d in days:
            if d["date"] < ep["opened"]:
                continue
            a = d["assessments"].get(loc)
            if a is None:
                continue
            if a["level"] == "NORMAL" and d["date"] > ep["opened"]:
                ep["closed"] = d["date"]
                break
            last = a
        a = last or {}
        ep["current_level"] = "NORMAL" if ep["closed"] else a.get("level", ep["highest_level"])
        ep["risk"] = a.get("risk")
        ep["households_3d"] = a.get("households_3d")
        info = names.get(loc, {})
        ep["locality_name"] = info.get("name", loc)
        ep["locality_name_hi"] = info.get("name_hi", "")
    return sorted(eps.values(), key=lambda e: (e["opened"], e["locality"]))


def _csv(header: list[str], rows: list[list]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    w.writerows(rows)
    return BOM + buf.getvalue()


def alerts_csv(replay: dict, upto: str, actions: dict[str, list[dict]]) -> str:
    rows = []
    for ep in alert_episodes(replay, upto):
        st = workflow.build(ep["key"], actions.get(ep["key"], []))
        rows.append([ep["key"], ep["locality_name"], ep["locality_name_hi"], ep["opened"], ep["closed"] or "",
                     ep["current_level"], ep["highest_level"], ep["risk"], ep["households_3d"], st["status"],
                     st["assignee"] or "", "" if st["last_chlorine_mg_l"] is None else st["last_chlorine_mg_l"]])
    return _csv(["alert_key", "locality", "locality_hi", "opened", "closed", "current_level", "highest_level",
                 "risk", "households_3d", "status", "assignee", "last_chlorine_mg_l"], rows)


def closures_csv(replay: dict) -> str:
    names = {loc["key"]: loc["name"] for loc in replay["localities"]}
    rows = [[r["id"], names.get(r["locality"], r["locality"] or ""), r["category"], r["ts"], r["closed_at"],
             r["action_taken"], "; ".join(r.get("reasons") or []), r.get("score")]
            for r in replay.get("audit", []) if r.get("suspect")]
    return _csv(["id", "locality", "category", "filed", "closed", "closure_note", "reasons", "score"], rows)
