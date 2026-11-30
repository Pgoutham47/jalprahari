"""Record the JalPrahari demo video end to end.

    deck/.venv-deck/bin/python deck/video/record_demo.py

1. Synthesises narration per scene with macOS `say` (Indian-English voice).
2. Drives the running app (http://127.0.0.1:8000) in headless Chrome, capturing
   1080p frames over the DevTools screencast, with an on-page cursor and captions.
3. Assembles frames + narration into deck/video/JalPrahari_demo.mp4 with ffmpeg.

Needs the server running with a freshly reset database.
"""
from __future__ import annotations

import asyncio
import base64
import json
import re
import shutil
import subprocess
import time
from pathlib import Path

from playwright.async_api import async_playwright

HERE = Path(__file__).resolve().parent
AUDIO = HERE / "audio"
FRAMES = HERE / "frames"
OUT = HERE / "JalPrahari_demo.mp4"
APP = "http://127.0.0.1:8000/"
VOICE = "Aman (English (India))"
RATE = "168"

NARRATION = {
    "title": "JalPrahari. Early warning for contaminated drinking water, built for Indore by team Against Default, for Build 2036.",
    "hook": "In December 2025, residents of Bhagirathpura in Indore complained for about two weeks that their tap water was foul. "
            "Every complaint was handled and closed on its own. Sewage was leaking into the drinking-water main. "
            "More than fourteen hundred people fell ill, and fifteen died.",
    "layer": "The warning signs were in the complaints, but nothing connected them. JalPrahari is that missing layer. "
             "It reads every complaint, spots clusters early, and makes the right people act.",
    "replay": "This is a replay of eight weeks in Indore. The complaints are simulated, modelled on the public timeline of the outbreak, "
              "because no public complaint data exists. Purple dots are water-quality complaints.",
    "watch": "On the fourteenth of December, three households report bad water within three days. Normally, this locality sees almost none. "
             "JalPrahari raises a Watch, and the zonal engineer gets a task: test chlorine, and call the residents back. "
             "That is thirteen days before anyone falls ill.",
    "warning": "Two days later, it becomes a Warning. The cluster persists, and the main here is old and crosses a sewer line. "
               "Flushing, tankers and a boil-water advisory go out in Hindi and English. If nobody acknowledges, "
               "the alert escalates to the zonal officer, then to the additional commissioner.",
    "illness": "The twenty-seventh is when people actually fell ill. In this replay, JalPrahari had been warning for eleven days.",
    "act": "Officers act right here. Acknowledge, and the escalation stops. Assign the field team. Log the chlorine reading: "
           "zero point one milligrams per litre is flagged as too low. Every step is logged, with who did it, and when.",
    "phones": "Citizens are kept in the loop on WhatsApp. This resident's ticket was closed with a note saying supply is normal. "
              "JalPrahari flags that closure and asks: was it really fixed? The answer is no, so the ticket reopens. "
              "The engineer gets each alert with the evidence and a checklist.",
    "intake": "New complaints arrive by WhatsApp, the 311 app, the CM Helpline, or as voice notes. Claude reads Hindi, Hinglish and English, "
              "even with typos and misspelt places. It finds the issue, the locality and the severity, puts it on the map, "
              "and replies to the citizen in Hindi.",
    "closure": "Then, the accountability check. A water-quality complaint closed as resolved, with no test and no evidence, "
               "is sent back for a callback, and Claude explains why.",
    "results": "Every morning, the commissioner gets a one-page water-safety brief. In our simulated tests, the warning came ten to fourteen days "
               "before the first illness, with no false warnings. On messy complaints, Claude understood all of our test cases, "
               "against sixty-eight percent for keyword rules.",
    "end": "No new sensors. Just the complaints Indore already receives, connected in time. JalPrahari.",
}

# On-page overlays used only for the recording: cursor, captions, title/end cards.
OVERLAY_JS = r"""
localStorage.setItem('jalprahari.operator', 'Zonal engineer, Zone 2');
window.addEventListener('DOMContentLoaded', () => {
  const css = document.createElement('style');
  css.textContent = `
    #demo-cursor{position:fixed;left:0;top:0;width:26px;height:26px;z-index:2147483647;pointer-events:none;transform:translate(-3px,-2px);transition:transform .05s}
    #demo-cursor svg{width:26px;height:26px;filter:drop-shadow(0 1px 2px rgba(0,0,0,.45))}
    .demo-ripple{position:fixed;z-index:2147483646;pointer-events:none;width:36px;height:36px;margin:-18px 0 0 -18px;border-radius:50%;border:3px solid #0ea5e9;animation:demo-rip .5s ease-out forwards}
    @keyframes demo-rip{from{transform:scale(.3);opacity:1}to{transform:scale(1.6);opacity:0}}
    #demo-caption{position:fixed;left:50%;bottom:16px;transform:translateX(-50%);z-index:2147483645;max-width:1060px;background:rgba(15,23,42,.88);color:#fff;
      font:500 19px/1.4 Inter,Arial,sans-serif;padding:9px 18px;border-radius:10px;text-align:center;pointer-events:none;transition:opacity .25s}
    #demo-caption:empty{opacity:0}
    #demo-card{position:fixed;inset:0;z-index:2147483640;display:flex;flex-direction:column;justify-content:center;align-items:center;gap:14px;
      background:radial-gradient(1200px 600px at 30% 20%,#0f4c75,#0b3b5c 55%,#06263d);color:#fff;font-family:Inter,Arial,sans-serif;text-align:center;transition:opacity .8s}
    #demo-card.hide{opacity:0;pointer-events:none}
    #demo-card .k{font-size:15px;letter-spacing:.18em;text-transform:uppercase;color:#7dd3fc;font-weight:600}
    #demo-card h1{font-size:64px;margin:0;letter-spacing:-.02em}
    #demo-card h1 span{color:#7dd3fc;font-weight:600;font-size:46px;margin-left:12px;font-family:'Noto Sans Devanagari',sans-serif}
    #demo-card p{font-size:24px;margin:0;color:#e0f2fe;max-width:900px;line-height:1.4}
    #demo-card .s{font-size:16px;color:#bae6fd;margin-top:18px}
    #demo-card .links{display:grid;gap:10px;margin-top:10px;font-size:22px}
    #demo-card .links b{color:#7dd3fc;font-weight:600}`;
  document.head.appendChild(css);
  const cur = document.createElement('div');
  cur.id = 'demo-cursor';
  cur.innerHTML = '<svg viewBox="0 0 24 24"><path d="M4 2l15 9.2-6.6 1.3 4 7.6-3 1.6-4-7.7L4 18.6z" fill="#fff" stroke="#0f172a" stroke-width="1.4" stroke-linejoin="round"/></svg>';
  document.body.appendChild(cur);
  document.addEventListener('mousemove', (e) => { cur.style.left = e.clientX + 'px'; cur.style.top = e.clientY + 'px'; }, true);
  document.addEventListener('mousedown', (e) => {
    const r = document.createElement('div'); r.className = 'demo-ripple';
    r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px';
    document.body.appendChild(r); setTimeout(() => r.remove(), 600);
  }, true);
  const cap = document.createElement('div'); cap.id = 'demo-caption'; document.body.appendChild(cap);
  const card = document.createElement('div'); card.id = 'demo-card';
  card.innerHTML = `<div class="k">Build 2036 · Frontier 06 · Team Against Default</div>
    <h1>JalPrahari<span>जल प्रहरी</span></h1>
    <p>AI early warning for drinking-water contamination, built from the complaints Indore already receives</p>
    <div class="s">Demo · simulated data modelled on the December 2025 Bhagirathpura outbreak</div>`;
  document.body.appendChild(card);
  window.__demo = {
    caption: (t) => { cap.textContent = t || ''; },
    hideCard: () => card.classList.add('hide'),
    endCard: () => {
      card.innerHTML = `<div class="k">Build 2036 · Team Against Default</div>
        <h1>JalPrahari<span>जल प्रहरी</span></h1>
        <p>No new sensors. Just the complaints Indore already receives, connected in time.</p>
        <div class="links"><div><b>Live demo</b> · pgoutham47.github.io/jalprahari</div><div><b>Code</b> · github.com/Pgoutham47/jalprahari</div></div>
        <div class="s">Simulated complaints, network and clinic data, modelled on public reporting of the Bhagirathpura outbreak</div>`;
      card.classList.remove('hide');
    },
  };
});
"""


def synth():
    if AUDIO.exists():
        shutil.rmtree(AUDIO)
    AUDIO.mkdir(parents=True)
    durs = {}
    for k, t in NARRATION.items():
        f = AUDIO / f"{k}.aiff"
        subprocess.run(["say", "-v", VOICE, "-r", RATE, "-o", str(f), t], check=True)
        d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                           check=True, capture_output=True, text=True).stdout.strip()
        durs[k] = float(d)
    return durs


def chunks(text, limit=105):
    parts = re.split(r"(?<=[.?!])\s+", text)
    out = []
    for p in parts:
        while len(p) > limit:
            cut = p.rfind(", ", 0, limit)
            cut = cut if cut > 30 else p.rfind(" ", 0, limit)
            out.append(p[: cut + 1].strip())
            p = p[cut + 1:].strip()
        if p:
            out.append(p)
    return out


class Demo:
    def __init__(self, page, durs):
        self.page = page
        self.durs = durs
        self.marks = []  # (key, wall_time)

    async def captions(self, key, start):
        parts = chunks(NARRATION[key])
        total = sum(len(p) for p in parts)
        t = start
        for p in parts:
            await self.page.evaluate("t => window.__demo.caption(t)", p)
            t += self.durs[key] * len(p) / total
            await asyncio.sleep(max(0, t - time.time()))
        await self.page.evaluate("() => window.__demo.caption('')")

    async def scene(self, key, actions=None, pad=0.7, min_len=0.0):
        start = time.time()
        self.marks.append((key, start))
        cap = asyncio.create_task(self.captions(key, start))
        if actions:
            await actions()
        end = start + max(self.durs[key] + pad, min_len)
        await asyncio.sleep(max(0, end - time.time()))
        await cap

    async def move_click(self, selector, steps=22, settle=0.25):
        loc = self.page.locator(selector).first
        await loc.scroll_into_view_if_needed()
        box = await loc.bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        await self.page.mouse.move(x, y, steps=steps)
        await asyncio.sleep(settle)
        await self.page.mouse.click(x, y)

    async def type_into(self, selector, text, delay=55):
        await self.move_click(selector)
        await self.page.fill(selector, "")
        await self.page.keyboard.type(text, delay=delay)


async def record(durs):
    if FRAMES.exists():
        shutil.rmtree(FRAMES)
    FRAMES.mkdir(parents=True)
    frames = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome", headless=True, args=["--hide-scrollbars"])
        ctx = await browser.new_context(viewport={"width": 1440, "height": 810}, device_scale_factor=4 / 3, locale="en-IN")
        await ctx.add_init_script(OVERLAY_JS)
        page = await ctx.new_page()
        cdp = await ctx.new_cdp_session(page)

        def on_frame(ev):
            n = len(frames)
            path = FRAMES / f"f{n:06d}.jpg"
            path.write_bytes(base64.b64decode(ev["data"]))
            frames.append((ev["metadata"]["timestamp"], path.name))
            asyncio.create_task(cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]}))

        cdp.on("Page.screencastFrame", on_frame)
        await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 90, "maxWidth": 1920, "maxHeight": 1080, "everyNthFrame": 1})
        await page.goto(APP)
        await page.wait_for_selector("#demo-card")
        await page.mouse.move(1300, 700)
        d = Demo(page, durs)
        t_start = time.time()

        # 1. Title card
        await d.scene("title", pad=0.9)
        await page.evaluate("() => window.__demo.hideCard()")
        await page.wait_for_selector("#intro:not(.hidden)", timeout=15000)
        await asyncio.sleep(0.9)

        # 2. Hook over the welcome screen
        await d.scene("hook", pad=0.5)

        async def point_steps():
            for sel in [".intro-steps li:nth-child(1)", ".intro-steps li:nth-child(2)", ".intro-steps li:nth-child(3)"]:
                box = await page.locator(sel).bounding_box()
                await page.mouse.move(box["x"] + box["width"] * 0.6, box["y"] + box["height"] / 2, steps=18)
                await asyncio.sleep(1.6)
        await d.scene("layer", point_steps, pad=0.4)

        # 3. Story replay
        await d.move_click("#intro-story")
        await page.wait_for_selector("#story-bar:not(.hidden)")
        await asyncio.sleep(0.8)

        async def point_dots():
            box = await page.locator("#map").bounding_box()
            await page.mouse.move(box["x"] + box["width"] * 0.47, box["y"] + box["height"] * 0.45, steps=25)
        await d.scene("replay", point_dots, pad=0.6)

        for key, step in [("watch", "Step 1"), ("warning", "Step 2"), ("illness", "Step 3")]:
            await d.move_click("#story-next")
            await page.wait_for_function(f"document.querySelector('#story-step').textContent.startsWith('{step}') && !document.querySelector('#story-bar').classList.contains('hidden')", timeout=30000)
            await asyncio.sleep(0.6)

            async def look(key=key):
                if key == "warning":
                    box = await page.locator(".alert").first.bounding_box()
                    await page.mouse.move(box["x"] + 140, box["y"] + 120, steps=25)
                    await asyncio.sleep(3.5)
                    await page.mouse.move(box["x"] + 200, box["y"] + box["height"] - 120, steps=20)
                elif key == "illness":
                    box = await page.locator("#real-world").bounding_box()
                    await page.mouse.move(box["x"] + 60, box["y"] + 40, steps=25)
                else:
                    box = await page.locator("#kpis").bounding_box()
                    await page.mouse.move(box["x"] + 420, box["y"] + 40, steps=25)
            await d.scene(key, look, pad=0.6)

        # 4. Act on the alert (back to 20 Dec)
        await d.move_click("#story-exit")
        await asyncio.sleep(0.5)

        async def act():
            for _ in range(7):
                await page.keyboard.press("ArrowLeft")
                await asyncio.sleep(0.16)
            await asyncio.sleep(0.5)
            await d.move_click('.alert [data-act="acknowledge"]')
            await asyncio.sleep(1.2)
            await d.move_click('.alert [data-form="assign"]')
            await page.keyboard.type("Zone 2 water team", delay=45)
            await d.move_click('.alert .flow-form button:not([data-cancel])', steps=12)
            await asyncio.sleep(1.0)
            await d.move_click('.alert [data-form="field_test"]')
            await page.keyboard.type("0.1", delay=90)
            await d.move_click('.alert .flow-form button:not([data-cancel])', steps=12)
        await d.scene("act", act, pad=0.8)

        # 5. Phones
        async def phones():
            await d.move_click('[data-tab="phones"]')
            await asyncio.sleep(0.6)
            await page.evaluate("""() => { const b=[...document.querySelectorAll('#phone-body .bubble')].find(x=>x.textContent.includes('☎')); b && b.scrollIntoView({behavior:'smooth', block:'center'}); }""")
            await asyncio.sleep(7.5)
            await d.move_click('#phone-toggle [data-phone="engineer"]')
        await d.scene("phones", phones, pad=1.0)

        # 6. Intake with Claude
        async def intake():
            await d.move_click('[data-tab="intake"]')
            await asyncio.sleep(0.4)
            await d.type_into("#live-text", "नवलखा में दो दिन से नल का पानी पीला और बदबूदार आ रहा है", delay=40)
            await d.move_click("#live-go")
            await page.wait_for_selector("#live-out .result", timeout=30000)
            await asyncio.sleep(1.2)
            await page.evaluate("() => document.querySelector('#live-out .wa').scrollIntoView({behavior:'smooth', block:'center'})")
            await asyncio.sleep(1.0)
            box = await page.locator("#live-out .wa").bounding_box()
            await page.mouse.move(box["x"] + 120, box["y"] + 30, steps=20)
        await d.scene("intake", intake, pad=1.2)

        # 7. Closure audit with Claude
        async def closure():
            await d.move_click('[data-tab="audit"]')
            await asyncio.sleep(0.5)
            await d.move_click(".checker summary")
            await asyncio.sleep(0.6)
            await d.move_click("#audit-go")
            await page.wait_for_selector("#audit-out .card", timeout=30000)
            await page.evaluate("() => document.querySelector('#audit-out .card').scrollIntoView({behavior:'smooth', block:'center'})")
            await asyncio.sleep(0.8)
            box = await page.locator("#audit-out .card").bounding_box()
            await page.mouse.move(box["x"] + 160, box["y"] + 18, steps=18)
            await asyncio.sleep(3.2)
        await d.scene("closure", closure, pad=1.0)

        # 8. Daily brief + results
        async def results():
            await d.move_click("#report-btn")
            await asyncio.sleep(3.2)
            await page.evaluate("() => document.querySelector('#report-modal .modal-card').scrollBy({top: 260, behavior: 'smooth'})")
            await asyncio.sleep(2.2)
            await d.move_click("#report-close")
            await asyncio.sleep(0.4)
            await d.move_click('[data-tab="results"]')
            await asyncio.sleep(1.5)
            await page.evaluate("() => document.querySelector('#messy-eval') && document.querySelector('#messy-eval').scrollIntoView({behavior:'smooth', block:'start'})")
        await d.scene("results", results, pad=1.0)

        # 9. End card
        await page.evaluate("() => window.__demo.endCard()")
        await asyncio.sleep(0.9)
        await d.scene("end", pad=2.2)
        t_end = time.time()
        await cdp.send("Page.stopScreencast")
        await asyncio.sleep(0.5)
        await browser.close()
    return frames, d.marks, t_start, t_end


def assemble(frames, marks, t_start, t_end, durs):
    frames = [f for f in frames if f[0] >= t_start - 0.05] or frames
    t0 = t_start
    lst = FRAMES / "list.txt"
    with lst.open("w") as fh:
        for i, (ts, name) in enumerate(frames):
            nxt = frames[i + 1][0] if i + 1 < len(frames) else t_end
            start = max(ts, t0)
            dur = max(0.001, nxt - start)
            fh.write(f"file '{name}'\nduration {dur:.4f}\n")
        fh.write(f"file '{frames[-1][1]}'\n")
    # Shift the first frame to t0 so audio and video share the same origin.
    silent = HERE / "video_only.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-vf", "fps=30,scale=1920:1080:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-preset", "slow",
                    "-crf", "18", "-movflags", "+faststart", str(silent)], check=True)
    inputs, filters = [], []
    for i, (key, ts) in enumerate(marks):
        inputs += ["-i", str(AUDIO / f"{key}.aiff")]
        delay = int(max(0, ts - t0) * 1000)
        filters.append(f"[{i + 1}:a]aresample=48000,adelay={delay}|{delay}[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(marks)))
    filters.append(f"{mix}amix=inputs={len(marks)}:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[aout]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(silent), *inputs, "-filter_complex", ";".join(filters),
                    "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                    "-movflags", "+faststart", str(OUT)], check=True)
    silent.unlink()
    return OUT


async def main():
    durs = synth()
    print("narration seconds:", round(sum(durs.values()), 1))
    frames, marks, t_start, t_end = await record(durs)
    print("frames:", len(frames), "length:", round(t_end - t_start, 1), "s")
    (HERE / "marks.json").write_text(json.dumps({"t_start": t_start, "marks": marks, "durs": durs}, indent=1))
    out = assemble(frames, marks, t_start, t_end, durs)
    print(out)


if __name__ == "__main__":
    asyncio.run(main())
