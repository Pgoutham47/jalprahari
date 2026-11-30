"""Complaint understanding: Hindi / Hinglish / English text -> structured signal.

Two engines share one output shape:
* `parse_offline` - a transparent multilingual lexicon + gazetteer, no network.
* `parse_with_claude` - Claude with a strict JSON schema, for messy real-world text.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass

from . import llm
from .geo import Locality, haversine_m

CATEGORIES = ["illness", "contamination", "sewer_overflow", "leakage", "no_supply",
              "low_pressure", "garbage", "streetlight", "other"]
WATER_CATEGORIES = {"illness", "contamination", "sewer_overflow", "leakage", "no_supply", "low_pressure"}

# Ordered by priority: the first category whose cues match wins.
LEXICON: list[tuple[str, list[str]]] = [
    ("illness", ["उल्टी", "दस्त", "बीमार", "अस्पताल", "भर्ती", "ulti", "dast", "loose motion", "vomit",
                 "diarrh", "bimar", "hospital", "fever", "बुखार"]),
    ("contamination", ["गंदा", "बदबू", "पीला", "मटमैला", "काला पानी", "कीड़े", "नाली जैसा", "सीवर जैसी",
                       "दूषित", "ganda", "gandha", "badbu", "peela", "mitti", "kala pani", "pani kala", "keede", "kide",
                       "sewage", "smell", "odour", "odor", "dirty", "yellow", "contaminat", "muddy"]),
    ("sewer_overflow", ["चैंबर", "ओवरफ्लो", "नाली चोक", "chamber", "overflow", "drainage", "choke", "sewer"]),
    ("leakage", ["लीक", "फूटी", "बह रहा", "leak", "phooti", "beh raha", "burst"]),
    ("no_supply", ["पानी नहीं आया", "नल नहीं आए", "nahi aaya", "supply band", "no water", "no supply"]),
    ("low_pressure", ["प्रेशर", "धीमा", "pressure", "dheema", "slow"]),
    ("garbage", ["कचरा", "kachra", "garbage", "waste"]),
    ("streetlight", ["स्ट्रीट लाइट", "streetlight", "street light"]),
]
SEVERE_CUES = ["बच्चे", "bacche", "children", "कीड़े", "keede", "worm", "hospital", "अस्पताल", "भर्ती", "कई"]
REPEAT_CUES = ["फिर भी", "closed kar di", "complaint closed", "problem same", "कोई सुनवाई नहीं"]


@dataclass
class Parsed:
    category: str
    water_related: bool
    contamination_signal: bool  # water-quality complaint (smell, colour, worms) or illness
    illness: bool
    severity: int  # 1 routine, 2 quality problem, 3 health risk
    locality: str | None
    locality_source: str  # "text" | "gps" | "none"
    says_unresolved: bool  # citizen says an earlier complaint was closed without a fix
    engine: str

    def dict(self) -> dict:
        return asdict(self)


def _norm(s: str) -> str:
    return unicodedata.normalize("NFC", s).lower()


def _match_locality(text: str, locs: dict[str, Locality]) -> str | None:
    t = _norm(text)
    best, best_len = None, 0
    for loc in locs.values():
        for a in loc.aliases:
            a_n = _norm(a)
            if a_n in t and len(a_n) > best_len:
                best, best_len = loc.key, len(a_n)
    return best


def _nearest(gps, locs: dict[str, Locality], max_m: float = 1500) -> str | None:
    if not gps:
        return None
    d, key = min((haversine_m(gps[0], gps[1], loc.lat, loc.lon), loc.key) for loc in locs.values())
    return key if d <= max_m else None


def parse_offline(text: str, gps, locs: dict[str, Locality]) -> Parsed:
    t = _norm(text)
    cat = "other"
    for c, cues in LEXICON:
        if any(_norm(cue) in t for cue in cues):
            cat = c
            break
    # "नाली जैसा पानी" (water like a drain) is a quality complaint, not an overflow.
    if cat == "sewer_overflow" and re.search(r"(नल|nal|tap|पीने|drinking|paani|pani|पानी)", t) and \
            re.search(r"(जैसा|jaisa|jaisi|smell|बदबू|badbu)", t):
        cat = "contamination"
    # "चैंबर ओवरफ्लो, गंदा पानी सड़क पर" is dirty water on the street, not in the tap.
    tap = re.search(r"(नल|\bnal\b|\btap\b|पीने|drinking|peene|pine)", t)
    if cat == "contamination" and not tap and any(_norm(cue) in t for cue in LEXICON[2][1]):
        cat = "sewer_overflow"
    illness = cat == "illness"
    contam = cat in ("contamination", "illness")
    sev = 3 if illness else 2 if contam else 1
    if contam and any(_norm(c) in t for c in SEVERE_CUES):
        sev = 3
    loc = _match_locality(text, locs)
    src = "text" if loc else "none"
    if not loc:
        loc = _nearest(gps, locs)
        src = "gps" if loc else "none"
    return Parsed(category=cat, water_related=cat in WATER_CATEGORIES, contamination_signal=contam,
                  illness=illness, severity=sev, locality=loc, locality_source=src,
                  says_unresolved=any(_norm(c) in t for c in REPEAT_CUES), engine="offline")


_SYSTEM = """You triage citizen complaints for the Indore Municipal Corporation water department.
Complaints arrive in Hindi, Hinglish (Hindi in Roman script) or English, often informal and misspelt.

For each complaint decide:
- category: the main issue. "contamination" = water that looks, smells or tastes wrong (dirty, yellow, black, sewage smell, worms). "illness" = people sick (vomiting, diarrhoea, hospital) linked to water. "sewer_overflow" = drains or chambers overflowing on the street, not tap water.
- locality: the key of the Indore locality the complaint is in, using the gazetteer below. Names may be misspelt or given as a well-known landmark or street inside the locality; use your knowledge of Indore only when you are confident. Use "unknown" if the text does not place the complaint.
- severity: 1 routine service issue, 2 water-quality problem, 3 health risk (illness, children affected, worms, many households).
- says_unresolved: true if the citizen says an earlier complaint was closed or ignored without a fix.
If a complaint mentions several issues, pick the one that matters most for public health.

Gazetteer (key: names):
{gazetteer}"""  # noqa: E501 (prompt text, kept verbatim)


def parse_with_claude(text: str, gps, locs: dict[str, Locality]) -> Parsed | None:
    gaz = "\n".join(f"{loc.key}: {loc.name}, {loc.name_hi}, {', '.join(loc.aliases)}" for loc in locs.values())
    schema = {
        "type": "object",
        "properties": {
            "category": {"type": "string", "enum": CATEGORIES},
            "locality": {"type": "string", "enum": [*locs.keys(), "unknown"]},
            "severity": {"type": "integer", "enum": [1, 2, 3]},
            "says_unresolved": {"type": "boolean"},
        },
        "required": ["category", "locality", "severity", "says_unresolved"],
        "additionalProperties": False,
    }
    out = llm.structured(_SYSTEM.format(gazetteer=gaz), f"Complaint: {text}", schema, effort="low")
    if not out:
        return None
    cat = out["category"]
    loc = out["locality"] if out["locality"] != "unknown" else None
    src = "text" if loc else "none"
    if not loc:
        loc = _nearest(gps, locs)
        src = "gps" if loc else "none"
    return Parsed(category=cat, water_related=cat in WATER_CATEGORIES,
                  contamination_signal=cat in ("contamination", "illness"), illness=cat == "illness",
                  severity=int(out["severity"]), locality=loc, locality_source=src,
                  says_unresolved=bool(out["says_unresolved"]), engine="claude")


def parse(text: str, gps, locs: dict[str, Locality], use_claude: bool = False) -> Parsed:
    if use_claude:
        p = parse_with_claude(text, gps, locs)
        if p:
            return p
    return parse_offline(text, gps, locs)
