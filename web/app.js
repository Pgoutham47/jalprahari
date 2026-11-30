// JalPrahari dashboard: replays the pipeline output day by day.
"use strict";

const LEVELS = ["NORMAL", "WATCH", "WARNING", "OUTBREAK_PROBABLE"];
const COLORS = { NORMAL: "#7c93a8", WATCH: "#f2a900", WARNING: "#e8590c", OUTBREAK_PROBABLE: "#c92a2a" };
const LEVEL_LABEL = { NORMAL: "Normal", WATCH: "Watch", WARNING: "Warning", OUTBREAK_PROBABLE: "Outbreak probable" };

const S = { R: null, i: 0, playing: false, timer: null, lang: "hi", sel: null, locs: {}, markers: {}, story: false,
  phone: "citizen", acks: {}, voice: false };
const $ = (q) => document.querySelector(q);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmtDate = (ds) => new Date(ds + "T00:00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
const daysBetween = (a, b) => Math.round((new Date(b) - new Date(a)) / 86400000);

let map, complaintLayer, ringLayer, liveLayer;

async function load() {
  let r;
  try { r = await fetch("/api/replay"); if (!r.ok) throw 0; }
  catch { r = await fetch("replay.json"); } // static hosting fallback
  S.R = await r.json();
  S.R.localities.forEach((l) => (S.locs[l.key] = l));
  S.sel = S.R.meta.outbreak_locality;
  initMap();
  initUI();
  const slider = $("#slider");
  slider.max = S.R.days.length - 1;
  S.i = S.R.days.findIndex((d) => d.date === "2025-12-10");
  if (S.i < 0) S.i = 0;
  slider.value = S.i;
  renderResults();
  render();
  Engine.init().then((mode) => {
    const p = $("#engine-pill"), st = Engine.status;
    if (mode === "server") {
      p.textContent = st.claude ? `Engine: Claude (${st.model})` : "Engine: offline (set ANTHROPIC_API_KEY for Claude)";
      if (st.claude) p.classList.add("on");
    } else {
      p.textContent = "Engine: offline, runs in your browser";
      p.title = "Static demo: the Python engine runs in the page via Pyodide. Claude needs the Python server and an API key.";
    }
  });
}

function initMap() {
  map = L.map("map", { zoomControl: true, preferCanvas: true }).setView([22.722, 75.866], 13);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18, attribution: "&copy; OpenStreetMap contributors",
  }).addTo(map);

  S.R.network.forEach((s) => {
    const latlngs = s.coords.map(([a, b]) => [a, b]);
    if (s.kind === "water") {
      const risky = s.crosses_sewer;
      L.polyline(latlngs, { color: risky ? "#e8590c" : "#1c7ed6", weight: risky ? 3.5 : 2, opacity: 0.55, dashArray: risky ? "6 4" : null })
        .bindTooltip(`${s.id} water main · ${s.material} · ${s.install_year}${s.crosses_sewer ? " · crosses sewer" : ""}${s.note ? "<br>" + esc(s.note) : ""}`)
        .addTo(map);
    } else {
      L.polyline(latlngs, { color: "#8d6e63", weight: 1.5, opacity: 0.4, dashArray: "2 4" }).addTo(map);
    }
  });

  complaintLayer = L.layerGroup().addTo(map);
  ringLayer = L.layerGroup().addTo(map);
  liveLayer = L.layerGroup().addTo(map);
  S.R.localities.forEach((l) => {
    const m = L.circleMarker([l.lat, l.lon], { radius: 9, color: "#fff", weight: 2, fillColor: COLORS.NORMAL, fillOpacity: 0.85 })
      .addTo(map)
      .on("click", () => { S.sel = l.key; showTab("locality"); render(); });
    m.bindTooltip(`${l.name} · ${l.name_hi}`, { direction: "top", offset: [0, -8] });
    S.markers[l.key] = m;
  });
}

function initUI() {
  document.querySelectorAll(".tabs button").forEach((b) => b.addEventListener("click", () => showTab(b.dataset.tab)));
  document.querySelectorAll("#lang-toggle button").forEach((b) => b.addEventListener("click", () => {
    S.lang = b.dataset.lang;
    document.querySelectorAll("#lang-toggle button").forEach((x) => x.classList.toggle("active", x === b));
    render();
  }));
  $("#slider").addEventListener("input", (e) => { S.i = +e.target.value; render(); });
  $("#play").addEventListener("click", () => (S.playing ? stop() : play()));
  $("#speed").addEventListener("change", () => { if (S.playing) { stop(); play(); } });
  $("#story").addEventListener("click", () => {
    S.sel = S.R.meta.outbreak_locality;
    S.i = Math.max(0, S.R.days.findIndex((d) => d.date === "2025-12-08"));
    map.flyTo([S.locs[S.sel].lat, S.locs[S.sel].lon], 14, { duration: 1.2 });
    showTab("alerts");
    S.story = true;
    render();
    play();
  });
  $("#live-go").addEventListener("click", analyze);
  initMic();
  document.querySelectorAll("#phone-toggle button").forEach((b) => b.addEventListener("click", () => {
    S.phone = b.dataset.phone;
    document.querySelectorAll("#phone-toggle button").forEach((x) => x.classList.toggle("active", x === b));
    renderPhone();
  }));
  $("#phone-body").addEventListener("click", (e) => {
    const k = e.target.closest("[data-ack]")?.dataset.ack;
    if (k) { S.acks[k] = new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" }); renderPhone(); }
  });
  $("#audit-go").addEventListener("click", auditNote);
  document.querySelectorAll("[data-example]").forEach((b) => b.addEventListener("click", () => {
    $("#live-text").value = b.dataset.example === "hinglish"
      ? "bhagirath pura me 4 din se nal ka pani kala aur badbudar aa raha h, complaint closed kar di par problem same hai"
      : "Vijay Nagar mein streetlight 3 din se band hai";
    analyze();
  }));
  window.addEventListener("resize", drawChart);
}

function showTab(t) {
  document.querySelectorAll(".tabs button").forEach((b) => b.classList.toggle("active", b.dataset.tab === t));
  document.querySelectorAll(".tab").forEach((el) => el.classList.toggle("hidden", el.id !== "tab-" + t));
  if (t === "live" && Engine.mode === "browser") Engine.loadPython(liveStatus).catch(() => {}); // warm up
}
const liveStatus = (msg) => { $("#mic-status").textContent = msg; };

function play() {
  S.playing = true;
  $("#play").textContent = "❚❚ Pause";
  S.timer = setInterval(() => {
    if (S.i >= S.R.days.length - 1) return stop();
    S.i++;
    render();
  }, +$("#speed").value);
}
function stop() {
  S.playing = false;
  clearInterval(S.timer);
  $("#play").textContent = "▶ Play";
}

function render() {
  const day = S.R.days[S.i];
  $("#slider").value = S.i;
  $("#date-label").textContent = fmtDate(day.date);
  const ill = S.R.meta.first_illness;
  const dd = daysBetween(day.date, ill);
  $("#date-sub").textContent = dd > 0 ? `${dd} days before the first illness` : dd === 0 ? "First illness reported" : `${-dd} days after the first illness`;

  // Locality markers
  ringLayer.clearLayers();
  for (const [key, a] of Object.entries(day.assessments)) {
    const m = S.markers[key];
    const r = 8 + Math.min(22, Math.sqrt(a.households_3d) * 4);
    m.setStyle({ fillColor: COLORS[a.level], radius: r, weight: key === S.sel ? 3.5 : 2, color: key === S.sel ? "#17212b" : "#fff" });
    if (a.level === "WARNING" || a.level === "OUTBREAK_PROBABLE") {
      const l = S.locs[key];
      L.circle([l.lat, l.lon], { radius: 650, color: COLORS[a.level], weight: 2, fill: false, className: "pulse" }).addTo(ringLayer);
    }
  }

  // Complaints from the last 3 days
  complaintLayer.clearLayers();
  for (let k = Math.max(0, S.i - 2); k <= S.i; k++) {
    const age = S.i - k;
    for (const c of S.R.days[k].complaints) {
      if (!c.pos) continue;
      L.circleMarker(c.pos, {
        radius: c.contamination ? 4 : 2.5, stroke: false,
        fillColor: c.contamination ? "#9c36b5" : "#adb5bd", fillOpacity: c.contamination ? 0.85 - age * 0.22 : 0.5 - age * 0.12,
      }).bindPopup(`<b>${esc(c.id)}</b> · ${esc(c.channel)}<br>${esc(c.text)}<br><span class="tag">${esc(c.category)}</span>${c.duplicate ? '<span class="tag">merged duplicate</span>' : ""}`)
        .addTo(complaintLayer);
    }
  }

  renderAlerts();
  renderLocality();
  renderAudit();
  renderPhone();
  renderRealWorld(day.date);
  drawChart();

  if (S.story && day.alerts.some((a) => a.locality === S.sel && a.kind !== "reminder")) {
    stop(); // pause on each new / escalated alert so the presenter can talk
  }
  if (S.story && S.i >= S.R.days.length - 1) S.story = false;
}

function alertCard(a) {
  const hi = S.lang === "hi";
  const kind = { new: "New alert", escalated: "Escalated", reminder: "Still unacknowledged" }[a.kind] || "";
  const ladder = a.notify.map((n, i) => (i === a.notify.length - 1 ? `<b>${esc(n)}</b>` : esc(n))).join(" → ");
  return `<div class="alert lvl-${a.level}">
    <div class="meta"><span>${esc(kind)} · ${fmtDate(a.day)}</span><span>Risk ${a.risk}</span></div>
    <h4>${esc(hi ? a.title_hi : a.title_en)}</h4>
    ${hi ? `<div class="muted">${esc(a.summary_hi)}</div>` : ""}
    <ul>${a.actions.map((x) => `<li>${esc(hi ? x.hi : x.en)}</li>`).join("")}</ul>
    <div class="reasons">${a.reasons.map(esc).join("<br>")}</div>
    <div class="notify">Notify: ${ladder}${a.kind === "reminder" ? ` <span class="tag">open since ${fmtDate(a.open_since)}</span>` : ""}</div>
  </div>`;
}

function renderAlerts() {
  const list = [];
  for (let k = S.i; k >= Math.max(0, S.i - 6); k--) {
    const seen = new Set();
    for (const a of S.R.days[k].alerts) {
      if (k !== S.i && a.kind === "reminder") continue; // only today's reminders
      if (seen.has(a.locality + a.kind)) continue;
      seen.add(a.locality + a.kind);
      list.push(a);
    }
  }
  $("#alerts").innerHTML = list.length
    ? list.map(alertCard).join("")
    : `<div class="empty">No alerts in the last 7 days.<br>Every complaint is still read, deduplicated and mapped.</div>`;
}

function renderLocality() {
  const day = S.R.days[S.i];
  const l = S.locs[S.sel];
  const a = day.assessments[S.sel];
  const todays = day.complaints.filter((c) => c.locality === S.sel);
  const contam = todays.filter((c) => c.contamination);
  $("#locality").innerHTML = `
    <h2>${esc(l.name)} <span class="muted">${esc(l.name_hi)}</span></h2>
    <span class="tag lvl" style="background:${COLORS[a.level]}">${LEVEL_LABEL[a.level]}</span>
    <span class="tag">Risk ${a.risk}/100</span>
    <div class="stats">
      <div class="stat"><b>${a.households_3d}</b><span>households reporting bad water, last 3 days (normal ${a.expected_3d})</span></div>
      <div class="stat"><b>${a.anomaly_score}</b><span>anomaly score (−log₁₀ p). Above 2 = 1-in-100 chance</span></div>
      <div class="stat"><b>${a.health_cases_3d}</b><span>diarrhoea cases at the PHC, last 3 days</span></div>
      <div class="stat"><b>${Math.round(a.vulnerability * 100)}%</b><span>network vulnerability</span></div>
    </div>
    ${a.reasons.length ? `<div class="card"><b>Why</b><br>${a.reasons.map(esc).join("<br>")}</div>` : ""}
    <div class="card"><b>Network</b><br>${l.vuln_reasons.length ? l.vuln_reasons.map(esc).join("<br>") : "No known weak points"}</div>
    <h3>Today's complaints (${todays.length}, ${contam.length} about water quality)</h3>
    ${todays.slice(0, 25).map((c) => `<div class="audit-row"><div class="q">${esc(c.ts.slice(11))} · ${esc(c.channel)} · ${esc(c.category)}${c.duplicate ? " · merged into " + esc(c.incident) : ""}</div>${esc(c.text)}</div>`).join("") || '<div class="empty">None today</div>'}`;
}

function renderAudit() {
  const day = S.R.days[S.i].date;
  const rows = S.R.audit.filter((r) => r.closed_at.slice(0, 10) <= day);
  const flagged = rows.filter((r) => r.suspect);
  const sel = flagged.filter((r) => r.locality === S.sel);
  $("#audit-summary").innerHTML = `
    <div class="stat"><b>${rows.length}</b><span>water tickets closed so far</span></div>
    <div class="stat"><b>${flagged.length}</b><span>flagged for re-verification</span></div>
    <div class="stat"><b>${sel.length}</b><span>flagged in ${esc(S.locs[S.sel].name)}</span></div>`;
  const show = (sel.length ? sel : flagged).slice(-30).reverse();
  $("#audit").innerHTML = show.map((r) => `<div class="audit-row">
      <div class="q">${esc(r.id)} · ${esc(S.locs[r.locality]?.name || "?")} · closed ${esc(r.closed_at.replace("T", " "))}</div>
      ${esc(r.text)}
      <div class="note">Closure note: ${esc(r.action_taken)}</div>
      <div class="why">⚑ ${r.reasons.map(esc).join(" · ")}</div>
    </div>`).join("") || '<div class="empty">Nothing flagged yet</div>';
}

function drawChart() {
  const cv = $("#chart");
  const W = cv.clientWidth, H = 110, dpr = window.devicePixelRatio || 1;
  cv.width = W * dpr; cv.height = H * dpr;
  const g = cv.getContext("2d");
  g.scale(dpr, dpr);
  g.clearRect(0, 0, W, H);
  const days = S.R.days, n = days.length, key = S.sel;
  $("#chart-title").textContent = `${S.locs[key].name}: water-quality complaints per day (bars), PHC diarrhoea cases (line), alert level (strip)`;
  const pad = 30, w = (W - pad - 8) / n, top = 14, base = H - 16;
  const bars = days.map((d) => d.complaints.filter((c) => c.locality === key && c.contamination && !c.duplicate).length);
  const health = days.map((d) => d.health[key] || 0);
  const bmax = Math.max(4, ...bars), hmax = Math.max(10, ...health);
  days.forEach((d, i) => {
    g.fillStyle = COLORS[d.assessments[key].level];
    g.globalAlpha = d.assessments[key].level === "NORMAL" ? 0.25 : 0.95;
    g.fillRect(pad + i * w, 2, Math.max(w - 0.5, 1), 7);
  });
  g.globalAlpha = 1;
  bars.forEach((b, i) => {
    const h = (b / bmax) * (base - top);
    g.fillStyle = i <= S.i ? "#9c36b5" : "#e9d8f0";
    g.fillRect(pad + i * w + 1, base - h, Math.max(w - 2, 1), h);
  });
  g.beginPath();
  health.forEach((v, i) => {
    const x = pad + i * w + w / 2, y = base - (v / hmax) * (base - top);
    i ? g.lineTo(x, y) : g.moveTo(x, y);
  });
  g.strokeStyle = "#c92a2a"; g.lineWidth = 1.6; g.stroke();
  const fi = days.findIndex((d) => d.date === S.R.meta.first_illness);
  if (fi >= 0) {
    g.strokeStyle = "#17212b"; g.setLineDash([3, 3]); g.beginPath();
    g.moveTo(pad + fi * w, top); g.lineTo(pad + fi * w, base); g.stroke(); g.setLineDash([]);
    g.fillStyle = "#17212b"; g.font = "11px sans-serif"; g.fillText("first illness", pad + fi * w + 4, top + 10);
  }
  g.fillStyle = "rgba(11,111,164,.12)";
  g.fillRect(pad + S.i * w, top - 4, w, base - top + 4);
  g.fillStyle = "#5f6b77"; g.font = "10px sans-serif";
  g.fillText(bmax, 4, top + 8); g.fillText("0", 4, base);
  [0, Math.floor(n / 2), n - 1].forEach((i) => g.fillText(fmtDate(days[i].date).replace(/ \d{4}$/, ""), pad + i * w - 10, H - 3));
}

function renderMessyEval(res) {
  const eng = res.engines, names = Object.keys(eng);
  const pc = (v) => (typeof v === "number" ? Math.round(v * 100) + "%" : esc(v ?? "-"));
  const row = (label, k) => `<tr><td>${label}</td>${names.map((n) => `<td><b>${pc(eng[n][k])}</b></td>`).join("")}</tr>`;
  $("#messy-eval").innerHTML = `
    <h3>Complaint understanding on messy complaints</h3>
    <p class="muted">${eng[names[0]].n} complaints in Hindi, Hinglish, English and code-mixed text, with typos, misspelt places and deliberate hard cases. They were written separately, without looking at the parser's keyword lists, so this is the realistic test for the offline rules.</p>
    <table class="evt"><tr><th></th>${names.map((n) => `<th>${n === "claude" ? "Claude" : "Offline rules"}</th>`).join("")}</tr>
      ${row("Category correct", "category_accuracy")}
      ${row("Water-quality reports caught", "water_quality_recall")}
      ${row("Water-quality flags that are right", "water_quality_precision")}
      ${row("Locality correct", "locality_accuracy")}
      ${row("Right type and place (usable by the detector)", "quality_reports_usable_for_detection")}
    </table>
    ${names.includes("claude") ? '<p class="muted small">The test complaints were written by a separate Claude agent, not by Indore residents, so Claude may agree with them more than with real complaints. Read 100% as "handles this kind of messiness", not as production accuracy. A set written by residents is the next step.</p>' : '<p class="muted small">Claude column appears after running <code>python -m jalprahari.eval_messy --claude</code> with an API key.</p>'}`;
}

function renderResults() {
  fetch("eval-results.json").then((r) => (r.ok ? r.json() : null)).then((res) => res && renderMessyEval(res)).catch(() => {});
  const m = S.R.metrics, e = m.early_warning, a = m.closure_audit, p = m.parsing, dd = m.dedup;
  const lead = e.lead_days_before_first_illness;
  $("#results").innerHTML = `
    <h2>What the replay shows</h2>
    <div class="stats">
      <div class="stat big"><b>${lead.WARNING ?? "-"} days</b><span>WARNING before the first illness (first alert ${fmtDate(e.first_alert_by_level.WARNING)})</span></div>
      <div class="stat big"><b>${lead.WATCH ?? "-"} days</b><span>first WATCH before the first illness</span></div>
      <div class="stat"><b>${e.false_warning_locality_days}</b><span>false WARNINGs in the other 19 localities over 8 weeks</span></div>
      <div class="stat"><b>${LEVEL_LABEL[e.decoy_max_level]}</b><span>highest level for the decoy (harmless dirty water after planned repairs in Vijay Nagar)</span></div>
      <div class="stat"><b>${dd.outbreak_tickets} → ${dd.outbreak_unique_households}</b><span>outbreak tickets merged into unique households</span></div>
      <div class="stat"><b>${e.outbreak_tickets_before_first_illness}</b><span>outbreak tickets filed before anyone fell ill</span></div>
      <div class="stat"><b>${Math.round(a.recall * 100)}%</b><span>of fake closures caught (precision ${Math.round(a.precision * 100)}%)</span></div>
      <div class="stat"><b>${a.outbreak_closures_flagged}/${a.outbreak_closures_before_illness}</b><span>outbreak tickets closed before the illness that the auditor flags</span></div>
    </div>
    <div id="messy-eval"></div>
    <h3>Complaint understanding on simulated (template) text</h3>
    <div class="kv card">
      <div>Category accuracy</div><div>${Math.round(p.category_accuracy * 1000) / 10}%</div>
      <div>Water-quality signal</div><div>precision ${p.water_quality_signal.precision}, recall ${p.water_quality_signal.recall}</div>
      <div>Locality accuracy</div><div>${Math.round(p.locality_accuracy * 1000) / 10}% (${Math.round(p.locality_from_text_share * 100)}% from text, rest from GPS)</div>
      ${p.claude_sample ? `<div>Claude sample</div><div>n=${p.claude_sample.n}: category ${p.claude_sample.category_acc}, locality ${p.claude_sample.locality_acc}</div>` : ""}
    </div>
    <div class="caveat"><b>Read these numbers honestly.</b> The complaints are simulated: no public 311 or CM Helpline 181 dataset exists. The outbreak follows the public timeline of the Dec 2025 Bhagirathpura incident (complaints from mid-December, taste and odour surge around 25 Dec, first illness 27 Dec). The template-text parser scores are high because the simulated text comes from templates; the messy-complaint test above is the realistic measure. The network is also simulated. These results show the method works on a realistic replay, not that it would have prevented the real outbreak.</div>`;
}

const CAT_HI = { illness: "बीमारी", contamination: "पानी की गुणवत्ता", sewer_overflow: "सीवर / नाली ओवरफ्लो", leakage: "पाइप लीकेज",
  no_supply: "पानी नहीं आया", low_pressure: "कम प्रेशर", garbage: "कचरा", streetlight: "स्ट्रीट लाइट", other: "अन्य" };

async function analyze() {
  const out = $("#live-out");
  const text = $("#live-text").value.trim();
  const voice = S.voice;
  S.voice = false;
  out.innerHTML = '<div class="empty">Analysing…</div>';
  try {
    const p = await Engine.analyze(text, liveStatus);
    const route = p.illness ? "OUTBREAK check: counted towards the locality's alarm, CMHO looped in"
      : p.contamination_signal ? "Counted towards the locality's contamination alarm"
      : p.water_related ? "Routed to the zonal water team as a routine ticket" : "Not a water complaint: routed to the right department";
    out.innerHTML = `<div class="card kv">
      <div>Category</div><div><b>${esc(p.category)}</b></div>
      <div>Locality</div><div>${p.locality ? esc(p.locality_name) + " · " + esc(p.locality_name_hi) + ` <span class="tag">from ${esc(p.locality_source)}</span>` : "not found (the bot asks the citizen to share location)"}</div>
      <div>Water quality</div><div>${p.contamination_signal ? "⚠ yes" : "no"}${p.illness ? " · illness reported" : ""}</div>
      <div>Severity</div><div>${["", "routine", "water-quality problem", "health risk"][p.severity]}</div>
      <div>Earlier ticket ignored?</div><div>${p.says_unresolved ? "yes, citizen says it was closed without a fix" : "no"}</div>
      <div>What happens</div><div>${esc(route)}</div>
      <div>Channel</div><div>${voice ? "voice note, transcribed in the browser" : "text"}</div>
      <div>Engine</div><div>${esc(p.engine)}</div>
    </div>
    <div class="reply-label">What the citizen gets back on WhatsApp</div>
    <div class="bubble bot">${citizenAck(p, "IMC-LIVE-" + String(Date.now()).slice(-5)).replace(/\n/g, "<br>")}</div>`;
    dropPin(p, text, voice);
  } catch (err) {
    out.innerHTML = `<div class="empty">Could not analyse: ${esc(err.message || err)}</div>`;
  }
}

function citizenAck(p, id) {
  if (!p.locality) return esc("🙏 शिकायत मिली। कृपया अपनी लोकेशन 📍 भेजें या मोहल्ले का नाम लिखें, ताकि सही टीम तक पहुँचे।\nPlease share your location so we can route this.");
  const where = `📍 ${p.locality_name_hi} · ${CAT_HI[p.category] || p.category}`;
  const lines = [`✅ शिकायत दर्ज हुई: ${id}`, where];
  if (p.illness) lines.push("🚑 उल्टी-दस्त हो तो ORS लें और नज़दीकी स्वास्थ्य केंद्र जाएँ। आपात स्थिति: 108", "स्वास्थ्य विभाग को सूचना दी गई है।");
  else if (p.contamination_signal) lines.push("जाँच होने तक पानी उबालकर पिएँ।", "आपके इलाके की ऐसी सभी शिकायतें मिलाकर देखी जाती हैं।");
  else if (p.water_related) lines.push("ज़ोनल जल टीम को भेजी गई।");
  else lines.push("संबंधित विभाग को भेजी गई।");
  if (p.says_unresolved) lines.push("🔁 आपने बताया कि पिछली शिकायत बिना हल के बंद हुई: उसे दोबारा जाँच के लिए खोला गया है।");
  return esc(lines.join("\n"));
}

function dropPin(p, text, voice) {
  if (p.lat == null) return;
  const pos = [p.lat + (Math.random() - 0.5) * 0.004, p.lon + (Math.random() - 0.5) * 0.004];
  const icon = L.divIcon({ className: "live-pin", html: `<span>${voice ? "🎙" : "📣"}</span>`, iconSize: [30, 30], iconAnchor: [15, 15] });
  L.marker(pos, { icon }).addTo(liveLayer)
    .bindPopup(`<b>Live complaint</b>${voice ? " · voice" : ""}<br>${esc(text)}<br><span class="tag">${esc(p.category)}</span><span class="tag">${esc(p.locality_name)}</span>`)
    .openPopup();
  map.flyTo(pos, 15, { duration: 1 });
  S.sel = p.locality;
  render();
}

function initMic() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const btn = $("#mic");
  if (!SR) {
    btn.disabled = true;
    $("#mic-status").textContent = "Voice input needs Chrome or Edge (it uses the browser's speech recognition).";
    return;
  }
  let rec = null;
  btn.addEventListener("click", () => {
    if (rec) return rec.stop();
    let finalText = "";
    rec = new SR();
    rec.lang = $("#mic-lang").value;
    rec.interimResults = true;
    rec.continuous = false;
    rec.onstart = () => { btn.classList.add("on"); $("#mic-label").textContent = "Listening… tap to stop"; $("#mic-status").textContent = ""; };
    rec.onresult = (e) => {
      let interim = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const t = e.results[i][0].transcript;
        if (e.results[i].isFinal) finalText += t; else interim += t;
      }
      $("#live-text").value = (finalText + interim).trim();
    };
    rec.onerror = (e) => {
      $("#mic-status").textContent = e.error === "not-allowed" ? "Microphone permission was blocked." : e.error === "no-speech" ? "Didn't hear anything. Try again." : "Speech error: " + e.error;
    };
    rec.onend = () => {
      btn.classList.remove("on");
      $("#mic-label").textContent = "Speak complaint";
      rec = null;
      if (finalText.trim()) { S.voice = true; analyze(); }
    };
    rec.start();
  });
}

async function auditNote() {
  const out = $("#audit-out");
  try {
    const a = await Engine.audit($("#live-text").value, $("#audit-note").value, liveStatus);
    out.innerHTML = `<div class="card"><b>${a.suspect ? "⚑ Needs re-verification" : "✓ Credible closure"}</b> <span class="tag">score ${a.score}</span> <span class="tag">${esc(a.engine)}</span><br><span class="muted">${a.reasons.map(esc).join(" · ") || "Describes a concrete action"}</span></div>`;
  } catch (err) {
    out.innerHTML = `<div class="empty">Could not check: ${esc(err.message || err)}</div>`;
  }
}

// ---- Phones: what a citizen and the zonal engineer actually receive -------------------------

function levelDays(key) {
  // First day (up to today) on which the locality reached each level.
  const first = {};
  for (let k = 0; k <= S.i; k++) {
    const lv = S.R.days[k].assessments[key].level;
    for (const L2 of LEVELS.slice(1, LEVELS.indexOf(lv) + 1)) if (!first[L2]) first[L2] = S.R.days[k].date;
  }
  return first;
}

function citizenThread(key) {
  const l = S.locs[key];
  const rows = S.R.audit.filter((r) => r.locality === key && ["contamination", "illness"].includes(r.category));
  const r = rows.find((x) => x.suspect) || rows[0];
  const today = S.R.days[S.i].date;
  const msgs = [];
  if (r) {
    const add = (ts, who, text, extra = {}) => { if (ts.slice(0, 10) <= today) msgs.push({ ts, who, text, ...extra }); };
    const plus = (ts, min) => { const d = new Date(ts + ":00Z"); d.setUTCMinutes(d.getUTCMinutes() + min); return d.toISOString().slice(0, 16); };
    add(r.ts, "me", r.text);
    add(plus(r.ts, 2), "bot", citizenAck({ locality: key, locality_name_hi: l.name_hi, category: r.category,
      illness: r.category === "illness", contamination_signal: true, water_related: true }, r.id));
    add(r.closed_at, "bot", esc(`ℹ️ ${r.id} को "हल" बताया गया है।\nअधिकारी का नोट: "${r.action_taken}"`));
    if (r.suspect) {
      add(plus(r.closed_at, 1), "bot", esc("☎️ क्या आपकी समस्या सच में ठीक हुई?\nDid the problem actually get fixed?"), { quick: ["1 हाँ, ठीक है", "2 नहीं, अभी भी है"] });
      add(plus(r.closed_at, 38), "me", "2", { sim: true });
      add(plus(r.closed_at, 39), "bot", esc("🔁 शिकायत दोबारा खोली गई। पानी की जाँच होने तक इसे हल नहीं माना जाएगा।\nReopened: it will not count as resolved until the water is tested."));
    }
  }
  const first = levelDays(key);
  if (first.WARNING) msgs.push({ ts: first.WARNING + "T09:00", who: "bot", broadcast: true, text: esc(
    `⚠️ जल चेतावनी · ${l.name_hi}\nआपके इलाके में कई परिवारों ने गंदे पानी की शिकायत की है। जाँच दल भेजा गया है।\n• पीने का पानी उबालकर पिएँ\n• टैंकर से पानी की व्यवस्था की जा रही है\n• उल्टी-दस्त हो तो ORS लें\nWater alert for ${l.name}: boil drinking water, tankers are being arranged.`) });
  if (first.OUTBREAK_PROBABLE) msgs.push({ ts: first.OUTBREAK_PROBABLE + "T08:00", who: "bot", broadcast: true, text: esc(
    `🚑 स्वास्थ्य सूचना · ${l.name_hi}\nनल का पानी न पिएँ। स्वास्थ्य शिविर लगाया जा रहा है। उल्टी-दस्त होने पर तुरंत नज़दीकी स्वास्थ्य केंद्र जाएँ। आपात स्थिति: 108\nHealth notice: do not drink tap water; a health camp is being set up.`) });
  return { r, msgs: msgs.sort((a, b) => a.ts.localeCompare(b.ts)) };
}

function engineerThread(key) {
  const msgs = [];
  // Once the engineer acknowledges an alert, the unacknowledged reminders that followed it stop.
  const acked = Object.keys(S.acks).filter((k) => k.startsWith(key + "20")).map((k) => k.slice(key.length, key.length + 10)).sort()[0];
  for (let k = 0; k <= S.i; k++) {
    for (const a of S.R.days[k].alerts) {
      if (a.locality !== key) continue;
      if (acked && a.kind === "reminder" && a.day >= acked) continue;
      msgs.push({ ts: a.day + (a.kind === "reminder" ? "T14:00" : "T07:30"), a });
    }
  }
  return msgs;
}

function renderPhone() {
  if (!S.R) return;
  const key = S.sel, l = S.locs[key], body = $("#phone-body");
  const time = (ts) => `${fmtDate(ts.slice(0, 10)).replace(/ \d{4}$/, "")}, ${ts.slice(11, 16)}`;
  if (S.phone === "citizen") {
    const { r, msgs } = citizenThread(key);
    $("#phone-title").textContent = "IMC जल सेवा · JalPrahari";
    $("#phone-sub").textContent = "WhatsApp · resident of " + l.name;
    $("#phone-caption").textContent = r
      ? `Simulated WhatsApp thread for one ${l.name} resident${r.suspect ? " whose ticket was closed without a fix" : ""}. Messages come from the replay; the citizen's reply is simulated. Locality advisories go to everyone registered in ${l.name}.`
      : `No water-quality complaints from ${l.name} in this replay. Pick Bhagirathpura on the map to see the full story.`;
    body.innerHTML = msgs.map((m) => `<div class="bubble ${m.who}${m.broadcast ? " broadcast" : ""}">
        ${m.broadcast ? '<div class="bc">Locality advisory</div>' : ""}${m.text.replace(/\n/g, "<br>")}
        ${m.quick ? `<div class="quick">${m.quick.map((q) => `<span>${esc(q)}</span>`).join("")}</div>` : ""}
        <div class="t">${time(m.ts)}${m.sim ? " · simulated reply" : ""}${m.who === "me" ? " ✓✓" : ""}</div></div>`).join("")
      || `<div class="empty">Nothing yet on ${fmtDate(S.R.days[S.i].date)}.${r ? ` This resident complains on ${fmtDate(r.ts.slice(0, 10))}.` : ""}</div>`;
  } else {
    const msgs = engineerThread(key);
    $("#phone-title").textContent = "JalPrahari alerts";
    $("#phone-sub").textContent = "Zonal engineer · " + l.name;
    $("#phone-caption").textContent = `Alerts for ${l.name} as the zonal engineer receives them. In the replay nobody acknowledges, so alerts climb the escalation ladder. Tap Acknowledge to see what stops it.`;
    const hi = S.lang === "hi";
    body.innerHTML = msgs.map(({ ts, a }) => {
      const k = a.locality + a.day + a.kind;
      const head = a.kind === "reminder"
        ? `⏰ <b>Still unacknowledged</b> since ${fmtDate(a.open_since)}<br>Escalated to: <b>${esc(a.notify[a.notify.length - 1])}</b>`
        : `<span class="lvl-chip" style="background:${COLORS[a.level]}">${LEVEL_LABEL[a.level]}</span> <b>${esc(hi ? a.title_hi : a.title_en)}</b>
           <div class="small">${esc(a.reasons[0] || "")}</div>
           <div class="checks">${a.actions.map((x) => `<label><input type="checkbox"> ${esc(hi ? x.hi : x.en)}</label>`).join("")}</div>`;
      return `<div class="bubble bot eng lvl-${a.level}">${head}
        <div class="quick">${S.acks[k] ? `<span class="done">✓ Acknowledged ${esc(S.acks[k])}: escalation stopped</span>` : `<span data-ack="${esc(k)}" class="act">Acknowledge</span><span class="act ghost">Call CMHO</span>`}</div>
        <div class="t">${time(ts)} · risk ${a.risk}</div></div>`;
    }).join("") || `<div class="empty">No alerts for ${esc(l.name)} up to ${fmtDate(S.R.days[S.i].date)}.</div>`;
  }
  body.scrollTop = body.scrollHeight;
}

// ---- Real-world timeline (public reporting), shown next to the simulated replay ----------------
const REAL_WORLD = [
  ["2025-12-12", "2025-12-26", "Residents reported discoloured, foul-smelling tap water from mid-December. The NHRC later noted that no action was taken."],
  ["2025-12-27", "2025-12-31", "Illness began on 27 December. Door-to-door screening of about 40,000 residents later found 2,456 suspected cases."],
  ["2026-01-01", "2026-12-31", "About 200 people were in hospital, 32 in ICUs. The municipal commissioner was removed. A medical panel counted 15 deaths."],
];
function renderRealWorld(date) {
  const el = $("#real-world");
  const hit = REAL_WORLD.find(([a, b]) => date >= a && date <= b);
  el.classList.toggle("hidden", !hit);
  if (hit) el.innerHTML = `<b>Bhagirathpura, real world</b>${esc(hit[2])}`;
}

load();
