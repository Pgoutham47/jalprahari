"""Build the Build 2036 prototype deck on Hack2skill's official template.

    deck/.venv-deck/bin/python deck/build_deck.py

Keeps each template slide's branded background (header logos, red footer) and
replaces the template prompts with JalPrahari content.
"""
from __future__ import annotations

import io
from pathlib import Path

import qrcode
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "template" / "build2036_template.pptx"
OUT = HERE / "JalPrahari_Build2036_Deck.pptx"
SHOTS = HERE / "shots"

GITHUB = "https://github.com/Pgoutham47/jalprahari"
DEMO = "https://pgoutham47.github.io/jalprahari/"
VIDEO = "https://youtu.be/TDASzHGjyhM"

FONT = "Arial"
INK = RGBColor(0x11, 0x18, 0x27)
INK2 = RGBColor(0x37, 0x41, 0x51)
MUTED = RGBColor(0x6B, 0x72, 0x80)
NAVY = RGBColor(0x0B, 0x3B, 0x5C)
BLUE = RGBColor(0x03, 0x69, 0xA1)
SKY = RGBColor(0xE0, 0xF2, 0xFE)
RED = RGBColor(0xE1, 0x06, 0x00)
RED_SOFT = RGBColor(0xFD, 0xEC, 0xEC)
CARD = RGBColor(0xF4, 0xF6, 0xF9)
LINE = RGBColor(0xE2, 0xE8, 0xF0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x15, 0x80, 0x3D)
GREEN_SOFT = RGBColor(0xE8, 0xF6, 0xEC)
ORANGE = RGBColor(0xEA, 0x58, 0x0C)
AMBER = RGBColor(0xD9, 0x77, 0x06)

L, R = 0.55, 9.45          # content margins (in)
W = R - L
TITLE_Y = 0.93
TOP = 1.62                 # content top
BOTTOM = 5.3               # content bottom (red footer starts at 5.5)


# --------------------------------------------------------------------------- helpers
def clear_slide(slide):
    """Remove everything except the template's full-bleed background picture."""
    for shp in list(slide.shapes):
        is_bg = shp.shape_type == 13 and shp.width > Inches(9)
        if not is_bg:
            shp._element.getparent().remove(shp._element)


def text(slide, x, y, w, h, paras, *, anchor="top", wrap=True, name=None, inset=0.0):
    """paras: list of paragraphs; each paragraph is a dict:
    {runs: [(text, {size, bold, color, italic})], align, space_after, space_before, line}"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = wrap
    tf.auto_size = None
    for side in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, side, Inches(inset))
    tf.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE, "bottom": MSO_ANCHOR.BOTTOM}[anchor]
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[p.get("align", "l")]
        if "space_after" in p:
            para.space_after = Pt(p["space_after"])
        if "space_before" in p:
            para.space_before = Pt(p["space_before"])
        if "line" in p:
            para.line_spacing = p["line"]
        for t, st in p["runs"]:
            r = para.add_run()
            r.text = t
            f = r.font
            f.name = FONT
            f.size = Pt(st.get("size", 11))
            f.bold = st.get("bold", False)
            f.italic = st.get("italic", False)
            f.color.rgb = st.get("color", INK)
    return tb


def P(*runs, **kw):
    """Paragraph from runs; a run is a str or (str, style)."""
    rs = [(r, {}) if isinstance(r, str) else r for r in runs]
    base = {k: kw.pop(k) for k in ("size", "bold", "color", "italic") if k in kw}
    rs = [(t, {**base, **st}) for t, st in rs]
    return {"runs": rs, **kw}


def box(slide, x, y, w, h, fill=CARD, line=None, radius=0.08, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = min(0.5, radius / min(w, h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(0.75)
    s.shadow.inherit = False
    s.text_frame.text = ""
    return s


def badge(slide, x, y, d, label, fill=NAVY, color=WHITE, size=11):
    c = box(slide, x, y, d, d, fill=fill, shape=MSO_SHAPE.OVAL)
    tf = c.text_frame
    for side in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, side, Inches(0))
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.color.rgb = color
    return c


def title(slide, t, sub=None):
    text(slide, L, TITLE_Y, W, 0.42, [P((t, {"size": 20, "bold": True, "color": INK}))], name="Title")
    if sub:
        text(slide, L, TITLE_Y + 0.37, W, 0.26, [P((sub, {"size": 10.5, "color": MUTED}))], name="Subtitle")


def picture(slide, path, x, y, w=None, h=None, border=True):
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y),
                                   Inches(w) if w else None, Inches(h) if h else None)
    if border:
        pic.line.color.rgb = LINE
        pic.line.width = Pt(0.75)
    return pic


def arrow(slide, x1, y1, x2, y2, color=MUTED, width=1.5):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd", {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)
    return c


def qr_png(url):
    q = qrcode.QRCode(border=1, box_size=10)
    q.add_data(url)
    q.make(fit=True)
    img = q.make_image(fill_color="#0B3B5C", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


def caption(slide, x, y, w, t):
    text(slide, x, y, w, 0.3, [P((t, {"size": 9, "color": MUTED, "italic": True}))])


def card_block(slide, x, y, w, h, heading, body_paras, *, num=None, fill=CARD, head_color=INK, name=None):
    box(slide, x, y, w, h, fill=fill, name=name)
    tx = x + 0.15
    if num is not None:
        badge(slide, x + 0.15, y + 0.15, 0.34, str(num), size=10)
        text(slide, x + 0.58, y + 0.13, w - 0.7, 0.4, [P((heading, {"size": 11.5, "bold": True, "color": head_color}))], anchor="middle")
        body_y = y + 0.58
    else:
        text(slide, tx, y + 0.13, w - 0.3, 0.32, [P((heading, {"size": 12, "bold": True, "color": head_color}))])
        body_y = y + 0.48
    text(slide, tx, body_y, w - 0.3, h - (body_y - y) - 0.1, body_paras)


def bullets(items, size=10, color=INK2, space=4, mark="•", mark_color=None):
    out = []
    for it in items:
        runs = [(f"{mark}  ", {"size": size, "color": mark_color or BLUE, "bold": True})]
        if isinstance(it, tuple):
            head, rest = it
            runs += [(head, {"size": size, "bold": True, "color": INK}), (rest, {"size": size, "color": color})]
        else:
            runs.append((it, {"size": size, "color": color}))
        out.append({"runs": runs, "space_after": space})
    return out


# --------------------------------------------------------------------------- slides
def s1_cover(slide):
    vals = {
        "Team Name :": "Against Default",
        "Team Leader Name :": "Goutham Pakala",
        "Problem Statement :": "AI early warning for drinking-water contamination (Frontier 06)",
    }
    for shp in slide.shapes:
        if not shp.has_text_frame:
            continue
        label = shp.text_frame.text.strip()
        if label in vals:
            p = shp.text_frame.paragraphs[0]
            for r0 in p.runs:
                r0.font.name = FONT
                r0.font.color.rgb = INK
            base = p.runs[0].font
            r = p.add_run()
            r.text = "  " + vals[label]
            r.font.name = FONT
            r.font.size = base.size or Pt(12)
            r.font.bold = True
            r.font.color.rgb = NAVY
    # Product name, tucked under the template's title art
    text(slide, 5.76, 2.42, 3.6, 0.75, [
        P(("JalPrahari  ", {"size": 18, "bold": True, "color": NAVY}), ("जल प्रहरी", {"size": 14, "bold": True, "color": BLUE}), space_after=2),
        P(("AI early warning for drinking-water contamination, built from citizen complaints", {"size": 9.5, "color": INK2}), line=1.0),
    ], name="Product")


def s2_brief(slide):
    title(slide, "Brief about the prototype")
    text(slide, L, TOP - 0.05, 4.35, 1.95, [
        P(("JalPrahari", {"bold": True, "color": NAVY}), (" (“water guard”) reads every civic water complaint in Hindi, Hinglish or English, notices when "
          "many households in one locality report bad water, and raises bilingual alerts with concrete actions before people fall ill. "
          "It also catches tickets closed as “resolved” without a fix.", {}), size=11, color=INK2, space_after=7, line=1.1),
        P(("Why: ", {"bold": True, "color": RED}), ("in Dec 2025, Bhagirathpura residents reported foul tap water for about two weeks. Each complaint was "
          "closed on its own. Sewage was leaking into the main: 1,400+ fell ill and a medical panel counted 15 deaths.", {}),
          size=11, color=INK2, line=1.1),
    ])
    stats = [("11 days", "Warning before the first illness (replay; 10–14 days over 8 runs)"),
             ("0", "false warnings in the 19 other localities"),
             ("100%", "Claude on 120 messy complaints (rules: 68%)")]
    sw = (4.35 - 2 * 0.12) / 3
    for i, (big, small) in enumerate(stats):
        x = L + i * (sw + 0.12)
        box(slide, x, 3.62, sw, 1.1, fill=CARD)
        text(slide, x + 0.1, 3.68, sw - 0.2, 0.42, [P((big, {"size": 17 if len(big) < 8 else 14, "bold": True, "color": RED}))], anchor="middle")
        text(slide, x + 0.1, 4.1, sw - 0.2, 0.6, [P((small, {"size": 8.5, "color": INK2}), line=1.0)])
    text(slide, L, 4.86, 4.4, 0.4, [P(("Working prototype · live demo: ", {"size": 9.5, "color": MUTED}),
                                      (DEMO, {"size": 9.5, "bold": True, "color": BLUE}))])
    picture(slide, SHOTS / "alerts.jpg", 5.12, TOP, w=4.33)
    caption(slide, 5.12, TOP + 2.75, 4.33, "Command-centre view, 20 Dec 2025 in the replay: Warning for Bhagirathpura, 7 days before the first illness. "
                                          "The zonal team is assigned and a low chlorine reading (0.1 mg/L) is flagged.")


def s3_opportunity(slide):
    title(slide, "The opportunity", "How it differs from what exists, how it solves the problem, and what makes it unique")
    cw = (W - 2 * 0.18) / 3
    cols = [
        ("How is it different?", [
            ("Today: ", "Indore 311, CM Helpline 181 and the command centre treat each complaint as a separate ticket and count closures."),
            ("Missing: ", "nothing groups complaints by place and meaning, links them to the pipe network and clinic data, or checks that “resolved” means fixed."),
            ("Proof: ", "CM Helpline reports 97% “resolved”, but only ~72% are closed with the citizen satisfied."),
            ("Sensors ", "on 3,000 km of pipe are costly and slow to roll out; JalPrahari uses signals the city already has."),
        ]),
        ("How does it solve the problem?", [
            ("Complaints → incidents: ", "duplicates merge into distinct households."),
            ("Early signal: ", "each locality is compared with its own 4-week normal (Poisson test)."),
            ("Context: ", "old mains crossing sewers, clinic diarrhoea counts, planned works."),
            ("Action: ", "Watch → Warning → Outbreak alerts with tasks and an escalation ladder."),
            ("Accountability: ", "fake closures go back for a citizen callback."),
        ]),
        ("USP", [
            ("No new hardware: ", "runs on existing complaint channels and data."),
            ("Hindi-first: ", "Hindi, Hinglish, English, typed or spoken."),
            ("Explainable: ", "“7 households in 3 days vs a normal of 0.2”, not a black box."),
            ("Closes the loop: ", "officers must acknowledge; citizens get updates on WhatsApp."),
            ("Never down: ", "falls back to an offline engine if the AI is unavailable."),
        ]),
    ]
    icons = ["≠", "✓", "★"]
    for i, (head, items) in enumerate(cols):
        x = L + i * (cw + 0.18)
        box(slide, x, TOP + 0.25, cw, BOTTOM - TOP - 0.25, fill=CARD)
        badge(slide, x + 0.16, TOP + 0.4, 0.4, icons[i], fill=NAVY if i < 2 else RED, size=13)
        text(slide, x + 0.66, TOP + 0.4, cw - 0.8, 0.4, [P((head, {"size": 12, "bold": True}))], anchor="middle")
        text(slide, x + 0.16, TOP + 0.92, cw - 0.3, BOTTOM - TOP - 1.05, bullets(items, size=9.5, space=5))


def s4_features(slide):
    title(slide, "Features", "What officials, engineers and citizens get")
    feats = [
        ("Understands every complaint", "Claude extracts the issue, locality, severity and “my earlier ticket was ignored”, from text or voice."),
        ("Merges duplicates", "A household filing five times counts once; 376 outbreak tickets became 238 households."),
        ("Detects clusters early", "Per-locality test against its own normal, with hysteresis so alerts don't flicker."),
        ("Scores risk with context", "Mains crossing sewers, clinic diarrhoea counts and planned works (to suppress false alarms)."),
        ("Bilingual alerts + escalation", "Hindi/English tasks; unacknowledged alerts climb from zonal engineer to commissioner."),
        ("Alert workflow", "Acknowledge, assign team, log chlorine test, resolve or mark false alarm; every step logged."),
        ("Closure audit", "Boilerplate “resolved” notes and closures during an active cluster go back for a callback."),
        ("Citizen loop + daily brief", "WhatsApp replies and advisories; a printable brief and Excel-ready exports for officials."),
    ]
    cw = (W - 3 * 0.15) / 4
    ch = 1.75
    for i, (h, d) in enumerate(feats):
        x = L + (i % 4) * (cw + 0.15)
        y = TOP + 0.12 + (i // 4) * (ch + 0.15)
        box(slide, x, y, cw, ch, fill=CARD)
        badge(slide, x + 0.14, y + 0.14, 0.34, str(i + 1), fill=RED if i in (2, 6) else NAVY, size=10)
        text(slide, x + 0.14, y + 0.56, cw - 0.28, 0.45, [P((h, {"size": 10.5, "bold": True}), line=1.0)])
        text(slide, x + 0.14, y + 0.98, cw - 0.28, ch - 1.04, [P((d, {"size": 9, "color": INK2}), line=1.05)])


def s5_flow(slide):
    title(slide, "Process flow", "From a citizen's complaint to action on the ground, and back to the citizen")
    steps = [
        ("Complaint", "WhatsApp, 311 app, CM Helpline 181 or a voice note"),
        ("Understand", "Claude: issue, place, severity; offline engine as fallback"),
        ("Merge", "Duplicates → distinct households, not tickets"),
        ("Detect", "Households vs the locality's own 4-week normal"),
        ("Score risk", "+ mains crossing sewers, clinic cases, planned works"),
        ("Alert & act", "Watch → Warning → Outbreak, with tasks"),
    ]
    gap = 0.2
    sw = (W - 5 * gap) / 6
    y, h = TOP + 0.12, 1.5
    for i, (hd, d) in enumerate(steps):
        x = L + i * (sw + gap)
        box(slide, x, y, sw, h, fill=SKY if i < 5 else RED_SOFT)
        badge(slide, x + 0.1, y + 0.12, 0.3, str(i + 1), fill=NAVY if i < 5 else RED, size=9)
        text(slide, x + 0.46, y + 0.1, sw - 0.5, 0.34, [P((hd, {"size": 10.5, "bold": True}))], anchor="middle")
        text(slide, x + 0.1, y + 0.52, sw - 0.2, h - 0.6, [P((d, {"size": 9, "color": INK2}), line=1.05)])
        if i < 5:
            arrow(slide, x + sw + 0.02, y + h / 2, x + sw + gap - 0.02, y + h / 2, color=NAVY, width=1.75)
    # Escalation ladder
    y2 = y + h + 0.25
    hw = (W - 0.2) / 2
    box(slide, L, y2, hw, BOTTOM - y2, fill=CARD)
    text(slide, L + 0.15, y2 + 0.1, hw - 0.3, 0.3, [P(("Escalation ladder (stops when acknowledged)", {"size": 11, "bold": True}))])
    ladder = [("Zonal engineer", NAVY), ("Zonal officer · 12 h", BLUE), ("Addl. Commissioner, water · 24 h", AMBER), ("Commissioner, CMHO, Collector · outbreak", RED)]
    ly = y2 + 0.48
    for i, (t, c) in enumerate(ladder):
        bx = L + 0.15 + i * 0.32
        by = ly + i * 0.29
        box(slide, bx, by, hw - 0.3 - i * 0.32, 0.25, fill=c, radius=0.05)
        text(slide, bx + 0.1, by, hw - 0.5 - i * 0.32, 0.25, [P((t, {"size": 8.5, "bold": True, "color": WHITE}))], anchor="middle")
    # Citizen + accountability loop
    x3 = L + hw + 0.2
    box(slide, x3, y2, hw, BOTTOM - y2, fill=CARD)
    text(slide, x3 + 0.15, y2 + 0.1, hw - 0.3, 0.3, [P(("Closing the loop", {"size": 11, "bold": True}))])
    text(slide, x3 + 0.15, y2 + 0.45, hw - 0.3, BOTTOM - y2 - 0.5, bullets([
        ("Citizen: ", "WhatsApp acknowledgement with ticket and locality, then boil-water / tanker / health advisories as the level rises."),
        ("Closure audit: ", "a “resolved” note with no evidence triggers a callback: “Was it really fixed?” A “no” reopens the ticket."),
        ("Officials: ", "a daily water-safety brief and CSV exports for review meetings."),
    ], size=9, space=4))


def s6_mock(slide):
    title(slide, "What people receive", "Mock-ups from the working prototype (Phones tab)")
    ph_h = BOTTOM - TOP - 0.05
    ph_w = ph_h * 684 / 974
    picture(slide, SHOTS / "citizen_phone.jpg", L, TOP, h=ph_h)
    picture(slide, SHOTS / "engineer_phone.jpg", L + ph_w + 0.2, TOP, h=ph_h)
    x = L + 2 * ph_w + 0.45
    w = R - x
    text(slide, x, TOP, w, BOTTOM - TOP, [
        P(("Citizen (left)", {"size": 12, "bold": True, "color": NAVY}), space_after=3),
        P(("A Bhagirathpura resident's ticket is closed with “Water supply is normal”. The auditor flags it, WhatsApp asks "
           "“Did the problem actually get fixed?”, and the reply “2” (no) reopens it until the water is tested.", {"size": 9.5, "color": INK2}),
          space_after=12, line=1.1),
        P(("Zonal engineer (right)", {"size": 12, "bold": True, "color": NAVY}), space_after=3),
        P(("Each alert arrives with the evidence (“7 households in 3 days, normal 0.2”) and a checklist: chlorine and "
           "bacteriological samples, inspect where the main crosses a sewer, flush, tankers. Acknowledge stops the escalation.", {"size": 9.5, "color": INK2}),
          space_after=12, line=1.1),
        P(("Messages are in Hindi first, with a short English line.", {"size": 9, "italic": True, "color": MUTED})),
    ])


def s7_architecture(slide):
    title(slide, "Architecture", "Plugs into the channels and data Indore already has")
    # Sources
    sx, sw = L, 1.95
    text(slide, sx, TOP, sw, 0.25, [P(("SOURCES", {"size": 8.5, "bold": True, "color": MUTED}))])
    srcs = ["Indore 311 app", "CM Helpline 181", "WhatsApp: text, voice, location", "Clinic / IDSP diarrhoea counts", "Pipe + sewer GIS", "Planned works schedule"]
    sy0, sh, sg = TOP + 0.28, 0.48, 0.1
    for i, s in enumerate(srcs):
        y = sy0 + i * (sh + sg)
        box(slide, sx, y, sw, sh, fill=WHITE, line=LINE)
        text(slide, sx + 0.1, y, sw - 0.2, sh, [P((s, {"size": 9, "bold": i < 3, "color": INK}))], anchor="middle")
    # Server
    cx, cw = sx + sw + 0.35, 4.15
    cy, chh = TOP + 0.28, BOTTOM - TOP - 0.28 - 0.62
    text(slide, cx, TOP, cw, 0.25, [P(("JALPRAHARI SERVER · FASTAPI", {"size": 8.5, "bold": True, "color": MUTED}))])
    box(slide, cx, cy, cw, chh, fill=SKY)
    mods = [
        ("Intake API + WhatsApp webhook", "signature check, rate limits"),
        ("Complaint understanding", "Claude Opus 5.5, strict JSON · offline fallback"),
        ("De-duplication", "same citizen / text similarity, 48 h"),
        ("Cluster detector", "Poisson test vs own baseline, hysteresis"),
        ("Risk scoring", "network, clinic counts, planned works"),
        ("Alerts + escalation", "Hindi / English tasks"),
        ("Closure auditor", "Claude or rules + context"),
        ("Workflow + SQLite", "action log; phones hashed + masked"),
    ]
    mw = (cw - 0.3 - 0.12) / 2
    mh = (chh - 0.3 - 3 * 0.1) / 4
    for i, (h, d) in enumerate(mods):
        x = cx + 0.15 + (i % 2) * (mw + 0.12)
        y = cy + 0.15 + (i // 2) * (mh + 0.1)
        box(slide, x, y, mw, mh, fill=WHITE, line=None)
        text(slide, x + 0.1, y + 0.04, mw - 0.2, mh - 0.08, [
            P((h, {"size": 9, "bold": True, "color": RED if "Claude" in d else NAVY}), line=1.0),
            P((d, {"size": 8, "color": INK2}), line=1.0),
        ], anchor="middle")
    # Outputs
    ox = cx + cw + 0.35
    ow = R - ox
    text(slide, ox, TOP, ow, 0.25, [P(("WHO GETS WHAT", {"size": 8.5, "bold": True, "color": MUTED}))])
    outs = ["Command-centre dashboard", "Zonal engineer: WhatsApp alerts", "Citizen: replies + advisories", "CMHO / Collector on outbreak", "Daily brief, CSV, REST API"]
    oh = (chh - 4 * 0.1) / 5
    for i, o in enumerate(outs):
        y = cy + i * (oh + 0.1)
        box(slide, ox, y, ow, oh, fill=RED_SOFT if i == 3 else WHITE, line=LINE)
        text(slide, ox + 0.1, y, ow - 0.2, oh, [P((o, {"size": 9, "bold": i == 0}))], anchor="middle")
    arrow(slide, sx + sw + 0.03, cy + chh / 2, cx - 0.03, cy + chh / 2, color=NAVY, width=2)
    arrow(slide, cx + cw + 0.03, cy + chh / 2, ox - 0.03, cy + chh / 2, color=NAVY, width=2)
    # Deployment strip
    dy = BOTTOM - 0.5
    box(slide, cx, dy, R - cx, 0.5, fill=CARD)
    text(slide, cx + 0.12, dy, R - cx - 0.24, 0.5, [
        P(("Runs on: ", {"size": 9, "bold": True}), ("Docker · Fly.io (Mumbai) or the city's own servers · GitHub Actions CI · public demo on GitHub Pages "
          "with the Python engine running in the browser (Pyodide)", {"size": 9, "color": INK2}), line=1.0)], anchor="middle")


def s8_tech(slide):
    title(slide, "Technologies used")
    rows = [
        ("AI", ["Claude Opus 5.5 (Anthropic API)", "Structured JSON outputs", "Prompt caching", "Offline lexicon fallback"]),
        ("Detection", ["Poisson anomaly test", "Shrunk baselines + hysteresis", "Trigram text similarity", "Pure Python, explainable"]),
        ("Backend", ["Python 3.12", "FastAPI + Pydantic", "SQLite", "JSON logs, health checks, rate limits"]),
        ("Frontend", ["Vanilla JavaScript", "Leaflet + OpenStreetMap", "Web Speech API (voice)", "Pyodide (Python in browser)"]),
        ("Channels", ["WhatsApp Cloud API webhook", "REST intake for 311 / 181", "Printable brief + CSV"]),
        ("Ops + quality", ["Docker, Fly.io", "GitHub Actions + Pages", "pytest (26 tests)", "Ruff lint"]),
    ]
    y0 = TOP
    rh = (BOTTOM - TOP) / len(rows)
    for i, (cat, chips) in enumerate(rows):
        y = y0 + i * rh
        glyph = {"AI": "AI", "Detection": "Σ", "Backend": "</>", "Frontend": "UI", "Channels": "@", "Ops + quality": "✓"}[cat]
        badge(slide, L, y + (rh - 0.36) / 2, 0.36, glyph, fill=RED if cat == "AI" else NAVY, size=9 if len(glyph) > 1 else 12)
        text(slide, L + 0.5, y, 1.25, rh, [P((cat, {"size": 11.5, "bold": True}))], anchor="middle")
        x = L + 1.8
        for c in chips:
            cw = 0.3 + 0.057 * len(c)
            box(slide, x, y + (rh - 0.36) / 2, cw, 0.36, fill=RED_SOFT if cat == "AI" else CARD, radius=0.18)
            text(slide, x, y + (rh - 0.36) / 2, cw, 0.36, [P((c, {"size": 9, "color": INK}), align="c")], anchor="middle")
            x += cw + 0.1


def s9_cost(slide):
    title(slide, "Estimated running cost", "Measured from our own Claude run; scenario volumes are assumptions")
    rows = [
        ("Item", "Basis", "Estimate"),
        ("Complaint understanding (Claude)", "Measured over 120 calls: ~56 input, ~1,860 cached and ~38 output tokens per complaint, "
         "at Opus 5.5 list prices ($4 / $20 per M tokens, cache reads $0.20)", "≈ $1.4 per 1,000 complaints"),
        ("City-scale example", "Assumes 2,000 water complaints a day", "≈ $2.7 a day, ≈ $80 a month"),
        ("Closure audit (Claude)", "One short call per closed water ticket, similar size", "Same order as above"),
        ("Hosting", "One small VM + 1 GB volume, or the command centre's own servers", "One small machine"),
        ("WhatsApp", "Replies inside the 24-hour service window are free under Meta's pricing; locality advisories are template messages", "Advisories billed per message"),
        ("Hardware / sensors", "None: uses existing complaints and data", "₹0"),
    ]
    tbl = slide.shapes.add_table(len(rows), 3, Inches(L), Inches(TOP), Inches(W), Inches(2.96)).table
    widths = [2.25, 4.45, 2.2]
    for i in range(len(rows)):
        tbl.rows[i].height = Inches(0.32 if i == 0 else 0.44)
    for j, w in enumerate(widths):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if i == 0 else (CARD if i % 2 else WHITE)
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            r = p.add_run()
            r.text = val
            r.font.name = FONT
            r.font.size = Pt(9 if i else 9.5)
            r.font.bold = i == 0 or j == 2 or j == 0
            r.font.color.rgb = WHITE if i == 0 else (RED if j == 2 else INK)
    text(slide, L, BOTTOM - 0.42, W, 0.4, [P(("If the city wants no external AI calls, the same system runs fully offline at no AI cost, with lower accuracy on messy text (68% vs 100% in our test). "
                                              "Prices are as listed in November 2026; volumes are illustrative.", {"size": 8.5, "italic": True, "color": MUTED}), line=1.0)])


def s10_snapshots(slide):
    title(slide, "Snapshots of the prototype", "Running app, replaying the Bhagirathpura outbreak")
    iw = (W - 0.25) / 2
    ih = iw * 1500 / 2400
    shots = [("locality.jpg", "Outbreak day (28 Dec): Bhagirathpura's drill-down shows 58 households in 3 days against a normal of 3.9, "
                              "the clinic surge and why the network is vulnerable."),
             ("audit.jpg", "Closure audit (24 Dec): tickets marked “resolved” with no evidence of a fix, or closed during an active "
                           "cluster, go back for a citizen callback.")]
    for i, (f, cap) in enumerate(shots):
        x = L + i * (iw + 0.25)
        picture(slide, SHOTS / f, x, TOP, w=iw)
        text(slide, x, TOP + ih + 0.08, iw, 0.6, [P((cap, {"size": 9, "color": MUTED, "italic": True}), line=1.05)])


def s11_benchmark(slide):
    title(slide, "Performance and benchmarking", "Early warning on 8 simulated cities · complaint understanding on 120 messy complaints")
    stats = [
        ("10–14 days", "Warning before the first illness (median 11)"),
        ("0", "false Warnings in other localities, all 8 runs"),
        ("8 / 8", "runs where the decoy (post-repair dirty water) stayed at Watch"),
        ("85% / 87%", "fake closures caught / flags that were right"),
        ("376 → 238", "outbreak tickets merged into households"),
        ("104 / 118", "outbreak tickets closed before the illness that the auditor flags"),
    ]
    cw = 1.98
    for i, (big, small) in enumerate(stats):
        x = L + (i % 2) * (cw + 0.12)
        y = TOP + 0.05 + (i // 2) * 1.12
        box(slide, x, y, cw, 1.0, fill=CARD)
        text(slide, x + 0.12, y + 0.06, cw - 0.24, 0.42, [P((big, {"size": 16, "bold": True, "color": RED if i == 0 else NAVY}))], anchor="middle")
        text(slide, x + 0.12, y + 0.48, cw - 0.24, 0.5, [P((small, {"size": 8.5, "color": INK2}), line=1.0)])
    # Native chart
    cx = L + 2 * cw + 0.4
    data = CategoryChartData()
    data.categories = ["Category", "Water-quality\nrecall", "Water-quality\nprecision", "Locality"]
    data.add_series("Offline rules", (0.675, 0.756, 0.895, 0.95))
    data.add_series("Claude", (1.0, 1.0, 1.0, 1.0))
    gf = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(cx), Inches(TOP), Inches(R - cx), Inches(3.05), data)
    ch = gf.chart
    ch.has_title = True
    ch.chart_title.text_frame.text = "Messy complaints: offline rules vs Claude"
    tp = ch.chart_title.text_frame.paragraphs[0]
    tp.runs[0].font.size = Pt(10)
    tp.runs[0].font.bold = True
    tp.runs[0].font.name = FONT
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.BOTTOM
    ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(9)
    ch.legend.font.name = FONT
    va = ch.value_axis
    va.maximum_scale = 1.0
    va.minimum_scale = 0
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = LINE
    va.tick_labels.font.size = Pt(8)
    va.tick_labels.font.color.rgb = MUTED
    va.tick_labels.number_format = "0%"
    va.tick_labels.number_format_is_linked = False
    va.format.line.fill.background()
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(8.5)
    ca.tick_labels.font.color.rgb = INK2
    ca.format.line.color.rgb = LINE
    plot = ch.plots[0]
    plot.gap_width = 70
    plot.overlap = -10
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = "0%"
    dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(8)
    dl.font.bold = True
    for s, col in zip(plot.series, (RGBColor(0x94, 0xA3, 0xB8), NAVY), strict=True):
        s.format.fill.solid()
        s.format.fill.fore_color.rgb = col
    text(slide, cx, TOP + 3.12, R - cx, 0.7, [P(("Read honestly: ", {"size": 8.5, "bold": True, "color": INK}),
        ("complaints, network and clinic data are simulated (no public 311 / 181 data exists). The 120 test complaints were "
         "written by a separate Claude agent without seeing the rules, so Claude's 100% shows it handles messy text, not a production figure.",
         {"size": 8.5, "color": MUTED}), line=1.0)])


def s12_future(slide):
    title(slide, "Future development", "From replay to a city pilot")
    steps = [
        ("Data access", "Read-only export of 311 / 181 tickets for one zone, plus the water and sewer GIS layer"),
        ("Shadow mode", "One zone for a month: alerts go to the zonal engineer; measure time-to-site and alarm precision"),
        ("Health feed", "Daily clinic / IDSP diarrhoea counts from the district health office"),
        ("Command centre", "Integrate with Indore's ICCC; MP's shared smart-city platform can carry it to six more cities"),
        ("Event pilot", "Ujjain Simhastha 2028: crowds, temporary water lines, high outbreak risk"),
    ]
    n = len(steps)
    sw = (W - (n - 1) * 0.15) / n
    y = TOP + 0.1
    line_y = y + 0.22
    conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(L + 0.22), Inches(line_y), Inches(L + (n - 1) * (sw + 0.15) + 0.22), Inches(line_y))
    conn.line.color.rgb = LINE
    conn.line.width = Pt(2)
    for i, (h, d) in enumerate(steps):
        x = L + i * (sw + 0.15)
        badge(slide, x, y, 0.44, str(i + 1), fill=RED if i == n - 1 else NAVY, size=12)
        text(slide, x, y + 0.55, sw, 0.3, [P((h, {"size": 11, "bold": True}))])
        text(slide, x, y + 0.86, sw - 0.05, 1.0, [P((d, {"size": 9, "color": INK2}), line=1.05)])
    by = y + 2.0
    box(slide, L, by, W, 1.35, fill=CARD)
    text(slide, L + 0.18, by + 0.1, W - 0.36, 0.3, [P(("Before go-live", {"size": 11, "bold": True}))])
    half = (W - 0.5) / 2
    text(slide, L + 0.18, by + 0.45, half, BOTTOM - by - 0.5, bullets([
        ("Officer sign-in: ", "roles through the city's single sign-on."),
        ("Live detection: ", "feed live intake into the detector (replay only today)."),
        ("Scale-out: ", "Postgres for several server processes."),
    ], size=9.5, space=4))
    text(slide, L + 0.32 + half, by + 0.45, half, BOTTOM - by - 0.5, bullets([
        ("Speech: ", "an Indian-language service the city controls, e.g. Bhashini."),
        ("Ground truth: ", "a test set written by Indore residents and real tickets."),
        ("Privacy: ", "DPDP Act notice and retention policy (draft in docs/PRIVACY.md)."),
    ], size=9.5, space=4))


def s13_links(slide):
    title(slide, "GitHub and demo video")
    items = [
        ("GitHub repository", GITHUB, "Code, tests, docs (API, deployment, privacy, architecture), Docker and CI", qr_png(GITHUB)),
        ("Live demo", DEMO, "Opens in any browser. Click “Watch the Bhagirathpura replay”", qr_png(DEMO)),
    ]
    cw = (W - 0.25) / 2
    for i, (h, url, d, qr) in enumerate(items):
        x = L + i * (cw + 0.25)
        box(slide, x, TOP, cw, 2.1, fill=CARD)
        slide.shapes.add_picture(qr, Inches(x + 0.2), Inches(TOP + 0.25), Inches(1.6), Inches(1.6))
        text(slide, x + 2.0, TOP + 0.25, cw - 2.15, 2.0, [
            P((h, {"size": 13, "bold": True, "color": NAVY}), space_after=6),
            P((url, {"size": 10, "bold": True, "color": BLUE}), space_after=8),
            P((d, {"size": 9.5, "color": INK2}), line=1.05),
        ])
    y = TOP + 2.3
    box(slide, L, y, W, 0.62, fill=RED_SOFT)
    text(slide, L + 0.2, y, W - 0.4, 0.62, [P(("Demo video (3 min):  ", {"size": 12, "bold": True, "color": RED}),
                                              (VIDEO, {"size": 12, "bold": True, "color": BLUE}),
                                              ("   narrated walkthrough of the live app", {"size": 10, "color": INK2}))], anchor="middle", name="DemoVideo")
    text(slide, L, y + 0.75, W, 0.5, [P(("Run locally: ", {"size": 9.5, "bold": True}),
        ("python -m jalprahari.server → http://127.0.0.1:8000 (Claude when ANTHROPIC_API_KEY is set; API docs at /docs)", {"size": 9.5, "color": INK2}))])


def s14_responsible(slide):
    title(slide, "AI with accountability", "Why this fits Build 2036, and how the AI is kept honest and safe")
    hw = (W - 0.2) / 2
    blocks = [
        ("Responsible AI", NAVY, [
            ("AI reads, statistics decide: ", "Claude understands messy text; the alarm itself is a transparent test an engineer can check."),
            ("Always available: ", "every Claude call falls back to the offline engine on any error."),
            ("Privacy by design: ", "phone numbers stored only as a salted hash and a mask; GPS rounded to ~100 m; written with the DPDP Act 2023 in mind."),
            ("Honest numbers: ", "simulated data is labelled on every screen and slide."),
        ]),
        ("Impact and scale", RED, [
            ("The gap is real: ", "Bhagirathpura's complaints existed for about two weeks before illness; nothing connected them."),
            ("The risk remains: ", "3,000 km of mains, and 910 illegal colonies outside the official sewage plan."),
            ("Low cost to adopt: ", "no sensors; about $1.4 per 1,000 complaints for the AI."),
            ("Reach: ", "one command-centre integration can serve MP's seven smart cities, and Simhastha 2028."),
        ]),
    ]
    for i, (h, col, items) in enumerate(blocks):
        x = L + i * (hw + 0.2)
        box(slide, x, TOP, hw, BOTTOM - TOP, fill=CARD)
        badge(slide, x + 0.18, TOP + 0.18, 0.4, "AI" if i == 0 else "↑", fill=col, size=10 if i == 0 else 14)
        text(slide, x + 0.7, TOP + 0.18, hw - 0.85, 0.4, [P((h, {"size": 13, "bold": True}))], anchor="middle")
        text(slide, x + 0.18, TOP + 0.78, hw - 0.36, BOTTOM - TOP - 0.85, bullets(items, size=11, space=10, mark_color=col))


BUILDERS = {
    1: s1_cover, 2: s2_brief, 3: s3_opportunity, 4: s4_features, 5: s5_flow, 6: s6_mock, 7: s7_architecture,
    8: s8_tech, 9: s9_cost, 10: s10_snapshots, 11: s11_benchmark, 12: s12_future, 13: s13_links, 14: s14_responsible,
}


def main():
    prs = Presentation(str(TEMPLATE))
    for n, slide in enumerate(prs.slides, start=1):
        fn = BUILDERS.get(n)
        if fn is None:
            continue  # 15: Thank you slide stays as designed
        if n != 1:
            clear_slide(slide)
        fn(slide)
        # Drop the template's speaker-note prompts
        if slide.has_notes_slide:
            slide.notes_slide.notes_text_frame.text = ""
    prs.core_properties.title = "JalPrahari · Build 2036 prototype submission"
    prs.core_properties.author = "Team Against Default"
    prs.save(str(OUT))
    print(OUT)


if __name__ == "__main__":
    main()
