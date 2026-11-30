"""Messages sent back to citizens, in Hindi first with a short English line.

Pure standard library: shared by the server, the WhatsApp webhook and the
in-browser (Pyodide) build.
"""
from __future__ import annotations

CATEGORY_HI = {
    "illness": "बीमारी",
    "contamination": "पानी की गुणवत्ता",
    "sewer_overflow": "सीवर / नाली ओवरफ्लो",
    "leakage": "पाइप लीकेज",
    "no_supply": "पानी नहीं आया",
    "low_pressure": "कम प्रेशर",
    "garbage": "कचरा",
    "streetlight": "स्ट्रीट लाइट",
    "other": "अन्य",
}


def _name_hi(locality) -> str:
    """Accept a geo.Locality, a dict with name_hi, or a plain string."""
    if isinstance(locality, str):
        return locality
    if isinstance(locality, dict):
        return locality.get("name_hi") or locality.get("locality_name_hi") or locality.get("name") or ""
    return getattr(locality, "name_hi", None) or getattr(locality, "name", "") or ""


def _name_en(locality) -> str:
    if isinstance(locality, str):
        return locality
    if isinstance(locality, dict):
        return locality.get("name") or locality.get("locality_name") or ""
    return getattr(locality, "name", "") or ""


def citizen_ack(parsed: dict, locality, ticket_id: str) -> str:
    """Acknowledgement for a new complaint.

    `parsed` is nlp.Parsed.dict(); `locality` is the matched locality
    (geo.Locality, a dict with name_hi, or None when it could not be placed).
    """
    if not locality:
        return ("🙏 शिकायत मिली। कृपया अपनी लोकेशन 📍 भेजें या मोहल्ले का नाम लिखें, ताकि सही टीम तक पहुँचे।\n"
                "Complaint received. Please share your location so we can route it.")
    category = parsed.get("category") or "other"
    lines = [f"✅ शिकायत दर्ज हुई: {ticket_id}", f"📍 {_name_hi(locality)} · {CATEGORY_HI.get(category, category)}"]
    if parsed.get("illness"):
        lines += ["🚑 उल्टी-दस्त हो तो ORS लें और नज़दीकी स्वास्थ्य केंद्र जाएँ। आपात स्थिति: 108",
                  "स्वास्थ्य विभाग को सूचना दी गई है।"]
        en = "Registered. Take ORS for vomiting or diarrhoea; emergency: 108. The health department has been informed."
    elif parsed.get("contamination_signal"):
        lines += ["जाँच होने तक पानी उबालकर पिएँ।", "आपके इलाके की ऐसी सभी शिकायतें मिलाकर देखी जाती हैं।"]
        en = "Registered. Boil drinking water until it is tested. Complaints from your area are looked at together."
    elif parsed.get("water_related"):
        lines.append("ज़ोनल जल टीम को भेजी गई।")
        en = "Registered and sent to the zonal water team."
    else:
        lines.append("संबंधित विभाग को भेजी गई।")
        en = "Registered and sent to the right department."
    if parsed.get("says_unresolved"):
        lines.append("🔁 आपने बताया कि पिछली शिकायत बिना हल के बंद हुई: उसे दोबारा जाँच के लिए खोला गया है।")
        en += " Your earlier complaint has been reopened for a re-check."
    lines.append(f"{en} Ticket {ticket_id}.")
    return "\n".join(lines)


def locality_advisory(level: str, locality) -> str:
    """Broadcast to residents of a locality when its alert level rises.
    Returns "" for levels that do not warrant a public advisory."""
    hi, en = _name_hi(locality), _name_en(locality) or _name_hi(locality)
    if level == "WARNING":
        return (f"⚠️ जल चेतावनी · {hi}\n"
                "आपके इलाके में कई परिवारों ने गंदे पानी की शिकायत की है। जाँच दल भेजा गया है।\n"
                "• पीने का पानी उबालकर पिएँ\n"
                "• टैंकर से पानी की व्यवस्था की जा रही है\n"
                "• उल्टी-दस्त हो तो ORS लें\n"
                f"Water alert for {en}: boil drinking water, tankers are being arranged, take ORS for diarrhoea.")
    if level == "OUTBREAK_PROBABLE":
        return (f"🚑 स्वास्थ्य सूचना · {hi}\n"
                "नल का पानी न पिएँ। स्वास्थ्य शिविर लगाया जा रहा है। "
                "उल्टी-दस्त होने पर तुरंत नज़दीकी स्वास्थ्य केंद्र जाएँ। आपात स्थिति: 108\n"
                f"Health notice for {en}: do not drink tap water; a health camp is being set up. Emergency: 108.")
    return ""


def help_text() -> str:
    """Reply to a message too short to be a complaint."""
    return ("🙏 नमस्ते! यह जल शिकायत सेवा है। अपनी पानी की समस्या और मोहल्ले का नाम लिखें, या लोकेशन 📍 भेजें।\n"
            "Hello! Describe your water problem and your locality, or share your location.")


def location_received() -> str:
    return ("📍 लोकेशन मिली। अब अपनी समस्या लिखें।\n"
            "Location received. Now describe the problem.")
