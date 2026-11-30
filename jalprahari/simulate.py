"""Generate a realistic synthetic complaint stream for Indore.

There is no public 311 / CM Helpline 181 dataset, so the demo runs on
simulated data. It plants a contamination cluster in Bhagirathpura that
follows the public timeline of the December 2025 outbreak:

* about mid-December: residents start reporting foul, discoloured water
* complaints rise for roughly ten days and are closed one ticket at a time
* about 25 December: taste and odour complaints surge
* 27 December: first illness (vomiting / diarrhoea)

Everything else is background noise drawn to look like a normal city:
low-pressure and leak complaints, a harmless post-repair turbidity blip
in Vijay Nagar (a decoy), garbage and streetlight complaints that are not
about water, people who file the same complaint several times a day,
and a mix of genuine and boilerplate closures.

Every record keeps hidden `truth_*` fields so the pipeline can be scored.
"""
from __future__ import annotations

import json
import math
import random
from dataclasses import asdict
from datetime import date, datetime, timedelta
from pathlib import Path

from .geo import build_localities, build_network

START = date(2025, 11, 10)
END = date(2026, 1, 4)
FIRST_ILLNESS = date(2025, 12, 27)
OUTBREAK_AT = "bhagirathpura"
DECOY_AT = "vijay_nagar"

# --- complaint text templates -------------------------------------------
# {loc} = locality alias, {g} = lane number, {lm} = landmark
T = {
    "contamination": {
        "hi": [
            "{loc} गली नंबर {g} में नल से गंदा और बदबूदार पानी आ रहा है",
            "{loc} में पीने का पानी पीला और मटमैला आ रहा है, बदबू भी है",
            "हमारे यहाँ {loc} {lm} के पास नल में नाली जैसा पानी आ रहा है",
            "{loc} में पानी में कीड़े दिख रहे हैं, बहुत बदबू है, कोई सुनवाई नहीं",
            "पानी से सीवर जैसी बदबू आ रही है, {loc} गली {g}",
            "{loc} में 3 दिन से काला पानी आ रहा है, शिकायत की थी फिर भी ठीक नहीं हुआ",
        ],
        "hinglish": [
            "{loc} gali no {g} me nal se ganda pani aa raha hai bahut badbu hai",
            "paani peela aur mitti wala aa raha hai {loc} {lm} ke paas",
            "{loc} mein drinking water me sewage jaisi smell hai pls check",
            "{loc} gali {g} - pani kala aur badbudar, bacche bimar na ho jaye",
            "nal ka pani gandha aa raha h {loc} me, complaint closed kar di par problem same hai",
        ],
        "en": [
            "Dirty smelly water coming from tap in {loc} lane {g}",
            "Yellowish water with sewage smell in {loc} near {lm}",
            "Drinking water in {loc} is contaminated, foul odour, please send team",
        ],
    },
    "illness": {
        "hi": [
            "{loc} में गंदा पानी पीने से घर के 3 लोगों को उल्टी दस्त हो रहे हैं",
            "{loc} गली {g} में कई बच्चे बीमार, उल्टी दस्त, पानी गंदा आ रहा था",
            "दूषित पानी से {loc} में लोग अस्पताल में भर्ती हो रहे हैं",
        ],
        "hinglish": [
            "{loc} me ganda pani pine se ulti dast ho rahe hai, 2 log hospital me",
            "{loc} gali {g} me sabko loose motion aur ulti, pani kharab hai",
        ],
        "en": [
            "Family members vomiting and diarrhoea after drinking tap water in {loc}",
        ],
    },
    "low_pressure": {
        "hi": ["{loc} में पानी का प्रेशर बहुत कम है, टंकी नहीं भरती", "{loc} गली {g} में नल में पानी धीमा आता है"],
        "hinglish": ["{loc} me pani ka pressure bahut kam hai", "{loc} gali {g} low pressure 2 din se"],
        "en": ["Very low water pressure in {loc} lane {g}"],
    },
    "no_supply": {
        "hi": ["{loc} में आज पानी नहीं आया", "{loc} {lm} के पास 2 दिन से नल नहीं आए"],
        "hinglish": ["{loc} me aaj pani nahi aaya", "{loc} gali {g} me supply band hai"],
        "en": ["No water supply today in {loc}"],
    },
    "leakage": {
        "hi": ["{loc} {lm} के पास पाइपलाइन फूटी है, पानी बह रहा है", "{loc} गली {g} में सड़क पर पानी की लाइन लीक"],
        "hinglish": ["{loc} {lm} ke paas pipeline leak hai pani beh raha", "{loc} me main line phooti hui hai"],
        "en": ["Water pipeline leaking on road near {lm}, {loc}"],
    },
    "sewer_overflow": {
        "hi": ["{loc} गली {g} में चैंबर ओवरफ्लो, गंदा पानी सड़क पर", "{loc} में नाली चोक है"],
        "hinglish": ["{loc} me drainage overflow ho raha hai", "{loc} gali {g} chamber choke"],
        "en": ["Sewer chamber overflowing in {loc} lane {g}"],
    },
    "garbage": {
        "hi": ["{loc} में कचरा गाड़ी 2 दिन से नहीं आई"],
        "hinglish": ["{loc} me kachra gadi nahi aayi"],
        "en": ["Garbage not collected in {loc}"],
    },
    "streetlight": {
        "hi": ["{loc} गली {g} की स्ट्रीट लाइट बंद है"],
        "hinglish": ["{loc} gali {g} streetlight kharab"],
        "en": ["Streetlight not working in {loc} lane {g}"],
    },
}
LANDMARKS = ["मंदिर", "चौकी", "school", "दूध डेयरी", "पानी की टंकी", "masjid", "बस स्टॉप", "park", "kirana store"]

GENUINE_CLOSURES = [
    "Zonal team visited {loc} lane {g}. Leaking joint on {seg} replaced, line flushed for 2 hrs, "
    "residual chlorine 0.5 mg/L tested OK. Citizen informed.",
    "Valve at {loc} {lm} repaired, supply restored at 6:40 AM. Photo uploaded.",
    "जोन टीम ने {loc} गली {g} में निरीक्षण किया, लीकेज ठीक किया गया, क्लोरीन जांच 0.4 mg/L, नागरिक से बात की गई",
    "Chamber at {loc} lane {g} desilted by sewer gang, overflow stopped. Before/after photos attached.",
    "Pressure issue in {loc}: booster pump timing changed to 5-7 AM, verified with resident on call.",
    "Leak fixed, gali {g}.",
    "लाइन सुधार दी गई, गली {g}",
    "Supply restored.",
]
BOILERPLATE_CLOSURES = [
    "शिकायत का निराकरण कर दिया गया है।",
    "Complaint resolved.",
    "संबंधित विभाग को अवगत कराया गया। शिकायत बंद।",
    "Forwarded to concerned zonal officer. Closed.",
    "Water supply is normal in the area. Closed.",
    "निराकृत",
    "Action taken as per rules. Disposed.",
    "Team visited {loc}, no problem found at site. Closed.",
    "पानी की जांच की गई, सप्लाई सामान्य है।",
]

CHANNELS = ["311 app", "CM Helpline 181", "WhatsApp", "311 voice"]


def _poisson(rng: random.Random, lam: float) -> int:
    if lam <= 0:
        return 0
    limit, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def outbreak_rate(d: date) -> float:
    """Expected new contamination complaints per day at the outbreak site."""
    t = (d - date(2025, 12, 12)).days
    if t < 0:
        return 0.0
    if t <= 3:
        return 0.9
    if t <= 7:
        return 2.2
    if t <= 10:
        return 4.5
    if t <= 12:
        return 8.0
    if t <= 14:
        return 15.0  # 25-26 Dec taste and odour surge
    if d <= date(2025, 12, 31):
        return 22.0
    return 9.0  # response begins


def outbreak_health(d: date) -> int:
    curve = {date(2025, 12, 27): 14, date(2025, 12, 28): 55, date(2025, 12, 29): 130,
             date(2025, 12, 30): 210, date(2025, 12, 31): 190, date(2026, 1, 1): 150,
             date(2026, 1, 2): 90, date(2026, 1, 3): 55, date(2026, 1, 4): 30}
    return curve.get(d, 0)


def _text(rng: random.Random, cat: str, loc, lang: str, mention_loc: bool) -> str:
    tpl = rng.choice(T[cat][lang])
    alias = rng.choice([a for a in loc.aliases if (a.isascii() == (lang != "hi"))] or loc.aliases)
    s = tpl.format(loc=alias if mention_loc else "", g=rng.randint(1, 14), lm=rng.choice(LANDMARKS))
    s = " ".join(s.split())
    if lang == "hinglish" and rng.random() < 0.3:
        s = s.replace("pani", "paani").replace("hai", "h")
    return s


def generate(seed: int = 7) -> dict:
    rng = random.Random(seed)
    locs = build_localities()
    net = build_network(locs)
    complaints, health = [], []
    citizen_seq = 0
    cid = 0
    days = (END - START).days + 1

    def add(d: date, loc, cat: str, outbreak: bool, citizen: str | None = None, lang: str | None = None):
        nonlocal cid, citizen_seq
        lang = lang or rng.choices(["hi", "hinglish", "en"], weights=[0.5, 0.38, 0.12])[0]
        mention = rng.random() > 0.18
        has_gps = rng.random() < 0.55 or not mention
        if citizen is None:
            citizen_seq += 1
            citizen = f"C{citizen_seq:05d}"
        ts = datetime.combine(d, datetime.min.time()) + timedelta(minutes=rng.randint(330, 1350))
        cid += 1
        jitter = 0.0035
        rec = {
            "id": f"IMC-{d.strftime('%y%m%d')}-{cid:05d}",
            "ts": ts.isoformat(timespec="minutes"),
            "channel": rng.choice(CHANNELS),
            "citizen": citizen,
            "text": _text(rng, cat, loc, lang, mention),
            "gps": ([round(loc.lat + rng.uniform(-jitter, jitter), 5), round(loc.lon + rng.uniform(-jitter, jitter), 5)]
                    if has_gps else None),
            "truth_locality": loc.key,
            "truth_category": cat,
            "truth_outbreak": outbreak,
            "truth_lang": lang,
        }
        complaints.append(rec)
        return rec

    base_rates = {"low_pressure": 0.55, "no_supply": 0.35, "leakage": 0.3, "sewer_overflow": 0.3,
                  "garbage": 0.45, "streetlight": 0.25, "contamination": 0.09}
    for di in range(days):
        d = START + timedelta(days=di)
        for loc in locs.values():
            scale = loc.population / 40000
            for cat, lam in base_rates.items():
                for _ in range(_poisson(rng, lam * scale)):
                    add(d, loc, cat, False)
            # Normal background diarrhoea seen at the local PHC.
            cases = _poisson(rng, 0.6 * scale)
            if loc.key == OUTBREAK_AT:
                cases += outbreak_health(d)
            for nb in locs[OUTBREAK_AT].neighbours[:2]:
                if loc.key == nb:
                    cases += outbreak_health(d) // 12
            health.append({"date": d.isoformat(), "locality": loc.key, "diarrhoea_cases": cases})

        # Planted outbreak: unique citizens + repeat filers.
        loc = locs[OUTBREAK_AT]
        n = _poisson(rng, outbreak_rate(d))
        for _ in range(n):
            cat = "illness" if d >= FIRST_ILLNESS and rng.random() < 0.45 else "contamination"
            first = add(d, loc, cat, True)
            if rng.random() < 0.22:  # files again, same day or next
                for _ in range(rng.randint(1, 4)):
                    add(d + timedelta(days=rng.randint(0, 1)), loc, cat, True,
                        citizen=first["citizen"], lang=first["truth_lang"])
        # Light spillover into the next-door locality.
        if outbreak_rate(d) > 3:
            nb = locs[loc.neighbours[0]]
            for _ in range(_poisson(rng, outbreak_rate(d) * 0.12)):
                add(d, nb, "contamination", True)

        # Decoy: harmless turbidity after a planned main repair.
        if d in (date(2025, 11, 27), date(2025, 11, 28)):
            for _ in range(4):
                add(d, locs[DECOY_AT], "contamination", False)

    # --- closures -------------------------------------------------------
    for c in complaints:
        d = datetime.fromisoformat(c["ts"])
        loc = locs[c["truth_locality"]]
        # During the outbreak, tickets were closed one at a time without a fix.
        p_fake = 0.85 if c["truth_outbreak"] and d.date() < FIRST_ILLNESS else 0.28
        fake = rng.random() < p_fake
        tpl = rng.choice(BOILERPLATE_CLOSURES if fake else GENUINE_CLOSURES)
        seg = next(s.id for s in net if s.locality == loc.key and s.kind == "water")
        c["closure"] = {
            "closed_at": (d + timedelta(hours=rng.randint(6, 70))).isoformat(timespec="minutes"),
            "action_taken": tpl.format(loc=loc.name, g=rng.randint(1, 14), lm=rng.choice(LANDMARKS), seg=seg),
            "truth_genuine": not fake,
        }

    complaints = [c for c in complaints if c["ts"][:10] <= END.isoformat()]
    complaints.sort(key=lambda c: c["ts"])
    return {
        "meta": {"start": START.isoformat(), "end": END.isoformat(), "first_illness": FIRST_ILLNESS.isoformat(),
                 "outbreak_locality": OUTBREAK_AT, "decoy_locality": DECOY_AT, "seed": seed,
                 "note": ("Synthetic data. Timeline modelled on public reporting of the "
                          "Dec 2025 Bhagirathpura outbreak.")},
        "planned_works": [
            {"locality": DECOY_AT, "date": "2025-11-26", "work": "Main valve replacement on W-06; flushing scheduled"},
            {"locality": "navlakha", "date": "2025-12-08", "work": "New service connections"},
        ],
        "localities": [asdict(loc) for loc in locs.values()],
        "network": [asdict(s) for s in net],
        "complaints": complaints,
        "health": health,
    }


def main(out: str = "data/sim.json") -> None:
    data = generate()
    p = Path(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    n_out = sum(c["truth_outbreak"] for c in data["complaints"])
    print(f"wrote {p}: {len(data['complaints'])} complaints ({n_out} outbreak-linked), "
          f"{len(data['health'])} health rows")


if __name__ == "__main__":
    main()
