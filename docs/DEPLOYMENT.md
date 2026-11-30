# Deploying JalPrahari

There are two ways to run it:

* **Server** (FastAPI): the dashboard plus live analysis with Claude, complaint intake, the alert workflow, CSV exports and the WhatsApp webhook. Needs a host that runs a container or Python.
* **Static demo** (GitHub Pages): the dashboard and the replay, with the live analyser running in the browser (Pyodide, offline engine). Alert actions and intake are kept in the visitor's browser (local storage), exports are generated in the page, and there is no Claude or WhatsApp.

## Configuration

All settings are environment variables. Locally they can also go in a `.env` file in the project folder (git-ignored; never commit it).

| Variable | Default | Purpose |
|---|---|---|
| `HOST` | `127.0.0.1` | Bind address (`0.0.0.0` in the container) |
| `PORT` | `8000` | Port |
| `ANTHROPIC_API_KEY` | none | Enables Claude for complaint understanding and closure audits. Without it the offline engine is used. |
| `JALPRAHARI_MODEL` | `claude-opus-5-5` | Claude model |
| `JALPRAHARI_OFFLINE` | unset | `1` forces the offline engine even if a key is present (tests, CI) |
| `JALPRAHARI_DB` | `data/jalprahari.db` | SQLite file for complaints and alert actions (relative paths are from the project folder) |
| `JALPRAHARI_SALT` | development value | Secret salt for phone-number hashing. **Set a long random value in production** (`openssl rand -hex 32`) and keep it stable: changing it breaks linking of repeat complaints. The server logs a warning at startup when it is unset. |
| `JALPRAHARI_RATE_LIMIT` | `30` | `POST` requests per minute per client IP on `analyze`, `audit` and `complaints`; `0` disables |
| `JALPRAHARI_CORS_ORIGINS` | none | Comma-separated origins allowed to call the API from a browser on another domain. Unset: no CORS headers. |
| `JALPRAHARI_TRUST_PROXY` | `0` | `1` takes the client IP from `Fly-Client-IP` / `X-Forwarded-For`. Only enable behind a proxy that sets these headers. |
| `WHATSAPP_VERIFY_TOKEN` | none | Any string you choose; Meta echoes it when you register the webhook |
| `WHATSAPP_APP_SECRET` | none | Meta app secret; when set, webhook signatures are verified |
| `WHATSAPP_TOKEN` | none | Access token for sending replies |
| `WHATSAPP_PHONE_NUMBER_ID` | none | The WhatsApp business phone number id replies are sent from |
| `LOG_LEVEL` | `INFO` | Logging level. Logs are one JSON object per line. |

**Run one server process per database.** The duplicate-merging index and the rate limiter live in memory, and SQLite is a single-writer database. One small machine handles a city zone's complaint volume comfortably; scale up the machine rather than out.

## Local

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements-dev.txt
.venv/bin/python -m jalprahari.server
```

Open http://127.0.0.1:8000 (dashboard) and http://127.0.0.1:8000/docs (API).

Checks:

```bash
.venv/bin/ruff check .
JALPRAHARI_OFFLINE=1 .venv/bin/python -m pytest -q
```

## Docker

```bash
docker build -t jalprahari .
docker run --rm -p 8000:8000 -v jalprahari-data:/data --env-file .env jalprahari
```

Or with Compose (reads `.env` if present, keeps the database in a named volume):

```bash
docker compose up --build
```

The image is `python:3.12-slim`, runs as a non-root user (`app`, uid 10001), bakes in the replay (`data/replay.json`) and the evaluation results, and stores the database at `/data/jalprahari.db`. `/data` is a volume so the database survives container restarts. The container has a `HEALTHCHECK` on `/healthz`. `.env`, `.venv`, databases and the generated `data/sim.json` are excluded from the build context by `.dockerignore`.

## Fly.io

`fly.toml` is set up for app `jalprahari` in Mumbai (`bom`), with a volume for the database and HTTP checks on `/healthz`.

```bash
fly launch --no-deploy --copy-config        # first time; keep the existing fly.toml
fly volumes create jalprahari_data --region bom --size 1
fly secrets set ANTHROPIC_API_KEY=sk-ant-... JALPRAHARI_SALT=$(openssl rand -hex 32)
fly deploy
```

* Secrets are set with `fly secrets set`, never in `fly.toml` or the image.
* The volume is mounted at `/data` (not over the image's `data/` folder, which holds the replay), and `JALPRAHARI_DB=/data/jalprahari.db`.
* `min_machines_running = 1` and a single volume keep it to one machine, as required above.
* `JALPRAHARI_TRUST_PROXY=1` is set so rate limiting uses the real client IP from Fly's proxy.
* After deploying, check `https://jalprahari.fly.dev/readyz`. If `database` is `false`, the volume is not writable by the container user; fix the ownership once with `fly ssh console -C "chown -R 10001:10001 /data"` and check again.
* Logs: `fly logs` (JSON lines: `method`, `path`, `status`, `ms`, `request_id`).

Any other container host (Render, Railway, Cloud Run, an IMC server) works the same way: run the image, mount persistent storage at `/data`, set the secrets as environment variables, and point a health check at `/healthz` (liveness) and `/readyz` (readiness). On hosts that can run several instances, pin it to one.

## GitHub Pages (static demo)

`.github/workflows/pages.yml` runs on every push to `main`: it installs `requirements-dev.txt`, runs `ruff check .`, runs the tests with `JALPRAHARI_OFFLINE=1`, builds `site/` with `python -m jalprahari.build_static`, and publishes it to GitHub Pages. In the repository settings, set **Pages > Source** to **GitHub Actions**.

To build it yourself:

```bash
.venv/bin/python -m jalprahari.build_static   # writes site/
```

`site/` is plain files: the dashboard, `replay.json`, `eval-results.json`, and the Python modules the browser runs through Pyodide (`build_static.PY_FILES`). Any static host can serve it. No API key is ever included.

## WhatsApp Cloud API

JalPrahari uses Meta's WhatsApp Cloud API directly (no third-party provider). You need a Meta developer account and a Meta Business account.

1. **Create an app.** At developers.facebook.com, create an app of type *Business* and add the **WhatsApp** product. Meta gives you a test business number and lets you add up to five recipient numbers for testing.
2. **Collect the ids.** In *WhatsApp > API Setup*, copy the **Phone number ID** (`WHATSAPP_PHONE_NUMBER_ID`) and the temporary access token (`WHATSAPP_TOKEN`; it expires after about a day). In *App settings > Basic*, copy the **App secret** (`WHATSAPP_APP_SECRET`).
3. **Choose a verify token**: any random string (`WHATSAPP_VERIFY_TOKEN`).
4. **Set the secrets** on the server (for Fly: `fly secrets set WHATSAPP_VERIFY_TOKEN=... WHATSAPP_APP_SECRET=... WHATSAPP_TOKEN=... WHATSAPP_PHONE_NUMBER_ID=...`) and deploy. `/api/v1/status` should show `"whatsapp": true`.
5. **Register the webhook.** In *WhatsApp > Configuration*, set the callback URL to `https://<your-host>/webhooks/whatsapp` and the verify token from step 3. Meta calls `GET /webhooks/whatsapp` and expects the challenge back. Then subscribe to the **messages** webhook field.
6. **Test.** From a recipient number you added, send "Bhagirathpura me nal se ganda pani aa raha hai". You should get the Hindi acknowledgement with a ticket id, and the complaint appears in `GET /api/v1/complaints` with channel `whatsapp`. Send a location pin after a complaint with no place name and the complaint is placed.
7. **Go live.** Create a permanent token through a *System user* in Meta Business settings (with `whatsapp_business_messaging` permission) and replace `WHATSAPP_TOKEN`. Add and verify the city's real business number and complete Meta's business verification.

Notes:

* Without `WHATSAPP_TOKEN` and `WHATSAPP_PHONE_NUMBER_ID`, the webhook still files complaints but only logs a `whatsapp_dry_run` line instead of replying. This is useful for a first test.
* Without `WHATSAPP_APP_SECRET`, signatures are not checked. Always set it in production so nobody else can post fake complaints to the webhook.
* Replies are free-form text messages, which WhatsApp only allows within 24 hours of the citizen's last message. That covers acknowledgements. Proactive messages (locality advisories, "was it really fixed?" callbacks days later) need pre-approved message templates; `replies.locality_advisory` has the text to submit as a template.
* The Graph API version is pinned to `v21.0` in `jalprahari/whatsapp.py`. Meta retires old versions on a schedule; update it when Meta deprecates it.
