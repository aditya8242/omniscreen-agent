from agents.win32_agent import Win32ScreenAgent, resolve_friendly_exe_name


def test_friendly_exe_names():
    assert resolve_friendly_exe_name("msedge.exe") == "Microsoft Edge"
    assert resolve_friendly_exe_name("Code.exe") == "VS Code"
    assert resolve_friendly_exe_name("WindowsTerminal.exe") == "Terminal"
    assert resolve_friendly_exe_name("mytool.exe") == "Mytool"


def test_sleep_hibernation_gap_does_not_inflate_time(monkeypatch):
    agent = Win32ScreenAgent(poll_interval=2.0, idle_threshold_seconds=120.0, flush_interval_seconds=9999.0)
    flushed = []
    monkeypatch.setattr(agent, "flush_now", lambda: flushed.append(list(agent._buffer)) or 0)
    monkeypatch.setattr(agent, "_is_workstation_locked", lambda: False)
    monkeypatch.setattr(agent, "_get_idle_seconds", lambda: 0.0)
    monkeypatch.setattr(agent, "_get_foreground_raw_exe", lambda: "chrome.exe")

    fake_now = [1000.0]
    monkeypatch.setattr("agents.win32_agent.time.time", lambda: fake_now[0])

    # Active at t=1000..1010 (10s of Chrome)
    agent.tick()
    fake_now[0] = 1010.0
    agent.tick()

    # Laptop sleeps for 4 hours (14400s), wakes at t=15410
    fake_now[0] = 15410.0
    agent.tick()

    assert len(agent._buffer) == 1
    iv = agent._buffer[0]
    assert iv["app_name"] == "Google Chrome"
    assert iv["start_ts"] == 1000.0
    assert iv["end_ts"] == 1010.0  # Strictly capped at pre-sleep moment, NOT 15410!


def test_lock_screen_pauses_tracking_immediately(monkeypatch):
    agent = Win32ScreenAgent(poll_interval=2.0, idle_threshold_seconds=120.0, flush_interval_seconds=9999.0)
    monkeypatch.setattr(agent, "flush_now", lambda: 0)
    monkeypatch.setattr(agent, "_get_idle_seconds", lambda: 0.0)

    locked = [False]
    raw_exe = ["Code.exe"]
    monkeypatch.setattr(agent, "_is_workstation_locked", lambda: locked[0])
    monkeypatch.setattr(agent, "_get_foreground_raw_exe", lambda: raw_exe[0])

    fake_now = [2000.0]
    monkeypatch.setattr("agents.win32_agent.time.time", lambda: fake_now[0])

    agent.tick()
    fake_now[0] = 2010.0
    agent.tick()
    fake_now[0] = 2020.0
    agent.tick()
    fake_now[0] = 2030.0
    locked[0] = True
    raw_exe[0] = "LockApp.exe"
    agent.tick()

    assert agent._is_idle is True
    assert len(agent._buffer) == 1
    assert agent._buffer[0]["app_name"] == "VS Code"
    assert agent._buffer[0]["end_ts"] - agent._buffer[0]["start_ts"] == 30.0


def test_default_idle_threshold_is_180_and_watermark_holds_away_time(monkeypatch):
    fake_now = [1000.0]
    idle_val = [0.0]
    posted_sessions = []
    monkeypatch.setattr("agents.win32_agent.time.time", lambda: fake_now[0])

    agent = Win32ScreenAgent(poll_interval=3.0, flush_interval_seconds=60.0)
    assert agent.idle_threshold_sec == 180.0

    monkeypatch.setattr(agent, "_is_workstation_locked", lambda: False)
    monkeypatch.setattr(agent, "_get_foreground_raw_exe", lambda: "chrome.exe")
    monkeypatch.setattr(agent, "_get_idle_seconds", lambda: idle_val[0])

    class FakeResp:
        status_code = 200

    monkeypatch.setattr(
        agent._http,
        "post",
        lambda url, json=None, timeout=None: posted_sessions.extend(json["sessions"]) or FakeResp(),
    )

    # Active from t=1000 to t=1050 (step 10s < sleep gap threshold)
    for t in range(1000, 1051, 10):
        fake_now[0] = float(t)
        idle_val[0] = 0.0
        agent.tick()

    # Walk away at t=1050: advance 10s ticks up to t=1110 (idle_sec=60s, periodic flush fires)
    for t in range(1060, 1111, 10):
        fake_now[0] = float(t)
        idle_val[0] = float(t - 1050)
        agent.tick()

    assert len(posted_sessions) == 1
    assert posted_sessions[0]["start_ts"] == 1000.0
    assert posted_sessions[0]["end_ts"] == 1050.0

    # Continue away from t=1120 to t=1170 (idle_sec=120s, periodic flush fires again):
    # unconfirmed tail stays out of SQLite.
    for t in range(1120, 1171, 10):
        fake_now[0] = float(t)
        idle_val[0] = float(t - 1050)
        agent.tick()
    assert len(posted_sessions) == 1

    # Cross 180s at t=1230: enters idle with 0.0s of away-time flushed
    for t in range(1180, 1231, 10):
        fake_now[0] = float(t)
        idle_val[0] = float(t - 1050)
        agent.tick()
    assert agent._is_idle is True
    assert len(posted_sessions) == 1


def test_silent_reading_resumes_full_credit_when_user_scrolls(monkeypatch):
    fake_now = [2000.0]
    idle_val = [0.0]
    posted_sessions = []
    monkeypatch.setattr("agents.win32_agent.time.time", lambda: fake_now[0])

    agent = Win32ScreenAgent(poll_interval=3.0, flush_interval_seconds=60.0)
    monkeypatch.setattr(agent, "_is_workstation_locked", lambda: False)
    monkeypatch.setattr(agent, "_get_foreground_raw_exe", lambda: "chrome.exe")
    monkeypatch.setattr(agent, "_get_idle_seconds", lambda: idle_val[0])

    class FakeResp:
        status_code = 200

    monkeypatch.setattr(
        agent._http,
        "post",
        lambda url, json=None, timeout=None: posted_sessions.extend(json["sessions"]) or FakeResp(),
    )

    agent.tick()  # t=2000
    # Reading silently for 70s in 10s ticks: at t=2060 periodic flush holds unconfirmed tail
    for t in range(2010, 2071, 10):
        fake_now[0] = float(t)
        idle_val[0] = float(t - 2000)
        agent.tick()
    assert posted_sessions == []

    # User scrolls at t=2090 -> idle resets to 0, then flush commits the full reading interval
    fake_now[0] = 2080.0
    idle_val[0] = 80.0
    agent.tick()
    fake_now[0] = 2090.0
    idle_val[0] = 0.0
    agent.tick()
    agent.flush_now()
    assert len(posted_sessions) == 1
    assert posted_sessions[0]["start_ts"] == 2000.0
    assert posted_sessions[0]["end_ts"] == 2090.0


def test_runtime_idle_threshold_setter_clamps_minimum():
    agent = Win32ScreenAgent()
    agent.set_idle_threshold_seconds(600.0)
    assert agent.idle_threshold_sec == 600.0
    agent.set_idle_threshold_seconds(5.0)
    assert agent.idle_threshold_sec == 30.0
