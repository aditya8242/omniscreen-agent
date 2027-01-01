import pytest
import csv
import io
import os
import tempfile
from fastapi.testclient import TestClient
from hub.server import app
from hub.database import init_db

@pytest.fixture(autouse=True)
def isolated_test_db(monkeypatch):
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    monkeypatch.setenv("OMNISCREEN_DB_PATH", path)
    init_db(path)
    yield path
    if os.path.exists(path):
        os.remove(path)

@pytest.fixture
def client(isolated_test_db):
    return TestClient(app)

def test_api_status(client):
    res = client.get("/api/status")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "live"
    assert data["version"] == app.version
    assert "devices_connected" in data
    assert "lan_ip" in data

def test_api_dashboard_and_qr(client):
    # Test Apple Dashboard HTML
    res_dash = client.get("/")
    assert res_dash.status_code == 200
    assert "OmniScreen Reality" in res_dash.text
    assert "Combined Screen Time" in res_dash.text

    # Test Local QR Code generation
    res_qr = client.get("/api/qr")
    assert res_qr.status_code == 200
    assert res_qr.headers["content-type"] == "image/png"
    assert res_qr.content.startswith(b"\x89PNG\r\n\x1a\n")
    assert "no-store" in res_qr.headers.get("cache-control", "")

    # Test Mobile QR Pairing handoff page
    res_pair = client.get("/pair")
    assert res_pair.status_code == 200
    assert "Connected to " in res_pair.text
    assert "omniscreen://pair?host=" in res_pair.text
    assert "&name=" in res_pair.text

def test_dashboard_keyboard_shortcuts_markup(client):
    response = client.get("/")
    assert response.status_code == 200
    html = response.text
    for shortcut in (
        "Previous day (Left Arrow)", "Next day (Right Arrow)",
        "Refresh metrics (R)", "Jump to today (T)",
    ):
        assert f'title="{shortcut}"' in html
    assert 'document.addEventListener("keydown"' in html
    assert 'e.target?.closest?.("input, textarea, select")' in html
    assert 'document.querySelectorAll(".modal-overlay")' in html


def test_api_sync_and_reality(client):
    # Sync PC session
    pc_payload = {
        "device_id": "test_pc_1",
        "device_name": "Workstation",
        "device_type": "pc",
        "sessions": [
            {"start_ts": 1731810000.0, "end_ts": 1731813600.0, "app_name": "VS Code"}
        ]
    }
    res_pc = client.post("/api/sync", json=pc_payload)
    assert res_pc.status_code == 200
    assert res_pc.json()["inserted_sessions"] == 1

    # Sync Android session (partially overlapping)
    android_payload = {
        "device_id": "test_android_1",
        "device_name": "Galaxy S23",
        "device_type": "android",
        "sessions": [
            {"start_ts": 1731811800.0, "end_ts": 1731815400.0, "app_name": "Instagram"}
        ]
    }
    res_android = client.post("/api/sync", json=android_payload)
    assert res_android.status_code == 200
    sync_body = res_android.json()
    assert sync_body["inserted_sessions"] == 1
    assert "pc_name" in sync_body
    assert isinstance(sync_body.get("reality"), dict)
    assert "true_exposure_formatted" in sync_body["reality"]
    assert "devices" in sync_body["reality"]
    assert sync_body["reality"]["settings"]["daily_goal_minutes"] == 480
    assert "focus_score_percent" in sync_body["reality"]

    from datetime import datetime
    date_str = datetime.fromtimestamp(1731810000.0).strftime("%Y-%m-%d")

    # Query reality for this specific date
    res_reality = client.get(f"/api/reality?date={date_str}")
    assert res_reality.status_code == 200
    reality = res_reality.json()
    assert reality["raw_total_seconds"] == 7200.0
    assert reality["true_exposure_seconds"] == 5400.0
    assert reality["second_screening_seconds"] == 1800.0
    assert "ssi_percent" in reality
    assert "ssi_status" in reality
    assert len(reality["devices"]) == 2

    # Verify device list endpoint
    res_devices = client.get("/api/devices")
    assert res_devices.status_code == 200
    assert len(res_devices.json()["devices"]) == 2

    # Test Rename Device (including apostrophe) and verify name stays locked on subsequent sync
    res_rename = client.post("/api/device/rename?device_id=test_pc_1&new_name=Aditya%27s%20Workstation")
    assert res_rename.status_code == 200
    res_dev_after_rename = client.get("/api/devices")
    names = [d["device_name"] for d in res_dev_after_rename.json()["devices"]]
    assert "Aditya's Workstation" in names

    # Re-sync PC with original default name; custom dashboard name must remain preserved
    res_pc_again = client.post("/api/sync", json=pc_payload)
    assert res_pc_again.status_code == 200
    names_after_resync = [d["device_name"] for d in client.get("/api/devices").json()["devices"]]
    assert "Aditya's Workstation" in names_after_resync

    # Test Delete Device
    res_del = client.post("/api/device/delete?device_id=test_android_1")
    assert res_del.status_code == 200
    res_dev_after_del = client.get("/api/devices")
    assert len(res_dev_after_del.json()["devices"]) == 1

    # Deleting already-removed device returns 404
    res_del_missing = client.post("/api/device/delete?device_id=test_android_1")
    assert res_del_missing.status_code == 404

def test_api_manual_tv_validation(client):
    res_bad = client.post("/api/tv/add", json={"device_name": "Living Room", "ip_address": "not-an-ip"})
    assert res_bad.status_code == 400

def test_api_export_csv_and_json(client):
    # Seed sessions via sync
    payload = {
        "device_id": "export_pc_1",
        "device_name": "Developer Machine",
        "device_type": "pc",
        "sessions": [
            {"start_ts": 1731810000.0, "end_ts": 1731813600.0, "app_name": "PyCharm"},
            {"start_ts": 1731814000.0, "end_ts": 1731815800.0, "app_name": "Chrome"}
        ]
    }
    sync_res = client.post("/api/sync", json=payload)
    assert sync_res.status_code == 200

    from datetime import datetime
    date_str = datetime.fromtimestamp(1731810000.0).strftime("%Y-%m-%d")

    # 1. Test CSV Export (default format)
    res_csv = client.get(f"/api/export?start_date={date_str}&end_date={date_str}")
    assert res_csv.status_code == 200
    assert "text/csv" in res_csv.headers["content-type"]
    assert "attachment; filename=" in res_csv.headers.get("content-disposition", "")
    assert res_csv.content.startswith(b"\xef\xbb\xbf")
    assert res_csv.headers["content-type"].lower() == "text/csv; charset=utf-8"
    lines = res_csv.text.lstrip("\ufeff").strip().splitlines()
    assert len(lines) == 3  # Header + 2 rows
    assert lines[0] == "device_id,device_name,device_type,app_name,start_time,end_time,duration_seconds,app_category"
    assert "export_pc_1,Developer Machine,pc,PyCharm" in lines[1]
    assert "3600.0" in lines[1]
    assert "export_pc_1,Developer Machine,pc,Chrome" in lines[2]
    assert "1800.0" in lines[2]
    assert lines[1].endswith(",Focus")
    assert lines[2].endswith(",Other")

    # 2. Test JSON Export
    res_json = client.get(f"/api/export?format=json&start_date={date_str}&end_date={date_str}")
    assert res_json.status_code == 200
    data = res_json.json()
    assert "sessions" in data
    assert data["count"] == 2
    assert len(data["sessions"]) == 2
    s1 = data["sessions"][0]
    assert s1["device_id"] == "export_pc_1"
    assert s1["device_name"] == "Developer Machine"
    assert s1["device_type"] == "pc"
    assert s1["app_name"] == "PyCharm"
    assert s1["duration_seconds"] == 3600.0
    assert "start_time" in s1
    assert "end_time" in s1
    assert s1["app_category"] == "Focus"
    assert data["sessions"][1]["app_category"] == "Other"
    assert "category" in s1

    # 3. Test Export with Out-of-Range Date Filter returns 0 records
    res_empty = client.get("/api/export?format=json&start_date=2020-01-01&end_date=2020-01-02")
    assert res_empty.status_code == 200
    assert res_empty.json()["count"] == 0
    assert res_empty.json()["sessions"] == []

    # 4. Test Invalid Format Validation
    res_invalid = client.get("/api/export?format=unsupported_format")
    assert res_invalid.status_code == 422
    res_ov = client.post("/api/categories/override", json={"app_name": "Chrome", "category": "Focus"})
    assert res_ov.status_code == 200
    res_csv_ov = client.get(f"/api/export?format=csv&start_date={date_str}&end_date={date_str}")
    lines_ov = res_csv_ov.text.strip().splitlines()
    assert lines_ov[2].endswith(",Focus")
    res_json_ov = client.get(f"/api/export?format=json&start_date={date_str}&end_date={date_str}")
    assert res_json_ov.json()["sessions"][1]["app_category"] == "Focus"
    client.post("/api/categories/override", json={"app_name": "Chrome", "category": "Auto"})


def test_api_export_category_filter(client):
    base_ts = 1732000000.0
    assert client.post("/api/sync", json={
        "device_id": "work",
        "device_name": "=Work",
        "device_type": "pc",
        "sessions": [
            {"start_ts": base_ts, "end_ts": base_ts + 60, "app_name": "PyCharm"},
            {"start_ts": base_ts + 60, "end_ts": base_ts + 120, "app_name": "Chrome"},
        ],
    }).status_code == 200
    assert client.post("/api/categories/override", json={
        "app_name": "Chrome", "category": "Leisure",
    }).status_code == 200

    result = client.get("/api/export", params={"format": "csv", "category": " FoCuS ", "device_id": "work"})
    assert result.status_code == 200
    assert result.headers["content-disposition"] == 'attachment; filename="omniscreen_sessions_all_to_all_work_focus.csv"'
    assert result.content.startswith(b"\xef\xbb\xbf")
    rows = list(csv.DictReader(io.StringIO(result.content.decode("utf-8-sig"))))
    assert [(row["app_name"], row["app_category"]) for row in rows] == [("PyCharm", "Focus")]
    assert rows[0]["device_name"] == "'=Work"

    result = client.get("/api/export?format=json&category=lEiSuRe")
    assert result.status_code == 200
    data = result.json()
    assert data["category"] == "Leisure"
    assert data["count"] == 1
    assert [(s["app_name"], s["app_category"]) for s in data["sessions"]] == [("Chrome", "Leisure")]
    assert data["sessions"][0]["device_name"] == "=Work"


@pytest.mark.parametrize("fmt,category", [("csv", "unknown"), ("json", " ")])
def test_api_export_invalid_category(client, fmt, category):
    response = client.get("/api/export", params={"format": fmt, "category": category})
    assert response.status_code == 400
    assert "Invalid category" in response.json()["detail"]


def test_api_export_device_id_filter_and_date_validation(client):
    from datetime import datetime

    base_ts = 1732000000.0
    date_str = datetime.fromtimestamp(base_ts).strftime("%Y-%m-%d")

    assert client.post(
        "/api/sync",
        json={
            "device_id": "export_pc_a",
            "device_name": "Work PC",
            "device_type": "pc",
            "sessions": [
                {"start_ts": base_ts, "end_ts": base_ts + 1800.0, "app_name": "PyCharm"},
            ],
        },
    ).status_code == 200
    assert client.post(
        "/api/sync",
        json={
            "device_id": "export_phone_b",
            "device_name": "Pixel Phone",
            "device_type": "android",
            "sessions": [
                {"start_ts": base_ts + 600.0, "end_ts": base_ts + 1200.0, "app_name": "WhatsApp"},
            ],
        },
    ).status_code == 200

    # CSV filtered by device_id returns only that device and appends a sanitized suffix
    res_csv = client.get(
        f"/api/export?format=csv&start_date={date_str}&end_date={date_str}&device_id=export_pc_a"
    )
    assert res_csv.status_code == 200
    assert (
        res_csv.headers.get("content-disposition")
        == f'attachment; filename="omniscreen_sessions_{date_str}_to_{date_str}_export_pc_a.csv"'
    )
    csv_lines = res_csv.text.lstrip("\ufeff").strip().splitlines()
    assert len(csv_lines) == 2
    assert "export_pc_a,Work PC,pc,PyCharm" in csv_lines[1]
    assert "export_phone_b" not in res_csv.text

    # JSON filtered by device_id returns only that device
    res_json = client.get(
        f"/api/export?format=json&start_date={date_str}&end_date={date_str}&device_id=export_phone_b"
    )
    assert res_json.status_code == 200
    data = res_json.json()
    assert data["count"] == 1
    assert data["device_id"] == "export_phone_b"
    assert [s["device_id"] for s in data["sessions"]] == ["export_phone_b"]
    assert data["sessions"][0]["app_name"] == "WhatsApp"

    # Omitting device_id preserves existing filenames and JSON response structure
    res_default_csv = client.get(f"/api/export?format=csv&start_date={date_str}&end_date={date_str}")
    assert res_default_csv.status_code == 200
    assert (
        res_default_csv.headers.get("content-disposition")
        == f'attachment; filename="omniscreen_sessions_{date_str}_to_{date_str}.csv"'
    )
    assert len(res_default_csv.text.lstrip("\ufeff").strip().splitlines()) == 3

    res_default_json = client.get(f"/api/export?format=json&start_date={date_str}&end_date={date_str}")
    assert res_default_json.status_code == 200
    default_data = res_default_json.json()
    assert set(default_data.keys()) == {"sessions", "count", "start_date", "end_date"}
    assert default_data["count"] == 2

    # Special characters in device_id are sanitized in Content-Disposition filename
    res_sanitized = client.get(
        f"/api/export?format=csv&start_date={date_str}&end_date={date_str}&device_id=bad%2Fdev%22name%3Bx"
    )
    assert res_sanitized.status_code == 200
    assert (
        res_sanitized.headers.get("content-disposition")
        == f'attachment; filename="omniscreen_sessions_{date_str}_to_{date_str}_bad_dev_name_x.csv"'
    )

    # Inverted date range returns HTTP 400 for both CSV and JSON
    for fmt in ("csv", "json"):
        res_bad_range = client.get(
            f"/api/export?format={fmt}&start_date=2025-02-10&end_date=2025-02-01"
        )
        assert res_bad_range.status_code == 400
        assert res_bad_range.json()["detail"] == "start_date cannot be after end_date"

    # Empty device_id query parameter is rejected by Query(min_length=1)
    res_empty_device = client.get("/api/export?format=json&device_id=")
    assert res_empty_device.status_code == 422


def test_api_export_csv_bom_and_formula_sanitization(client):
    """CSV exports are BOM-prefixed, Excel-safe, and preserve unicode; JSON stays raw."""
    from datetime import datetime

    base_ts = 1731810000.0
    dangerous_device_name = '=HYPERLINK("http://example.invalid")'
    sessions = [
        {"start_ts": base_ts, "end_ts": base_ts + 60.0, "app_name": "Café — 音楽"},
        {"start_ts": base_ts + 120.0, "end_ts": base_ts + 180.0, "app_name": "=SUM(A1:A2)"},
        {"start_ts": base_ts + 240.0, "end_ts": base_ts + 300.0, "app_name": "+1+1"},
        {"start_ts": base_ts + 360.0, "end_ts": base_ts + 420.0, "app_name": "-1+1"},
        {"start_ts": base_ts + 480.0, "end_ts": base_ts + 540.0, "app_name": "@SUM(1,1)"},
    ]
    sync_res = client.post(
        "/api/sync",
        json={
            "device_id": "csv_safety_device",
            "device_name": dangerous_device_name,
            "device_type": "pc",
            "sessions": sessions,
        },
    )
    assert sync_res.status_code == 200
    date_str = datetime.fromtimestamp(base_ts).strftime("%Y-%m-%d")

    res_csv = client.get(f"/api/export?format=csv&start_date={date_str}&end_date={date_str}")
    assert res_csv.status_code == 200
    assert res_csv.headers["content-type"].lower() == "text/csv; charset=utf-8"
    assert res_csv.content.startswith(b"\xef\xbb\xbf")

    rows = list(csv.reader(io.StringIO(res_csv.content.decode("utf-8-sig"))))
    assert len(rows) == 1 + len(sessions)
    assert rows[0] == [
        "device_id",
        "device_name",
        "device_type",
        "app_name",
        "start_time",
        "end_time",
        "duration_seconds",
        "app_category",
    ]
    assert [row[3] for row in rows[1:]] == [
        "Café — 音楽",
        "'=SUM(A1:A2)",
        "'+1+1",
        "'-1+1",
        "'@SUM(1,1)",
    ]
    assert all(row[1] == "'" + dangerous_device_name for row in rows[1:])
    for row in rows[1:]:
        for cell in row:
            assert not cell.startswith(("=", "+", "-", "@", "\t", "\r"))

    res_json = client.get(f"/api/export?format=json&start_date={date_str}&end_date={date_str}")
    assert res_json.status_code == 200
    json_sessions = {s["app_name"]: s for s in res_json.json()["sessions"]}
    assert json_sessions["=SUM(A1:A2)"]["device_name"] == dangerous_device_name
    assert json_sessions["Café — 音楽"]["device_name"] == dangerous_device_name


def test_api_reality_card_export_components(client):
    """Verify that the dashboard serves the Daily Reality Card HTML5 canvas and export actions."""
    res = client.get("/")
    assert res.status_code == 200
    html = res.text

    # 1. Action Triggers
    assert "openRealityCardModal()" in html
    assert "Share Card" in html
    assert "Reality Card" in html

    # 2. Modal Structure
    assert 'id="realityCardModal"' in html
    assert 'id="realityCardCanvas"' in html
    assert 'width="1200"' in html
    assert 'height="675"' in html

    # 3. Client-Side Export Logic
    assert "renderRealityCardCanvas" in html
    assert "downloadRealityCardImage" in html
    assert "copyRealityCardImage" in html
    assert "OmniScreen-Reality-Card-" in html


def test_dashboard_export_filter_ui(client):
    """Verify dashboard export modal offers date, category, and format filters."""
    res = client.get("/")
    assert res.status_code == 200
    html = res.text

    assert 'id="exportModal"' in html
    assert 'id="btnExportDownload" class="modal-btn modal-btn-primary" href="/api/export?format=csv"' in html
    assert "openExportModal('csv')" in html
    assert "openExportModal('json')" in html
    assert "function buildExportUrl()" in html
    assert "function selectExportPill(group, value)" in html
    assert "closeExportModal();" in html

    for marker in (
        'data-export-date="all"', 'data-export-date="day"',
        'data-export-category=""', 'data-export-category="Focus"',
        'data-export-category="Leisure"', 'data-export-category="Other"',
        'data-export-format="csv"', 'data-export-format="json"',
        'params.set("start_date", selectedDate)',
        'params.set("end_date", selectedDate)',
        'params.set("category", category)',
    ):
        assert marker in html

    assert client.get("/api/export?format=csv").status_code == 200
    assert client.get("/api/export?format=json").status_code == 200
    assert client.get(
        "/api/export?format=json&start_date=2026-12-28&end_date=2026-12-28&category=Focus"
    ).json()["count"] == 0


def test_api_history_and_date_navigation_components(client):
    """Verify multi-day /api/history aggregation, delta calculation, validation, and UI widgets."""
    from datetime import datetime, timedelta

    day1_dt = datetime(2026, 11, 18, 10, 0, 0)
    day2_dt = day1_dt + timedelta(days=1)

    day1_start = day1_dt.timestamp()
    day2_start = day2_dt.timestamp()

    # Day 1: PC 2 hours + Android 1 hour overlapping = 2h true exposure, 1h overlap
    assert client.post("/api/sync", json={
        "device_id": "hist_pc",
        "device_name": "Workstation",
        "device_type": "pc",
        "sessions": [
            {"start_ts": day1_start, "end_ts": day1_start + 7200.0, "app_name": "VS Code"},
            {"start_ts": day2_start, "end_ts": day2_start + 3600.0, "app_name": "VS Code"},
        ]
    }).status_code == 200

    assert client.post("/api/sync", json={
        "device_id": "hist_phone",
        "device_name": "Pixel",
        "device_type": "android",
        "sessions": [
            {"start_ts": day1_start, "end_ts": day1_start + 3600.0, "app_name": "YouTube"},
        ]
    }).status_code == 200

    end_date_str = day2_dt.strftime("%Y-%m-%d")
    res = client.get(f"/api/history?days=7&end_date={end_date_str}")
    assert res.status_code == 200
    body = res.json()

    assert body["days"] == 7
    assert body["end_date"] == end_date_str
    assert len(body["history"]) == 7
    assert body["active_day_count"] == 2
    assert body["average_true_exposure_seconds"] == 5400.0
    assert body["delta_percent"] == -50.0  # Day 2 (3600s) vs Day 1 (7200s)

    day1_entry = body["history"][-2]
    day2_entry = body["history"][-1]
    assert day1_entry["date"] == day1_dt.strftime("%Y-%m-%d")
    assert day1_entry["true_exposure_seconds"] == 7200.0
    assert day1_entry["second_screening_seconds"] == 3600.0
    assert day2_entry["date"] == end_date_str
    assert day2_entry["true_exposure_seconds"] == 3600.0
    assert day2_entry["second_screening_seconds"] == 0.0

    # Validation checks: out-of-range days and impossible calendar date
    assert client.get("/api/history?days=0").status_code == 422
    assert client.get("/api/history?days=31").status_code == 422
    assert client.get("/api/history?end_date=2026-02-31").status_code == 400
    assert client.get("/api/reality?date=2026-02-31").status_code == 400

    # Dashboard HTML contains Date Switcher & 7-Day Trend elements
    dash_html = client.get("/").text
    assert 'id="dateNavBar"' in dash_html
    assert 'id="historyTrendCard"' in dash_html
    assert 'id="historyChartBars"' in dash_html
    assert "loadHistoryTrend" in dash_html


def test_api_history_csv_matches_daily_json_without_raw_sessions(client):
    """CSV is a projection of the same daily union metrics, not raw sessions."""
    from datetime import datetime, timedelta

    day1 = datetime(2026, 11, 18, 10, 0)
    day2 = day1 + timedelta(days=1)
    for device, kind, sessions in (
        ("hist_csv_pc", "pc", [
            {"start_ts": day1.timestamp(), "end_ts": day1.timestamp() + 7200, "app_name": "Private PC App"},
            {"start_ts": day2.timestamp(), "end_ts": day2.timestamp() + 3600, "app_name": "Private PC App"},
        ]),
        ("hist_csv_phone", "android", [
            {"start_ts": day1.timestamp(), "end_ts": day1.timestamp() + 3600, "app_name": "Private Phone App"},
        ]),
    ):
        assert client.post("/api/sync", json={
            "device_id": device, "device_name": "Synthetic " + device,
            "device_type": kind, "sessions": sessions,
        }).status_code == 200

    end_date = day2.strftime("%Y-%m-%d")
    params = {"days": 3, "end_date": end_date}
    original = client.get("/api/history", params=params)
    explicit = client.get("/api/history", params={**params, "format": "json"})
    assert original.status_code == explicit.status_code == 200
    assert explicit.json() == original.json()

    response = client.get("/api/history", params={**params, "format": "csv"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["content-disposition"] == (
        'attachment; filename="omniscreen_history_2026-11-17_to_2026-11-19.csv"'
    )
    assert response.content.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" in response.content
    reader = csv.DictReader(io.StringIO(response.content.decode("utf-8-sig")))
    assert reader.fieldnames == [
        "date", "weekday", "true_exposure_seconds", "true_exposure_formatted",
        "raw_total_seconds", "second_screening_seconds", "ssi_percent",
        "focus_score_percent", "device_count",
    ]
    rows = list(reader)
    assert len(rows) == 3
    assert rows == [
        {field: str(day[field]) for field in reader.fieldnames}
        for day in original.json()["history"]
    ]
    assert [float(row["true_exposure_seconds"]) for row in rows] == [0, 7200, 3600]
    assert [float(row["raw_total_seconds"]) for row in rows] == [0, 10800, 3600]
    assert [float(row["second_screening_seconds"]) for row in rows] == [0, 3600, 0]
    assert [int(row["device_count"]) for row in rows] == [0, 2, 1]
    assert "Private PC App" not in response.text
    assert "hist_csv_phone" not in response.text


@pytest.mark.parametrize("days", [1, 30])
def test_api_history_csv_empty_days_and_window_limits(client, days):
    from datetime import datetime, timedelta

    end = "2026-11-19"
    response = client.get("/api/history", params={
        "days": days, "end_date": end, "format": "csv",
    })
    assert response.status_code == 200
    rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
    assert len(rows) == days
    assert rows[-1]["date"] == end
    assert rows[0]["date"] == (
        datetime.strptime(end, "%Y-%m-%d") - timedelta(days=days - 1)
    ).strftime("%Y-%m-%d")
    assert all(float(row["true_exposure_seconds"]) == 0 for row in rows)
    assert all(int(row["device_count"]) == 0 for row in rows)


@pytest.mark.parametrize("params,status", [
    ({"format": "xml"}, 422),
    ({"format": "csv", "days": 0}, 422),
    ({"format": "csv", "days": 31}, 422),
    ({"format": "csv", "end_date": "2026-02-31"}, 400),
    ({"format": "csv", "end_date": "not-a-date"}, 422),
])
def test_api_history_csv_invalid_requests(client, params, status):
    assert client.get("/api/history", params=params).status_code == status


def test_api_overlap_timeline_payload_and_ui(client):
    """Verify /api/reality returns structured 24h timeline swimlanes and dashboard renders them."""
    from datetime import datetime
    base_dt = datetime(2026, 12, 4, 10, 0, 0)
    t0 = base_dt.timestamp()

    assert client.post("/api/sync", json={
        "device_id": "tl_pc",
        "device_name": "Desktop",
        "device_type": "pc",
        "sessions": [{"start_ts": t0, "end_ts": t0 + 3600.0, "app_name": "VS Code"}],
    }).status_code == 200

    assert client.post("/api/sync", json={
        "device_id": "tl_phone",
        "device_name": "Phone",
        "device_type": "android",
        "sessions": [{"start_ts": t0 + 1800.0, "end_ts": t0 + 5400.0, "app_name": "WhatsApp"}],
    }).status_code == 200

    date_str = base_dt.strftime("%Y-%m-%d")
    res = client.get(f"/api/reality?date={date_str}")
    assert res.status_code == 200
    tl = res.json()["timeline"]
    assert len(tl["pc"]) == 1
    assert len(tl["mobile"]) == 1
    assert tl["tv"] == []
    assert len(tl["overlap"]) == 1
    assert tl["overlap"][0]["duration_seconds"] == 1800.0

    dash_html = client.get("/").text
    assert 'id="timelineCard"' in dash_html
    assert 'id="timelineLanes"' in dash_html
    assert "renderTimeline" in dash_html


def test_api_settings_read_update_and_validation(client):
    # 1. Default settings returned before any updates
    res_default = client.get("/api/settings")
    assert res_default.status_code == 200
    assert res_default.json() == {
        "daily_goal_minutes": 480,
        "ssi_alert_threshold": 25.0,
        "idle_timeout_minutes": 3,
        "leisure_alert_minutes": 0,
    }

    # 2. Full update persists across subsequent GET
    res_update = client.post(
        "/api/settings",
        json={"daily_goal_minutes": 360, "ssi_alert_threshold": 20.0, "idle_timeout_minutes": 5},
    )
    assert res_update.status_code == 200
    update_body = res_update.json()
    assert update_body["status"] == "ok"
    assert update_body["settings"] == {
        "daily_goal_minutes": 360,
        "ssi_alert_threshold": 20.0,
        "idle_timeout_minutes": 5,
        "leisure_alert_minutes": 0,
    }

    res_persisted = client.get("/api/settings")
    assert res_persisted.status_code == 200
    assert res_persisted.json() == {
        "daily_goal_minutes": 360,
        "ssi_alert_threshold": 20.0,
        "idle_timeout_minutes": 5,
        "leisure_alert_minutes": 0,
    }

    # 3. Partial update preserves untouched preference keys
    res_partial = client.post("/api/settings", json={"daily_goal_minutes": 600})
    assert res_partial.status_code == 200
    assert client.get("/api/settings").json() == {
        "daily_goal_minutes": 600,
        "ssi_alert_threshold": 20.0,
        "idle_timeout_minutes": 5,
        "leisure_alert_minutes": 0,
    }

    # 4. Boundary values (min/max) accepted
    assert client.post(
        "/api/settings",
        json={"daily_goal_minutes": 30, "ssi_alert_threshold": 0.0, "idle_timeout_minutes": 1},
    ).status_code == 200
    assert client.post(
        "/api/settings",
        json={"daily_goal_minutes": 1440, "ssi_alert_threshold": 100.0, "idle_timeout_minutes": 60},
    ).status_code == 200

    # 5. Out-of-bounds and invalid types return 422 and do not overwrite saved values
    assert client.post("/api/settings", json={"daily_goal_minutes": 29}).status_code == 422
    assert client.post("/api/settings", json={"daily_goal_minutes": 1441}).status_code == 422
    assert client.post("/api/settings", json={"daily_goal_minutes": "eight hours"}).status_code == 422
    assert client.post("/api/settings", json={"ssi_alert_threshold": -0.5}).status_code == 422
    assert client.post("/api/settings", json={"ssi_alert_threshold": 101.0}).status_code == 422
    assert client.post("/api/settings", json={"idle_timeout_minutes": 0}).status_code == 422
    assert client.post("/api/settings", json={"idle_timeout_minutes": 61}).status_code == 422
    assert client.post("/api/settings", json={"idle_timeout_minutes": "three"}).status_code == 422

    assert client.get("/api/settings").json() == {
        "daily_goal_minutes": 1440,
        "ssi_alert_threshold": 100.0,
        "idle_timeout_minutes": 60,
        "leisure_alert_minutes": 0,
    }


def test_api_settings_applied_to_reality_and_dashboard(client):
    from hub.database import get_day_boundaries

    day_start, _, date_str = get_day_boundaries(None)
    # Sync overlapping PC + Phone sessions yielding SSI = 33.3%
    assert client.post(
        "/api/sync",
        json={
            "device_id": "pc-settings-test",
            "device_name": "Desk PC",
            "device_type": "pc",
            "sessions": [
                {"start_ts": day_start + 3600, "end_ts": day_start + 7200, "app_name": "Code"},
            ],
        },
    ).status_code == 200
    assert client.post(
        "/api/sync",
        json={
            "device_id": "mob-settings-test",
            "device_name": "Phone",
            "device_type": "android",
            "sessions": [
                {"start_ts": day_start + 5400, "end_ts": day_start + 9000, "app_name": "Chat"},
            ],
        },
    ).status_code == 200

    # Default threshold (25.0%) marks 33.3% as High Overlap
    res_default = client.get(f"/api/reality?date={date_str}").json()
    assert res_default["settings"] == {"daily_goal_minutes": 480, "ssi_alert_threshold": 25.0, "idle_timeout_minutes": 3, "leisure_alert_minutes": 0}
    assert res_default["ssi_status"] == "High Overlap"

    # Raising SSI threshold to 45.0% and setting custom goal propagates to /api/reality & /api/history
    assert client.post(
        "/api/settings",
        json={"daily_goal_minutes": 360, "ssi_alert_threshold": 45.0},
    ).status_code == 200

    res_updated = client.get(f"/api/reality?date={date_str}").json()
    assert res_updated["settings"] == {"daily_goal_minutes": 360, "ssi_alert_threshold": 45.0, "idle_timeout_minutes": 3, "leisure_alert_minutes": 0}
    assert res_updated["ssi_status"] == "Some Overlap"

    hist_days = client.get(f"/api/history?days=1&end_date={date_str}").json()["history"]
    assert hist_days[0]["ssi_status"] == "Some Overlap"

    dash_html = client.get("/").text
    assert 'id="settingsModal"' in dash_html
    assert 'id="inputIdleTimeout"' in dash_html
    assert 'id="idlePresetPills"' in dash_html
    assert 'id="heroGoalPill"' in dash_html
    assert "saveSettingsModal" in dash_html
    assert "openSettingsModal" in dash_html


def test_api_categories_override_focus_score_and_ui(client):
    from hub.database import get_day_boundaries

    day_start, _, date_str = get_day_boundaries(None)
    assert client.post(
        "/api/sync",
        json={
            "device_id": "pc-cat-test",
            "device_name": "Work PC",
            "device_type": "pc",
            "sessions": [
                {"start_ts": day_start + 3600, "end_ts": day_start + 5400, "app_name": "VS Code"},
                {"start_ts": day_start + 5400, "end_ts": day_start + 7200, "app_name": "YouTube"},
            ],
        },
    ).status_code == 200

    # 1800s Focus (VS Code) + 1800s Leisure (YouTube) -> 50.0% Focus
    reality = client.get(f"/api/reality?date={date_str}").json()
    assert reality["focus_score_percent"] == 50.0
    assert len(reality["categories"]) == 4

    # Reclassify YouTube -> Focus (e.g. coding tutorials) -> 100.0% Focus
    res_override = client.post(
        "/api/categories/override",
        json={"app_name": "YouTube", "category": "Focus"},
    )
    assert res_override.status_code == 200
    assert res_override.json()["is_overridden"] is True

    reality_after = client.get(f"/api/reality?date={date_str}").json()
    assert reality_after["focus_score_percent"] == 100.0

    # History endpoint also reflects updated Focus Score
    hist_day = client.get(f"/api/history?days=1&end_date={date_str}").json()["history"][0]
    assert hist_day["focus_score_percent"] == 100.0

    # Reset back to Auto restores Leisure -> 50.0% Focus
    res_auto = client.post(
        "/api/categories/override",
        json={"app_name": "YouTube", "category": "Auto"},
    )
    assert res_auto.status_code == 200
    assert res_auto.json()["category"] == "Leisure"
    assert client.get(f"/api/reality?date={date_str}").json()["focus_score_percent"] == 50.0

    # Invalid inputs rejected cleanly with 422
    assert client.post("/api/categories/override", json={"app_name": "YouTube", "category": "Games"}).status_code == 422
    assert client.post("/api/categories/override", json={"app_name": "   ", "category": "Focus"}).status_code == 422

    dash_html = client.get("/").text
    assert 'id="focusCard"' in dash_html
    assert 'id="focusScoreBadge"' in dash_html
    assert 'id="categoryModal"' in dash_html
    assert "submitCategoryOverride" in dash_html


def test_api_apps_rejects_invalid_filters(client):
    for limit in (0, 201):
        assert client.get("/api/apps", params={"limit": limit}).status_code == 422
    response = client.get("/api/apps?category=unknown")
    assert response.status_code == 400
    assert "category" in response.json()["detail"].lower()


def test_api_apps_leaderboard_and_dashboard_ui(client):
    from hub.database import get_day_boundaries

    day_start, _, date_str = get_day_boundaries(None)
    assert client.post(
        "/api/sync",
        json={
            "device_id": "pc-lb",
            "device_name": "Desktop",
            "device_type": "pc",
            "sessions": [
                {"start_ts": day_start + 1000, "end_ts": day_start + 2800, "app_name": "VS Code"},
                {"start_ts": day_start + 3000, "end_ts": day_start + 4200, "app_name": "YouTube"},
            ],
        },
    ).status_code == 200
    assert client.post(
        "/api/sync",
        json={
            "device_id": "mob-lb",
            "device_name": "Phone",
            "device_type": "android",
            "sessions": [
                {"start_ts": day_start + 5000, "end_ts": day_start + 7400, "app_name": "YouTube"},
            ],
        },
    ).status_code == 200

    res_all = client.get(f"/api/apps?date={date_str}")
    assert res_all.status_code == 200
    body = res_all.json()
    assert body["date"] == date_str
    assert body["device_id"] is None
    assert body["app_count"] == 2
    assert body["total_seconds"] == 5400.0
    assert [a["app_name"] for a in body["apps"]] == ["YouTube", "VS Code"]
    assert body["apps"][0]["seconds"] == 3600.0
    assert body["apps"][0]["share_percent"] == 66.7
    assert body["apps"][0]["category"] == "Leisure"
    assert [d["device_name"] for d in body["apps"][0]["devices"]] == ["Phone", "Desktop"]

    top = client.get(f"/api/apps?date={date_str}&limit=1")
    assert top.status_code == 200
    assert top.json()["apps"] == body["apps"][:1]
    focus = client.get(f"/api/apps?date={date_str}&category=focus&limit=1")
    assert focus.status_code == 200
    assert focus.json()["apps"] == [dict(body["apps"][1], rank=1)]

    # Override reflects in /api/apps
    assert client.post("/api/categories/override", json={"app_name": "YouTube", "category": "Focus"}).status_code == 200
    res_filtered = client.get(f"/api/apps?date={date_str}&device_id=mob-lb")
    assert res_filtered.status_code == 200
    fbody = res_filtered.json()
    assert fbody["app_count"] == 1
    assert fbody["apps"][0]["app_name"] == "YouTube"
    assert fbody["apps"][0]["category"] == "Focus"
    assert fbody["apps"][0]["is_overridden"] is True
    assert fbody["apps"][0]["share_percent"] == 100.0
    assert len(fbody["devices"]) == 2

    # Invalid date returns 422
    assert client.get("/api/apps?date=not-a-date").status_code == 422

    # Dashboard includes App Leaderboard card and handlers
    dash_html = client.get("/").text
    assert 'id="appLeaderboardCard"' in dash_html
    assert 'id="leaderboardSearchInput"' in dash_html
    assert 'id="leaderboardDeviceFilter"' in dash_html
    assert 'class="leaderboard-device-pills"' in dash_html
    assert "<select id=\"leaderboardDeviceFilter\"" not in dash_html
    assert 'id="leaderboardToggleBtn"' in dash_html
    assert "loadAppLeaderboard" in dash_html
    assert "initFluidScroll" in dash_html


def test_api_weekly_report_and_preferences(client):
    from datetime import datetime, timedelta

    # Sunday reference date -> Dec 21..27 vs Dec 14..20
    prev_ts = datetime(2026, 12, 16, 14, 0, 0).timestamp()
    curr_ts = datetime(2026, 12, 23, 14, 0, 0).timestamp()

    client.post(
        "/api/sync",
        json={
            "device_id": "pc-wk",
            "device_name": "Workstation",
            "device_type": "pc",
            "sessions": [
                {"start_ts": prev_ts, "end_ts": prev_ts + 3600, "app_name": "VS Code"},
                {"start_ts": curr_ts, "end_ts": curr_ts + 1800, "app_name": "VS Code"},
            ],
        },
    )

    res = client.get("/api/weekly-report?date=2026-12-27")
    assert res.status_code == 200
    body = res.json()
    assert body["week_key"] == "2026-W52"
    assert body["direction"] == "less"
    assert body["delta_minutes"] == -30
    assert body["notification_body"] == "You've used your screens 30 minutes less than last week"
    assert body["notifications_enabled"] is True

    pref_res = client.post("/api/weekly-report/preferences", json={"enabled": False})
    assert pref_res.status_code == 200
    assert pref_res.json()["notifications_enabled"] is False
    assert client.get("/api/weekly-report?date=2026-12-27").json()["notifications_enabled"] is False

    dash_html = client.get("/").text
    assert 'id="weeklyReportCard"' in dash_html
    assert 'id="inputWeeklyNotifications"' in dash_html
    assert "loadWeeklyReport" in dash_html


def test_api_omnilock_leisure_budget_settings_and_reality(client):
    from datetime import datetime

    base_ts = datetime(2026, 12, 28, 10, 0, 0).timestamp()
    date_str = datetime.fromtimestamp(base_ts).strftime("%Y-%m-%d")

    sync_res = client.post(
        "/api/sync",
        json={
            "device_id": "omnilock_pc",
            "device_name": "Workstation",
            "device_type": "pc",
            "sessions": [
                {"start_ts": base_ts, "end_ts": base_ts + 2400.0, "app_name": "YouTube"},
            ],
        },
    )
    assert sync_res.status_code == 200

    # Invalid negative budget rejected
    bad_res = client.post("/api/settings", json={"leisure_alert_minutes": -5})
    assert bad_res.status_code == 422

    # Set 30m leisure budget -> 40m YouTube triggers alert
    save_res = client.post("/api/settings", json={"leisure_alert_minutes": 30})
    assert save_res.status_code == 200
    assert save_res.json()["settings"]["leisure_alert_minutes"] == 30

    reality = client.get(f"/api/reality?date={date_str}").json()
    assert reality["leisure_alert_minutes"] == 30
    assert reality["leisure_seconds"] == 2400.0
    assert reality["leisure_alert_triggered"] is True

    # Reset back to disabled (0)
    reset_res = client.post("/api/settings", json={"leisure_alert_minutes": 0})
    assert reset_res.status_code == 200
    assert client.get(f"/api/reality?date={date_str}").json()["leisure_alert_triggered"] is False

    dash_html = client.get("/").text
    assert 'id="inputLeisureBudget"' in dash_html
    assert 'id="leisureBudgetBanner"' in dash_html


def test_api_desktop_widget_endpoints_and_ui(client, tmp_path, monkeypatch):
    from hub import server

    monkeypatch.setattr("hub.widget.get_user_data_dir", lambda: tmp_path)
    calls = []
    server.set_widget_callback(lambda enabled: calls.append(enabled))
    try:
        assert client.get("/api/widget").json() == {"enabled": False}

        res_on = client.post("/api/widget", json={"enabled": True})
        assert res_on.status_code == 200
        assert res_on.json() == {"status": "ok", "enabled": True}
        assert calls == [True]

        res_off = client.post("/api/widget", json={"enabled": False})
        assert res_off.status_code == 200
        assert res_off.json() == {"status": "ok", "enabled": False}
        assert calls == [True, False]
    finally:
        server.set_widget_callback(None)

    dash_html = client.get("/").text
    assert 'id="heroWidgetPill"' in dash_html
    assert 'id="inputDesktopWidget"' in dash_html
    assert "toggleDesktopWidget" in dash_html


def test_api_device_clear_day_and_tv_shared_controls(client, tmp_path, monkeypatch):
    from datetime import datetime, timedelta
    from agents.tv_sensor import SmartTVSensor
    from hub import server

    today_dt = datetime(2026, 12, 31, 14, 0)
    yest_dt = today_dt - timedelta(days=1)
    today_str = today_dt.strftime("%Y-%m-%d")
    yest_str = yest_dt.strftime("%Y-%m-%d")

    assert client.post("/api/sync", json={
        "device_id": "tv_10_0_0_44",
        "device_name": "Living Room TV",
        "device_type": "tv",
        "sessions": [
            {"start_ts": yest_dt.timestamp(), "end_ts": yest_dt.timestamp() + 1800, "app_name": "Smart TV Streaming", "category": "screen_on"},
            {"start_ts": today_dt.timestamp(), "end_ts": today_dt.timestamp() + 3600, "app_name": "Smart TV Streaming", "category": "screen_on"},
        ],
    }).status_code == 200

    assert client.post("/api/sync", json={
        "device_id": "pc_main",
        "device_name": "Work PC",
        "device_type": "pc",
        "sessions": [
            {"start_ts": today_dt.timestamp(), "end_ts": today_dt.timestamp() + 900, "app_name": "VS Code", "category": "workstation"},
        ],
    }).status_code == 200

    clear_res = client.post("/api/device/clear-day", json={"device_id": "tv_10_0_0_44", "date": today_str})
    assert clear_res.status_code == 200
    assert clear_res.json()["deleted_sessions"] == 1

    # Today's TV sessions cleared, PC kept, yesterday's TV kept
    r_today = client.get(f"/api/reality?date={today_str}").json()
    assert [d["device_id"] for d in r_today["devices"]] == ["pc_main"]
    r_yest = client.get(f"/api/reality?date={yest_str}").json()
    assert [d["device_id"] for d in r_yest["devices"]] == ["tv_10_0_0_44"]

    assert client.post("/api/device/clear-day", json={"device_id": "missing_dev", "date": today_str}).status_code == 404
    assert client.post("/api/device/clear-day", json={"device_id": "", "date": today_str}).status_code == 400

    # TV mode & watch endpoints + UI hooks
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(
        '{"smart_tvs":[{"device_id":"tv_10_0_0_44","device_name":"Living Room TV","ip_address":"10.0.0.44","check_ports":[8001],"tracking_mode":"personal"}]}',
        encoding="utf-8",
    )
    sensor = SmartTVSensor(config_path=cfg_path)
    monkeypatch.setattr(sensor, "_is_host_reachable", lambda ip, ports: False)
    server.set_tv_sensor(sensor)
    try:
        m_res = client.post("/api/tv/mode", json={"device_id": "tv_10_0_0_44", "tracking_mode": "shared"})
        assert m_res.status_code == 200
        assert m_res.json()["tv"]["tracking_mode"] == "shared"

        w_res = client.post("/api/tv/watch", json={"device_id": "tv_10_0_0_44", "watching": True})
        assert w_res.status_code == 200
        assert w_res.json()["tv"]["manual_watch_active"] is True
    finally:
        server.set_tv_sensor(None)

    dash_html = client.get("/").text
    assert 'id="btnTvModeToggle"' in dash_html
    assert 'id="btnTvWatchToggle"' in dash_html
    assert "clearDeviceSelectedDay" in dash_html


