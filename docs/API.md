# JalPrahari API

Base URL: `http://127.0.0.1:8000` locally, or your deployment (for example `https://jalprahari.fly.dev`).
Interactive docs: `/docs` (Swagger UI) and `/redoc`. Machine-readable schema: `/openapi.json`.

* Requests and responses are JSON (UTF-8) unless noted.
* Errors are JSON: `{"detail": "..."}`. Validation errors (422) use FastAPI's shape: `{"detail": [{"loc": [...], "msg": "...", ...}]}`.
* Every response carries an `X-Request-ID` header. Send your own (`[A-Za-z0-9._-]`, up to 128 characters) to trace a request through the logs.
* Live `POST` endpoints (`analyze`, `audit`, `complaints`) are rate-limited per client IP (default 30 per minute, `JALPRAHARI_RATE_LIMIT`). Over the limit you get `429` with a `Retry-After` header (seconds):

  ```json
  {"detail": "Too many requests: limit is 30 per minute. Try again in 41 s."}
  ```
* Responses over 1 KB are gzip-compressed when the client sends `Accept-Encoding: gzip` (the replay drops from about 2.4 MB).
* Claude is used for complaint understanding and closure audits when an API key is configured; otherwise, or on any Claude error, the offline engine answers. The `engine` field says which one did.

## Endpoint list

| Method | Path | Purpose |
|---|---|---|
| GET | `/healthz` | Liveness |
| GET | `/readyz` | Readiness (replay file present, database writable) |
| GET | `/api/v1/status` | Server capabilities |
| GET | `/api/status` | Claude availability (legacy shape) |
| GET | `/api/v1/replay`, `/api/replay` | The simulated 8-week replay |
| POST | `/api/v1/analyze`, `/api/analyze` | Classify a complaint, draft the citizen reply (nothing stored) |
| POST | `/api/v1/audit`, `/api/audit` | Check a closure note (nothing stored) |
| POST | `/api/v1/complaints` | File and store a complaint |
| GET | `/api/v1/complaints` | Recent stored complaints |
| GET | `/api/v1/alerts/state` | Workflow state of every alert that has actions |
| GET | `/api/v1/alerts/{alert_key}` | Workflow state of one alert |
| POST | `/api/v1/alerts/{alert_key}/actions` | Record an action on an alert |
| GET | `/api/v1/export/alerts.csv` | Alert episodes as CSV |
| GET | `/api/v1/export/closures.csv` | Flagged closures as CSV |
| GET | `/webhooks/whatsapp` | Meta webhook verification |
| POST | `/webhooks/whatsapp` | Incoming WhatsApp messages |
| GET | `/eval-results.json` | Messy-complaint evaluation results |
| GET | `/` and static files | The dashboard (`web/`) |

The unversioned `/api/...` endpoints are kept unchanged for the existing dashboard. New clients should use `/api/v1/...`.

---

## Status

### `GET /healthz`

```json
{"status": "ok"}
```

### `GET /readyz`

`200` when ready, `503` otherwise.

```json
{"status": "ok", "checks": {"replay": true, "database": true}}
```

### `GET /api/v1/status`

```json
{
  "claude": true,
  "model": "claude-opus-5-5",
  "version": "1.0.0",
  "mode": "server",
  "features": {"intake": true, "alert_actions": true, "exports": true, "whatsapp": false}
}
```

`claude` is `false` and `model` is `null` without an API key (or with `JALPRAHARI_OFFLINE=1`). `features.whatsapp` is `true` when `WHATSAPP_VERIFY_TOKEN` is set.

### `GET /api/status` (legacy)

```json
{"claude": false, "model": null}
```

---

## Replay

### `GET /api/v1/replay` (also `/api/replay`)

Returns `data/replay.json`: `meta`, `localities`, `network`, `planned_works`, `days[]` (each with `assessments`, `alerts`, `health`, `complaints`), `audit[]` and `metrics`. Alerts carry `open_since`, which with the locality key forms the alert key used by the workflow endpoints (`bhagirathpura:2025-12-14`).

---

## Analysis (nothing is stored)

### `POST /api/v1/analyze` (also `/api/analyze`)

Request:

```json
{"text": "bhagirath pura me nal se kala badbudar pani", "gps": null}
```

`text`: 3 to 1000 characters. `gps`: optional `[lat, lon]`, used to place the complaint when the text names no locality.

Response:

```json
{
  "category": "contamination",
  "water_related": true,
  "contamination_signal": true,
  "illness": false,
  "severity": 2,
  "locality": "bhagirathpura",
  "locality_source": "text",
  "says_unresolved": false,
  "engine": "offline",
  "locality_name": "Bhagirathpura",
  "locality_name_hi": "भागीरथपुरा",
  "lat": 22.7305,
  "lon": 75.8655,
  "claude_available": false,
  "reply": "✅ शिकायत दर्ज हुई: IMC-LIVE-06491\n📍 भागीरथपुरा · पानी की गुणवत्ता\nजाँच होने तक पानी उबालकर पिएँ।\nआपके इलाके की ऐसी सभी शिकायतें मिलाकर देखी जाती हैं।\nRegistered. Boil drinking water until it is tested. Complaints from your area are looked at together. Ticket IMC-LIVE-06491."
}
```

* `category`: `illness`, `contamination`, `sewer_overflow`, `leakage`, `no_supply`, `low_pressure`, `garbage`, `streetlight` or `other`.
* `severity`: 1 routine, 2 water-quality problem, 3 health risk.
* `locality_source`: `text`, `gps` or `none`.
* `reply`: the WhatsApp acknowledgement the citizen would get (Hindi first, then one English line). The ticket id here is a display id derived from the clock; only `POST /api/v1/complaints` issues stored ids.

### `POST /api/v1/audit` (also `/api/audit`)

Request:

```json
{"complaint": "नल से गंदा पानी आ रहा है", "action_taken": "शिकायत का निराकरण कर दिया गया है।"}
```

Response:

```json
{
  "suspect": true,
  "score": 0.8,
  "reasons": [
    "closure note describes no specific action or test",
    "boilerplate wording: निराकरण",
    "water-quality complaint closed without a water test"
  ],
  "engine": "offline"
}
```

---

## Intake

### `POST /api/v1/complaints`

Request:

```json
{
  "text": "भागीरथपुरा गली 4 में नल से बदबूदार पीला पानी आ रहा है",
  "channel": "whatsapp",
  "phone": "+91 98765 43247",
  "gps": [22.7306, 75.8656]
}
```

* `text`: 3 to 1000 characters.
* `channel`: `whatsapp`, `311`, `181`, `voice` or `web`.
* `phone` (optional): stored only as a salted SHA-256 hash (to link repeat complaints from one household) and a masked form. The number itself is never stored or returned.
* `gps` (optional): `[lat, lon]`, rounded to 3 decimals (about 100 m) before it is stored.

The complaint is parsed (Claude if configured, otherwise offline), checked against complaints from the last 48 hours for duplicates (same phone, or nearly the same text in the same locality), stored, and answered.

Response `201`:

```json
{
  "id": "IMC-LIVE-00001",
  "received_at": "2026-11-30T11:30:06+00:00",
  "channel": "whatsapp",
  "category": "contamination",
  "water_related": true,
  "contamination_signal": true,
  "illness": false,
  "severity": 2,
  "locality": "bhagirathpura",
  "locality_source": "text",
  "says_unresolved": false,
  "engine": "offline",
  "locality_name": "Bhagirathpura",
  "locality_name_hi": "भागीरथपुरा",
  "lat": 22.731,
  "lon": 75.866,
  "phone_masked": "••••••••47",
  "duplicate": false,
  "incident": "INC-LIVE-00001",
  "reply": "✅ शिकायत दर्ज हुई: IMC-LIVE-00001\n📍 भागीरथपुरा · पानी की गुणवत्ता\n..."
}
```

A near-identical second complaint returns `"duplicate": true` and the first complaint's `incident`. `lat`/`lon` are the rounded GPS if given, otherwise the locality centroid (or `null`).

### `GET /api/v1/complaints?limit=50`

`limit`: 1 to 200 (default 50). Newest first. Phone hashes are never returned.

```json
{
  "complaints": [
    {
      "id": "IMC-LIVE-00001",
      "received_at": "2026-11-30T11:30:06+00:00",
      "channel": "whatsapp",
      "text": "भागीरथपुरा गली 4 में नल से बदबूदार पीला पानी आ रहा है",
      "phone_masked": "••••••••47",
      "lat": 22.731,
      "lon": 75.866,
      "locality": "bhagirathpura",
      "category": "contamination",
      "duplicate": false,
      "incident": "INC-LIVE-00001",
      "engine": "offline",
      "parsed": {"category": "contamination", "water_related": true, "contamination_signal": true, "illness": false,
                 "severity": 2, "locality": "bhagirathpura", "locality_source": "text", "says_unresolved": false,
                 "engine": "offline"}
    }
  ]
}
```

---

## Alert workflow

An **alert key** is `{locality_key}:{YYYY-MM-DD}`, the locality and the day the alert episode opened (`open_since` in the replay), for example `bhagirathpura:2025-12-14`. A malformed key or impossible date returns `422`; an unknown locality returns `404`.

### Alert state shape

```json
{
  "key": "bhagirathpura:2025-12-14",
  "status": "investigating",
  "assignee": null,
  "acknowledged_at": "2026-11-30T11:30:06+00:00",
  "resolved_at": null,
  "last_chlorine_mg_l": 0.05,
  "history": [
    {"at": "2026-11-30T11:30:06+00:00", "action": "acknowledge", "by": "AE Zone 3", "note": null, "chlorine_mg_l": null},
    {"at": "2026-11-30T11:30:06+00:00", "action": "field_test", "by": "JE Sharma", "note": "tap at gali 4", "chlorine_mg_l": 0.05}
  ]
}
```

### Status machine

| Action | Allowed from | Moves to | Also |
|---|---|---|---|
| `acknowledge` | `open` | `acknowledged` | sets `acknowledged_at` |
| `assign` | `acknowledged`, `investigating` | `investigating` | `assignee` = `note`, or `by` if no note |
| `field_test` | `acknowledged`, `investigating` | `investigating` | requires `chlorine_mg_l`; sets `last_chlorine_mg_l` |
| `resolve` | `acknowledged`, `investigating` | `resolved` | sets `resolved_at` |
| `false_alarm` | `acknowledged`, `investigating` | `false_alarm` | sets `resolved_at` |
| `reopen` | `resolved`, `false_alarm` | `open` | clears `acknowledged_at` and `resolved_at` |
| `note` | any | unchanged | history only |

Anything else returns `409`.

### `POST /api/v1/alerts/{alert_key}/actions`

Request:

```json
{"action": "field_test", "by": "JE Sharma", "note": "tap at gali 4", "chlorine_mg_l": 0.05}
```

* `action`: one of the actions above.
* `by`: 1 to 60 characters (who did it).
* `note` (optional): up to 500 characters.
* `chlorine_mg_l` (optional, 0 to 10): residual chlorine in mg/L. Required for `field_test` (`422` without it).

Response `200`: the new state (shape above). Invalid transition, `409`:

```json
{"detail": "cannot acknowledge an alert that is investigating: only an open alert can be acknowledged"}
```

```json
{"detail": "cannot resolve an alert that is open: acknowledge the alert first"}
```

### `GET /api/v1/alerts/{alert_key}`

The state of one alert. An alert with no actions is `open` with an empty `history`.

### `GET /api/v1/alerts/state`

Every alert key that has at least one action, mapped to its state:

```json
{"bhagirathpura:2025-12-14": {"key": "bhagirathpura:2025-12-14", "status": "investigating", "...": "..."}}
```

---

## Exports

CSV files are UTF-8 with a byte-order mark, so Excel shows Hindi names correctly, and are sent as attachments (`Content-Disposition: attachment`).

### `GET /api/v1/export/alerts.csv?date=YYYY-MM-DD`

One row per alert episode issued on or before `date` (default: the last day of the replay). Status, assignee and last chlorine reading come from the alert workflow.

```csv
alert_key,locality,locality_hi,opened,closed,current_level,highest_level,risk,households_3d,status,assignee,last_chlorine_mg_l
vijay_nagar:2025-11-27,Vijay Nagar,विजय नगर,2025-11-27,2025-12-01,NORMAL,WATCH,38.5,5,open,,
bhagirathpura:2025-12-14,Bhagirathpura,भागीरथपुरा,2025-12-14,,OUTBREAK_PROBABLE,OUTBREAK_PROBABLE,100.0,89,investigating,,0.05
```

`closed` is the day the locality returned to NORMAL (blank if still open on `date`). `current_level`, `risk` and `households_3d` are as of `date` (or the last day before the episode closed).

### `GET /api/v1/export/closures.csv`

Closures the audit flagged as suspect in the replay.

```csv
id,locality,category,filed,closed,closure_note,reasons,score
IMC-251110-00008,Khajrana,low_pressure,2025-11-10T07:35,2025-11-11T15:35,Water supply is normal in the area. Closed.,"closure note describes no specific action or test; boilerplate wording: closed, is normal",0.65
```

---

## WhatsApp Cloud API webhook

See [DEPLOYMENT.md](DEPLOYMENT.md#whatsapp-cloud-api) for setup.

### `GET /webhooks/whatsapp`

Meta calls this once when you register the webhook:

```
GET /webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=<WHATSAPP_VERIFY_TOKEN>&hub.challenge=1158201444
```

Returns the challenge as `text/plain` (`1158201444`) if the token matches, otherwise `403`.

### `POST /webhooks/whatsapp`

Meta's standard payload:

```json
{
  "object": "whatsapp_business_account",
  "entry": [{
    "id": "WABA_ID",
    "changes": [{
      "field": "messages",
      "value": {
        "messaging_product": "whatsapp",
        "metadata": {"display_phone_number": "15550000000", "phone_number_id": "PHONE_ID"},
        "contacts": [{"profile": {"name": "Resident"}, "wa_id": "919876500011"}],
        "messages": [
          {"from": "919876500011", "id": "wamid.1", "timestamp": "1766000000", "type": "location",
           "location": {"latitude": 22.7306, "longitude": 75.8656}},
          {"from": "919876500011", "id": "wamid.2", "timestamp": "1766000005", "type": "text",
           "text": {"body": "nal se ganda badbudar pani aa raha hai"}}
        ]
      }
    }]
  }]
}
```

* If `WHATSAPP_APP_SECRET` is set, `X-Hub-Signature-256: sha256=<hex HMAC-SHA256 of the raw body>` must match, else `401`.
* Body that is not a JSON object: `400`.
* Valid requests return `200 {"status": "ok"}` immediately; messages are processed in the background.
* `text` messages are filed as complaints with `channel: "whatsapp"` and the sender's number as `phone` (hashed and masked). Text shorter than 3 characters gets a help reply instead.
* `location` messages: if the sender's complaint from the last 2 hours could not be placed, it is placed now and the sender gets the full acknowledgement. Otherwise the location is held for 30 minutes and attached to the sender's next text.
* Other message types (images, audio, reactions) and status callbacks are ignored.
* Retried deliveries with an already-seen message id are skipped.
* The reply is sent through `POST https://graph.facebook.com/v21.0/{WHATSAPP_PHONE_NUMBER_ID}/messages` when `WHATSAPP_TOKEN` and `WHATSAPP_PHONE_NUMBER_ID` are set; otherwise a `whatsapp_dry_run` log line is written instead.

---

## Evaluation and dashboard

* `GET /eval-results.json`: the messy-complaint evaluation (`eval/results.json`); `404` if it has not been generated.
* `GET /` and everything else not matched above: static files from `web/`.
