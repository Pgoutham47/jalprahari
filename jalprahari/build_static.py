"""Build a static copy of the dashboard for free hosting (GitHub Pages).

    python -m jalprahari.build_static      # writes site/

The live analyser and closure checker still work: the browser runs the same
`jalprahari` Python package through Pyodide (offline engine, no server).
"""
from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY_FILES = ["__init__.py", "geo.py", "llm.py", "nlp.py", "audit.py", "replies.py", "api_core.py"]


def build(out: Path = ROOT / "site") -> Path:
    from .server import ensure_replay
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "web", out)
    # Tell the page it is static, so it skips the server API probes.
    index = out / "index.html"
    marker = '<meta charset="utf-8">'
    html = index.read_text(encoding="utf-8")
    html = html.replace(marker, marker + '\n  <meta name="jalprahari-mode" content="static">', 1)
    index.write_text(html, encoding="utf-8")
    shutil.copy(ensure_replay(), out / "replay.json")
    res = ROOT / "eval" / "results.json"
    if res.exists():
        shutil.copy(res, out / "eval-results.json")
    py = out / "py" / "jalprahari"
    py.mkdir(parents=True)
    for f in PY_FILES:
        shutil.copy(ROOT / "jalprahari" / f, py / f)
    (out / ".nojekyll").write_text("")
    return out


if __name__ == "__main__":
    print(build())
