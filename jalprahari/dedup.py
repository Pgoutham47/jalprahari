"""Merge duplicate complaints into incidents.

One household filing five times a day, or ten neighbours describing the
same leak, should count as evidence of one problem in one place, not as
ten unrelated tickets. Two complaints are merged when they are in the same
locality within a short time window and either come from the same citizen
or say nearly the same thing (character-trigram cosine similarity, which
copes with Hinglish spelling variation better than word tokens).
"""
from __future__ import annotations

import math
import re
from collections import Counter
from datetime import datetime, timedelta


def trigrams(text: str) -> Counter:
    t = re.sub(r"[\d\W_]+", " ", text.lower()).strip()
    t = f"  {t}  "
    return Counter(t[i:i + 3] for i in range(len(t) - 2))


def cosine(a: Counter, b: Counter) -> float:
    if not a or not b:
        return 0.0
    dot = sum(v * b.get(k, 0) for k, v in a.items())
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb)


class IncidentIndex:
    """Online deduplication: feed complaints in time order; each one is
    either attached to an open incident or starts a new one."""

    def __init__(self, window_hours: int = 48, sim_threshold: float = 0.55):
        self.window = timedelta(hours=window_hours)
        self.threshold = sim_threshold
        self.incidents: list[dict] = []
        self._by_loc: dict[tuple, list[dict]] = {}

    def add(self, c: dict) -> dict:
        p = c["parsed"]
        ts = datetime.fromisoformat(c["ts"])
        key = (p["locality"], p["contamination_signal"])
        vec = trigrams(c["text"])
        best, best_sim = None, 0.0
        for inc in reversed(self._by_loc.get(key, [])):
            if ts - inc["last_ts"] > self.window:
                break
            if c["citizen"] in inc["citizens"]:
                best, best_sim = inc, 1.0
                break
            sim = cosine(vec, inc["vec"])
            if sim > best_sim:
                best, best_sim = inc, sim
        if best is not None and best_sim >= self.threshold:
            best["complaint_ids"].append(c["id"])
            best["citizens"].add(c["citizen"])
            best["last_ts"] = ts
            best["vec"] = best["vec"] + vec
            best["severity"] = max(best["severity"], p["severity"])
            c["incident"] = best["id"]
            c["duplicate"] = True
            return best
        inc = {
            "id": f"INC-{len(self.incidents) + 1:05d}", "locality": p["locality"], "category": p["category"],
            "contamination_signal": p["contamination_signal"], "first_ts": ts, "last_ts": ts,
            "complaint_ids": [c["id"]], "citizens": {c["citizen"]}, "vec": vec, "severity": p["severity"],
        }
        self.incidents.append(inc)
        self._by_loc.setdefault(key, []).append(inc)
        c["incident"] = inc["id"]
        c["duplicate"] = False
        return inc
