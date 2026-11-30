"""Turn a risk assessment into an actionable alert, in Hindi and English,
with an escalation ladder if nobody acknowledges it."""
from __future__ import annotations

ACTIONS = {
    "WATCH": [
        ("Test residual chlorine at 3 taps in the cluster today", "आज क्लस्टर के 3 नलों पर क्लोरीन जांच करें"),
        ("Call back 3 complainants to confirm the problem", "3 शिकायतकर्ताओं को कॉल करके समस्या की पुष्टि करें"),
    ],
    "WARNING": [
        ("Send a zonal team within 6 hours: chlorine + bacteriological samples",
         "6 घंटे में जोन टीम भेजें: क्लोरीन और जीवाणु जांच के सैंपल"),
        ("Inspect the main where it crosses sewer / drain lines", "जहां मेन लाइन सीवर/नाली के पास से गुजरती है वहां जांच करें"),
        ("Flush the line and arrange tanker supply for affected lanes", "लाइन फ्लश करें, प्रभावित गलियों में टैंकर से पानी दें"),
        ("Reopen tickets closed in this cluster in the last 7 days", "पिछले 7 दिनों में बंद की गई शिकायतें फिर से खोलें"),
    ],
    "OUTBREAK_PROBABLE": [
        ("Stop supply on the suspect main; tanker supply only", "संदिग्ध लाइन से सप्लाई रोकें, केवल टैंकर से पानी"),
        ("Issue a boil-water advisory in Hindi by loudspeaker and SMS", "पानी उबालकर पीने की सलाह लाउडस्पीकर और SMS से दें"),
        ("Alert CMHO: door-to-door ORS and screening, open a health camp",
         "CMHO को सूचित करें: घर-घर ORS, जांच और स्वास्थ्य शिविर"),
    ],
}
ESCALATION = {
    "WATCH": ["Zonal engineer"],
    "WARNING": ["Zonal engineer", "Zonal officer (after 12 h unacknowledged)",
                "Additional Commissioner, water (after 24 h)"],
    "OUTBREAK_PROBABLE": ["Zonal officer", "Municipal Commissioner", "CMHO / district health", "Collector"],
}
LEVEL_HI = {"WATCH": "निगरानी", "WARNING": "चेतावनी", "OUTBREAK_PROBABLE": "संभावित प्रकोप"}


def make_alert(day: str, a: dict, loc) -> dict:
    lvl = a["level"]
    title_en = f"{lvl.replace('_', ' ').title()}: possible drinking-water contamination in {loc.name}"
    title_hi = f"{LEVEL_HI[lvl]}: {loc.name_hi} में पीने के पानी में संभावित प्रदूषण"
    summary_hi = (f"{loc.name_hi} में पिछले 3 दिन में {a['households_3d']} परिवारों ने गंदे/बदबूदार पानी की शिकायत की, "
                  f"जबकि सामान्य संख्या {a['expected_3d']:.1f} है।")
    if a["health_cases_3d"] and a["health_score"] >= 2:
        summary_hi += f" स्वास्थ्य केंद्र पर दस्त के {a['health_cases_3d']} मामले।"
    return {
        "day": day, "locality": a["locality"], "level": lvl, "risk": a["risk"],
        "title_en": title_en, "title_hi": title_hi, "summary_hi": summary_hi,
        "reasons": a["reasons"],
        "actions": [{"en": en, "hi": hi} for en, hi in ACTIONS[lvl]],
        "notify": ESCALATION[lvl],
        "acknowledged": False,
    }
