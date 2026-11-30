# JalPrahari (जल प्रहरी)

**AI early warning for drinking-water contamination, built for Indore.**
Build 2036 · Frontier 06: The Rise of New India · Civic governance + clean urban infrastructure

**Live demo:** https://pgoutham47.github.io/jalprahari/ (click **Watch the Bhagirathpura replay**, then try **Alerts**, **Phones** and **Intake**)

**Demo video (3 min):** https://youtu.be/TDASzHGjyhM

## The problem

In December 2025, residents of Bhagirathpura, Indore reported foul, discoloured tap water for about two weeks. Each complaint was handled as its own ticket and closed. Sewage was leaking into a drinking-water main beneath a public toilet block with no septic tank. More than 1,400 people fell ill, around 200 were hospitalised, and a medical panel counted at least 15 deaths. The municipal commissioner was removed, and a High Court-appointed commission investigated.

The city already had the complaint channels: the 311 app, CM Helpline 181 and WhatsApp. What it lacked was a layer that reads every complaint, sees that many households in one place are describing the same problem, and acts before people fall sick. Indore's command centre already ingests 311 data. Nothing in it groups complaints by place or checks whether a "resolved" ticket was actually fixed. Statewide, CM Helpline reported 97% of complaints "resolved" while only about 72% were closed with the citizen satisfied.

Sources are in [the research report](reports/Frontier%2006%20Indore%20problem%20statements.md).

## What JalPrahari does

1. **Understands every complaint.** It reads Hindi, Hinglish and English, by text or voice (voice is transcribed first). It extracts the issue, the locality and the severity, and whether the citizen says an earlier ticket was ignored.
2. **Merges duplicates.** A household filing five times, or ten neighbours describing the same leak, counts as evidence from distinct households, not ten tickets.
3. **Detects abnormal clusters.** For each locality, it compares today's count of households reporting bad water against that locality's own 4-week baseline, using a Poisson test.
4. **Scores contamination risk.** The cluster is combined with network weak points (old cast-iron mains, mains that cross sewers), PHC diarrhoea counts, and planned works (dirty water right after a repair is expected).
5. **Alerts and escalates.** It sends Hindi and English alerts with concrete actions: chlorine test, flushing, tankers, boil-water advisory, a health alert to the CMHO. Unacknowledged alerts climb an escalation ladder.
6. **Audits closures.** Tickets closed with boilerplate ("निराकरण कर दिया गया"), or closed while the cluster is still active, go back for a citizen callback.
7. **Closes the loop with citizens.** The citizen gets a WhatsApp acknowledgement, a "was it really fixed?" callback when a closure looks fake (a "no" reopens the ticket), and locality advisories (boil water, tankers, ORS, health camp) when the alert level rises.

### The product

A command-centre dashboard for the city's water and health officials, with the same alerts going to engineers' and citizens' phones.

- **City overview.** Live KPIs: active alerts by level, alerts awaiting acknowledgement, households reporting bad water against the city's normal, today's complaints, and closures sent back for re-check. A map of the 20 localities with complaints, water mains and mains that cross sewers.
- **Alert workflow.** Each alert is an episode with an owner: **Acknowledge** (stops the escalation ladder), **Assign team**, **Log chlorine test** (readings below 0.2 mg/L are flagged), **Resolve** or **False alarm** with a reason, and **Reopen**. Every action is logged with who did it and when. Invalid steps are refused.
- **Intake.** Speak or type a complaint in Hindi, Hinglish or English, or receive it from WhatsApp, 311 or 181 through the API. It is understood, de-duplicated, mapped and answered with a WhatsApp reply. Phone numbers are stored only as a salted hash and a masked form.
- **Closure audit.** Flagged "resolved" tickets with the reason, plus a checker for any closure note.
- **Phones.** One Bhagirathpura resident's WhatsApp thread (acknowledgement, fake-closure callback, locality advisories) and the zonal engineer's alert feed with Acknowledge.
- **Daily brief.** A printable one-page water-safety brief for the commissioner (print or save as PDF), and CSV exports of alerts and flagged closures that open correctly in Excel, Hindi included.
- **Story mode.** A guided replay of Bhagirathpura that pauses at each escalation with a plain-language caption, next to what actually happened on those dates.
- **Works everywhere.** Hindi and English throughout, keyboard shortcuts (space plays, arrow keys step days), a phone layout, and a hosted demo that runs the Python engine in the browser, so it works from a plain link.

## Results on the simulated replay

There is no public 311 or 181 dataset, so the prototype runs on a **simulated** Indore complaint stream: about 3,000 complaints over 8 weeks across 20 localities. A contamination cluster is planted in Bhagirathpura that follows the public timeline: complaints from mid-December, a taste and odour surge around 25 December, first illness on 27 December. Routine noise is added, plus a decoy (harmless dirty water after a planned valve replacement in Vijay Nagar).

Across 8 random simulated cities (seeds 1–8):

| | Result |
|---|---|
| WARNING raised before the first illness | **10–14 days** (median 11) |
| First WATCH before the first illness | 11–15 days |
| False WARNINGs in the 19 other localities | **0** in all 8 runs |
| Decoy (post-repair dirty water) | capped at WATCH in all 8 runs |
| Fake closures caught (recall / precision) | ~85% / ~87% |
| Outbreak tickets → unique households (seed 7) | 376 → 238 |

**Read these honestly.**
- The complaints, the pipe network and the PHC counts are simulated, so these numbers show the method works on a realistic replay. They do not show it would have prevented the real outbreak.
- The offline parser scores about 99% on the simulated complaints only because they come from templates. The messy-complaint test below is the realistic measure.

### Messy, hand-written complaints

To test complaint understanding fairly, [`eval/messy_complaints.jsonl`](eval/messy_complaints.jsonl) holds 120 complaints written separately from the parser, without looking at its keyword lists. They use Devanagari Hindi, Hinglish, English and code-mixed text, with typos, landmarks instead of locality names, and deliberate hard cases (sewage on the street vs. in the tap, illness without the word "water", two issues in one complaint). The set is held out: the parser was not tuned on it.

| | Offline rules | Claude (`claude-opus-5-5`) |
|---|---|---|
| Category correct | 68% | **100%** |
| Water-quality reports caught (recall) | 76% | **100%** |
| Water-quality flags that are right (precision) | 90% | **100%** |
| Locality correct | 95% | **100%** |
| Quality reports with the right type and place | 32 of 45 | **45 of 45** |
| "Closed without a fix" read correctly | 90% | **99%** |

Category accuracy by language, offline vs Claude: Hinglish 57% vs 100%, Devanagari Hindi 64% vs 100%, code-mixed 78% vs 100%, English 89% vs 100%.

The offline rules fall from 99% on template text to 68% on messy text, and get the type or place wrong for 13 of the 45 water-quality and illness reports, the ones the outbreak detector depends on. Claude, with low effort and a strict JSON schema, got every category and locality right, including misspelt place names the gazetteer misses ("rajwade ke paas", "malhargunj", "sudama ngr", "Bengali chouraha"). The run used 120 calls and 4,614 output tokens; 222,840 of the 229,543 input tokens were served from the prompt cache.

**Caveat on the Claude score.** The 120 complaints were written by a separate Claude agent, not by Indore residents. It never saw the offline keyword lists, which makes the test fair to the rules engine, but Claude classifying text that another Claude instance wrote and labelled may agree more than it would on real complaints. Treat 100% as "Claude handles this kind of messiness", not as a production accuracy figure. The next step is a set written by people from Indore (and, with access, a sample of real 311 / 181 tickets). Full per-complaint results are in [`eval/RESULTS.md`](eval/RESULTS.md).

## Architecture

```mermaid
flowchart LR
  subgraph Sources
    A[311 app] --> I
    B[CM Helpline 181] --> I
    C[WhatsApp / voice] --> I
    H[PHC / IDSP diarrhoea counts] --> R
    N[Pipe + sewer GIS, SCADA] --> R
    W[Planned works schedule] --> R
  end
  I[Ingest] --> U[Complaint understanding<br/>Claude, structured output<br/>offline lexicon fallback]
  U --> D[Dedup<br/>same citizen / trigram similarity]
  D --> S[Spatio-temporal detector<br/>Poisson scan vs own baseline]
  S --> R[Risk scoring<br/>network + health + context]
  R --> AL[Alerts, Hindi + English<br/>escalation ladder]
  AL --> ICCC[ICCC dashboard / zonal engineer / CMHO]
  D --> AU[Closure auditor<br/>Claude or rules + context]
  AU --> CB[Citizen callback IVR / WhatsApp]
```

| Module | What it does |
|---|---|
| `jalprahari/simulate.py` | Generates the synthetic Indore complaint stream, health data and closures, with hidden ground truth |
| `jalprahari/geo.py` | 20 Indore localities (approximate centroids), synthetic water/sewer network, vulnerability scoring |
| `jalprahari/nlp.py` | Complaint understanding: offline multilingual lexicon + gazetteer, or Claude with a strict JSON schema |
| `jalprahari/dedup.py` | Online incident merging (same citizen, or character-trigram cosine ≥ 0.55 within 48 h) |
| `jalprahari/detect.py` | Per-locality Poisson anomaly test with a shrunk baseline, health signal, hysteresis, planned-works suppression, banded risk |
| `jalprahari/alerts.py` | Hindi and English alerts, recommended actions, escalation ladder |
| `jalprahari/audit.py` | Closure auditor: evidence of action, boilerplate, repeat complaints, active cluster |
| `jalprahari/pipeline.py` | Runs everything day by day with no look-ahead, writes `data/replay.json` and the evaluation |
| `jalprahari/api_core.py` | The live operations (analyse a complaint, audit a closure), shared by the server and the in-browser build |
| `jalprahari/replies.py` | Citizen WhatsApp replies and locality advisories in Hindi and English |
| `jalprahari/server.py` | FastAPI app: dashboard, versioned API, middleware (logging, request IDs, security headers, gzip, rate limits), health checks |
| `jalprahari/intake.py`, `store.py` | Complaint intake with de-duplication, SQLite persistence, phone hashing and masking |
| `jalprahari/workflow.py` | Alert episode state machine and action log |
| `jalprahari/exports.py` | CSV exports of alerts and flagged closures |
| `jalprahari/whatsapp.py` | WhatsApp Cloud API webhook: verification, signature check, message and location handling, replies |
| `jalprahari/config.py`, `logs.py` | Settings from the environment; JSON structured logs |
| `jalprahari/eval_messy.py` | Evaluates the offline engine and Claude on the messy hand-written complaints |
| `jalprahari/build_static.py` | Builds `site/` for static hosting, with the Python package for Pyodide |
| `web/` | The dashboard (vanilla JavaScript, Leaflet + OpenStreetMap) |
| `web/engine.js` | Talks to the server API when there is one; otherwise runs the Python package in the browser with Pyodide and keeps workflow and intake in local storage |

### Where Claude is used

- **Complaint understanding** (`nlp.parse_with_claude`), measured on the messy-complaint test above: category, locality (from a gazetteer of names, Hindi spellings and landmarks), severity, and whether the citizen says an earlier ticket was ignored. Uses `claude-opus-5-5` with a strict JSON schema, low effort, and a cached system prompt.
- **Closure audit** (`audit.claude_check`): does the action-taken note show real work that addresses this complaint?
- Requests enable server-side refusal fallbacks (`fallbacks: "default"`). Every Claude call falls back to the offline engine on any error, so the demo never breaks.

The anomaly detection is plain statistics on purpose. It is transparent, cheap, and explainable to an engineer: "16 households in 3 days against a normal 0.4".

## Production readiness

| Area | What is in place |
|---|---|
| API | Versioned REST API under `/api/v1` with OpenAPI docs at `/docs`: intake, alert workflow, exports, live analysis and audit. See [docs/API.md](docs/API.md). |
| Channels | WhatsApp Cloud API webhook with token verification, HMAC signature checks, location messages and replies. 311 / 181 exports post to the intake API. |
| Data | SQLite persistence for complaints and alert actions. Phone numbers are kept only as a salted SHA-256 hash and a masked form, and GPS is rounded to about 100 m. See [docs/PRIVACY.md](docs/PRIVACY.md) (written with India's DPDP Act 2023 in mind). |
| Reliability | Every Claude call falls back to the offline engine. `/healthz` and `/readyz` checks, JSON logs with request IDs, gzip responses. |
| Security | Rate limits on the paid and write endpoints, security headers, CORS off by default, no secrets in the frontend, `.env` git-ignored. |
| Deployment | Dockerfile (non-root, health check), docker-compose, and a Fly.io config for the Mumbai region with a persistent volume. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). |
| Quality | 26 automated tests: pipeline, parser, API, webhook, workflow, exports and rate limits. Ruff lint. GitHub Actions runs lint and tests on every push before deploying the demo. |

**Not yet done:** officer sign-in and roles (the officer endpoints are open, so put them behind the city's single sign-on or a VPN before going live). Live intake is stored and de-duplicated but does not yet feed the outbreak detector, which still runs on the replay. One server process per database.

Architecture details are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Run it

```bash
uv venv --python 3.12 .venv
```

```bash
uv pip install --python .venv/bin/python -r requirements.txt
```

```bash
.venv/bin/python -m jalprahari.server
```

Open http://127.0.0.1:8000 and click **Replay Bhagirathpura, Dec 2025**.

To use Claude for the live analyser and the audit, put `ANTHROPIC_API_KEY=...` in a `.env` file in the project folder (it is git-ignored) or set it in the environment before starting the server. To rebuild the data and see the evaluation:

```bash
.venv/bin/python -m jalprahari.simulate && .venv/bin/python -m jalprahari.pipeline
```

To evaluate on the messy hand-written complaints (offline is free; `--claude` makes about 120 paid API calls):

```bash
.venv/bin/python -m jalprahari.eval_messy
```

```bash
.venv/bin/python -m jalprahari.eval_messy --claude
```

Tests and lint:

```bash
uv pip install --python .venv/bin/python -r requirements-dev.txt
```

```bash
JALPRAHARI_OFFLINE=1 .venv/bin/python -m pytest -q
```

```bash
.venv/bin/ruff check .
```

With Docker:

```bash
docker compose up --build
```

**Static hosting:** `.venv/bin/python -m jalprahari.build_static` writes `site/`, which any static host can serve. The live tools run in the browser with the offline engine, and alert actions and intake are kept in the browser's local storage. On every push to `main`, GitHub Actions runs the tests, builds `site/` and publishes it to GitHub Pages ([`.github/workflows/pages.yml`](.github/workflows/pages.yml)).

**Voice:** the demo uses the browser's built-in speech recognition, which in Chrome sends audio to Google's speech service. A deployment would use an Indian-language speech service under the city's control, such as Bhashini, and the same parser behind it.

## Path to a real deployment

1. **Data access:** a read-only export of 311 and 181 tickets for one zone, plus IMC's water/sewer GIS layer.
2. **Shadow mode** in one zone for a month: alerts go to the zonal engineer, and the team measures time-to-site and alarm precision.
3. **Health feed:** daily PHC / IDSP diarrhoea counts from the district health office.
4. **Integration:** add the module to Indore's command centre (ICCC). MP's first command centre was built as shared infrastructure for all seven MP smart cities, so one integration can reach Bhopal, Ujjain, Gwalior, Jabalpur, Satna and Sagar.
5. **Event pilot:** Ujjain Simhastha 2028.
6. **Before go-live:** officer sign-in through the city's single sign-on, live intake feeding the detector, a Postgres database for multiple server processes, and a speech service under the city's control.

## Tech stack

Python 3.12, FastAPI, Pydantic, Anthropic Python SDK (Claude `claude-opus-5-5`, structured outputs), pure-Python statistics (Poisson scan, trigram similarity), SQLite, Leaflet + OpenStreetMap, vanilla JavaScript, Web Speech API, Pyodide (Python in the browser), WhatsApp Cloud API, Docker, Fly.io, pytest, Ruff, GitHub Actions + GitHub Pages.
