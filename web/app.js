// JalPrahari dashboard.
"use strict";

const LEVELS = ["NORMAL", "WATCH", "WARNING", "OUTBREAK_PROBABLE"];
const COLORS = { NORMAL: "#94a3b8", WATCH: "#d97706", WARNING: "#ea580c", OUTBREAK_PROBABLE: "#dc2626" };
const LEVEL_LABEL = { NORMAL: "Normal", WATCH: "Watch", WARNING: "Warning", OUTBREAK_PROBABLE: "Outbreak probable" };
const LEVEL_HI = { NORMAL: "सामान्य", WATCH: "निगरानी", WARNING: "चेतावनी", OUTBREAK_PROBABLE: "प्रकोप संभावित" };
const STATUS_LABEL = { open: "Awaiting acknowledgement", acknowledged: "Acknowledged", investigating: "Investigating", resolved: "Resolved", false_alarm: "False alarm" };
const CAT_LABEL = { illness: "Illness", contamination: "Water quality", sewer_overflow: "Sewer overflow", leakage: "Leakage", no_supply: "No supply", low_pressure: "Low pressure", garbage: "Garbage", streetlight: "Streetlight", other: "Other" };
const CAT_HI = { illness: "बीमारी", contamination: "पानी की गुणवत्ता", sewer_overflow: "सीवर / नाली ओवरफ्लो", leakage: "पाइप लीकेज", no_supply: "पानी नहीं आया", low_pressure: "कम प्रेशर", garbage: "कचरा", streetlight: "स्ट्रीट लाइट", other: "अन्य" };
const CHANNEL_LABEL = { whatsapp: "WhatsApp", 311: "311 app", 181: "CM Helpline 181", voice: "Voice", web: "Web form" };

const S = {
  R: null, i: 0, playing: false, timer: null, lang: "hi", sel: null, locs: {}, markers: {},
  story: null, phone: "citizen", states: {}, voice: false, operator: "Duty officer", form: null,
};
const $ = (q, el = document) => el.querySelector(q);
const $$ = (q, el = document) => [...el.querySelectorAll(q)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmtDate = (ds) => new Date(ds.slice(0, 10) + "T00:00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
const fmtShort = (ds) => new Date(ds.slice(0, 10) + "T00:00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short" });
const fmtStamp = (iso) => new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const daysBetween = (a, b) => Math.round((new Date(b) - new Date(a)) / 86400000);
const today = () => S.R.days[S.i].date;
const ICON = {
  check: '<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
  alert: '<svg viewBox="0 0 24 24"><path d="M12 3 2.5 20h19z"/><path d="M12 10v4.5M12 17.2v.3"/></svg>',
  mic: '<svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"/></svg>',
  chat: '<svg viewBox="0 0 24 24"><path d="M4 5h16v11H8l-4 4z"/></svg>',
  pin: '<svg viewBox="0 0 24 24"><path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></svg>',
  play: '<path d="M7 4.5v15l12-7.5z"/>',
  pause: '<path d="M7 4.5h3.5v15H7zM13.5 4.5H17v15h-3.5z"/>',
};

let map, complaintLayer, ringLayer, liveLayer, labelLayer;

// ---------------------------------------------------------------- boot
async function load() {
  S.operator = localStorage.getItem(LS.operator) || "Duty officer";
  $("#operator-name").textContent = S.operator;
  let r;
  if (Engine.isStatic) r = await fetch("replay.json");
  else { try { r = await fetch("/api/replay"); if (!r.ok) throw 0; } catch { r = await fetch("replay.json"); } }
  S.R = await r.json();
  S.R.localities.forEach((l) => (S.locs[l.key] = l));
  S.sel = S.R.meta.outbreak_locality;
  initMap();
  initUI();
  $("#slider").max = S.R.days.length - 1;
  S.i = Math.max(0, S.R.days.findIndex((d) => d.date === "2025-12-10"));
  drawTicks();
  renderResults();
  await Engine.init();
  renderEngineChip();
  await refreshStates();
  const deep = applyHash();
  render();
  refreshQueue();
  if (!localStorage.getItem(LS.intro) && !deep) openIntro();
}

// Deep links: #day=2025-12-24&loc=bhagirathpura&tab=phones&phone=engineer&lang=en
function applyHash() {
  const h = new URLSearchParams(location.hash.slice(1));
  if (![...h.keys()].length) return false;
  const di = S.R.days.findIndex((d) => d.date === h.get("day"));
  if (di >= 0) S.i = di;
  if (S.locs[h.get("loc")]) {
    S.sel = h.get("loc");
    const l = S.locs[S.sel];
    map.setView([l.lat, l.lon], +(h.get("zoom") || 14));
  }
  if (["hi", "en"].includes(h.get("lang"))) {
    S.lang = h.get("lang");
    $$("#lang-toggle button").forEach((x) => x.classList.toggle("active", x.dataset.lang === S.lang));
  }
  if (["citizen", "engineer"].includes(h.get("phone"))) {
    S.phone = h.get("phone");
    $$("#phone-toggle button").forEach((x) => x.classList.toggle("active", x.dataset.phone === S.phone));
  }
  if (h.get("tab")) showTab(h.get("tab"));
  return true;
}

function renderEngineChip() {
  const c = $("#engine-chip"), st = Engine.status;
  if (Engine.mode === "server" && st?.claude) {
    c.textContent = `Claude · ${st.model}`;
    c.classList.add("on");
    c.title = "Complaints and closure notes are understood by Claude, with the offline engine as fallback.";
  } else if (Engine.mode === "server") {
    c.textContent = "Offline engine";
    c.title = "Set ANTHROPIC_API_KEY on the server to use Claude.";
  } else {
    c.textContent = "Offline engine · in browser";
    c.title = "Static demo: the Python engine runs in this page. Claude needs the server and an API key.";
  }
}

async function refreshStates() {
  try { S.states = await Engine.alertStates(); } catch { S.states = {}; }
}

// ---------------------------------------------------------------- map
function initMap() {
  map = L.map("map", { zoomControl: false, preferCanvas: true }).setView([22.724, 75.868], 13);
  L.control.zoom({ position: "topleft" }).addTo(map);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, className: "base-tiles",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  }).addTo(map);
  S.R.network.forEach((s) => {
    if (s.kind === "water") {
      const risky = s.crosses_sewer;
      L.polyline(s.coords, { color: risky ? COLORS.WARNING : "#2563eb", weight: risky ? 3.5 : 2, opacity: risky ? 0.75 : 0.45, dashArray: risky ? "6 5" : null })
        .bindTooltip(`<b>${esc(s.id)}</b> water main · ${esc(s.material)} · ${esc(s.install_year)}${s.crosses_sewer ? " · crosses a sewer" : ""}${s.note ? "<br>" + esc(s.note) : ""}`, { sticky: true })
        .addTo(map);
    } else {
      L.polyline(s.coords, { color: "#a16207", weight: 1.4, opacity: 0.35, dashArray: "2 5" }).addTo(map);
    }
  });
  complaintLayer = L.layerGroup().addTo(map);
  ringLayer = L.layerGroup().addTo(map);
  labelLayer = L.layerGroup().addTo(map);
  liveLayer = L.layerGroup().addTo(map);
  S.R.localities.forEach((l) => {
    const m = L.circleMarker([l.lat, l.lon], { radius: 9, color: "#fff", weight: 2, fillColor: COLORS.NORMAL, fillOpacity: 0.9 })
      .addTo(map)
      .on("click", () => selectLocality(l.key, true));
    m.bindTooltip(`${esc(l.name)} · ${esc(l.name_hi)}`, { direction: "top", offset: [0, -8] });
    S.markers[l.key] = m;
  });
}

function selectLocality(key, openTab) {
  S.sel = key;
  if (openTab) showTab("locality");
  render();
}

// ---------------------------------------------------------------- UI wiring
function initUI() {
  $$(".tabs button").forEach((b) => b.addEventListener("click", () => showTab(b.dataset.tab)));
  $$("#lang-toggle button").forEach((b) => b.addEventListener("click", () => {
    S.lang = b.dataset.lang;
    $$("#lang-toggle button").forEach((x) => x.classList.toggle("active", x === b));
    render();
  }));
  $("#slider").addEventListener("input", (e) => { S.i = +e.target.value; render(); });
  $("#play").addEventListener("click", () => (S.playing ? stop() : play()));
  $("#speed").addEventListener("change", () => { if (S.playing) { stop(); play(); } });
  $("#story").addEventListener("click", startStory);
  $("#story-next").addEventListener("click", () => { $("#story-bar").classList.add("hidden"); if (S.story?.done) return endStory(); play(); });
  $("#story-exit").addEventListener("click", endStory);
  $("#live-go").addEventListener("click", submitComplaint);
  $("#audit-go").addEventListener("click", auditNote);
  $$("[data-example]").forEach((b) => b.addEventListener("click", () => {
    $("#live-text").value = {
      hinglish: "bhagirath pura me 4 din se nal ka pani kala aur badbudar aa raha h, complaint closed kar di par problem same hai",
      english: "Tap water in Navlakha smells like sewage since yesterday, two kids in our lane have loose motions",
      routine: "Vijay Nagar mein streetlight 3 din se band hai",
    }[b.dataset.example];
    submitComplaint();
  }));
  $("#phone-toggle").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-phone]");
    if (!b) return;
    S.phone = b.dataset.phone;
    $$("#phone-toggle button").forEach((x) => x.classList.toggle("active", x === b));
    renderPhone();
  });
  $("#phone-body").addEventListener("click", (e) => {
    const k = e.target.closest("[data-ack]")?.dataset.ack;
    if (k) doAction(k, "acknowledge");
  });
  $("#alerts").addEventListener("click", onAlertClick);
  $("#alerts").addEventListener("submit", onAlertSubmit);
  $("#locality").addEventListener("click", (e) => { if (e.target.closest("[data-goto-alerts]")) showTab("alerts"); });
  $("#queue").addEventListener("click", (e) => {
    const it = e.target.closest("[data-lat]");
    if (it) map.flyTo([+it.dataset.lat, +it.dataset.lon], 15, { duration: 0.8 });
  });
  $("#export-alerts").addEventListener("click", exportAlertsCSV);
  $("#export-closures").addEventListener("click", exportClosuresCSV);
  $("#report-btn").addEventListener("click", openReport);
  $("#report-close").addEventListener("click", () => $("#report-modal").classList.add("hidden"));
  $("#report-print").addEventListener("click", () => window.print());
  $("#operator-btn").addEventListener("click", async () => {
    const name = await askText("Who is taking actions?", "Your name or role, e.g. Zonal engineer, Zone 4", S.operator);
    if (name) { S.operator = name.slice(0, 60); localStorage.setItem(LS.operator, S.operator); $("#operator-name").textContent = S.operator; toast("Actions will be logged as " + S.operator); }
  });
  $("#help-btn").addEventListener("click", openIntro);
  $("#intro-close").addEventListener("click", closeIntro);
  $("#intro-story").addEventListener("click", () => { closeIntro(); startStory(); });
  $("#intro-reset").addEventListener("click", async () => {
    Engine.resetLocal();
    await refreshStates();
    liveLayer.clearLayers();
    render(); refreshQueue();
    toast(Engine.serverActions ? "Cleared this browser's data (server data is kept)" : "Demo actions and complaints cleared");
  });
  $$(".modal").forEach((m) => m.addEventListener("click", (e) => { if (e.target === m) m.classList.add("hidden"); }));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") $$(".modal").forEach((m) => m.classList.add("hidden"));
    if (e.target.closest("input, textarea, select, [contenteditable]")) return;
    if (e.key === " ") { e.preventDefault(); S.playing ? stop() : play(); }
    if (e.key === "ArrowRight") { S.i = Math.min(S.R.days.length - 1, S.i + 1); render(); }
    if (e.key === "ArrowLeft") { S.i = Math.max(0, S.i - 1); render(); }
  });
  initMic();
  window.addEventListener("resize", drawChart);
}

function showTab(t) {
  $$(".tabs button").forEach((b) => { const on = b.dataset.tab === t; b.classList.toggle("active", on); b.setAttribute("aria-selected", on); });
  $$(".tab").forEach((el) => el.classList.toggle("hidden", el.id !== "tab-" + t));
  if (t === "intake" && Engine.mode === "browser") Engine.loadPython(liveStatus).catch(() => {});
  if (t === "intake") refreshQueue();
}
const liveStatus = (msg) => { $("#live-status").textContent = msg; };

function openIntro() { $("#intro").classList.remove("hidden"); $("#intro-story").focus(); }
function closeIntro() { $("#intro").classList.add("hidden"); localStorage.setItem(LS.intro, "1"); }

function toast(msg, err = false) {
  const t = document.createElement("div");
  t.className = "toast" + (err ? " err" : "");
  t.innerHTML = (err ? ICON.alert : ICON.check) + `<span>${esc(msg)}</span>`;
  $("#toasts").appendChild(t);
  setTimeout(() => t.remove(), 3200);
}

function askText(title, placeholder, value = "") {
  return new Promise((resolve) => {
    const m = document.createElement("div");
    m.className = "modal";
    m.innerHTML = `<form class="modal-card" style="max-width:420px;padding:20px 22px">
      <h2 style="margin-bottom:10px">${esc(title)}</h2>
      <input type="text" style="width:100%" maxlength="60" placeholder="${esc(placeholder)}" value="${esc(value)}" required>
      <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:14px">
        <button type="button" class="btn btn-ghost">Cancel</button><button class="btn">Save</button></div></form>`;
    document.body.appendChild(m);
    const input = $("input", m);
    input.focus(); input.select();
    const done = (v) => { m.remove(); resolve(v); };
    $("form", m).addEventListener("submit", (e) => { e.preventDefault(); done(input.value.trim()); });
    $("button[type=button]", m).addEventListener("click", () => done(null));
    m.addEventListener("click", (e) => { if (e.target === m) done(null); });
  });
}

// ---------------------------------------------------------------- playback
function setPlayIcon() {
  $("#play-icon").innerHTML = S.playing ? ICON.pause : ICON.play;
  $("#play-label").textContent = S.playing ? "Pause" : "Play";
  $("#play").setAttribute("aria-label", S.playing ? "Pause replay" : "Play replay");
}
function play() {
  if (S.playing) return;
  if (S.i >= S.R.days.length - 1) S.i = 0;
  S.playing = true;
  setPlayIcon();
  S.timer = setInterval(() => {
    if (S.i >= S.R.days.length - 1) { stop(); if (S.story) storyEnd(); return; }
    S.i++;
    render();
  }, +$("#speed").value);
}
function stop() { S.playing = false; clearInterval(S.timer); setPlayIcon(); }

// ---------------------------------------------------------------- derived data
function episodesUpTo(i) {
  const eps = new Map();
  for (let k = 0; k <= i; k++) {
    for (const a of S.R.days[k].alerts) {
      const key = `${a.locality}:${a.open_since}`;
      let e = eps.get(key);
      if (!e) { e = { key, locality: a.locality, open_since: a.open_since, alerts: [], max: "NORMAL" }; eps.set(key, e); }
      e.alerts.push(a);
      if (a.kind !== "reminder") e.latest = a;
      if (LEVELS.indexOf(a.level) > LEVELS.indexOf(e.max)) e.max = a.level;
      e.last_day = a.day;
    }
  }
  const lastOpen = {};
  for (const e of eps.values()) if (!lastOpen[e.locality] || e.open_since > lastOpen[e.locality]) lastOpen[e.locality] = e.open_since;
  const day = S.R.days[i];
  for (const e of eps.values()) {
    if (!e.latest) e.latest = e.alerts[e.alerts.length - 1];
    e.assess = day.assessments[e.locality];
    e.active = e.open_since === lastOpen[e.locality] && e.assess.level !== "NORMAL";
    e.state = S.states[e.key] || { key: e.key, status: "open", history: [] };
  }
  return [...eps.values()];
}

function citywide(i) {
  const day = S.R.days[i];
  const a = Object.values(day.assessments);
  return {
    households: a.reduce((s, x) => s + x.households_3d, 0),
    expected: a.reduce((s, x) => s + x.expected_3d, 0),
    complaints: day.complaints.length,
    quality: day.complaints.filter((c) => c.contamination).length,
  };
}

// ---------------------------------------------------------------- render
function render() {
  const day = S.R.days[S.i];
  $("#slider").value = S.i;
  $("#date-label").textContent = fmtDate(day.date);
  const dd = daysBetween(day.date, S.R.meta.first_illness);
  $("#date-sub").textContent = dd > 0 ? `${dd} days before the first illness` : dd === 0 ? "First illness reported" : `${-dd} days after the first illness`;

  const eps = episodesUpTo(S.i);
  S.eps = eps;

  ringLayer.clearLayers();
  labelLayer.clearLayers();
  for (const [key, a] of Object.entries(day.assessments)) {
    const m = S.markers[key], l = S.locs[key];
    const r = 8 + Math.min(22, Math.sqrt(a.households_3d) * 4);
    const sel = key === S.sel;
    m.setStyle({ fillColor: COLORS[a.level], radius: r, weight: sel ? 3.5 : 2, color: sel ? "#0f172a" : "#fff" });
    if (a.level === "WARNING" || a.level === "OUTBREAK_PROBABLE") {
      L.circle([l.lat, l.lon], { radius: 650, color: COLORS[a.level], weight: 2, fill: false, className: "pulse", interactive: false }).addTo(ringLayer);
    }
    if (a.level !== "NORMAL" || sel) {
      L.tooltip({ permanent: true, direction: "right", offset: [r + 2, 0], className: "loc-label", interactive: false })
        .setLatLng([l.lat, l.lon]).setContent(esc(S.lang === "hi" ? l.name_hi : l.name)).addTo(labelLayer);
    }
  }

  complaintLayer.clearLayers();
  for (let k = Math.max(0, S.i - 2); k <= S.i; k++) {
    const age = S.i - k;
    for (const c of S.R.days[k].complaints) {
      if (!c.pos) continue;
      L.circleMarker(c.pos, {
        radius: c.contamination ? 4 : 2.5, stroke: false,
        fillColor: c.contamination ? "#9333ea" : "#94a3b8", fillOpacity: c.contamination ? 0.85 - age * 0.22 : 0.45 - age * 0.1,
      }).bindPopup(`<b>${esc(c.id)}</b> · ${esc(c.channel)}<br>${esc(c.text)}<br><span class="tag">${esc(CAT_LABEL[c.category] || c.category)}</span>${c.duplicate ? '<span class="tag">merged duplicate</span>' : ""}`)
        .addTo(complaintLayer);
    }
  }

  renderKPIs(eps);
  renderAlerts(eps);
  renderLocality(eps);
  renderAudit();
  renderPhone();
  renderRealWorld(day.date);
  drawChart();
  storyTick();
}

function renderKPIs(eps) {
  const active = eps.filter((e) => e.active);
  const by = (lv) => active.filter((e) => e.assess.level === lv).length;
  const awaiting = active.filter((e) => e.state.status === "open").length;
  const c = citywide(S.i);
  const closed = S.R.audit.filter((r) => r.closed_at.slice(0, 10) <= today());
  const flagged = closed.filter((r) => r.suspect).length;
  const lv = ["OUTBREAK_PROBABLE", "WARNING", "WATCH"].filter(by).map((l) => `<span class="${l}" title="${LEVEL_LABEL[l]}">${by(l)} ${LEVEL_LABEL[l].split(" ")[0]}</span>`).join("");
  $("#kpis").innerHTML = `
    <div class="kpi"><div class="k-label">Active alerts</div><div class="k-value k-levels">${lv || '<span class="none">None</span>'}</div></div>
    <div class="kpi ${awaiting ? "warn" : ""}"><div class="k-label">Awaiting acknowledgement</div><div class="k-value">${awaiting}<small>${awaiting ? "escalating" : "all handled"}</small></div></div>
    <div class="kpi"><div class="k-label">Households reporting bad water · 3 days</div><div class="k-value">${c.households}<small>normal ≈ ${c.expected.toFixed(1)}</small></div></div>
    <div class="kpi"><div class="k-label">Complaints today</div><div class="k-value">${c.complaints}<small>${c.quality} about water quality</small></div></div>
    <div class="kpi"><div class="k-label">Closures sent back for re-check</div><div class="k-value">${flagged}<small>of ${closed.length} closed</small></div></div>`;
  const badge = $("#alerts-badge");
  badge.textContent = awaiting;
  badge.classList.toggle("hidden", !awaiting);
}

// ---------------------------------------------------------------- alerts + workflow
function alertCard(e) {
  const hi = S.lang === "hi", a = e.latest, st = e.state, lvl = e.active ? e.assess.level : e.max;
  const l = S.locs[e.locality];
  const risk = e.active ? e.assess.risk : a.risk;
  const closed = st.status === "resolved" || st.status === "false_alarm";
  const ladder = a.notify.map((n, i) => (i === a.notify.length - 1 ? `<b>${esc(n)}</b>` : esc(n))).join(" → ");
  const reminders = e.alerts.filter((x) => x.kind === "reminder").length;
  const escal = st.status === "open"
    ? `<div class="notify">Notify: ${ladder}${reminders ? ` <span class="tag">unacknowledged ${reminders} day${reminders > 1 ? "s" : ""}</span>` : ""}</div>`
    : `<div class="notify">${ICON.check.replace("<svg", '<svg style="width:13px;height:13px;vertical-align:-2px;color:#15803d"')} Escalation stopped${st.acknowledged_at ? ` · acknowledged ${esc(fmtStamp(st.acknowledged_at))}` : ""}</div>`;
  const title = hi ? (a.title_hi || "").replace(/^[^:]+:\s*/, `${LEVEL_HI[lvl]}: `) : (a.title_en || "").replace(/^[^:]+:\s*/, `${LEVEL_LABEL[lvl]}: `);
  return `<article class="alert lvl-${lvl}${closed ? " closed" : ""}" data-key="${esc(e.key)}">
    <div class="alert-main">
      <div class="alert-top">
        <div class="left"><span class="lvl-badge ${lvl}">${hi ? LEVEL_HI[lvl] : LEVEL_LABEL[lvl]}</span><span class="status ${st.status}">${STATUS_LABEL[st.status]}</span></div>
        <span class="alert-meta">since ${fmtShort(e.open_since)}</span>
      </div>
      <h4 data-select="${esc(e.locality)}" ${hi ? 'lang="hi"' : ""}>${esc(title)}</h4>
      ${hi && a.summary_hi ? `<div class="summary" lang="hi">${esc(a.summary_hi)}</div>` : ""}
      <div class="risk"><span>Risk</span><div class="risk-bar"><i style="width:${risk}%;background:${COLORS[lvl]}"></i></div><b>${Math.round(risk)}</b></div>
      ${closed ? "" : `<ul>${a.actions.map((x) => `<li ${hi ? 'lang="hi"' : ""}>${esc(hi ? x.hi : x.en)}</li>`).join("")}</ul>`}
      <details class="more"><summary>Why this alert</summary><div class="why">${a.reasons.map(esc).join("<br>")}${l.vuln_reasons.length ? "<br>" + l.vuln_reasons.map(esc).join("<br>") : ""}</div></details>
      ${escal}
    </div>
    <div class="alert-flow">${flowControls(e)}</div>
  </article>`;
}

function flowControls(e) {
  const st = e.state, s = st.status, f = S.form?.key === e.key ? S.form.kind : null;
  let btns = "";
  if (s === "open") btns = `<button class="btn btn-sm" data-act="acknowledge">Acknowledge</button><button class="btn btn-ghost btn-sm" data-form="note">Add note</button>`;
  else if (s === "acknowledged" || s === "investigating") btns = `
      <button class="btn btn-ghost btn-sm" data-form="assign">Assign team</button>
      <button class="btn btn-ghost btn-sm" data-form="field_test">Log chlorine test</button>
      <button class="btn btn-ok btn-sm" data-form="resolve">Resolve</button>
      <button class="btn btn-danger btn-sm" data-form="false_alarm">False alarm</button>
      <button class="btn btn-ghost btn-sm" data-form="note">Note</button>`;
  else btns = `<button class="btn btn-ghost btn-sm" data-act="reopen">Reopen</button>`;
  const info = [st.assignee ? `Team: <b>${esc(st.assignee)}</b>` : "", st.last_chlorine_mg_l != null ? `Last chlorine: <b>${st.last_chlorine_mg_l} mg/L</b>${st.last_chlorine_mg_l < 0.2 ? ' <span class="tag" style="background:#fee2e2;color:#991b1b">below 0.2</span>' : ""}` : ""].filter(Boolean).join(" · ");
  const forms = {
    assign: `<input type="text" name="note" maxlength="120" placeholder="Team or person, e.g. Zone 4 water team" required>`,
    field_test: `<input type="number" name="chlorine" min="0" max="10" step="0.05" placeholder="mg/L" required><input type="text" name="note" maxlength="200" placeholder="Where tested (optional)">`,
    resolve: `<input type="text" name="note" maxlength="300" placeholder="What fixed it, e.g. joint on W-02 replaced, line flushed" required>`,
    false_alarm: `<input type="text" name="note" maxlength="300" placeholder="Why, e.g. turbidity after planned flushing" required>`,
    note: `<input type="text" name="note" maxlength="300" placeholder="Note for the record" required>`,
  };
  const hist = st.history?.length ? `<details class="more"><summary>Activity (${st.history.length})</summary><div class="history">${st.history.slice().reverse().map((h) =>
    `<div><span class="h-time">${esc(fmtStamp(h.at))}</span> · <b>${esc(h.action.replace("_", " "))}</b> by ${esc(h.by)}${h.chlorine_mg_l != null ? ` · ${h.chlorine_mg_l} mg/L` : ""}${h.note ? ` · ${esc(h.note)}` : ""}</div>`).join("")}</div></details>` : "";
  return `<div class="flow-row">${info ? `<span class="who">${info}</span>` : ""}${btns}</div>
    ${f ? `<form class="flow-form" data-kind="${f}">${forms[f]}<button class="btn btn-sm">Save</button><button type="button" class="btn btn-ghost btn-sm" data-cancel>Cancel</button></form>` : ""}
    ${hist}`;
}

function renderAlerts(eps) {
  const active = eps.filter((e) => e.active)
    .sort((a, b) => LEVELS.indexOf(b.assess.level) - LEVELS.indexOf(a.assess.level) || b.assess.risk - a.assess.risk);
  const recent = eps.filter((e) => !e.active && daysBetween(e.last_day, today()) <= 7);
  $("#alerts").innerHTML = (active.length ? active.map(alertCard).join("")
    : `<div class="empty">No active alerts on ${fmtDate(today())}.<br>Every complaint is still read, deduplicated and mapped.</div>`)
    + (recent.length ? `<div class="group-label">Ended in the last 7 days</div>${recent.map(alertCard).join("")}` : "");
}

function onAlertClick(ev) {
  const card = ev.target.closest(".alert");
  if (!card) return;
  const key = card.dataset.key;
  const sel = ev.target.closest("[data-select]");
  if (sel) { const l = S.locs[sel.dataset.select]; map.flyTo([l.lat, l.lon], 14, { duration: 0.8 }); selectLocality(l.key, false); return; }
  const act = ev.target.closest("[data-act]");
  if (act) return doAction(key, act.dataset.act);
  const form = ev.target.closest("[data-form]");
  if (form) { S.form = { key, kind: form.dataset.form }; renderAlerts(S.eps); $(`.alert[data-key="${CSS.escape(key)}"] .flow-form input`)?.focus(); return; }
  if (ev.target.closest("[data-cancel]")) { S.form = null; renderAlerts(S.eps); }
}

function onAlertSubmit(ev) {
  ev.preventDefault();
  const f = ev.target, key = f.closest(".alert").dataset.key, kind = f.dataset.kind;
  const note = f.note?.value.trim() || null;
  const extra = { note };
  if (kind === "field_test") extra.chlorine_mg_l = parseFloat(f.chlorine.value);
  doAction(key, kind, extra);
}

async function doAction(key, action, extra = {}) {
  try {
    const st = await Engine.alertAction(key, { action, by: S.operator, ...extra });
    S.states[key] = st;
    S.form = null;
    const loc = S.locs[key.split(":")[0]]?.name || "";
    toast({ acknowledge: `Acknowledged · escalation stopped for ${loc}`, assign: `Assigned: ${extra.note}`, field_test: `Chlorine ${extra.chlorine_mg_l} mg/L logged for ${loc}`,
      resolve: `${loc} alert resolved`, false_alarm: `${loc} marked as a false alarm`, reopen: `${loc} alert reopened`, note: "Note added" }[action] || "Saved");
    render();
  } catch (err) {
    toast(err.message || String(err), true);
  }
}

// ---------------------------------------------------------------- locality
function renderLocality(eps) {
  const day = S.R.days[S.i], l = S.locs[S.sel], a = day.assessments[S.sel];
  const todays = day.complaints.filter((c) => c.locality === S.sel);
  const contam = todays.filter((c) => c.contamination);
  const ep = eps.find((e) => e.locality === S.sel && e.active);
  $("#locality").innerHTML = `
    <div class="loc-head">
      <div><h2>${esc(l.name)} <span class="muted" lang="hi" style="font-weight:500">${esc(l.name_hi)}</span></h2>
      <div class="sub">Population about ${l.population.toLocaleString("en-IN")} · click any locality on the map</div></div>
      <span class="lvl-badge ${a.level}">${LEVEL_LABEL[a.level]}</span>
    </div>
    ${ep ? `<div class="card" style="display:flex;justify-content:space-between;align-items:center;gap:8px"><span>Alert since ${fmtShort(ep.open_since)} · <span class="status ${ep.state.status}">${STATUS_LABEL[ep.state.status]}</span></span><button class="btn btn-sm" data-goto-alerts>Open alert</button></div>` : ""}
    <div class="stat-grid">
      <div class="stat"><b>${a.households_3d}</b><span>households reporting bad water, last 3 days (normal ${a.expected_3d})</span></div>
      <div class="stat"><b>${a.anomaly_score}</b><span>anomaly score (−log₁₀ p). Above 2 is a 1-in-100 chance</span></div>
      <div class="stat"><b>${a.health_cases_3d}</b><span>diarrhoea cases at the local clinic, last 3 days</span></div>
      <div class="stat"><b>${Math.round(a.vulnerability * 100)}%</b><span>network vulnerability</span></div>
    </div>
    <div class="card"><div class="card-title">Risk ${Math.round(a.risk)}/100 · why</div>${a.reasons.length ? a.reasons.map(esc).join("<br>") : "Nothing unusual today."}</div>
    <div class="card"><div class="card-title">Pipe network</div>${l.vuln_reasons.length ? l.vuln_reasons.map(esc).join("<br>") : "No known weak points"}</div>
    <div class="section-head"><h3>Today's complaints</h3><span class="sub">${todays.length} total · ${contam.length} about water quality</span></div>
    ${todays.slice(0, 30).map((c) => `<div class="row-item"><div class="q"><span>${esc(c.ts.slice(11))}</span><span>·</span><span>${esc(c.channel)}</span><span class="tag">${esc(CAT_LABEL[c.category] || c.category)}</span>${c.duplicate ? `<span class="tag">duplicate of ${esc(c.incident)}</span>` : ""}</div>${esc(c.text)}</div>`).join("") || '<div class="empty">No complaints today.</div>'}`;
}

// ---------------------------------------------------------------- closures
function renderAudit() {
  const day = today();
  const rows = S.R.audit.filter((r) => r.closed_at.slice(0, 10) <= day);
  const flagged = rows.filter((r) => r.suspect);
  const sel = flagged.filter((r) => r.locality === S.sel);
  $("#audit-summary").innerHTML = `
    <div class="stat"><b>${rows.length}</b><span>water tickets closed so far</span></div>
    <div class="stat"><b>${flagged.length}</b><span>sent back for a citizen callback</span></div>
    <div class="stat"><b>${sel.length}</b><span>in ${esc(S.locs[S.sel].name)}</span></div>`;
  const show = (sel.length ? sel : flagged).slice(-30).reverse();
  $("#audit").innerHTML = `<div class="section-head"><h3>${sel.length ? `Flagged in ${esc(S.locs[S.sel].name)}` : "Flagged closures"}</h3><span class="sub">newest first</span></div>`
    + (show.map((r) => `<div class="row-item">
      <div class="q"><b>${esc(r.id)}</b><span>·</span><span>${esc(S.locs[r.locality]?.name || "?")}</span><span>·</span><span>closed ${esc(fmtShort(r.closed_at))}</span><span class="tag">${esc(CAT_LABEL[r.category] || r.category)}</span></div>
      ${esc(r.text)}
      <div class="note"><b>Closure note:</b> ${esc(r.action_taken)}</div>
      <div class="flag">⚑ ${r.reasons.map(esc).join(" · ")}</div></div>`).join("") || '<div class="empty">Nothing flagged yet.</div>');
}

async function auditNote() {
  const out = $("#audit-out");
  out.innerHTML = '<div class="sub" style="margin-top:8px">Checking…</div>';
  try {
    const a = await Engine.audit($("#audit-complaint").value, $("#audit-note").value, (m) => (out.innerHTML = `<div class="sub" style="margin-top:8px">${esc(m)}</div>`));
    out.innerHTML = `<div class="card" style="margin-bottom:0"><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><b style="color:${a.suspect ? "#b91c1c" : "#15803d"}">${a.suspect ? "⚑ Send back for re-verification" : "✓ Credible closure"}</b><span class="tag">score ${a.score}</span><span class="tag">${esc(a.engine)}</span></div><div class="sub" style="margin-top:6px">${a.reasons.map(esc).join(" · ") || "Describes a concrete action"}</div></div>`;
  } catch (err) {
    out.innerHTML = `<div class="empty">Could not check: ${esc(err.message || err)}</div>`;
  }
}

// ---------------------------------------------------------------- intake
function citizenAckJS(p, id) {
  if (!p.locality) return "🙏 शिकायत मिली। कृपया अपनी लोकेशन 📍 भेजें या मोहल्ले का नाम लिखें, ताकि सही टीम तक पहुँचे।\nPlease share your location so we can route this.";
  const lines = [`✅ शिकायत दर्ज हुई: ${id}`, `📍 ${p.locality_name_hi} · ${CAT_HI[p.category] || p.category}`];
  if (p.illness) lines.push("🚑 उल्टी-दस्त हो तो ORS लें और नज़दीकी स्वास्थ्य केंद्र जाएँ। आपात स्थिति: 108", "स्वास्थ्य विभाग को सूचना दी गई है।");
  else if (p.contamination_signal) lines.push("जाँच होने तक पानी उबालकर पिएँ।", "आपके इलाके की ऐसी सभी शिकायतें मिलाकर देखी जाती हैं।");
  else if (p.water_related) lines.push("ज़ोनल जल टीम को भेजी गई।");
  else lines.push("संबंधित विभाग को भेजी गई।");
  if (p.says_unresolved) lines.push("🔁 आपने बताया कि पिछली शिकायत बिना हल के बंद हुई: उसे दोबारा जाँच के लिए खोला गया है।");
  return lines.join("\n");
}

async function submitComplaint() {
  const text = $("#live-text").value.trim();
  if (text.length < 3) return toast("Write a complaint first", true);
  const voice = S.voice;
  S.voice = false;
  const btn = $("#live-go");
  btn.disabled = true;
  $("#live-out").innerHTML = '<div class="sub" style="margin:10px 2px">Understanding the complaint…</div>';
  try {
    const channel = voice ? "voice" : $("#intake-channel").value;
    const p = await Engine.intake({ text, channel }, liveStatus);
    const route = p.illness ? ["high", "Outbreak check: counted towards the locality's alarm and the health officer is looped in"]
      : p.contamination_signal ? ["mid", "Counted towards the locality's contamination alarm"]
      : p.water_related ? ["low", "Routed to the zonal water team as a routine ticket"] : ["low", "Not a water complaint: routed to the right department"];
    const reply = p.reply || citizenAckJS(p, p.id);
    $("#live-out").innerHTML = `<div class="result">
      <div class="result-head"><b>${esc(p.id)}</b><span>${p.duplicate ? `<span class="tag">duplicate of ${esc(p.incident)}</span>` : ""}<span class="tag">${esc(CHANNEL_LABEL[channel] || channel)}</span></span></div>
      <div class="result-body">
        <div class="kv">
          <div>Issue</div><div><b>${esc(CAT_LABEL[p.category] || p.category)}</b>${p.category === "illness" ? " · linked to water" : ""}</div>
          <div>Locality</div><div>${p.locality ? `${esc(p.locality_name)} <span lang="hi">· ${esc(p.locality_name_hi)}</span> <span class="tag">from ${esc(p.locality_source)}</span>` : "Not found: the bot asks for a location"}</div>
          <div>Severity</div><div>${["", "Routine", "Water-quality problem", "Health risk"][p.severity]}</div>
          <div>Earlier ticket ignored?</div><div>${p.says_unresolved ? "Yes: the earlier ticket is reopened" : "No"}</div>
          <div>Engine</div><div>${esc(p.engine)}</div>
        </div>
        <div class="route ${route[0]}">${ICON.alert}<span>${esc(route[1])}</span></div>
        <div class="reply-label">Reply sent to the citizen on WhatsApp</div>
        <div class="wa"><div class="bubble" lang="hi">${esc(reply).replace(/\n/g, "<br>")}</div></div>
      </div></div>`;
    dropPin(p, text, voice);
    refreshQueue();
  } catch (err) {
    $("#live-out").innerHTML = `<div class="empty">Could not process the complaint: ${esc(err.message || err)}</div>`;
  } finally {
    btn.disabled = false;
  }
}

function dropPin(p, text, voice) {
  if (p.lat == null) return;
  const pos = [p.lat + (Math.random() - 0.5) * 0.004, p.lon + (Math.random() - 0.5) * 0.004];
  const icon = L.divIcon({ className: "live-pin", html: voice ? ICON.mic : ICON.chat, iconSize: [30, 30], iconAnchor: [15, 15] });
  L.marker(pos, { icon, title: "Live complaint" }).addTo(liveLayer)
    .bindPopup(`<b>${esc(p.id || "Live complaint")}</b>${voice ? " · voice" : ""}<br>${esc(text)}<br><span class="tag">${esc(CAT_LABEL[p.category] || p.category)}</span><span class="tag">${esc(p.locality_name)}</span>`)
    .openPopup();
  map.flyTo(pos, 15, { duration: 1 });
  S.sel = p.locality;
  render();
}

async function refreshQueue() {
  let list = [];
  try { list = await Engine.intakeList(); } catch { /* ignore */ }
  // The server list stores the locality key and rounded GPS; fill in display fields.
  list = list.map((c) => {
    const l = S.locs[c.locality];
    return { ...c, ...(c.parsed || {}), id: c.id, locality_name: c.locality_name || l?.name,
      lat: c.lat ?? l?.lat ?? null, lon: c.lon ?? l?.lon ?? null };
  });
  $("#queue-sub").textContent = list.length ? `${list.length} received${Engine.serverIntake ? "" : " in this browser"}` : "";
  $("#queue").innerHTML = list.slice(0, 30).map((c) => `<div class="row-item" ${c.lat != null ? `data-lat="${c.lat}" data-lon="${c.lon}" style="cursor:pointer"` : ""}>
      <div class="q"><b>${esc(c.id)}</b><span>·</span><span>${esc(fmtStamp(c.received_at))}</span><span>·</span><span>${esc(CHANNEL_LABEL[c.channel] || c.channel)}</span>${c.phone_masked ? `<span>· ${esc(c.phone_masked)}</span>` : ""}</div>
      ${esc(c.text)}
      <div style="margin-top:5px"><span class="tag">${esc(CAT_LABEL[c.category] || c.category)}</span>${c.locality_name ? `<span class="tag">${ICON.pin.replace("<svg", '<svg style="width:11px;height:11px"')}${esc(c.locality_name)}</span>` : '<span class="tag">no location</span>'}${c.duplicate ? `<span class="tag">duplicate of ${esc(c.incident)}</span>` : ""}${c.severity === 3 ? '<span class="tag" style="background:#fee2e2;color:#991b1b">health risk</span>' : ""}</div>
    </div>`).join("") || '<div class="empty">No new complaints yet. Submit one above, or connect WhatsApp, 311 and 181 to the intake API.</div>';
}

function initMic() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const btn = $("#mic");
  if (!SR) {
    btn.disabled = true;
    btn.title = "Voice input needs Chrome or Edge";
    $("#mic-label").textContent = "Voice needs Chrome";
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
    rec.onstart = () => { btn.classList.add("on"); btn.setAttribute("aria-pressed", "true"); $("#mic-label").textContent = "Listening… tap to stop"; liveStatus(""); };
    rec.onresult = (e) => {
      let interim = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const t = e.results[i][0].transcript;
        if (e.results[i].isFinal) finalText += t; else interim += t;
      }
      $("#live-text").value = (finalText + interim).trim();
    };
    rec.onerror = (e) => liveStatus(e.error === "not-allowed" ? "Microphone permission was blocked. Allow it in the address bar and try again." : e.error === "no-speech" ? "Didn't hear anything. Try again." : "Speech error: " + e.error);
    rec.onend = () => {
      btn.classList.remove("on");
      btn.setAttribute("aria-pressed", "false");
      $("#mic-label").textContent = "Speak";
      rec = null;
      if (finalText.trim()) { S.voice = true; submitComplaint(); }
    };
    rec.start();
  });
}

// ---------------------------------------------------------------- phones
function levelDays(key) {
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
  const msgs = [];
  if (r) {
    const add = (ts, who, text, extra = {}) => { if (ts.slice(0, 10) <= today()) msgs.push({ ts, who, text, ...extra }); };
    const plus = (ts, min) => { const d = new Date(ts + ":00Z"); d.setUTCMinutes(d.getUTCMinutes() + min); return d.toISOString().slice(0, 16); };
    add(r.ts, "me", esc(r.text));
    add(plus(r.ts, 2), "bot", esc(citizenAckJS({ locality: key, locality_name_hi: l.name_hi, category: r.category, illness: r.category === "illness", contamination_signal: true, water_related: true }, r.id)));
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

function renderPhone() {
  if (!S.R) return;
  const key = S.sel, l = S.locs[key], body = $("#phone-body");
  const time = (ts) => ts.slice(11, 16);
  const withDays = (msgs, fn) => {
    let last = "", out = "";
    for (const m of msgs) {
      const d = m.ts.slice(0, 10);
      if (d !== last) { out += `<div class="day-sep">${fmtShort(d)}</div>`; last = d; }
      out += fn(m);
    }
    return out;
  };
  if (S.phone === "citizen") {
    const { r, msgs } = citizenThread(key);
    $("#phone-title").textContent = "जल सेवा · JalPrahari";
    $("#phone-sub").textContent = "WhatsApp · resident of " + l.name;
    $("#phone-caption").textContent = r
      ? `One ${l.name} resident's WhatsApp thread${r.suspect ? ", whose ticket was closed without a fix" : ""}. Built from the replay; the citizen's reply is simulated. Locality advisories go to everyone registered in ${l.name}.`
      : `No water-quality complaints from ${l.name} in this replay. Select Bhagirathpura on the map for the full story.`;
    body.innerHTML = withDays(msgs, (m) => `<div class="bubble ${m.who}${m.broadcast ? " broadcast" : ""}" lang="hi">
        ${m.broadcast ? '<div class="bc">Locality advisory</div>' : ""}${m.text.replace(/\n/g, "<br>")}
        ${m.quick ? `<div class="quick">${m.quick.map((q) => `<span>${esc(q)}</span>`).join("")}</div>` : ""}
        <div class="t">${time(m.ts)}${m.sim ? " · simulated reply" : ""}${m.who === "me" ? " ✓✓" : ""}</div></div>`)
      || `<div class="empty" style="background:#fff">Nothing yet on ${fmtDate(today())}.${r ? ` This resident first complains on ${fmtDate(r.ts)}.` : ""}</div>`;
  } else {
    const hi = S.lang === "hi";
    const msgs = [];
    for (let k = 0; k <= S.i; k++) for (const a of S.R.days[k].alerts) {
      if (a.locality !== key) continue;
      const ek = `${a.locality}:${a.open_since}`, st = S.states[ek];
      if (a.kind === "reminder" && st && st.status !== "open") continue; // acknowledged: reminders stop
      msgs.push({ ts: a.day + (a.kind === "reminder" ? "T14:00" : "T07:30"), a, ek, st });
    }
    $("#phone-title").textContent = "JalPrahari alerts";
    $("#phone-sub").textContent = "Zonal engineer · " + l.name;
    $("#phone-caption").textContent = `Alerts for ${l.name} as the zonal engineer receives them. Unacknowledged alerts climb the escalation ladder; Acknowledge here stops it (the same action as on the Alerts tab).`;
    const firstOf = {};
    msgs.forEach((m, i) => { if (!(m.ek in firstOf) && m.a.kind !== "reminder") firstOf[m.ek] = i; });
    body.innerHTML = withDays(msgs, (m) => {
      const { a, ek, st } = m;
      const head = a.kind === "reminder"
        ? `⏰ <b>Still unacknowledged</b> since ${fmtShort(a.open_since)}<br>Escalated to <b>${esc(a.notify[a.notify.length - 1])}</b>`
        : `<span class="lvl-badge ${a.level}">${hi ? LEVEL_HI[a.level] : LEVEL_LABEL[a.level]}</span> <b ${hi ? 'lang="hi"' : ""}>${esc(hi ? a.title_hi : a.title_en)}</b>
           <div class="small" style="margin-top:4px">${esc(a.reasons[0] || "")}</div>
           <div class="checks">${a.actions.map((x) => `<label ${hi ? 'lang="hi"' : ""}><input type="checkbox"> ${esc(hi ? x.hi : x.en)}</label>`).join("")}</div>`;
      const acked = st && st.status !== "open";
      const showBtn = firstOf[ek] === msgs.indexOf(m) || a.kind === "reminder";
      return `<div class="bubble eng lvl-${a.level}">${head}
        ${showBtn ? `<div class="quick">${acked ? `<span class="done">✓ ${esc(STATUS_LABEL[st.status])}${st.history?.[0] ? " by " + esc(st.history[0].by) : ""}</span>` : `<span data-ack="${esc(ek)}" class="act">Acknowledge</span><span class="act ghost">Call health officer</span>`}</div>` : ""}
        <div class="t">${time(m.ts)} · risk ${Math.round(a.risk)}</div></div>`;
    }) || `<div class="empty" style="background:#fff">No alerts for ${esc(l.name)} up to ${fmtDate(today())}.</div>`;
  }
  body.scrollTop = body.scrollHeight;
}

// ---------------------------------------------------------------- real-world timeline
const REAL_WORLD = [
  ["2025-12-12", "2025-12-26", "Residents reported discoloured, foul-smelling tap water from mid-December. The NHRC later noted that no action was taken."],
  ["2025-12-27", "2025-12-31", "Illness began on 27 December. Door-to-door screening of about 40,000 residents later found 2,456 suspected cases."],
  ["2026-01-01", "2026-12-31", "About 200 people were in hospital, 32 in ICUs. The municipal commissioner was removed. A medical panel counted 15 deaths."],
];
function renderRealWorld(date) {
  const el = $("#real-world");
  const hit = REAL_WORLD.find(([a, b]) => date >= a && date <= b);
  el.classList.toggle("hidden", !hit);
  if (hit) el.innerHTML = `<b>Bhagirathpura · what really happened</b>${esc(hit[2])}`;
}

// ---------------------------------------------------------------- chart + ticks
function drawTicks() {
  const n = S.R.days.length, key = S.R.meta.outbreak_locality;
  const html = [];
  S.R.days.forEach((d, i) => {
    const a = d.alerts.find((x) => x.locality === key && x.kind !== "reminder");
    if (a) html.push(`<i style="left:${(i / (n - 1)) * 100}%;background:${COLORS[a.level]}" title="${LEVEL_LABEL[a.level]} · ${fmtShort(d.date)}"></i>`);
  });
  const fi = S.R.days.findIndex((d) => d.date === S.R.meta.first_illness);
  if (fi >= 0) html.push(`<i style="left:${(fi / (n - 1)) * 100}%;background:#0f172a;height:28px;width:2px;top:0;opacity:.5"></i>`);
  $("#ticks").innerHTML = html.join("");
}

function drawChart() {
  const cv = $("#chart");
  if (!cv.clientWidth) return;
  const W = cv.clientWidth, H = 96, dpr = window.devicePixelRatio || 1;
  cv.width = W * dpr; cv.height = H * dpr;
  const g = cv.getContext("2d");
  g.scale(dpr, dpr);
  g.clearRect(0, 0, W, H);
  const days = S.R.days, n = days.length, key = S.sel;
  $("#chart-title").innerHTML = `<b>${esc(S.locs[key].name)}</b> · water-quality complaints per day (bars) · clinic diarrhoea cases (line) · alert level (strip)`;
  const pad = 28, w = (W - pad - 6) / n, top = 13, base = H - 15;
  const bars = days.map((d) => d.complaints.filter((c) => c.locality === key && c.contamination && !c.duplicate).length);
  const health = days.map((d) => d.health[key] || 0);
  const bmax = Math.max(4, ...bars), hmax = Math.max(10, ...health);
  days.forEach((d, i) => {
    const lv = d.assessments[key].level;
    g.fillStyle = COLORS[lv];
    g.globalAlpha = lv === "NORMAL" ? 0.22 : 0.95;
    g.fillRect(pad + i * w, 2, Math.max(w - 0.6, 1), 6);
  });
  g.globalAlpha = 1;
  bars.forEach((b, i) => {
    const h = (b / bmax) * (base - top);
    g.fillStyle = i <= S.i ? "#9333ea" : "#ede4f7";
    g.fillRect(pad + i * w + 1, base - h, Math.max(w - 2, 1), h);
  });
  g.beginPath();
  health.forEach((v, i) => { const x = pad + i * w + w / 2, y = base - (v / hmax) * (base - top); i ? g.lineTo(x, y) : g.moveTo(x, y); });
  g.strokeStyle = "#dc2626"; g.lineWidth = 1.6; g.stroke();
  const fi = days.findIndex((d) => d.date === S.R.meta.first_illness);
  if (fi >= 0) {
    g.strokeStyle = "#0f172a"; g.setLineDash([3, 3]); g.beginPath(); g.moveTo(pad + fi * w, top); g.lineTo(pad + fi * w, base); g.stroke(); g.setLineDash([]);
    g.fillStyle = "#0f172a"; g.font = "600 10.5px Inter, sans-serif"; g.fillText("first illness", pad + fi * w + 4, top + 9);
  }
  g.fillStyle = "rgba(3,105,161,.12)";
  g.fillRect(pad + S.i * w, top - 4, Math.max(w, 2), base - top + 4);
  g.fillStyle = "#64748b"; g.font = "10px Inter, sans-serif";
  g.fillText(bmax, 4, top + 8); g.fillText("0", 4, base);
  [0, Math.floor(n / 2), n - 1].forEach((i) => g.fillText(fmtShort(days[i].date), Math.min(W - 40, pad + i * w - 10), H - 2));
}

// ---------------------------------------------------------------- story mode
function startStory() {
  const key = S.R.meta.outbreak_locality, l = S.locs[key];
  const stops = [];
  let prev = "NORMAL";
  S.R.days.forEach((d, i) => {
    const lv = d.assessments[key].level;
    if (LEVELS.indexOf(lv) > LEVELS.indexOf(prev)) stops.push(i);
    if (lv !== prev) prev = lv;
  });
  const fi = S.R.days.findIndex((d) => d.date === S.R.meta.first_illness);
  if (fi >= 0 && !stops.includes(fi)) stops.push(fi);
  stops.sort((a, b) => a - b);
  S.story = { stops: new Set(stops), shown: new Set(), done: false, step: 0, total: stops.length + 1 };
  $(".legend").open = false;
  S.sel = key;
  stop();
  S.i = Math.max(0, S.R.days.findIndex((d) => d.date === "2025-12-08"));
  map.flyTo([l.lat, l.lon], 14, { duration: 1.2 });
  showTab("alerts");
  render();
  showStoryBar(`Bhagirathpura, 8 December 2025. An old cast-iron main runs under a public toilet block with no septic tank. Watch the complaints (purple dots) and the alert level as the replay plays.`, "The setting");
}

function storyTick() {
  const st = S.story;
  if (!st || !S.playing || !st.stops.has(S.i) || st.shown.has(S.i)) return;
  st.shown.add(S.i);
  stop();
  const key = S.R.meta.outbreak_locality, d = S.R.days[S.i], a = d.assessments[key];
  const dd = daysBetween(d.date, S.R.meta.first_illness);
  const when = dd > 0 ? `${dd} days before anyone falls ill` : dd === 0 ? "the day the first illness is reported" : `${-dd} days after the first illness`;
  const txt = {
    WATCH: `${fmtShort(d.date)} · <b>Watch</b>. ${a.households_3d} households reported bad water in 3 days, against a normal of ${a.expected_3d}. The zonal engineer gets a task: chlorine tests and callbacks. That is ${when}.`,
    WARNING: `${fmtShort(d.date)} · <b>Warning</b>. The cluster persists and the main here crosses a sewer. Flushing, tankers and a boil-water advisory go out in Hindi and English, and residents get a WhatsApp alert. ${when[0].toUpperCase() + when.slice(1)}.`,
    OUTBREAK_PROBABLE: `${fmtShort(d.date)} · <b>Outbreak probable</b>. Clinic diarrhoea cases have jumped too. The health officer and the collector are alerted; health camps and ORS distribution start.`,
  }[a.level] || `${fmtShort(d.date)} · <b>First illness</b> in the real outbreak. In this replay, the system had already been warning for days.`;
  st.step++;
  showStoryBar(txt, `Step ${st.step} of ${st.total - 1}`);
}

function storyEnd() {
  const e = S.R.metrics.early_warning;
  S.story.done = true;
  showStoryBar(`In this simulation, JalPrahari raised a <b>Warning ${e.lead_days_before_first_illness.WARNING} days before the first illness</b>, with no false warnings in the other 19 localities. Open the <b>Phones</b> tab to see what residents and engineers received, or try your own complaint in <b>Intake</b>.`, "What it shows");
  $("#story-next").textContent = "Finish";
}

function showStoryBar(html, step) {
  $("#story-step").textContent = step;
  $("#story-text").innerHTML = html;
  $("#story-next").textContent = S.story?.done ? "Finish" : "Continue";
  $("#story-bar").classList.remove("hidden");
}

function endStory() {
  S.story = null;
  stop();
  $("#story-bar").classList.add("hidden");
}

// ---------------------------------------------------------------- exports + daily brief
function csv(rows) {
  const q = (v) => { const s = String(v ?? ""); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
  return "﻿" + rows.map((r) => r.map(q).join(",")).join("\r\n");
}
function download(name, text) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
function exportAlertsCSV() {
  const rows = [["alert_key", "locality", "opened", "current_level", "highest_level", "risk", "households_3d", "normal_3d", "status", "team", "last_chlorine_mg_l"]];
  for (const e of S.eps) rows.push([e.key, S.locs[e.locality].name, e.open_since, e.active ? e.assess.level : "ENDED", e.max, Math.round(e.active ? e.assess.risk : e.latest.risk), e.assess.households_3d, e.assess.expected_3d, e.state.status, e.state.assignee || "", e.state.last_chlorine_mg_l ?? ""]);
  download(`jalprahari-alerts-${today()}.csv`, csv(rows));
  toast(`Exported ${rows.length - 1} alerts`);
}
function exportClosuresCSV() {
  const rows = [["ticket", "locality", "category", "filed", "closed", "closure_note", "reasons"]];
  for (const r of S.R.audit.filter((x) => x.suspect && x.closed_at.slice(0, 10) <= today())) rows.push([r.id, S.locs[r.locality]?.name, r.category, r.ts, r.closed_at, r.action_taken, r.reasons.join("; ")]);
  download(`jalprahari-flagged-closures-${today()}.csv`, csv(rows));
  toast(`Exported ${rows.length - 1} flagged closures`);
}

function openReport() {
  const eps = S.eps, active = eps.filter((e) => e.active).sort((a, b) => b.assess.risk - a.assess.risk);
  const c = citywide(S.i);
  const flagged = S.R.audit.filter((r) => r.suspect && r.closed_at.slice(0, 10) <= today() && daysBetween(r.closed_at, today()) <= 7);
  const top = active[0];
  $("#report").innerHTML = `
    <div class="rep-head">
      <div><h1>Daily water-safety brief</h1><div class="muted">Indore · ${fmtDate(today())} · prepared by JalPrahari for ${esc(S.operator)}</div></div>
      <div style="text-align:right" class="muted small">Generated ${esc(new Date().toLocaleString("en-IN"))}<br><b>Simulated data</b> (demo replay)</div>
    </div>
    <div class="rep-kpis">
      <div><b>${active.length}</b><span>active alerts</span></div>
      <div><b>${active.filter((e) => e.state.status === "open").length}</b><span>awaiting acknowledgement</span></div>
      <div><b>${c.households}</b><span>households reporting bad water, 3 days (normal ${c.expected.toFixed(1)})</span></div>
      <div><b>${flagged.length}</b><span>closures sent back for re-check, last 7 days</span></div>
    </div>
    <h3>Active alerts</h3>
    ${active.length ? `<table><tr><th>Locality</th><th>Level</th><th>Risk</th><th>Households (3 d)</th><th>Since</th><th>Status</th><th>Team</th></tr>
      ${active.map((e) => `<tr><td><b>${esc(S.locs[e.locality].name)}</b></td><td>${LEVEL_LABEL[e.assess.level]}</td><td>${Math.round(e.assess.risk)}</td><td>${e.assess.households_3d} (normal ${e.assess.expected_3d})</td><td>${fmtShort(e.open_since)}</td><td>${STATUS_LABEL[e.state.status]}</td><td>${esc(e.state.assignee || "-")}</td></tr>`).join("")}</table>` : "<p>No active alerts.</p>"}
    ${top ? `<h3>Priority: ${esc(S.locs[top.locality].name)}</h3>
      <p>${top.latest.reasons.map(esc).join("<br>")}</p>
      <table><tr><th>Action</th><th lang="hi">कार्रवाई</th></tr>${top.latest.actions.map((x) => `<tr><td>${esc(x.en)}</td><td lang="hi">${esc(x.hi)}</td></tr>`).join("")}</table>` : ""}
    <h3>Closures sent back for re-check (last 7 days)</h3>
    ${flagged.length ? `<table><tr><th>Ticket</th><th>Locality</th><th>Closed</th><th>Closure note</th><th>Why</th></tr>
      ${flagged.slice(-10).reverse().map((r) => `<tr><td>${esc(r.id)}</td><td>${esc(S.locs[r.locality]?.name)}</td><td>${fmtShort(r.closed_at)}</td><td>${esc(r.action_taken)}</td><td>${r.reasons.map(esc).join("; ")}</td></tr>`).join("")}</table>` : "<p>None.</p>"}
    <p class="muted small" style="margin-top:18px">Alert levels come from a per-locality statistical test on distinct households reporting bad water, combined with pipe-network weak points, clinic diarrhoea counts and planned works. Complaint text is understood by ${Engine.mode === "server" && Engine.status?.claude ? "Claude" : "the offline engine"}. This brief uses simulated data modelled on the December 2025 Bhagirathpura outbreak.</p>`;
  $("#report-modal").classList.remove("hidden");
}

// ---------------------------------------------------------------- results
function renderMessyEval(res) {
  const eng = res.engines, names = Object.keys(eng);
  const pc = (v) => (typeof v === "number" ? Math.round(v * 100) + "%" : esc(v ?? "-"));
  const row = (label, k) => `<tr><td>${label}</td>${names.map((n) => `<td class="num ${n === "claude" ? "win" : ""}">${pc(eng[n][k])}</td>`).join("")}</tr>`;
  $("#messy-eval").innerHTML = `
    <h3 style="margin-top:22px">Understanding messy complaints</h3>
    <p class="sub">${eng[names[0]].n} complaints in Hindi, Hinglish, English and code-mixed text, with typos, misspelt places and deliberate hard cases, written without looking at the parser's keyword lists.</p>
    <table class="evt"><tr><th></th>${names.map((n) => `<th>${n === "claude" ? "Claude" : "Offline rules"}</th>`).join("")}</tr>
      ${row("Category correct", "category_accuracy")}
      ${row("Water-quality reports caught", "water_quality_recall")}
      ${row("Water-quality flags that are right", "water_quality_precision")}
      ${row("Locality correct", "locality_accuracy")}
      ${row("Right type and place (usable by the detector)", "quality_reports_usable_for_detection")}
    </table>
    ${names.includes("claude") ? '<p class="sub small">The test complaints were written by a separate Claude agent, not by Indore residents, so Claude may agree with them more than with real complaints. Read 100% as "handles this kind of messiness", not as production accuracy. A set written by residents is the next step.</p>' : '<p class="sub small">The Claude column appears after running <code>python -m jalprahari.eval_messy --claude</code> with an API key.</p>'}`;
}

function renderResults() {
  const m = S.R.metrics, e = m.early_warning, a = m.closure_audit, dd = m.dedup;
  const lead = e.lead_days_before_first_illness;
  $("#results").innerHTML = `
    <div class="tab-head"><div><h2>What the replay shows</h2><p class="sub">Measured on 8 weeks of simulated complaints with a contamination event planted in Bhagirathpura and a decoy in Vijay Nagar.</p></div></div>
    <div class="stat-grid">
      <div class="stat hero"><b>${lead.WARNING ?? "-"} days</b><span>Warning before the first illness (first warning ${fmtShort(e.first_alert_by_level.WARNING)})</span></div>
      <div class="stat hero"><b>${lead.WATCH ?? "-"} days</b><span>first Watch before the first illness</span></div>
      <div class="stat"><b>${e.false_warning_locality_days}</b><span>false warnings in the other 19 localities over 8 weeks</span></div>
      <div class="stat"><b>${LEVEL_LABEL[e.decoy_max_level]}</b><span>highest level for the decoy (harmless dirty water after planned repairs)</span></div>
      <div class="stat"><b>${dd.outbreak_tickets} → ${dd.outbreak_unique_households}</b><span>outbreak tickets merged into unique households</span></div>
      <div class="stat"><b>${Math.round(a.recall * 100)}%</b><span>of fake closures caught (precision ${Math.round(a.precision * 100)}%)</span></div>
    </div>
    <p class="sub">Across 8 different simulated cities: Warning 10–14 days before the first illness, no false warnings, decoy never above Watch.</p>
    <div id="messy-eval"></div>
    <div class="caveat"><b>Read these honestly.</b> No public 311 or CM Helpline 181 dataset exists, so complaints, the pipe network and clinic counts are simulated. The outbreak follows the public Bhagirathpura timeline. These results show the method works on a realistic replay, not that it would have prevented the real outbreak.</div>`;
  fetch("eval-results.json").then((r) => (r.ok ? r.json() : null)).then((res) => res && renderMessyEval(res)).catch(() => {});
}

load().catch((err) => {
  document.body.insertAdjacentHTML("beforeend", `<div class="modal"><div class="modal-card" style="padding:24px;max-width:460px"><h2>Could not load the replay</h2><p class="sub" style="margin-top:8px">${esc(err.message || err)}. Start the server with <code>python -m jalprahari.server</code> or rebuild the static site.</p></div></div>`);
});
