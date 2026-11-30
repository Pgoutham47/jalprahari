"""API tests with FastAPI's TestClient: temp database, offline engine, no network.

    JALPRAHARI_OFFLINE=1 .venv/bin/python -m pytest -q tests/test_api.py
"""
import hashlib
import hmac
import json
import os

import pytest

os.environ["JALPRAHARI_OFFLINE"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

from jalprahari import replies, server  # noqa: E402
from jalprahari.config import Settings  # noqa: E402

SECRET = "test-app-secret"
VERIFY = "test-verify-token"


@pytest.fixture
def make_client(tmp_path, monkeypatch):
    """Build a fresh app on a temp database; extra env vars override defaults."""
    clients = []

    def _make(**env):
        base = {"JALPRAHARI_DB": str(tmp_path / "test.db"), "JALPRAHARI_SALT": "test-salt",
                "JALPRAHARI_RATE_LIMIT": "1000", "WHATSAPP_VERIFY_TOKEN": VERIFY, "WHATSAPP_APP_SECRET": SECRET,
                # Never send real WhatsApp messages from tests, even if .env has credentials.
                "WHATSAPP_TOKEN": "", "WHATSAPP_PHONE_NUMBER_ID": ""}
        for k, v in {**base, **env}.items():
            monkeypatch.setenv(k, v)
        c = TestClient(server.create_app(Settings.load()))
        c.__enter__()
        clients.append(c)
        return c

    yield _make
    for c in clients:
        c.__exit__(None, None, None)


@pytest.fixture
def client(make_client):
    return make_client()


def test_status_health_ready(client):
    s = client.get("/api/v1/status").json()
    assert s["mode"] == "server" and s["version"] == "1.0.0" and s["claude"] is False
    assert s["features"] == {"intake": True, "alert_actions": True, "exports": True, "whatsapp": True}
    assert client.get("/api/status").json() == {"claude": False, "model": None}
    assert client.get("/healthz").json() == {"status": "ok"}
    r = client.get("/readyz")
    assert r.status_code == 200 and r.json()["checks"] == {"replay": True, "database": True}


def test_security_headers_and_request_id(client):
    r = client.get("/healthz", headers={"X-Request-ID": "abc-123"})
    assert r.headers["X-Request-ID"] == "abc-123"
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "microphone=(self)" in r.headers["Permissions-Policy"]
    assert len(client.get("/healthz").headers["X-Request-ID"]) == 32


def test_analyze_returns_reply(client):
    for path in ("/api/analyze", "/api/v1/analyze"):
        a = client.post(path, json={"text": "bhagirath pura me nal se kala badbudar pani"}).json()
        assert a["category"] == "contamination"
        assert "शिकायत दर्ज हुई: IMC-LIVE-" in a["reply"] and "उबालकर" in a["reply"]
    a = client.post("/api/v1/analyze", json={"text": "nal se ganda pani aa raha hai"}).json()
    assert "लोकेशन" in a["reply"]
    au = client.post("/api/v1/audit", json={"complaint": "नल से गंदा पानी", "action_taken": "निराकरण कर दिया"}).json()
    assert au["suspect"] is True


def test_replies_text():
    p = {"category": "illness", "illness": True, "contamination_signal": True, "water_related": True,
         "says_unresolved": True}
    t = replies.citizen_ack(p, {"name_hi": "भागीरथपुरा"}, "IMC-LIVE-00001")
    assert "108" in t and "बीमारी" in t and "दोबारा" in t
    assert "उबालकर" in replies.locality_advisory("WARNING", {"name_hi": "भागीरथपुरा", "name": "Bhagirathpura"})
    assert "108" in replies.locality_advisory("OUTBREAK_PROBABLE", {"name_hi": "x", "name": "x"})
    assert replies.locality_advisory("WATCH", "x") == ""


def test_intake_stores_masks_and_dedups(client):
    r1 = client.post("/api/v1/complaints", json={
        "text": "भागीरथपुरा गली 4 में नल से बदबूदार पीला पानी आ रहा है", "channel": "whatsapp",
        "phone": "+91 98765 43247", "gps": [22.73051, 75.86552]})
    assert r1.status_code == 201
    a = r1.json()
    assert a["id"].startswith("IMC-LIVE-") and a["locality"] == "bhagirathpura"
    assert a["phone_masked"] == "••••••••47" and a["duplicate"] is False
    assert a["lat"] == 22.731 and "शिकायत दर्ज हुई: " + a["id"] in a["reply"]
    b = client.post("/api/v1/complaints", json={
        "text": "भागीरथपुरा गली 4 में नल से बदबूदार पीला पानी आ रहा है!!", "channel": "311"}).json()
    assert b["id"] != a["id"] and b["duplicate"] is True and b["incident"] == a["incident"]

    listed = client.get("/api/v1/complaints?limit=10").json()["complaints"]
    assert [c["id"] for c in listed] == [b["id"], a["id"]]
    assert all("phone_hash" not in c for c in listed)
    assert listed[1]["phone_masked"] == "••••••••47"
    assert "98765" not in json.dumps(listed)

    # Raw number never reaches the database file.
    db = client.app.state.settings.db_path
    for f in db.parent.glob(db.name + "*"):  # main file plus WAL
        assert b"9876543247" not in f.read_bytes()

    assert client.get("/api/v1/complaints?limit=0").status_code == 422
    assert client.post("/api/v1/complaints", json={"text": "hi", "channel": "web"}).status_code == 422
    assert client.post("/api/v1/complaints", json={"text": "kuch bhi", "channel": "fax"}).status_code == 422


def test_dedup_index_rebuilt_on_restart(make_client):
    c1 = make_client()
    a = c1.post("/api/v1/complaints", json={"text": "Kalani Nagar me pani ka pressure bahut kam hai",
                                            "channel": "web", "phone": "9000000011"}).json()
    c2 = make_client()  # same database, new app instance
    b = c2.post("/api/v1/complaints", json={"text": "kalani nagar pani pressure kam",
                                            "channel": "web", "phone": "9000000011"}).json()
    assert b["duplicate"] is True and b["incident"] == a["incident"]


def test_alert_workflow(client):
    key = "bhagirathpura:2025-12-14"
    assert client.get(f"/api/v1/alerts/{key}").json() == {
        "key": key, "status": "open", "assignee": None, "acknowledged_at": None, "resolved_at": None,
        "last_chlorine_mg_l": None, "history": []}
    r = client.post(f"/api/v1/alerts/{key}/actions", json={"action": "resolve", "by": "AE Zone 3"})
    assert r.status_code == 409 and "acknowledge" in r.json()["detail"]

    def act(**body):
        r = client.post(f"/api/v1/alerts/{key}/actions", json=body)
        assert r.status_code == 200, r.text
        return r.json()

    assert act(action="acknowledge", by="AE Zone 3")["status"] == "acknowledged"
    s = act(action="assign", by="AE Zone 3", note="JE Sharma")
    assert s["status"] == "investigating" and s["assignee"] == "JE Sharma"
    assert client.post(f"/api/v1/alerts/{key}/actions",
                       json={"action": "field_test", "by": "JE Sharma"}).status_code == 422
    s = act(action="field_test", by="JE Sharma", chlorine_mg_l=0.05, note="tap at gali 4")
    assert s["last_chlorine_mg_l"] == 0.05
    assert act(action="note", by="JE Sharma", note="sewer crossing found")["status"] == "investigating"
    s = act(action="resolve", by="AE Zone 3")
    assert s["status"] == "resolved" and s["resolved_at"] and len(s["history"]) == 5
    assert client.post(f"/api/v1/alerts/{key}/actions", json={"action": "acknowledge", "by": "x"}).status_code == 409
    assert act(action="reopen", by="AE Zone 3")["status"] == "open"

    states = client.get("/api/v1/alerts/state").json()
    assert list(states) == [key] and states[key]["history"][0]["action"] == "acknowledge"


def test_bad_alert_keys(client):
    assert client.get("/api/v1/alerts/not-a-key").status_code == 422
    assert client.get("/api/v1/alerts/bhagirathpura:2025-13-40").status_code == 422
    assert client.get("/api/v1/alerts/atlantis:2025-12-14").status_code == 404
    r = client.post("/api/v1/alerts/atlantis:2025-12-14/actions", json={"action": "acknowledge", "by": "x"})
    assert r.status_code == 404
    r = client.post("/api/v1/alerts/bhagirathpura:2025-12-14/actions", json={"action": "explode", "by": "x"})
    assert r.status_code == 422


def test_csv_exports(client):
    client.post("/api/v1/alerts/bhagirathpura:2025-12-14/actions", json={"action": "acknowledge", "by": "AE"})
    r = client.get("/api/v1/export/alerts.csv")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"]
    assert r.content.startswith("﻿".encode())
    lines = r.content.decode("utf-8-sig").splitlines()
    assert lines[0].startswith("alert_key,locality,locality_hi,opened")
    row = next(line for line in lines if line.startswith("bhagirathpura:2025-12-14"))
    assert "acknowledged" in row and "भागीरथपुरा" in row
    early = client.get("/api/v1/export/alerts.csv?date=2025-11-28").content.decode("utf-8-sig").splitlines()
    assert len(early) == 2 and early[1].startswith("vijay_nagar:")
    assert client.get("/api/v1/export/alerts.csv?date=2025-1-1").status_code == 422

    r = client.get("/api/v1/export/closures.csv")
    assert r.content.startswith("﻿".encode())
    lines = r.content.decode("utf-8-sig").splitlines()
    assert lines[0] == "id,locality,category,filed,closed,closure_note,reasons,score" and len(lines) > 10


def test_webhook_verify(client):
    params = {"hub.mode": "subscribe", "hub.verify_token": VERIFY, "hub.challenge": "1158201444"}
    r = client.get("/webhooks/whatsapp", params=params)
    assert r.status_code == 200 and r.text == "1158201444" and r.headers["content-type"].startswith("text/plain")
    assert client.get("/webhooks/whatsapp", params={**params, "hub.verify_token": "wrong"}).status_code == 403
    assert client.get("/webhooks/whatsapp", params={**params, "hub.mode": "unsubscribe"}).status_code == 403


def _meta_payload(*messages):
    value = {"messaging_product": "whatsapp",
             "metadata": {"display_phone_number": "15550000000", "phone_number_id": "PHONE_ID"},
             "contacts": [{"profile": {"name": "Resident"}, "wa_id": "919876500011"}],
             "messages": list(messages)}
    return {"object": "whatsapp_business_account",
            "entry": [{"id": "WABA_ID", "changes": [{"field": "messages", "value": value}]}]}


def _signed_post(client, payload, secret=SECRET):
    raw = json.dumps(payload, ensure_ascii=False).encode()
    sig = "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    return client.post("/webhooks/whatsapp", content=raw,
                       headers={"Content-Type": "application/json", "X-Hub-Signature-256": sig})


def test_webhook_messages(client):
    sender = "919876500011"
    payload = _meta_payload(
        {"from": sender, "id": "wamid.1", "timestamp": "1766000000", "type": "location",
         "location": {"latitude": 22.7306, "longitude": 75.8656}},
        {"from": sender, "id": "wamid.2", "timestamp": "1766000005", "type": "text",
         "text": {"body": "nal se ganda badbudar pani aa raha hai"}},
        {"from": sender, "id": "wamid.3", "timestamp": "1766000006", "type": "image", "image": {"id": "x"}},
    )
    assert _signed_post(client, payload, secret="wrong-secret").status_code == 401
    r = client.post("/webhooks/whatsapp", json=payload)  # no signature header
    assert r.status_code == 401
    assert client.get("/api/v1/complaints").json()["complaints"] == []

    r = _signed_post(client, payload)
    assert r.status_code == 200 and r.json() == {"status": "ok"}
    rows = client.get("/api/v1/complaints").json()["complaints"]
    assert len(rows) == 1
    c = rows[0]
    assert c["channel"] == "whatsapp" and c["locality"] == "bhagirathpura"  # placed by the shared location
    assert c["phone_masked"] == "••••••••11" and c["parsed"]["locality_source"] == "gps"

    # Meta retries: the same message ids are not processed twice.
    _signed_post(client, payload)
    assert len(client.get("/api/v1/complaints").json()["complaints"]) == 1

    # Text first with no place, then the location: the complaint gets placed.
    other = "919876500022"
    _signed_post(client, _meta_payload({"from": other, "id": "wamid.4", "type": "text",
                                        "text": {"body": "nal se ganda pani aa raha hai"}}))
    first = client.get("/api/v1/complaints").json()["complaints"][0]
    assert first["locality"] is None
    _signed_post(client, _meta_payload({"from": other, "id": "wamid.5", "type": "location",
                                        "location": {"latitude": 22.6927, "longitude": 75.8674}}))
    placed = client.get("/api/v1/complaints").json()["complaints"][0]
    assert placed["id"] == first["id"] and placed["locality"] == "bhawarkua"

    # Status callbacks and malformed bodies.
    assert _signed_post(client, {"object": "whatsapp_business_account", "entry": [
        {"changes": [{"value": {"statuses": [{"status": "read"}]}}]}]}).status_code == 200
    raw = b"not json"
    sig = "sha256=" + hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest()
    assert client.post("/webhooks/whatsapp", content=raw, headers={"X-Hub-Signature-256": sig}).status_code == 400


def test_webhook_without_secret_accepts_unsigned(make_client):
    c = make_client(WHATSAPP_APP_SECRET="")
    r = c.post("/webhooks/whatsapp", json=_meta_payload(
        {"from": "919000000033", "id": "wamid.9", "type": "text", "text": {"body": "Kalani Nagar me pani nahi aaya"}}))
    assert r.status_code == 200
    assert c.get("/api/v1/complaints").json()["complaints"][0]["channel"] == "whatsapp"


def test_rate_limit(make_client):
    c = make_client(JALPRAHARI_RATE_LIMIT="3")
    body = {"text": "nal se ganda pani aa raha hai"}
    assert [c.post("/api/v1/analyze", json=body).status_code for _ in range(3)] == [200, 200, 200]
    r = c.post("/api/analyze", json=body)
    assert r.status_code == 429 and int(r.headers["Retry-After"]) >= 1 and "detail" in r.json()
    assert c.get("/healthz").status_code == 200  # GETs are not limited


def test_existing_routes_still_work(client):
    assert client.get("/api/replay").status_code == 200
    r = client.get("/api/v1/replay", headers={"Accept-Encoding": "gzip"})
    assert r.status_code == 200 and r.headers.get("content-encoding") == "gzip"
    assert client.get("/").status_code == 200
    assert client.get("/eval-results.json").status_code in (200, 404)
    assert client.get("/docs").status_code == 200
    assert client.get("/api/does-not-exist").json() == {"detail": "Not Found"}


def test_cors_only_when_configured(make_client):
    hdr = {"Origin": "https://dash.example.org"}
    assert "access-control-allow-origin" not in make_client().get("/healthz", headers=hdr).headers
    c = make_client(JALPRAHARI_CORS_ORIGINS="https://dash.example.org, https://other.example.org")
    assert c.get("/healthz", headers=hdr).headers["access-control-allow-origin"] == "https://dash.example.org"
