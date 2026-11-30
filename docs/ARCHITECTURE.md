# Architecture

JalPrahari reads citizen complaints about water, merges duplicates, detects abnormal clusters of water-quality complaints per locality, scores contamination risk, raises alerts with concrete actions, audits ticket closures, and tracks what the water department did.

## Components

```
                   ┌──────────── citizens ────────────┐
                   │ WhatsApp   311 app   CM Helpline 181   voice   web │
                   └──────┬───────────────┬───────────────────────┬────┘
           Meta webhook   │               │ POST /api/v1/complaints│
     /webhooks/whatsapp   ▼               ▼                        │
                   ┌─────────────────────────────────────┐         │
                   │ intake.py                            │         │
                   │  nlp.parse  (Claude → offline rules) │◄── api_core.py (pure Python,
                   │  dedup.IncidentIndex (48 h, memory)  │     also runs in the browser)
                   │  replies.citizen_ack                 │
                   └───────┬──────────────────────┬──────┘
                           │                      │ reply text
                    store.py (SQLite)        whatsapp.send_text (Graph API)
                    complaints, alert_actions
                           │
     simulate.py ──► pipeline.py (day by day, no look-ahead)
                      nlp → dedup → detect.Detector → alerts.make_alert → audit.check
                           │
                     data/replay.json ──► server.py ──► web/ dashboard (Leaflet)
                                              │
                                  workflow.py (alert status machine)
                                  exports.py (CSV for officers)
```

| Module | Role |
|---|---|
| `geo.py` | 20 Indore localities (names, Hindi names, spelling variants, approximate centroids) and a synthetic water/sewer network with a vulnerability score per locality |
| `nlp.py` | Complaint understanding: an offline multilingual lexicon and gazetteer, or Claude with a strict JSON schema. Both return the same `Parsed` shape. |
| `dedup.py` | Online incident merging: same household, or character-trigram cosine ≥ 0.55 in the same locality within 48 hours |
| `detect.py` | Per-locality Poisson anomaly test with a shrunk baseline, health signal, hysteresis and planned-works suppression; banded 0–100 risk |
| `alerts.py` | Hindi and English alerts with recommended actions and an escalation ladder |
| `audit.py` | Closure auditor: evidence of action, boilerplate wording, repeat complaints, closure during an active cluster (offline rules or Claude) |
| `replies.py` | Citizen acknowledgements and locality advisories, Hindi first |
| `api_core.py` | The live operations (`analyze`, `audit_closure`) shared by the server and the in-browser Pyodide build |
| `pipeline.py` | Runs the whole chain over the simulated stream, one day at a time, and writes `data/replay.json` and the evaluation |
| `simulate.py` | Generates the synthetic complaint stream, PHC counts and closures, with hidden ground truth |
| `config.py` | Settings from environment variables |
| `store.py` | SQLite persistence; phone numbers stored only as salted hash + mask |
| `intake.py` | Live intake: parse, dedup, store, reply |
| `workflow.py` | Alert status machine (open → acknowledged → investigating → resolved / false alarm) |
| `exports.py` | Alert-episode and flagged-closure CSVs |
| `whatsapp.py` | Webhook signature check, payload parsing, Graph API send |
| `logs.py` | JSON log lines |
| `server.py` | FastAPI app: routes, middleware (request id, security headers, rate limit, gzip, CORS), static dashboard |
| `build_static.py` | Builds `site/` for GitHub Pages, copying the modules `api_core` needs for Pyodide |

`api_core.py` and everything it imports (`geo`, `nlp`, `audit`, `llm`, `replies`) are standard library only, so the same code runs on the server and in the browser. Server-only modules (`store`, `intake`, `workflow`, `exports`, `whatsapp`, `config`, `logs`, `server`) are never shipped to the browser.

## Data flow

**Replay (batch).** `simulate.py` produces about 3,000 complaints over 8 weeks across 20 localities, with an outbreak planted in Bhagirathpura that follows the public timeline of December 2025 and a decoy (dirty water after planned works in Vijay Nagar). `pipeline.py` then, for each day in order: parses the day's complaints, merges duplicates, feeds distinct households with water-quality complaints and PHC diarrhoea counts to the detector, evaluates every locality, issues new, escalated or reminder alerts, and finally audits every closure. The dashboard plays back `replay.json`.

**Live (server).** A complaint arrives through `POST /api/v1/complaints` or the WhatsApp webhook. It is parsed, compared with the last 48 hours of complaints for duplicates, stored, and answered with a Hindi acknowledgement (ORS and 108 for illness; boil water for contamination; routing otherwise; "reopened" if the resident says an earlier ticket was closed without a fix). Officers act on alerts through `POST /api/v1/alerts/{key}/actions` and download CSVs.

Live complaints are stored and de-duplicated, but they are not yet fed into the detector: detection currently runs over the replay. Running `Detector.evaluate` once a day over stored complaints is the next integration step.

## Why plain statistics for detection

The detector counts distinct households reporting a water-quality problem in a locality over 3 days and asks how surprising that count is against the locality's own 4-week baseline (shrunk toward the city-wide rate so a quiet locality does not alarm on its first complaint), using a Poisson tail probability.

* **Explainable.** An engineer can check the reason directly: "16 households in 3 days against a normal 0.4", with the chance of that count arising by luck stated on the alert.
* **Works without training data.** There is no labelled history of Indore contamination events to train a model on. A baseline-and-surprise test needs only the complaint stream itself.
* **Predictable failure modes.** Thresholds, hysteresis (no flicker between levels) and planned-works suppression are visible in about 140 lines of `detect.py` and can be tuned by people who are accountable for the alerts.
* **Cheap and fast.** It runs in milliseconds per day for the whole city, with no external calls.
* **Context is added transparently.** Network vulnerability (old mains, sewer crossings), PHC diarrhoea counts and "closed without a fix" reports raise the level by explicit rules, and every reason is listed on the alert.

On the simulated replay this raises a WARNING 10 to 14 days before the first illness with no false WARNINGs in other localities (README). Those numbers come from simulated data and show the method works on a realistic replay, not that it would have prevented the real outbreak.

## How Claude is used, and the fallback

Claude does the language work, where rules are weakest: messy Hindi, Hinglish and English with typos and landmarks instead of locality names.

* **Complaint understanding** (`nlp.parse_with_claude`): the complaint text goes to Claude with a cached system prompt containing the locality gazetteer, and a strict JSON schema constrains the answer to a category, a locality key (or `unknown`), a severity and a "closed without a fix" flag. On the held-out messy-complaint test (120 complaints, see README) it scored 100% on category and locality versus 68% and 95% for the offline rules; that test set was itself written by another Claude agent, a caveat the README states.
* **Closure audit** (`audit.claude_check`): does the officer's note describe real work that addresses this complaint?
* Requests use low effort, prompt caching and server-side fallbacks (`llm.py`).

**Fallback.** Claude is optional. `llm.enabled()` is false without a key or with `JALPRAHARI_OFFLINE=1`, and `llm.structured` returns `None` on any API error, rate limit, refusal or unparseable output. Every caller then uses the offline engine, so the system keeps classifying and alerting if the API is unavailable. The `engine` field on every result says which engine answered. The static demo always uses the offline engine.

Claude never decides whether to raise an alert: it turns text into structured fields, and the statistics decide.

## Operational design

* One process per database: the dedup index (rebuilt from the last 48 hours at startup) and the rate limiter are in memory, and SQLite is single-writer.
* Middleware adds an `X-Request-ID`, security headers, gzip (the replay is 2.4 MB), optional CORS, and a per-IP sliding-window rate limit on live `POST` endpoints. Unhandled errors return JSON with the request id.
* `/healthz` for liveness, `/readyz` for readiness (replay file present, database writable).
* Logs are one JSON object per line.
