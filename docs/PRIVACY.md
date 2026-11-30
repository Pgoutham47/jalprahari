# Privacy and data protection

JalPrahari handles complaints from residents, so it handles personal data. This note describes what the prototype collects, where it goes, and what a deployment should decide. It is a description of the code, not legal advice; the city's legal and IT teams should review it before any real deployment.

## Relevant law

India's **Digital Personal Data Protection Act, 2023** (DPDP Act) governs digital personal data. A deployment by the Indore Municipal Corporation (IMC) would make IMC the *data fiduciary* (it decides why and how the data is processed) and residents the *data principals*. Points that matter here:

* **Lawful basis.** The Act allows processing with consent, or without it for certain "legitimate uses" listed in Section 7, which include some functions of the State. Whether complaint handling and public-health early warning fall under those uses, or need consent at the point of intake, is for IMC's legal team to confirm.
* **Notice.** Residents should be told, in Hindi and English, what is collected and why, for example in the first WhatsApp reply and on the 311 app.
* **Purpose limitation and minimisation.** Collect only what complaint routing and outbreak detection need (the design choices below follow this).
* **Rights.** Residents can ask for access, correction and erasure, and must have a way to raise a grievance. IMC needs a process for these requests.
* **Security and breaches.** Reasonable security safeguards are required, and personal data breaches must be reported to the Data Protection Board and to affected people.
* **Processors.** Services that process data on IMC's behalf (cloud hosting, an AI provider, the WhatsApp platform) need contracts that cover these obligations.

The Act's implementing rules phase in obligations over time; check the current rules when planning a deployment.

## What is collected and stored

The server stores two tables in a SQLite database (`JALPRAHARI_DB`).

**`complaints`**

| Field | What it is |
|---|---|
| `id`, `received_at`, `channel` | Ticket id, time received (UTC), and where it came from (`whatsapp`, `311`, `181`, `voice`, `web`) |
| `text` | The complaint as written or transcribed. It may contain personal details a resident chooses to include (a name, a house number). |
| `phone_hash` | SHA-256 of a secret salt plus the phone number's digits. Used only to tell that two complaints came from the same household. |
| `phone_masked` | `••••••••47`: a fixed-width mask with the last two digits, for officers to recognise a caller on a callback |
| `lat`, `lon` | Shared GPS rounded to 3 decimal places (about 100 m), or the locality centroid |
| `parsed`, `locality`, `category`, `duplicate`, `incident`, `engine` | The classification and the duplicate-merging result |

**`alert_actions`**: who acknowledged, assigned, field-tested, resolved or reopened an alert, when, with an optional note and chlorine reading. These are officers' work records, not residents' data.

### Phone numbers

* The raw phone number is **never written** to the database or the logs. It exists in memory only while a request is processed (for WhatsApp, long enough to send the reply).
* The hash is **pseudonymous, not anonymous.** Indian mobile numbers are a small space (about ten billion), so anyone who has both the database and the salt could recover numbers by trying them all. The salt must therefore be a long random secret kept outside the database (an environment secret), and the database must be protected like personal data. Treat `phone_hash` as personal data under the DPDP Act.
* The API never returns `phone_hash`; list endpoints show only `phone_masked`.

### What is not stored

* Raw phone numbers, names from WhatsApp profiles, message ids beyond a short in-memory list used to skip Meta's retries, audio.
* A location shared on WhatsApp without a complaint is held in memory for up to 30 minutes (keyed by the phone hash) and then discarded.

### Logs

Request logs record method, path, status code, duration and a request id. They do not record query strings (which can carry tokens), request bodies or complaint text. The WhatsApp module logs only the masked number and the reply length.

## Where data goes

### Claude API (Anthropic)

Only when `ANTHROPIC_API_KEY` is set and `JALPRAHARI_OFFLINE` is not:

* **Complaint understanding** sends the complaint text, with the system prompt and the locality gazetteer, to Anthropic's Messages API. GPS coordinates and phone numbers are not sent.
* **Closure audit** sends the complaint text, the officer's action-taken note, and two yes/no context flags.
* Claude returns a category, locality, severity and flags in a fixed JSON schema. If the call fails or the key is absent, the offline engine runs locally and nothing leaves the server.

Anthropic's handling of API data (retention, use for training, location of processing) is set by Anthropic's commercial terms and the plan IMC signs up for; review those terms and record Anthropic as a processor. A deployment that must keep all text on its own infrastructure can run with `JALPRAHARI_OFFLINE=1`, at the cost of the accuracy measured in the README.

### Speech recognition (dashboard demo)

The dashboard's voice input uses the browser's built-in Web Speech API. In Chrome, this sends the audio to Google's speech service for transcription; other browsers have their own implementations. JalPrahari receives only the resulting text. A deployment should use a speech service under the city's control or contract, such as Bhashini, and say so in the notice.

### WhatsApp (Meta)

Messages to the city's WhatsApp number pass through Meta's WhatsApp Business Platform, which processes them under Meta's terms; Meta necessarily knows the sender's number. JalPrahari receives the message through the webhook and sends the reply back through Meta's Graph API.

### Static demo (GitHub Pages)

The hosted demo has no server: the analyser runs in the visitor's browser and nothing typed into it is sent anywhere by JalPrahari (voice input aside, as above). The replay data is simulated.

## Retention (suggested)

The detector needs about five weeks of history (a 28-day baseline plus a 4-day gap and the 3-day window), and duplicate merging needs 48 hours. A reasonable starting policy for IMC to adopt or adjust:

* Complaint text, phone hash and mask: keep for **90 days**, then delete or replace the text with its classification only.
* Aggregated counts (households per locality per day) and alert episodes: keep for trend analysis; they are not personal data once the phone hash and text are gone.
* Alert actions: keep as part of IMC's official work records under its records-retention rules.
* Backups follow the same schedule.

The prototype does not delete anything automatically yet; a scheduled job should run the policy above.

## Security checklist for a deployment

* Set `JALPRAHARI_SALT` to a long random secret and store it, the Anthropic key and the WhatsApp credentials as host secrets.
* Set `WHATSAPP_APP_SECRET` so webhook signatures are verified.
* Serve only over HTTPS (Fly's `force_https` does this).
* Protect the database volume and its backups; restrict who can open the officer endpoints (the prototype has no login yet: put it behind the city's single sign-on or a VPN before real use).
* Keep `JALPRAHARI_CORS_ORIGINS` limited to the city's own dashboard domains.
