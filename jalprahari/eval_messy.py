"""Evaluate complaint understanding on messy, hand-written complaints.

The simulator's complaints come from templates, so parser accuracy on them
says little. `eval/messy_complaints.jsonl` was written separately, without
looking at the parser's keyword lists: typos, mixed scripts, landmarks
instead of locality names, and deliberate hard cases.

    python -m jalprahari.eval_messy              # offline engine only (free)
    python -m jalprahari.eval_messy --claude     # also Claude (paid API calls)

Writes eval/results.json and eval/RESULTS.md.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import llm, nlp
from .geo import build_localities

ROOT = Path(__file__).resolve().parent.parent
EVAL = ROOT / "eval"
QUALITY = {"contamination", "illness"}  # what feeds the outbreak detector


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def score(rows: list[dict], preds: list[dict | None]) -> dict:
    n = len(rows)
    ok = [p is not None for p in preds]
    pairs = list(zip(rows, preds, strict=False))
    cat = sum(p is not None and p["category"] == r["category"] for r, p in pairs)
    loc = sum(p is not None and (p["locality"] or "unknown") == r["locality"] for r, p in pairs)
    unres = sum(p is not None and p["says_unresolved"] == r["says_unresolved"] for r, p in pairs)
    # The detector only needs to know "is this a water-quality / illness report, and where".
    tp = sum(p is not None and r["category"] in QUALITY and p["category"] in QUALITY for r, p in pairs)
    fp = sum(p is not None and r["category"] not in QUALITY and p["category"] in QUALITY for r, p in pairs)
    fn = sum(r["category"] in QUALITY and (p is None or p["category"] not in QUALITY) for r, p in pairs)
    usable = sum(p is not None and r["category"] in QUALITY and p["category"] in QUALITY
                 and (p["locality"] or "unknown") == r["locality"] for r, p in pairs)
    n_quality = sum(r["category"] in QUALITY for r in rows)
    by_lang = defaultdict(lambda: [0, 0])
    for r, p in pairs:
        by_lang[r["lang"]][1] += 1
        by_lang[r["lang"]][0] += p is not None and p["category"] == r["category"]
    return {
        "n": n,
        "answered": sum(ok),
        "category_accuracy": round(cat / n, 3),
        "locality_accuracy": round(loc / n, 3),
        "says_unresolved_accuracy": round(unres / n, 3),
        "water_quality_precision": round(tp / (tp + fp), 3) if tp + fp else None,
        "water_quality_recall": round(tp / (tp + fn), 3) if tp + fn else None,
        "quality_reports_usable_for_detection": f"{usable}/{n_quality}",
        "category_accuracy_by_language": {k: round(a / b, 3) for k, (a, b) in sorted(by_lang.items())},
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--claude", action="store_true", help="also run Claude (makes paid API calls)")
    ap.add_argument("--file", default=str(EVAL / "messy_complaints.jsonl"))
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    rows = load(Path(args.file))
    locs = build_localities()
    engines = {"offline": [nlp.parse_offline(r["text"], None, locs).dict() for r in rows]}

    if args.claude:
        if not llm.enabled():
            raise SystemExit("No Claude credentials: put ANTHROPIC_API_KEY in .env or the environment.")

        def one(r):
            p = nlp.parse_with_claude(r["text"], None, locs)
            return p.dict() if p else None

        with ThreadPoolExecutor(args.workers) as ex:
            engines["claude"] = list(ex.map(one, rows))

    results = {"file": Path(args.file).name, "model": llm.MODEL if args.claude else None,
               "engines": {k: score(rows, v) for k, v in engines.items()},
               "claude_usage": dict(llm.USAGE) if args.claude else None,
               "label_counts": dict(Counter(r["category"] for r in rows)),
               "errors": {}}
    for k, preds in engines.items():
        results["errors"][k] = [
            {"id": r["id"], "text": r["text"], "expected": [r["category"], r["locality"]],
             "got": [p["category"], p["locality"] or "unknown"] if p else None}
            for r, p in zip(rows, preds, strict=False)
            if p is None or p["category"] != r["category"] or (p["locality"] or "unknown") != r["locality"]]

    EVAL.mkdir(exist_ok=True)
    (EVAL / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    (EVAL / "RESULTS.md").write_text(report(results), encoding="utf-8")
    print(json.dumps({k: v for k, v in results.items() if k != "errors"}, ensure_ascii=False, indent=1))


def report(res: dict) -> str:
    eng = res["engines"]
    names = list(eng)
    rows = [("Category correct", "category_accuracy"), ("Locality correct", "locality_accuracy"),
            ("Water-quality report detected (recall)", "water_quality_recall"),
            ("Water-quality flags that are right (precision)", "water_quality_precision"),
            ("Quality reports usable by the detector (right type + right place)",
             "quality_reports_usable_for_detection"),
            ("“Closed without a fix” correct", "says_unresolved_accuracy")]

    def fmt(v):
        return f"{v:.0%}" if isinstance(v, float) else str(v)

    out = ["# Messy-complaint evaluation\n",
           f"{eng[names[0]]['n']} hand-written complaints in Hindi, Hinglish, English and code-mixed text "
           f"(`{res['file']}`), written without reference to the parser's keyword lists.\n",
           "| | " + " | ".join(n.capitalize() for n in names) + " |",
           "|---|" + "---|" * len(names)]
    for label, key in rows:
        out.append(f"| {label} | " + " | ".join(fmt(eng[n][key]) for n in names) + " |")
    out.append("\n**Category accuracy by language**\n")
    langs = sorted(eng[names[0]]["category_accuracy_by_language"])
    out.append("| Language | " + " | ".join(n.capitalize() for n in names) + " |")
    out.append("|---|" + "---|" * len(names))
    for lg in langs:
        out.append(f"| {lg} | " + " | ".join(fmt(eng[n]["category_accuracy_by_language"][lg]) for n in names) + " |")
    if res.get("model"):
        u = res["claude_usage"]
        out.append(f"\nClaude model: `{res['model']}`, {u['calls']} calls, {u['input_tokens']:,} input and "
                   f"{u['output_tokens']:,} output tokens "
                   f"({u['cache_read_input_tokens']:,} input tokens read from cache).")
    for n in names:
        errs = res["errors"][n]
        out.append(f"\n<details><summary>{n.capitalize()} mistakes ({len(errs)})</summary>\n")
        out.append("| id | text | expected | got |\n|---|---|---|---|")
        for e in errs:
            t = e["text"].replace("|", "/").replace("\n", " ")
            got = " / ".join(e["got"]) if e["got"] else "no answer"
            out.append(f"| {e['id']} | {t} | {' / '.join(e['expected'])} | {got} |")
        out.append("\n</details>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    main()
