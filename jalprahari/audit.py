"""Closure auditor: is a "resolved" ticket actually fixed?

CM Helpline reported 97% of complaints "resolved" while only about 72%
were closed with the citizen satisfied. A closure note with no evidence of
work, closed while the problem is still being reported in the same place,
is flagged for re-verification (an IVR or WhatsApp callback to the
citizen) before it can count as resolved.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta

from . import llm

# Phrases typical of closures with no described action (from CM Helpline
# and municipal practice). Specific evidence is what makes a closure credible.
GENERIC = ["निराकरण", "निराकृत", "अवगत", "शिकायत बंद", "resolved", "disposed", "closed", "forwarded",
           "as per rules", "is normal", "concerned", "no problem found", "सामान्य"]
EVIDENCE = [r"\d+(\.\d+)?\s?(mg/l|ppm|hrs?|am|pm|मिनट|घंटे)", r"\b[ws]-\d{2}\b", r"photo|फोटो",
            r"replac|repair|fixed|restored|सुधार|flush|desilt|chlorine|क्लोरीन|ठीक किया|निरीक्षण|visited|verified|बात की",
            r"valve|joint|pump|chamber|line|लाइन|लीकेज"]


def offline_check(c: dict, ctx: dict) -> dict:
    note = c["closure"]["action_taken"]
    t = note.lower()
    evidence = [p for p in EVIDENCE if re.search(p, t)]
    generic = [g for g in GENERIC if g in t]
    reasons = []
    score = 0.0
    if len(evidence) <= 1:
        score += 0.35
        reasons.append("closure note describes no specific action or test")
    if generic and len(evidence) <= 1:
        score += 0.2
        reasons.append("boilerplate wording: " + ", ".join(generic[:2]))
    if len(note) < 45:
        score += 0.1
    if ctx.get("same_citizen_again"):
        score += 0.3
        reasons.append("same citizen complained again within 5 days of closure")
    if ctx.get("cluster_active"):
        score += 0.25
        reasons.append(f"closed while locality was on {ctx['cluster_active']} alert")
    if c["parsed"]["contamination_signal"] and len(evidence) <= 2 and "chlorine" not in t and "क्लोरीन" not in t:
        score += 0.15
        reasons.append("water-quality complaint closed without a water test")
    score = min(score, 1.0)
    return {"suspect": score >= 0.6, "score": round(score, 2), "reasons": reasons, "engine": "offline"}


_SYSTEM = """You audit closed municipal complaints in Indore. Given a citizen complaint and the
officer's action-taken note, decide whether the note shows that the problem was actually
investigated and fixed. A credible note names a concrete action, place or test result. Notes
that only say resolved, forwarded or "supply normal" with no evidence are not credible,
especially for water-quality complaints, which need a water test."""


def claude_check(c: dict, ctx: dict) -> dict | None:
    schema = {
        "type": "object",
        "properties": {
            "evidence_of_action": {"type": "boolean"},
            "addresses_complaint": {"type": "boolean"},
            "reason": {"type": "string"},
        },
        "required": ["evidence_of_action", "addresses_complaint", "reason"],
        "additionalProperties": False,
    }
    user = (f"Complaint: {c['text']}\nAction-taken note: {c['closure']['action_taken']}\n"
            f"Same citizen complained again within 5 days: {bool(ctx.get('same_citizen_again'))}\n"
            f"Locality on contamination alert at closure: {ctx.get('cluster_active') or 'no'}")
    out = llm.structured(_SYSTEM, user, schema, effort="low", max_tokens=1500)
    if not out:
        return None
    suspect = not (out["evidence_of_action"] and out["addresses_complaint"]) or bool(ctx.get("same_citizen_again"))
    return {"suspect": suspect, "score": 0.9 if suspect else 0.1, "reasons": [out["reason"]], "engine": "claude"}


def context_for(c: dict, by_citizen: dict[str, list[dict]], level_on: dict) -> dict:
    closed = datetime.fromisoformat(c["closure"]["closed_at"])
    again = any(closed < datetime.fromisoformat(o["ts"]) <= closed + timedelta(days=5)
                for o in by_citizen.get(c["citizen"], []) if o["id"] != c["id"])
    lvl = level_on.get((c["parsed"]["locality"], closed.date().isoformat()), "NORMAL")
    return {"same_citizen_again": again, "cluster_active": lvl if lvl != "NORMAL" else None}


def check(c: dict, ctx: dict, use_claude: bool = False) -> dict:
    if use_claude:
        r = claude_check(c, ctx)
        if r:
            return r
    return offline_check(c, ctx)
