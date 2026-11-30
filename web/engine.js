// Live engine for "Try it live".
// With the Python server running, requests go to /api/* (and use Claude when a key is set).
// On static hosting there is no server, so the same Python package runs in the browser
// via Pyodide: identical offline results, no backend, nothing leaves the page.
"use strict";

const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.5/full/";
const PY_FILES = ["__init__.py", "geo.py", "llm.py", "nlp.py", "audit.py", "api_core.py"];

const Engine = {
  mode: null, // "server" | "browser"
  status: null,
  _py: null,

  async init() {
    try {
      const r = await fetch("/api/status");
      if (!r.ok) throw new Error(String(r.status));
      this.status = await r.json();
      this.mode = "server";
    } catch {
      this.mode = "browser";
    }
    return this.mode;
  },

  // Load Pyodide and the jalprahari package once; later calls reuse it.
  loadPython(onStatus = () => {}) {
    if (this._py) return this._py;
    this._py = (async () => {
      onStatus("Loading the Python engine in your browser (first time only, a few seconds)…");
      if (!window.loadPyodide) {
        await new Promise((ok, fail) => {
          const s = document.createElement("script");
          s.src = PYODIDE + "pyodide.js";
          s.onload = ok;
          s.onerror = () => fail(new Error("could not load Pyodide"));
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

  async analyze(text, onStatus) {
    if (this.mode === "server") {
      const r = await fetch("/api/analyze", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) });
      const p = await r.json();
      if (!r.ok) throw new Error(p.detail?.[0]?.msg || "error");
      return p;
    }
    const py = await this.loadPython(onStatus);
    return { ...JSON.parse(py.globals.get("_analyze")(text)), engine: "offline (in browser)" };
  },

  async audit(complaint, note, onStatus) {
    if (this.mode === "server") {
      const r = await fetch("/api/audit", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ complaint, action_taken: note }) });
      if (!r.ok) throw new Error("error");
      return r.json();
    }
    const py = await this.loadPython(onStatus);
    return { ...JSON.parse(py.globals.get("_audit")(complaint, note)), engine: "offline (in browser)" };
  },
};
