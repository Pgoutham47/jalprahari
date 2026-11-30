// JalPrahari data/engine layer.
// Server mode: the FastAPI backend (Claude when a key is set, SQLite persistence, intake API).
// Browser mode (static hosting): the same Python package runs in the page via Pyodide, and
// alert actions / intake are kept in localStorage. Both modes expose the same interface.
"use strict";

const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.5/full/";
const PY_FILES = ["__init__.py", "geo.py", "llm.py", "nlp.py", "audit.py", "replies.py", "api_core.py"];
const LS = { actions: "jalprahari.alertActions.v1", intake: "jalprahari.intake.v1", operator: "jalprahari.operator", intro: "jalprahari.introSeen" };

// Same state machine as the backend (jalprahari/store.py).
const TRANSITIONS = {
  acknowledge: { from: ["open"], to: "acknowledged" },
  assign: { from: ["acknowledged", "investigating"], to: "investigating" },
  field_test: { from: ["acknowledged", "investigating"], to: "investigating" },
  resolve: { from: ["acknowledged", "investigating"], to: "resolved" },
  false_alarm: { from: ["acknowledged", "investigating"], to: "false_alarm" },
  reopen: { from: ["resolved", "false_alarm"], to: "open" },
  note: { from: null, to: null },
};

const readLS = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const writeLS = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } };

function foldState(key, history) {
  const st = { key, status: "open", assignee: null, acknowledged_at: null, resolved_at: null, last_chlorine_mg_l: null, history };
  for (const h of history) {
    const t = TRANSITIONS[h.action];
    if (t?.to) st.status = t.to;
    if (h.action === "acknowledge") st.acknowledged_at = h.at;
    if (h.action === "assign") st.assignee = h.note || h.by;
    if (h.action === "field_test") st.last_chlorine_mg_l = h.chlorine_mg_l;
    if (h.action === "resolve" || h.action === "false_alarm") st.resolved_at = h.at;
    if (h.action === "reopen") st.resolved_at = null;
  }
  return st;
}

const Engine = {
  mode: null, // "server" | "browser"
  status: null,
  features: {},
  _py: null,

  get isStatic() { return document.querySelector('meta[name="jalprahari-mode"]')?.content === "static"; },

  async init() {
    if (this.isStatic) { this.mode = "browser"; this.features = {}; return this.mode; }
    for (const url of ["/api/v1/status", "/api/status"]) {
      try {
        const r = await fetch(url, { headers: { Accept: "application/json" } });
        if (!r.ok) continue;
        this.status = await r.json();
        this.mode = "server";
        this.features = this.status.features || {};
        return this.mode;
      } catch { /* try next */ }
    }
    this.mode = "browser";
    this.features = {};
    return this.mode;
  },

  get serverActions() { return this.mode === "server" && !!this.features.alert_actions; },
  get serverIntake() { return this.mode === "server" && !!this.features.intake; },

  async _json(url, opts = {}) {
    const r = await fetch(url, { ...opts, headers: { "Content-Type": "application/json", Accept: "application/json", ...(opts.headers || {}) } });
    let body = null;
    try { body = await r.json(); } catch { /* empty */ }
    if (!r.ok) {
      const d = body?.detail;
      throw new Error(typeof d === "string" ? d : Array.isArray(d) ? d.map((x) => x.msg).join("; ") : `HTTP ${r.status}`);
    }
    return body;
  },

  // ---- Python in the browser ----
  loadPython(onStatus = () => {}) {
    if (this._py) return this._py;
    this._py = (async () => {
      onStatus("Loading the Python engine in your browser (first time only, a few seconds)…");
      if (!window.loadPyodide) {
        await new Promise((ok, fail) => {
          const s = document.createElement("script");
          s.src = PYODIDE + "pyodide.js";
          s.onload = ok;
          s.onerror = () => fail(new Error("could not load the in-browser engine (offline?)"));
          document.head.appendChild(s);
        });
      }
      const py = await window.loadPyodide({ indexURL: PYODIDE });
      py.FS.mkdirTree("/home/pyodide/jalprahari");
      await Promise.all(PY_FILES.map(async (f) => {
        const r = await fetch("py/jalprahari/" + f);
        if (!r.ok) throw new Error("missing " + f);
        py.FS.writeFile("/home/pyodide/jalprahari/" + f, await r.text());
      }));
      py.runPython(`
import os, sys, json
os.environ["JALPRAHARI_OFFLINE"] = "1"
sys.path.insert(0, "/home/pyodide")
from jalprahari import api_core
def _analyze(text): return json.dumps(api_core.analyze(text, None, use_claude=False), ensure_ascii=False)
def _audit(c, n): return json.dumps(api_core.audit_closure(c, n, use_claude=False), ensure_ascii=False)
`);
      onStatus("");
      return py;
    })();
    this._py.catch(() => (this._py = null));
    return this._py;
  },

  // ---- Complaint understanding ----
  async analyze(text, onStatus) {
    if (this.mode === "server") return this._json("/api/analyze", { method: "POST", body: JSON.stringify({ text }) });
    const py = await this.loadPython(onStatus);
    return { ...JSON.parse(py.globals.get("_analyze")(text)), engine: "offline (in browser)" };
  },

  async audit(complaint, note, onStatus) {
    if (this.mode === "server") return this._json("/api/audit", { method: "POST", body: JSON.stringify({ complaint, action_taken: note }) });
    const py = await this.loadPython(onStatus);
    return { ...JSON.parse(py.globals.get("_audit")(complaint, note)), engine: "offline (in browser)" };
  },

  // ---- Intake (new complaints) ----
  async intake({ text, channel }, onStatus) {
    if (this.serverIntake) return this._json("/api/v1/complaints", { method: "POST", body: JSON.stringify({ text, channel }) });
    const p = await this.analyze(text, onStatus);
    const rec = { ...p, id: "IMC-LIVE-" + String(Date.now()).slice(-5), received_at: new Date().toISOString(), channel, text, duplicate: false, incident: null, phone_masked: null };
    const list = readLS(LS.intake, []);
    // Light duplicate check in the browser: same locality + category within 48 h.
    const dup = list.find((x) => x.locality && x.locality === rec.locality && x.category === rec.category && Date.now() - Date.parse(x.received_at) < 48 * 3600e3);
    if (dup) { rec.duplicate = true; rec.incident = dup.incident || dup.id; } else { rec.incident = rec.id; }
    list.unshift(rec);
    writeLS(LS.intake, list.slice(0, 200));
    return rec;
  },

  async intakeList() {
    if (this.serverIntake) { const r = await this._json("/api/v1/complaints?limit=50"); return r.complaints || r; }
    return readLS(LS.intake, []);
  },

  // ---- Alert workflow ----
  async alertStates() {
    if (this.serverActions) return this._json("/api/v1/alerts/state");
    const all = readLS(LS.actions, {});
    return Object.fromEntries(Object.entries(all).map(([k, h]) => [k, foldState(k, h)]));
  },

  async alertAction(key, body) {
    if (this.serverActions) return this._json(`/api/v1/alerts/${encodeURIComponent(key)}/actions`, { method: "POST", body: JSON.stringify(body) });
    const all = readLS(LS.actions, {});
    const history = all[key] || [];
    const cur = foldState(key, history);
    const t = TRANSITIONS[body.action];
    if (!t) throw new Error("Unknown action");
    if (t.from && !t.from.includes(cur.status)) throw new Error(`Cannot ${body.action.replace("_", " ")} an alert that is ${cur.status.replace("_", " ")}`);
    if (body.action === "field_test" && !(body.chlorine_mg_l >= 0 && body.chlorine_mg_l <= 10)) throw new Error("Enter a chlorine reading between 0 and 10 mg/L");
    history.push({ at: new Date().toISOString(), action: body.action, by: body.by, note: body.note || null, chlorine_mg_l: body.chlorine_mg_l ?? null });
    all[key] = history;
    writeLS(LS.actions, all);
    return foldState(key, history);
  },

  resetLocal() { localStorage.removeItem(LS.actions); localStorage.removeItem(LS.intake); },
};
