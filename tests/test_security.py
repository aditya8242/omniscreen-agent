import os
import tempfile
import pytest
from fastapi.testclient import TestClient
from hub.server import app, require_localhost
from hub.database import init_db
from starlette.requests import Request
from fastapi import HTTPException


@pytest.fixture(autouse=True)
def isolated_db(monkeypatch):
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    monkeypatch.setenv("OMNISCREEN_DB_PATH", path)
    init_db(path)
    yield path
    if os.path.exists(path):
        os.remove(path)


@pytest.fixture
def client(isolated_db):
    return TestClient(app)


def test_security_headers_present(client):
    res = client.get("/api/status")
    assert res.status_code == 200
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
    assert res.headers.get("referrer-policy") == "no-referrer"


def test_cors_blocks_untrusted_origins(client):
    res = client.get("/api/reality", headers={"Origin": "https://evil-site.example"})
    assert res.status_code == 200
    # Untrusted external origins must never receive Access-Control-Allow-Origin
    assert res.headers.get("access-control-allow-origin") is None


def test_require_localhost_blocks_remote_ip():
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/shutdown",
        "headers": [],
        "client": ("10.175.204.222", 54321),
    }
    req = Request(scope)
    with pytest.raises(HTTPException) as exc:
        require_localhost(req)
    assert exc.value.status_code == 403


def test_sync_rejects_negative_or_oversized_payload(client):
    # Negative timestamps rejected
    bad_ts = {
        "device_id": "android_test",
        "device_name": "Test Phone",
        "device_type": "android",
        "sessions": [{"start_ts": -100.0, "end_ts": 50.0, "app_name": "Chrome"}]
    }
    res = client.post("/api/sync", json=bad_ts)
    assert res.status_code == 422

    # Oversized DoS session list (>5000 items) rejected
    dos_payload = {
        "device_id": "android_test",
        "device_name": "Test Phone",
        "device_type": "android",
        "sessions": [{"start_ts": 1000.0 + i, "end_ts": 1001.0 + i, "app_name": "A"} for i in range(5005)]
    }
    res_dos = client.post("/api/sync", json=dos_payload)
    assert res_dos.status_code == 422


def test_favicon_svg_served(client):
    res = client.get("/favicon.svg")
    assert res.status_code == 200
    assert "image/svg+xml" in res.headers.get("content-type", "")
    assert "<svg" in res.text


def test_post_settings_blocks_non_localhost_client(isolated_db):
    remote_client = TestClient(app, client=("192.168.1.42", 54321))

    # GET /api/settings remains safe and read-only
    res_get = remote_client.get("/api/settings")
    assert res_get.status_code == 200
    assert res_get.json()["daily_goal_minutes"] == 480

    # POST /api/settings must reject non-localhost LAN clients with 403
    res_post = remote_client.post(
        "/api/settings",
        json={"daily_goal_minutes": 120, "ssi_alert_threshold": 10.0},
    )
    assert res_post.status_code == 403

    # Verify preferences were not altered
    assert remote_client.get("/api/settings").json()["daily_goal_minutes"] == 480


def test_post_category_override_blocks_non_localhost_client(isolated_db):
    remote_client = TestClient(app, client=("192.168.1.42", 54321))

    res_get = remote_client.get("/api/categories")
    assert res_get.status_code == 200
    assert res_get.json()["overrides"] == {}

    res_post = remote_client.post(
        "/api/categories/override",
        json={"app_name": "YouTube", "category": "Focus"},
    )
    assert res_post.status_code == 403
    assert remote_client.get("/api/categories").json()["overrides"] == {}


def test_post_weekly_report_prefs_blocks_non_localhost_client(isolated_db):
    remote_client = TestClient(app, client=("192.168.1.42", 54321))
    assert remote_client.get("/api/weekly-report").status_code == 200
    res_post = remote_client.post("/api/weekly-report/preferences", json={"enabled": False})
    assert res_post.status_code == 403
    assert remote_client.get("/api/weekly-report").json()["notifications_enabled"] is True


def test_post_tv_and_clear_day_blocks_non_localhost_client(isolated_db):
    remote_client = TestClient(app, client=("192.168.1.42", 54321))
    assert remote_client.post("/api/device/clear-day", json={"device_id": "tv_1", "date": "2026-12-31"}).status_code == 403
    assert remote_client.post("/api/tv/mode", json={"device_id": "tv_1", "tracking_mode": "shared"}).status_code == 403
    assert remote_client.post("/api/tv/watch", json={"device_id": "tv_1", "watching": True}).status_code == 403
