"""Run the full early-warning pipeline over the complaint stream, one day
at a time, as a live system would (no peeking at future data), and write
the replay the dashboard plays back plus an evaluation against the hidden
ground truth.

    python -m jalprahari.pipeline            # offline engines
    python -m jalprahari.pipeline --claude 40 # also run Claude on a sample
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

from . import audit, llm, nlp
from .alerts import make_alert
from .dedup import IncidentIndex
from .detect import LEVELS, Detector
from .geo import build_localities, build_network, vulnerability, Segment


def _pos(c: dict, locs) -> list[float]:
    if c["gps"]:
        return c["gps"]
    loc = locs.get(c["parsed"]["locality"])
    if not loc:
        return None
    r = random.Random(c["id"])
    return [round(loc.lat + r.uniform(-0.003, 0.003), 5), round(loc.lon + r.uniform(-0.003, 0.003), 5)]


def run(sim_path: str = "data/sim.json", out_dir: str = "data", claude_sample: int = 0) -> dict:
    sim = json.loads(Path(sim_path).read_text())
    locs = build_localities()
    net = build_network(locs)
    vuln = {k: vulnerability(net, k) for k in locs}
    complaints = sim["complaints"]

    # 1. Understand every complaint.
    for c in complaints:
        c["parsed"] = nlp.parse_offline(c["text"], c["gps"], locs).dict()

    # Optional: Claude on a random sample, to compare engines.
    claude_cmp = None
    if claude_sample and llm.enabled():
        rng = random.Random(1)
        sample = rng.sample(complaints, min(claude_sample, len(complaints)))
        rows = []
        for c in sample:
            p = nlp.parse_with_claude(c["text"], c["gps"], locs)
            if p:
                rows.append((c, p.dict()))
        claude_cmp = {
            "n": len(rows),
            "category_acc": _acc([(p["category"], c["truth_category"]) for c, p in rows]),
            "locality_acc": _acc([(p["locality"], c["truth_locality"]) for c, p in rows]),
        }

    # 2. Day-by-day: dedup, detect, alert.
    detector = Detector(locs, vuln, sim.get("planned_works", []))
    index = IncidentIndex()
    health_by_day = defaultdict(dict)
    for h in sim["health"]:
        health_by_day[h["date"]][h["locality"]] = h["diarrhoea_cases"]
    by_day = defaultdict(list)
    for c in complaints:
        by_day[c["ts"][:10]].append(c)

    start, end = date.fromisoformat(sim["meta"]["start"]), date.fromisoformat(sim["meta"]["end"])
    days, alerts, level_on = [], [], {}
    open_alert_since: dict[str, str] = {}
    d = start
    while d <= end:
        ds = d.isoformat()
        for c in by_day.get(ds, []):
            index.add(c)
            detector.observe_complaint(d, c)
        for loc, n in health_by_day.get(ds, {}).items():
            detector.observe_health(d, loc, n)
        assessments = detector.evaluate(d)
        day_alerts = []
        for a in assessments:
            level_on[(a["locality"], ds)] = a["level"]
            lvl, prev = LEVELS.index(a["level"]), LEVELS.index(a["prev_level"])
            if a["level"] == "NORMAL":
                open_alert_since.pop(a["locality"], None)
                continue
            if lvl > prev:
                al = make_alert(ds, a, locs[a["locality"]])
                open_alert_since.setdefault(a["locality"], ds)
                al["open_since"] = open_alert_since[a["locality"]]
                al["kind"] = "new" if prev == 0 else "escalated"
                day_alerts.append(al)
            elif a["level"] in ("WARNING", "OUTBREAK_PROBABLE"):
                # Persisting and still unacknowledged in the simulation:
                # move one step up the escalation ladder each day.
                since = date.fromisoformat(open_alert_since.setdefault(a["locality"], ds))
                al = make_alert(ds, a, locs[a["locality"]])
                step = min((d - since).days, len(al["notify"]) - 1)
                al["kind"] = "reminder"
                al["open_since"] = since.isoformat()
                al["notify"] = al["notify"][: step + 1]
                day_alerts.append(al)
        alerts += day_alerts
        days.append({
            "date": ds,
            "assessments": {a["locality"]: a for a in assessments},
            "alerts": day_alerts,
            "health": health_by_day.get(ds, {}),
            "complaints": [{
                "id": c["id"], "ts": c["ts"], "channel": c["channel"], "text": c["text"],
                "pos": _pos(c, locs), "category": c["parsed"]["category"],
                "contamination": c["parsed"]["contamination_signal"], "locality": c["parsed"]["locality"],
                "duplicate": c["duplicate"], "incident": c["incident"],
            } for c in by_day.get(ds, [])],
        })
        d += timedelta(days=1)

    # 3. Audit every closure.
    by_citizen = defaultdict(list)
    for c in complaints:
        by_citizen[c["citizen"]].append(c)
    audit_rows = []
    for c in complaints:
        if not c["parsed"]["water_related"]:
            continue
        ctx = audit.context_for(c, by_citizen, level_on)
        r = audit.check(c, ctx)
        c["audit"] = r
        audit_rows.append({
            "id": c["id"], "locality": c["parsed"]["locality"], "category": c["parsed"]["category"],
            "ts": c["ts"], "closed_at": c["closure"]["closed_at"], "text": c["text"],
            "action_taken": c["closure"]["action_taken"], **r,
        })

    metrics = evaluate(sim, complaints, days, alerts, claude_cmp)
    replay = {
        "meta": sim["meta"],
        "localities": [{
            "key": l.key, "name": l.name, "name_hi": l.name_hi, "lat": l.lat, "lon": l.lon,
            "population": l.population, "vulnerability": vuln[l.key][0], "vuln_reasons": vuln[l.key][1],
        } for l in locs.values()],
        "network": [{"id": s.id, "kind": s.kind, "locality": s.locality, "coords": s.coords,
                     "install_year": s.install_year, "material": s.material,
                     "crosses_sewer": s.crosses_sewer, "note": s.note} for s in net],
        "planned_works": sim.get("planned_works", []),
        "days": days,
        "audit": sorted(audit_rows, key=lambda r: r["ts"]),
        "metrics": metrics,
    }
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "replay.json").write_text(json.dumps(replay, ensure_ascii=False))
    (out / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    return metrics


def _acc(pairs) -> float:
    pairs = list(pairs)
    return round(sum(a == b for a, b in pairs) / max(len(pairs), 1), 3)


def _prf(pred: list[bool], truth: list[bool]) -> dict:
    tp = sum(p and t for p, t in zip(pred, truth))
    fp = sum(p and not t for p, t in zip(pred, truth))
    fn = sum(t and not p for p, t in zip(pred, truth))
    prec = tp / max(tp + fp, 1)
    rec = tp / max(tp + fn, 1)
    return {"precision": round(prec, 3), "recall": round(rec, 3), "tp": tp, "fp": fp, "fn": fn}


def evaluate(sim, complaints, days, alerts, claude_cmp) -> dict:
    meta = sim["meta"]
    ob, decoy = meta["outbreak_locality"], meta["decoy_locality"]
    first_ill = date.fromisoformat(meta["first_illness"])

    def first_day(loc, level):
        idx = LEVELS.index(level)
        for d in days:
            if LEVELS.index(d["assessments"][loc]["level"]) >= idx:
                return d["date"]
        return None

    first = {lvl: first_day(ob, lvl) for lvl in LEVELS[1:]}
    lead = {lvl: (first_ill - date.fromisoformat(v)).days if v else None for lvl, v in first.items()}
    ob_keys = {ob} | {c["truth_locality"] for c in complaints if c["truth_outbreak"]}
    false_warn = sorted({(d["date"], k) for d in days for k, a in d["assessments"].items()
                         if k not in ob_keys and a["level"] in ("WARNING", "OUTBREAK_PROBABLE")})
    false_watch_days = sum(1 for d in days for k, a in d["assessments"].items()
                           if k not in ob_keys and a["level"] == "WATCH")
    decoy_max = max((LEVELS.index(d["assessments"][decoy]["level"]) for d in days), default=0)

    water = [c for c in complaints if c["parsed"]["water_related"] or c["truth_category"] in nlp.WATER_CATEGORIES]
    contam_pred = [c["parsed"]["contamination_signal"] for c in complaints]
    contam_truth = [c["truth_category"] in ("contamination", "illness") for c in complaints]
    ob_complaints = [c for c in complaints if c["truth_locality"] == ob and c["truth_outbreak"]]
    before_ill = [c for c in ob_complaints if c["ts"][:10] < meta["first_illness"]]
    audited = [c for c in complaints if "audit" in c]

    return {
        "complaints_total": len(complaints),
        "parsing": {
            "engine": "offline",
            "category_accuracy": _acc((c["parsed"]["category"], c["truth_category"]) for c in complaints),
            "water_quality_signal": _prf(contam_pred, contam_truth),
            "locality_accuracy": _acc((c["parsed"]["locality"], c["truth_locality"]) for c in complaints),
            "locality_from_text_share": round(sum(c["parsed"]["locality_source"] == "text" for c in complaints) / len(complaints), 3),
            "claude_sample": claude_cmp,
        },
        "dedup": {
            "outbreak_tickets": len(ob_complaints),
            "outbreak_unique_households": len({c["citizen"] for c in ob_complaints}),
            "duplicates_merged": sum(c["duplicate"] for c in complaints),
            "incidents": len({c["incident"] for c in complaints}),
        },
        "early_warning": {
            "outbreak_locality": ob, "first_illness": meta["first_illness"],
            "first_alert_by_level": first, "lead_days_before_first_illness": lead,
            "outbreak_tickets_before_first_illness": len(before_ill),
            "false_warning_locality_days": len(false_warn), "false_warnings": false_warn[:10],
            "watch_locality_days_elsewhere": false_watch_days,
            "decoy_locality": decoy, "decoy_max_level": LEVELS[decoy_max],
        },
        "closure_audit": {
            "audited": len(audited),
            "flagged": sum(c["audit"]["suspect"] for c in audited),
            **_prf([c["audit"]["suspect"] for c in audited], [not c["closure"]["truth_genuine"] for c in audited]),
            "outbreak_closures_before_illness": len(before_ill),
            "outbreak_closures_flagged": sum(c["audit"]["suspect"] for c in before_ill if "audit" in c),
        },
        "alerts_issued": len(alerts),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--claude", type=int, default=0, help="also parse N random complaints with Claude")
    args = ap.parse_args()
    m = run(claude_sample=args.claude)
    print(json.dumps(m, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
