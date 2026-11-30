"""Indore localities and a simulated water / sewer network.

Locality centroids are approximate (good to a few hundred metres) and are used
only to place simulated complaints on a real map. The pipe and sewer network is
synthetic: Indore's real network data is not public. Swap in the IMC GIS layer
when it is available.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# (key, English name, Hindi name, lat, lon, landmarks / spelling variants)
_LOCALITIES = [
    ("bhagirathpura", "Bhagirathpura", "भागीरथपुरा", 22.7305, 75.8655,
     ["bhagirathpura", "bhagirath pura", "bhagirathpur", "भागीरथपुरा", "भगीरथपुरा"]),
    ("rajwada", "Rajwada", "राजवाड़ा", 22.7186, 75.8553,
     ["rajwada", "rajbada", "राजवाड़ा", "राजबाड़ा"]),
    ("malharganj", "Malharganj", "मल्हारगंज", 22.7235, 75.8420,
     ["malharganj", "malhar ganj", "मल्हारगंज"]),
    ("pardeshipura", "Pardeshipura", "परदेशीपुरा", 22.7385, 75.8705,
     ["pardeshipura", "pardesipura", "परदेशीपुरा"]),
    ("banganga", "Banganga", "बाणगंगा", 22.7470, 75.8480,
     ["banganga", "baan ganga", "बाणगंगा", "बानगंगा"]),
    ("palasia", "Palasia", "पलासिया", 22.7244, 75.8839,
     ["palasia", "palasiya", "पलासिया"]),
    ("vijay_nagar", "Vijay Nagar", "विजय नगर", 22.7533, 75.8937,
     ["vijay nagar", "vijaynagar", "विजय नगर", "विजयनगर"]),
    ("khajrana", "Khajrana", "खजराना", 22.7340, 75.9070,
     ["khajrana", "खजराना"]),
    ("bengali_square", "Bengali Square", "बंगाली चौराहा", 22.7215, 75.9060,
     ["bengali square", "bengali chauraha", "बंगाली चौराहा"]),
    ("navlakha", "Navlakha", "नवलखा", 22.7040, 75.8780,
     ["navlakha", "naulakha", "नवलखा"]),
    ("bhawarkua", "Bhawarkua", "भंवरकुआं", 22.6926, 75.8673,
     ["bhawarkua", "bhanwarkuan", "bhawarkuan", "भंवरकुआं"]),
    ("musakhedi", "Musakhedi", "मूसाखेड़ी", 22.7000, 75.8900,
     ["musakhedi", "moosakhedi", "मूसाखेड़ी"]),
    ("sudama_nagar", "Sudama Nagar", "सुदामा नगर", 22.6996, 75.8296,
     ["sudama nagar", "sudamanagar", "सुदामा नगर"]),
    ("annapurna", "Annapurna", "अन्नपूर्णा", 22.6950, 75.8390,
     ["annapurna", "अन्नपूर्णा"]),
    ("rajendra_nagar", "Rajendra Nagar", "राजेंद्र नगर", 22.6770, 75.8340,
     ["rajendra nagar", "rajendranagar", "राजेंद्र नगर"]),
    ("sukhliya", "Sukhliya", "सुखलिया", 22.7600, 75.8700,
     ["sukhliya", "sukhaliya", "सुखलिया"]),
    ("scheme_78", "Scheme No. 78", "स्कीम 78", 22.7610, 75.8950,
     ["scheme 78", "scheme no 78", "scheme no. 78", "स्कीम 78"]),
    ("nipania", "Nipania", "निपानिया", 22.7650, 75.9150,
     ["nipania", "nipaniya", "निपानिया"]),
    ("kalani_nagar", "Kalani Nagar", "कालानी नगर", 22.7270, 75.8150,
     ["kalani nagar", "kalaninagar", "कालानी नगर"]),
    ("juni_indore", "Juni Indore", "जूनी इंदौर", 22.7120, 75.8620,
     ["juni indore", "जूनी इंदौर"]),
]


@dataclass
class Locality:
    key: str
    name: str
    name_hi: str
    lat: float
    lon: float
    aliases: list[str]
    population: int = 0
    unsewered_share: float = 0.0  # share of households not on the sewer network
    neighbours: list[str] = field(default_factory=list)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def build_localities() -> dict[str, Locality]:
    # Simulated attributes. Older, denser inner-city areas get higher
    # unsewered shares; that mirrors the NGT finding that 910 illegal
    # colonies sit outside the official sewage estimate.
    inner = {"bhagirathpura", "rajwada", "malharganj", "pardeshipura", "banganga", "juni_indore", "khajrana"}
    locs: dict[str, Locality] = {}
    for i, (key, name, hi, lat, lon, aliases) in enumerate(_LOCALITIES):
        locs[key] = Locality(
            key=key, name=name, name_hi=hi, lat=lat, lon=lon, aliases=aliases,
            population=28000 + (i * 7919) % 30000,
            unsewered_share=0.32 if key in inner else 0.08 + (i % 4) * 0.03,
        )
    for a in locs.values():
        dists = sorted(
            (haversine_m(a.lat, a.lon, b.lat, b.lon), b.key) for b in locs.values() if b.key != a.key
        )
        a.neighbours = [k for d, k in dists if d < 2600][:4]
    return locs


@dataclass
class Segment:
    """One stretch of water main or sewer line (simulated)."""
    id: str
    kind: str  # "water" | "sewer"
    locality: str
    coords: list[tuple[float, float]]
    install_year: int
    material: str
    crosses_sewer: bool = False  # water main runs under or beside a sewer / open drain
    note: str = ""


def build_network(locs: dict[str, Locality]) -> list[Segment]:
    """A small synthetic network: one feeder main per locality from the
    nearest reservoir, plus a sewer line. Deterministic, so the demo is
    reproducible."""
    reservoirs = [(22.7400, 75.8600), (22.7050, 75.8500), (22.7500, 75.9000)]
    segs: list[Segment] = []
    for i, loc in enumerate(locs.values()):
        rlat, rlon = min(reservoirs, key=lambda r: haversine_m(r[0], r[1], loc.lat, loc.lon))
        old = loc.unsewered_share > 0.2
        segs.append(Segment(
            id=f"W-{i:02d}", kind="water", locality=loc.key,
            coords=[(rlat, rlon), (loc.lat + 0.0015, loc.lon - 0.001), (loc.lat, loc.lon)],
            install_year=1978 + (i * 3) % 20 if old else 2005 + i % 12,
            material="CI (cast iron)" if old else "DI (ductile iron)",
            crosses_sewer=old and i % 2 == 0,
        ))
        segs.append(Segment(
            id=f"S-{i:02d}", kind="sewer", locality=loc.key,
            coords=[(loc.lat - 0.002, loc.lon - 0.002), (loc.lat + 0.001, loc.lon + 0.0015)],
            install_year=1990 + i % 25, material="RCC",
        ))
    # The real failure point in the Dec 2025 incident: a main running under a
    # toilet block with no septic tank. Encode it as a known vulnerability.
    for s in segs:
        if s.locality == "bhagirathpura" and s.kind == "water":
            s.crosses_sewer = True
            s.install_year = 1984
            s.material = "CI (cast iron)"
            s.note = "Main runs beneath a public toilet block with no septic tank"
    return segs


def vulnerability(segs: list[Segment], locality: str, now_year: int = 2025) -> tuple[float, list[str]]:
    """0..1 score for how likely the locality's network is to admit sewage,
    plus human-readable reasons."""
    score, reasons = 0.0, []
    for s in segs:
        if s.locality != locality or s.kind != "water":
            continue
        age = now_year - s.install_year
        if age >= 35:
            score += 0.35
            reasons.append(f"{s.id}: {age}-year-old {s.material} main")
        elif age >= 20:
            score += 0.15
        if s.crosses_sewer:
            score += 0.35
            reasons.append(f"{s.id}: water main crosses a sewer / drain line")
        if s.note:
            score += 0.15
            reasons.append(f"{s.id}: {s.note}")
    return min(score, 1.0), reasons
