// JalPrahari dashboard: replays the pipeline output day by day.
"use strict";

const LEVELS = ["NORMAL", "WATCH", "WARNING", "OUTBREAK_PROBABLE"];
const COLORS = { NORMAL: "#7c93a8", WATCH: "#f2a900", WARNING: "#e8590c", OUTBREAK_PROBABLE: "#c92a2a" };
const LEVEL_LABEL = { NORMAL: "Normal", WATCH: "Watch", WARNING: "Warning", OUTBREAK_PROBABLE: "Outbreak probable" };

const S = { R: null, i: 0, playing: false, timer: null, lang: "hi", sel: null, locs: {}, markers: {}, story: false };
const $ = (q) => document.querySelector(q);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmtDate = (ds) => new Date(ds + "T00:00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
const daysBetween = (a, b) => Math.round((new Date(b) - new Date(a)) / 86400000);

let map, complaintLayer, ringLayer;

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
  fetch("/api/status").then((x) => x.json()).then((st) => {
    const p = $("#engine-pill");
    p.textContent = st.claude ? `Engine: Claude (${st.model})` : "Engine: offline (set ANTHROPIC_API_KEY for Claude)";
    if (st.claude) p.classList.add("on");
  }).catch(() => ($("#engine-pill").textContent = "Static demo"));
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
}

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

function renderResults() {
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
    <h3>Complaint understanding (offline engine)</h3>
    <div class="kv card">
      <div>Category accuracy</div><div>${Math.round(p.category_accuracy * 1000) / 10}%</div>
      <div>Water-quality signal</div><div>precision ${p.water_quality_signal.precision}, recall ${p.water_quality_signal.recall}</div>
      <div>Locality accuracy</div><div>${Math.round(p.locality_accuracy * 1000) / 10}% (${Math.round(p.locality_from_text_share * 100)}% from text, rest from GPS)</div>
      ${p.claude_sample ? `<div>Claude sample</div><div>n=${p.claude_sample.n}: category ${p.claude_sample.category_acc}, locality ${p.claude_sample.locality_acc}</div>` : ""}
    </div>
    <div class="caveat"><b>Read these numbers honestly.</b> The complaints are simulated: no public 311 or CM Helpline 181 dataset exists. The outbreak follows the public timeline of the Dec 2025 Bhagirathpura incident (complaints from mid-December, taste and odour surge around 25 Dec, first illness 27 Dec). The parser scores are high because the simulated text comes from templates; real complaints are messier, which is why the production engine uses Claude. The network is also simulated. These results show the method works on a realistic replay, not that it would have prevented the real outbreak.</div>`;
}

async function analyze() {
  const out = $("#live-out");
  out.innerHTML = '<div class="empty">Analysing…</div>';
  try {
    const r = await fetch("/api/analyze", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: $("#live-text").value }) });
    const p = await r.json();
    if (!r.ok) throw new Error(p.detail?.[0]?.msg || "error");
    const route = p.illness ? "OUTBREAK check: counted towards the locality's alarm, CMHO looped in"
      : p.contamination_signal ? "Counted towards the locality's contamination alarm"
      : p.water_related ? "Routed to the zonal water team as a routine ticket" : "Not a water complaint: routed to the right department";
    out.innerHTML = `<div class="card kv">
      <div>Category</div><div><b>${esc(p.category)}</b></div>
      <div>Locality</div><div>${p.locality ? esc(p.locality_name) + " · " + esc(p.locality_name_hi) + ` <span class="tag">from ${esc(p.locality_source)}</span>` : "not found (ask the citizen to share location)"}</div>
      <div>Water quality</div><div>${p.contamination_signal ? "⚠ yes" : "no"}${p.illness ? " · illness reported" : ""}</div>
      <div>Severity</div><div>${["", "routine", "water-quality problem", "health risk"][p.severity]}</div>
      <div>Earlier ticket ignored?</div><div>${p.says_unresolved ? "yes, citizen says it was closed without a fix" : "no"}</div>
      <div>What happens</div><div>${esc(route)}</div>
      <div>Engine</div><div>${esc(p.engine)}</div>
    </div>`;
  } catch (err) {
    out.innerHTML = `<div class="empty">The live analyser needs the Python server (python -m jalprahari.server). ${esc(err.message || "")}</div>`;
  }
}

async function auditNote() {
  const out = $("#audit-out");
  try {
    const r = await fetch("/api/audit", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ complaint: $("#live-text").value, action_taken: $("#audit-note").value }) });
    const a = await r.json();
    out.innerHTML = `<div class="card"><b>${a.suspect ? "⚑ Needs re-verification" : "✓ Credible closure"}</b> <span class="tag">score ${a.score}</span> <span class="tag">${esc(a.engine)}</span><br><span class="muted">${a.reasons.map(esc).join(" · ") || "Describes a concrete action"}</span></div>`;
  } catch {
    out.innerHTML = '<div class="empty">Needs the Python server.</div>';
  }
}

load();
