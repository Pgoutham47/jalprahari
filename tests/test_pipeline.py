"""End-to-end checks on several simulated cities (offline, no API key needed).

    .venv/bin/python -m pytest -q
"""
import json
import os

import pytest

os.environ["JALPRAHARI_OFFLINE"] = "1"

from jalprahari import nlp, pipeline, simulate  # noqa: E402
from jalprahari.geo import build_localities  # noqa: E402

LOCS = build_localities()


@pytest.mark.parametrize("seed", [1, 4, 7])
def test_early_warning_and_audit(tmp_path, seed):
    sim = tmp_path / "sim.json"
    sim.write_text(json.dumps(simulate.generate(seed), ensure_ascii=False))
    m = pipeline.run(str(sim), str(tmp_path))
    e, a = m["early_warning"], m["closure_audit"]
    assert e["lead_days_before_first_illness"]["WARNING"] >= 7, "should warn at least a week before illness"
    assert e["false_warning_locality_days"] == 0, "no WARNING in localities without contamination"
    assert e["decoy_max_level"] == "WATCH", "post-repair turbidity must not escalate"
    assert a["precision"] > 0.8 and a["recall"] > 0.8
    assert m["dedup"]["outbreak_unique_households"] < m["dedup"]["outbreak_tickets"]


@pytest.mark.parametrize("text,cat,loc", [
    ("भागीरथपुरा गली 4 में नल से बदबूदार पीला पानी आ रहा है", "contamination", "bhagirathpura"),
    ("bhagirath pura me ganda pani pine se ulti dast ho rahe hai", "illness", "bhagirathpura"),
    ("भंवरकुआं गली 6 में चैंबर ओवरफ्लो, गंदा पानी सड़क पर", "sewer_overflow", "bhawarkua"),
    ("Kalani Nagar me pani ka pressure bahut kam hai", "low_pressure", "kalani_nagar"),
    ("Vijay Nagar mein streetlight 3 din se band hai", "streetlight", "vijay_nagar"),
])
def test_offline_parser(text, cat, loc):
    p = nlp.parse_offline(text, None, LOCS)
    assert p.category == cat
    assert p.locality == loc


def test_gps_fallback():
    p = nlp.parse_offline("nal se ganda pani aa raha hai", [22.7306, 75.8656], LOCS)
    assert p.locality == "bhagirathpura" and p.locality_source == "gps"


def test_live_api_core():
    from jalprahari import api_core
    a = api_core.analyze("bhagirath pura me nal se kala badbudar pani", use_claude=False)
    assert a["category"] == "contamination" and a["lat"] and a["locality_name"] == "Bhagirathpura"
    c = api_core.audit_closure("नल से गंदा पानी आ रहा है", "शिकायत का निराकरण कर दिया गया है।", use_claude=False)
    assert c["suspect"]


def test_static_build(tmp_path):
    from jalprahari import build_static
    out = build_static.build(tmp_path / "site")
    for f in ["index.html", "app.js", "engine.js", "replay.json", "py/jalprahari/api_core.py", ".nojekyll"]:
        assert (out / f).exists(), f
