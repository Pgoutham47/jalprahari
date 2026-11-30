"""Spatio-temporal anomaly detection and contamination risk scoring.

For every locality, at the end of every day, using only data up to that
day:

1. Signal: k = distinct households reporting a water-quality problem
   (contamination or illness) in the last 3 days. Repeat filers count once.
2. Baseline: the locality's own rate over the previous 4 weeks, shrunk
   towards the city-wide rate so that a quiet locality with no history
   does not alarm on its first complaint.
3. Anomaly: Poisson tail probability p = P(X >= k | baseline). The score
   is -log10(p).
4. Context: network vulnerability (old mains, sewer crossings), PHC
   diarrhoea counts (the same Poisson test), planned works (post-repair
   turbidity is expected), and citizens saying earlier tickets were closed
   without a fix.
5. Level: NORMAL -> WATCH -> WARNING -> OUTBREAK PROBABLE.
"""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import date, timedelta

LEVELS = ["NORMAL", "WATCH", "WARNING", "OUTBREAK_PROBABLE"]
WINDOW = 3
BASELINE_DAYS = 28
GAP = 4  # keep the most recent days out of the baseline so a slow build-up is not absorbed


def poisson_sf(k: int, mu: float) -> float:
    """P(X >= k) for X ~ Poisson(mu)."""
    if k <= 0:
        return 1.0
    mu = max(mu, 1e-9)
    term = math.exp(-mu)
    cdf = term
    for i in range(1, k):
        term *= mu / i
        cdf += term
    return max(1.0 - cdf, 1e-16)


def score(p: float) -> float:
    return round(-math.log10(max(p, 1e-16)), 2)


class Detector:
    def __init__(self, localities: dict, vulnerability: dict[str, tuple[float, list[str]]],
                 planned_works: list[dict]):
        self.locs = localities
        self.vuln = vulnerability
        self.works = planned_works
        self.daily_households: dict[str, dict[date, set]] = defaultdict(lambda: defaultdict(set))
        self.daily_unresolved: dict[str, dict[date, int]] = defaultdict(lambda: defaultdict(int))
        self.health: dict[str, dict[date, int]] = defaultdict(dict)
        self.level: dict[str, str] = {k: "NORMAL" for k in localities}

    def observe_complaint(self, d: date, c: dict) -> None:
        p = c["parsed"]
        if not p["contamination_signal"] or not p["locality"]:
            return
        self.daily_households[p["locality"]][d].add(c["citizen"])
        if p["says_unresolved"]:
            self.daily_unresolved[p["locality"]][d] += 1

    def observe_health(self, d: date, locality: str, cases: int) -> None:
        self.health[locality][d] = cases

    def _window_sum(self, series: dict[date, int], d: date, n: int) -> int:
        return sum(series.get(d - timedelta(days=i), 0) for i in range(n))

    def _rate(self, series_fn, d: date) -> tuple[float, int]:
        start = d - timedelta(days=GAP + BASELINE_DAYS - 1)
        days = [start + timedelta(days=i) for i in range(BASELINE_DAYS)]
        return sum(series_fn(x) for x in days), BASELINE_DAYS

    def evaluate(self, d: date) -> list[dict]:
        out = []
        # City-wide prior (households per locality per day).
        tot, n = 0, 0
        for loc in self.locs:
            s, nd = self._rate(lambda x, loc=loc: len(self.daily_households[loc].get(x, ())), d)
            tot, n = tot + s, n + nd
        city_rate = max(tot / max(n, 1), 0.05)
        for key in self.locs:
            hh = self.daily_households[key]
            k = len(set().union(*(hh.get(d - timedelta(days=i), set()) for i in range(WINDOW))))
            hist, nd = self._rate(lambda x, hh=hh: len(hh.get(x, ())), d)
            alpha = 14.0  # prior strength, in days
            lam = (hist + alpha * city_rate) / (nd + alpha)
            mu = lam * WINDOW
            s_c = score(poisson_sf(k, mu))

            hs = self.health[key]
            h_k = self._window_sum(hs, d, WINDOW)
            h_hist, h_nd = self._rate(lambda x, hs=hs: hs.get(x, 0), d)
            h_mu = max(h_hist / h_nd, 0.2) * WINDOW
            s_h = score(poisson_sf(h_k, h_mu)) if h_k > h_mu else 0.0

            vuln, vreasons = self.vuln.get(key, (0.0, []))
            unresolved = self._window_sum(self.daily_unresolved[key], d, 7)
            works = [w for w in self.works if w["locality"] == key
                     and 0 <= (d - date.fromisoformat(w["date"])).days <= WINDOW + 2]

            level = "NORMAL"
            persisted = self.level[key] != "NORMAL"  # was already on WATCH or above yesterday
            if (s_c >= 2.0 and k >= 3) or (persisted and s_c >= 1.3 and k >= 2):  # hysteresis: no flicker
                level = "WATCH"
            if level == "WATCH" and persisted and ((s_c >= 3.0 and vuln >= 0.5) or s_c >= 6.0 or unresolved >= 3):
                level = "WARNING"
            if works and not (s_h >= 3.0 and h_k >= 10) and level != "NORMAL":
                level = "WATCH"  # expected turbidity after planned works; keep watching
            if level in ("WATCH", "WARNING") and s_h >= 3.0 and h_k >= 10:
                level = "OUTBREAK_PROBABLE"

            # Risk 0-100, banded so it always agrees with the level:
            # NORMAL 0-24, WATCH 25-59, WARNING 60-84, OUTBREAK PROBABLE 85-100.
            raw = min(1.0, (8 * min(s_c, 8) + 25 * vuln + 3 * min(s_h, 6) + 2 * min(unresolved, 5)) / 112)
            lo, hi = {"NORMAL": (0, 24), "WATCH": (25, 59), "WARNING": (60, 84), "OUTBREAK_PROBABLE": (85, 100)}[level]
            risk = round(lo + raw * (hi - lo), 1)
            reasons = []
            if k:
                odds = 10 ** s_c
                luck = "less than 1 in a million" if odds >= 1e6 else f"1 in {odds:,.0f}"
                reasons.append(f"{k} households reported water-quality problems in {WINDOW} days "
                               f"(normal: {mu:.1f}; chance of this by luck: {luck})")
            if s_h >= 2:
                reasons.append(f"PHC diarrhoea cases: {h_k} in {WINDOW} days vs normal {h_mu:.1f}")
            if unresolved:
                reasons.append(f"{unresolved} citizens say earlier complaints were closed without a fix")
            if level != "NORMAL":
                reasons += vreasons
            if works:
                reasons.append(f"Planned works on {works[0]['date']}: {works[0]['work']} - turbidity may be expected")
            prev = self.level[key]
            self.level[key] = level
            out.append({"locality": key, "households_3d": k, "expected_3d": round(mu, 2),
                        "anomaly_score": s_c, "health_cases_3d": h_k, "health_score": s_h,
                        "vulnerability": round(vuln, 2), "unresolved_7d": unresolved,
                        "risk": risk, "level": level, "prev_level": prev, "reasons": reasons})
        return out
