import pytest
import os
import tempfile
from datetime import datetime
from hub.database import (
    init_db,
    insert_sessions_idempotent,
    get_sessions_for_day,
    get_sessions_for_date_range,
    get_all_devices
)

@pytest.fixture
def temp_db():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    init_db(path)
    yield path
    if os.path.exists(path):
        os.remove(path)

def test_database_idempotent_sync(temp_db):
    day_start = 1731801600.0
    
    # First sync: 2 sessions
    sessions_v1 = [
        {"start_ts": day_start + 100, "end_ts": day_start + 500, "app_name": "Chrome"},
        {"start_ts": day_start + 600, "end_ts": day_start + 900, "app_name": "VS Code"}
    ]
    
    ins1 = insert_sessions_idempotent(
        device_id="pc_test",
        device_name="Test PC",
        device_type="pc",
        sessions=sessions_v1,
        replace_day_start_ts=day_start,
        db_path=temp_db
    )
    assert ins1 == 2
    
    # Verify devices
    devs = get_all_devices(db_path=temp_db)
    assert len(devs) == 1
    assert devs[0]["device_id"] == "pc_test"
    
    # Second sync: replaces day with 3 sessions (simulating phone or pc pushing updated timeline)
    sessions_v2 = [
        {"start_ts": day_start + 100, "end_ts": day_start + 500, "app_name": "Chrome"},
        {"start_ts": day_start + 600, "end_ts": day_start + 900, "app_name": "VS Code"},
        {"start_ts": day_start + 1000, "end_ts": day_start + 1500, "app_name": "Spotify"}
    ]
    ins2 = insert_sessions_idempotent(
        device_id="pc_test",
        device_name="Test PC",
        device_type="pc",
        sessions=sessions_v2,
        replace_day_start_ts=day_start,
        db_path=temp_db
    )
    assert ins2 == 3
    
    # Query sessions back
    # All sessions should equal exactly 3 (no duplicates!)
    from hub.database import get_connection
    conn = get_connection(temp_db)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM sessions WHERE device_id='pc_test'")
    count = cur.fetchone()[0]
    conn.close()
    assert count == 3

def test_database_deduplicates_reinstalled_mobile(temp_db):
    day1_start = 1731715200.0
    day2_start = 1731801600.0

    # Old APK build syncs yesterday + earlier today with old device_id
    insert_sessions_idempotent(
        device_id="android_old11111",
        device_name="Galaxy F17 5G",
        device_type="android",
        sessions=[
            {"start_ts": day1_start + 100, "end_ts": day1_start + 500, "app_name": "Instagram"},
            {"start_ts": day2_start + 100, "end_ts": day2_start + 900, "app_name": "StaleWrong"}
        ],
        replace_day_start_ts=None,
        db_path=temp_db
    )

    # Reinstalled APK build syncs today with new device_id and same phone name
    insert_sessions_idempotent(
        device_id="android_new22222",
        device_name="Galaxy F17 5G",
        device_type="android",
        sessions=[
            {"start_ts": day2_start + 100, "end_ts": day2_start + 400, "app_name": "Instagram"}
        ],
        replace_day_start_ts=day2_start,
        db_path=temp_db
    )

    devs = get_all_devices(db_path=temp_db)
    assert len(devs) == 1
    assert devs[0]["device_id"] == "android_new22222"

    # Yesterday history preserved under new ID; stale today session replaced
    from hub.database import get_connection
    conn = get_connection(temp_db)
    rows = conn.execute("SELECT device_id, app_name FROM sessions ORDER BY start_ts ASC").fetchall()
    conn.close()
    assert len(rows) == 2
    assert all(r["device_id"] == "android_new22222" for r in rows)
    assert [r["app_name"] for r in rows] == ["Instagram", "Instagram"]

def test_database_get_sessions_for_date_range(temp_db):
    from hub.database import get_sessions_for_date_range

    # Insert sessions across 3 days: 2024-11-15, 2024-11-16, 2024-11-17
    # 2024-11-15 12:00:00 UTC = 1731672000
    # 2024-11-16 12:00:00 UTC = 1731758400
    # 2024-11-17 12:00:00 UTC = 1731844800
    from datetime import datetime
    dt1 = datetime(2024, 11, 15, 10, 0, 0)
    dt2 = datetime(2024, 11, 16, 10, 0, 0)
    dt3 = datetime(2024, 11, 17, 10, 0, 0)

    insert_sessions_idempotent(
        device_id="pc_export_test",
        device_name="Work PC",
        device_type="pc",
        sessions=[
            {"start_ts": dt1.timestamp(), "end_ts": dt1.timestamp() + 3600, "app_name": "Slack"},
            {"start_ts": dt2.timestamp(), "end_ts": dt2.timestamp() + 1800, "app_name": "VS Code"},
            {"start_ts": dt3.timestamp(), "end_ts": dt3.timestamp() + 7200, "app_name": "Terminal"},
        ],
        db_path=temp_db
    )

    # Query all
    all_sessions = get_sessions_for_date_range(db_path=temp_db)
    assert len(all_sessions) == 3

    # Query range: 2024-11-15 to 2024-11-16
    filtered = get_sessions_for_date_range(start_date="2024-11-15", end_date="2024-11-16", db_path=temp_db)
    assert len(filtered) == 2
    assert [s["app_name"] for s in filtered] == ["Slack", "VS Code"]

    # Query single day range
    single_day = get_sessions_for_date_range(start_date="2024-11-17", end_date="2024-11-17", db_path=temp_db)
    assert len(single_day) == 1
    assert single_day[0]["app_name"] == "Terminal"
    assert single_day[0]["device_name"] == "Work PC"


def test_database_settings_defaults_and_persistence(temp_db):
    from hub.database import get_settings, update_settings

    defaults = get_settings(db_path=temp_db)
    assert defaults == {"daily_goal_minutes": 480, "ssi_alert_threshold": 25.0, "idle_timeout_minutes": 3, "leisure_alert_minutes": 0}
    assert isinstance(defaults["daily_goal_minutes"], int)
    assert isinstance(defaults["ssi_alert_threshold"], float)
    assert isinstance(defaults["idle_timeout_minutes"], int)
    assert isinstance(defaults["leisure_alert_minutes"], int)

    # Partial update preserves existing defaults
    after_goal = update_settings({"daily_goal_minutes": 360}, db_path=temp_db)
    assert after_goal == {"daily_goal_minutes": 360, "ssi_alert_threshold": 25.0, "idle_timeout_minutes": 3, "leisure_alert_minutes": 0}

    # Subsequent updates persist across fresh reads
    after_ssi = update_settings({"ssi_alert_threshold": 18.5, "idle_timeout_minutes": 5}, db_path=temp_db)
    assert after_ssi == {"daily_goal_minutes": 360, "ssi_alert_threshold": 18.5, "idle_timeout_minutes": 5, "leisure_alert_minutes": 0}
    assert get_settings(db_path=temp_db) == {"daily_goal_minutes": 360, "ssi_alert_threshold": 18.5, "idle_timeout_minutes": 5, "leisure_alert_minutes": 0}

@pytest.mark.parametrize("end_date", [None, "2025-01-02"])
def test_date_range_requires_overlap_at_start(temp_db, end_date):
    midnight = datetime(2025, 1, 2).timestamp()
    sessions = [
        {"start_ts": midnight - 60, "end_ts": midnight, "app_name": "Previous day"},
        {"start_ts": midnight - 30, "end_ts": midnight + 30, "app_name": "Spans midnight"},
        {"start_ts": midnight, "end_ts": midnight + 60, "app_name": "Starts at midnight"},
    ]
    insert_sessions_idempotent("pc", "PC", "pc", sessions, db_path=temp_db)
    rows = get_sessions_for_date_range("2025-01-02", end_date, db_path=temp_db)
    assert [row["app_name"] for row in rows] == ["Spans midnight", "Starts at midnight"]


def test_database_get_sessions_for_date_range_device_filter(temp_db):
    from hub.database import get_sessions_for_date_range

    day1 = datetime(2025, 3, 10, 9, 0, 0).timestamp()
    day2 = datetime(2025, 3, 11, 9, 0, 0).timestamp()

    insert_sessions_idempotent(
        device_id="pc_filter_a",
        device_name="Workstation",
        device_type="pc",
        sessions=[
            {"start_ts": day1, "end_ts": day1 + 1200, "app_name": "VS Code"},
            {"start_ts": day2, "end_ts": day2 + 600, "app_name": "Terminal"},
        ],
        db_path=temp_db,
    )
    insert_sessions_idempotent(
        device_id="phone_filter_b",
        device_name="Pixel",
        device_type="android",
        sessions=[
            {"start_ts": day1 + 300, "end_ts": day1 + 900, "app_name": "WhatsApp"},
        ],
        db_path=temp_db,
    )

    pc_only = get_sessions_for_date_range(device_id="pc_filter_a", db_path=temp_db)
    assert [s["app_name"] for s in pc_only] == ["VS Code", "Terminal"]
    assert all(s["device_id"] == "pc_filter_a" for s in pc_only)

    day1_pc = get_sessions_for_date_range(
        start_date="2025-03-10",
        end_date="2025-03-10",
        device_id="pc_filter_a",
        db_path=temp_db,
    )
    assert [s["app_name"] for s in day1_pc] == ["VS Code"]

    phone_only = get_sessions_for_date_range(device_id="phone_filter_b", db_path=temp_db)
    assert [s["app_name"] for s in phone_only] == ["WhatsApp"]

    unfiltered = get_sessions_for_date_range(device_id="   ", db_path=temp_db)
    assert len(unfiltered) == 3

    unknown = get_sessions_for_date_range(device_id="nonexistent_device", db_path=temp_db)
    assert unknown == []
