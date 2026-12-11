from types import SimpleNamespace

from agents.tv_sensor import SmartTVSensor, load_or_create_config, save_config


def test_load_or_create_and_save_config(tmp_path):
    cfg_path = tmp_path / "nested" / "config.json"

    created = load_or_create_config(cfg_path)
    assert created == {"smart_tvs": []}
    assert cfg_path.exists()

    updated = {
        "smart_tvs": [
            {
                "device_id": "tv_1",
                "device_name": "Living Room TV",
                "ip_address": "192.0.2.10",
            }
        ]
    }
    save_config(updated, cfg_path)
    assert load_or_create_config(cfg_path) == updated

    cfg_path.write_text("{not valid json", encoding="utf-8")
    assert load_or_create_config(cfg_path) == {"smart_tvs": []}


def test_check_tvs_transitions_and_short_blip_ignored(tmp_path, monkeypatch):
    cfg_path = tmp_path / "config.json"
    save_config(
        {
            "smart_tvs": [
                {
                    "device_id": "tv_1",
                    "device_name": "Living Room TV",
                    "ip_address": "192.0.2.10",
                }
            ]
        },
        cfg_path,
    )

    now = [1000.0]
    reachable = [False]
    monkeypatch.setattr("agents.tv_sensor.time.time", lambda: now[0])

    sensor = SmartTVSensor(config_path=cfg_path)
    monkeypatch.setattr(sensor, "_is_host_reachable", lambda ip, ports, timeout=0.8: reachable[0])

    assert sensor.check_tvs() == 1
    assert sensor._tv_states["tv_1"]["is_online"] is False

    now[0] = 1010.0
    reachable[0] = True
    sensor.check_tvs()
    assert sensor._tv_states["tv_1"]["is_online"] is True
    assert sensor._tv_states["tv_1"]["session_start"] == 1010.0

    now[0] = 1040.0
    sensor.check_tvs()
    assert sensor._tv_states["tv_1"]["last_seen"] == 1040.0

    now[0] = 1041.0
    reachable[0] = False
    sensor.check_tvs()
    assert sensor._tv_states["tv_1"]["is_online"] is False
    assert len(sensor._completed_sessions) == 1
    session = sensor._completed_sessions[0]
    assert session["device_id"] == "tv_1"
    assert session["device_type"] == "tv"
    assert session["app_name"] == "Smart TV Streaming"
    assert session["start_ts"] == 1010.0
    assert session["end_ts"] == 1040.0

    # Short blip (<= 5s) must not record a completed session
    now[0] = 2000.0
    reachable[0] = True
    sensor.check_tvs()
    now[0] = 2003.0
    reachable[0] = False
    sensor.check_tvs()
    assert len(sensor._completed_sessions) == 1


def test_get_status_summary(tmp_path, monkeypatch):
    cfg_path = tmp_path / "config.json"
    save_config(
        {
            "smart_tvs": [
                {
                    "device_id": "tv_1",
                    "device_name": "Living Room TV",
                    "ip_address": "192.0.2.10",
                }
            ]
        },
        cfg_path,
    )

    reachable = [True]
    sensor = SmartTVSensor(config_path=cfg_path)
    monkeypatch.setattr(sensor, "_is_host_reachable", lambda ip, ports, timeout=0.8: reachable[0])

    sensor.check_tvs()
    summary = sensor.get_status_summary()
    assert len(summary) == 1
    assert summary[0]["is_online"] is True
    assert summary[0]["status_label"] == "Active (Streaming)"

    reachable[0] = False
    sensor.check_tvs()
    summary = sensor.get_status_summary()
    assert summary[0]["is_online"] is False
    assert summary[0]["status_label"] == "Standby (Screen Off)"


def test_flush_now_groups_sessions_and_handles_errors(tmp_path, monkeypatch):
    cfg_path = tmp_path / "config.json"
    save_config(
        {
            "smart_tvs": [
                {
                    "device_id": "tv_1",
                    "device_name": "Living Room TV",
                    "ip_address": "192.0.2.10",
                }
            ]
        },
        cfg_path,
    )

    now = [3000.0]
    monkeypatch.setattr("agents.tv_sensor.time.time", lambda: now[0])

    sensor = SmartTVSensor(config_path=cfg_path)
    monkeypatch.setattr(sensor, "_is_host_reachable", lambda ip, ports, timeout=0.8: True)
    sensor.check_tvs()

    sensor._completed_sessions.append(
        {
            "device_id": "tv_1",
            "device_name": "Living Room TV",
            "device_type": "tv",
            "start_ts": 2500.0,
            "end_ts": 2600.0,
            "app_name": "Smart TV Streaming",
            "category": "screen_on",
        }
    )

    posts = []

    def fake_post(url, json=None, timeout=None):
        posts.append({"url": url, "json": json, "timeout": timeout})
        return SimpleNamespace(status_code=200)

    monkeypatch.setattr(sensor._http, "post", fake_post)
    now[0] = 3020.0
    synced = sensor.flush_now()

    assert synced == 2
    assert len(posts) == 1
    assert posts[0]["url"].endswith("/api/sync")
    assert posts[0]["json"]["device_type"] == "tv"
    assert len(posts[0]["json"]["sessions"]) == 2
    assert sensor._completed_sessions == []
    assert sensor._tv_states["tv_1"]["session_start"] == 3020.0

    sensor._completed_sessions.append(
        {
            "device_id": "tv_1",
            "device_name": "Living Room TV",
            "device_type": "tv",
            "start_ts": 3100.0,
            "end_ts": 3150.0,
            "app_name": "Smart TV Streaming",
            "category": "screen_on",
        }
    )

    def failing_post(url, json=None, timeout=None):
        raise ConnectionError("hub unreachable")

    monkeypatch.setattr(sensor._http, "post", failing_post)
    assert sensor.flush_now() == 0
 "nested" / "config.json"
