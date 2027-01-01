import json
import subprocess
import sys

import main
from agents.base_desktop_agent import resolve_friendly_app_name
from agents.linux_agent import LinuxScreenAgent
from agents.macos_agent import MacOSScreenAgent
from agents.win32_agent import Win32ScreenAgent


def _completed(stdout: str = "", returncode: int = 0) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(args=[], returncode=returncode, stdout=stdout, stderr="")


def test_cross_platform_friendly_app_names():
    assert resolve_friendly_app_name("google-chrome") == "Google Chrome"
    assert resolve_friendly_app_name("Visual Studio Code.app") == "VS Code"
    assert resolve_friendly_app_name("gnome-terminal-server") == "Terminal"
    assert resolve_friendly_app_name("iTerm2") == "Terminal"
    assert resolve_friendly_app_name("Finder") == "Finder"


def test_create_desktop_agent_routes_by_platform(monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    assert isinstance(main.create_desktop_agent("http://127.0.0.1:8765", 180.0), Win32ScreenAgent)

    monkeypatch.setattr(sys, "platform", "darwin")
    assert isinstance(main.create_desktop_agent("http://127.0.0.1:8765", 180.0), MacOSScreenAgent)

    monkeypatch.setattr(sys, "platform", "linux")
    linux_agent = main.create_desktop_agent("http://127.0.0.1:8765", 180.0)
    assert isinstance(linux_agent, LinuxScreenAgent)
    assert linux_agent.device_type == "pc"


def test_linux_x11_detection_and_idle(monkeypatch):
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    monkeypatch.setenv("XDG_SESSION_TYPE", "x11")

    def fake_run(cmd, **kwargs):
        if cmd == ["xdotool", "getwindowfocus", "getwindowclassname"]:
            return _completed("code\n")
        if cmd == ["xprintidle"]:
            return _completed("45000\n")
        if cmd[:2] == ["gdbus", "call"]:
            return _completed("(false,)\n")
        return _completed("", returncode=1)

    monkeypatch.setattr("agents.base_desktop_agent.subprocess.run", fake_run)

    agent = LinuxScreenAgent(poll_interval=3.0, idle_threshold_seconds=180.0, flush_interval_seconds=9999.0)
    assert agent._get_idle_seconds() == 45.0
    assert agent._is_workstation_locked() is False
    assert agent._format_app_name(agent._get_active_app_raw()) == "VS Code"


def test_linux_xprop_fallback_and_wayland_sway(monkeypatch):
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    monkeypatch.setenv("XDG_SESSION_TYPE", "x11")

    def fake_xprop_run(cmd, **kwargs):
        if cmd[:2] == ["xdotool", "getwindowfocus"]:
            return _completed("", returncode=1)
        if cmd == ["xprop", "-root", "_NET_ACTIVE_WINDOW"]:
            return _completed("_NET_ACTIVE_WINDOW(WINDOW): window id # 0x3a00007\n")
        if cmd == ["xprop", "-id", "0x3a00007", "WM_CLASS"]:
            return _completed('WM_CLASS(STRING) = "Navigator", "firefox"\n')
        return _completed("", returncode=1)

    monkeypatch.setattr("agents.base_desktop_agent.subprocess.run", fake_xprop_run)
    agent = LinuxScreenAgent()
    assert agent._format_app_name(agent._get_active_app_raw()) == "Firefox"

    # Switch to Wayland + Sway
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-1")
    monkeypatch.setenv("SWAYSOCK", "/run/user/1000/sway-ipc.sock")
    sway_tree = {
        "type": "root",
        "nodes": [
            {
                "type": "workspace",
                "nodes": [
                    {"type": "con", "focused": False, "app_id": "firefox"},
                    {"type": "con", "focused": True, "app_id": "org.gnome.Nautilus"},
                ],
            }
        ],
    }

    def fake_sway_run(cmd, **kwargs):
        if cmd == ["swaymsg", "-t", "get_tree"]:
            return _completed(json.dumps(sway_tree))
        if "org.gnome.Mutter.IdleMonitor" in cmd:
            return _completed("(uint64 12500,)\n")
        return _completed("", returncode=1)

    monkeypatch.setattr("agents.base_desktop_agent.subprocess.run", fake_sway_run)
    assert agent._format_app_name(agent._get_active_app_raw()) == "Files"
    assert agent._get_idle_seconds() == 12.5


def test_linux_lock_screen_pauses_interval(monkeypatch):
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    monkeypatch.setenv("XDG_SESSION_TYPE", "x11")

    fake_now = [1000.0]
    locked_flag = [False]
    monkeypatch.setattr("agents.base_desktop_agent.time.time", lambda: fake_now[0])

    def fake_run(cmd, **kwargs):
        if cmd[:2] == ["gdbus", "call"] and "GetActive" in cmd[-1]:
            return _completed("(true,)\n" if locked_flag[0] else "(false,)\n")
        if cmd == ["xdotool", "getwindowfocus", "getwindowclassname"]:
            return _completed("firefox\n")
        if cmd == ["xprintidle"]:
            return _completed("0\n")
        return _completed("", returncode=1)

    monkeypatch.setattr("agents.base_desktop_agent.subprocess.run", fake_run)

    agent = LinuxScreenAgent(poll_interval=2.0, idle_threshold_seconds=120.0, flush_interval_seconds=9999.0)
    monkeypatch.setattr(agent, "flush_now", lambda: 0)

    agent.tick()
    fake_now[0] = 1015.0
    agent.tick()
    fake_now[0] = 1020.0
    locked_flag[0] = True
    agent.tick()

    assert agent._is_idle is True
    assert len(agent._buffer) == 1
    assert agent._buffer[0]["app_name"] == "Firefox"
    assert agent._buffer[0]["end_ts"] - agent._buffer[0]["start_ts"] == 20.0


def test_macos_osascript_ioreg_and_lock(monkeypatch):
    monkeypatch.setattr("agents.macos_agent.IS_MACOS", False)
    fake_now = [5000.0]
    idle_ns = [2_500_000_000]  # 2.5s
    locked = [False]
    monkeypatch.setattr("agents.base_desktop_agent.time.time", lambda: fake_now[0])

    def fake_run(cmd, **kwargs):
        if cmd == ["ioreg", "-c", "IOHIDSystem", "-d", "4"]:
            return _completed(f'    "HIDIdleTime" = {idle_ns[0]}\n')
        if cmd == ["ioreg", "-n", "Root", "-d1"]:
            val = "Yes" if locked[0] else "No"
            return _completed(f'    "CGSSessionScreenIsLocked" = {val}\n')
        if cmd[0] == "osascript":
            return _completed("Visual Studio Code\n")
        return _completed("", returncode=1)

    monkeypatch.setattr("agents.base_desktop_agent.subprocess.run", fake_run)

    agent = MacOSScreenAgent(poll_interval=2.0, idle_threshold_seconds=120.0, flush_interval_seconds=9999.0)
    monkeypatch.setattr(agent, "flush_now", lambda: 0)

    assert agent._get_idle_seconds() == 2.5
    agent.tick()
    fake_now[0] = 5015.0
    agent.tick()
    fake_now[0] = 5025.0
    agent.tick()

    # Screen locks at t=5030 -> closes interval cleanly
    fake_now[0] = 5030.0
    locked[0] = True
    agent.tick()

    assert agent._is_idle is True
    assert len(agent._buffer) == 1
    assert agent._buffer[0]["app_name"] == "VS Code"
    assert agent._buffer[0]["end_ts"] - agent._buffer[0]["start_ts"] == 30.0


def test_tv_sensor_respects_samsung_and_roku_standby_state(monkeypatch):
    from unittest.mock import MagicMock
    from agents.tv_sensor import SmartTVSensor

    sensor = SmartTVSensor()

    class FakeSocket:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def settimeout(self, t):
            pass

        def connect_ex(self, addr):
            return 0

    monkeypatch.setattr("agents.tv_sensor.socket.socket", FakeSocket)

    # Samsung Tizen standby must return False even when TCP 8001 accepts connections
    standby_resp = MagicMock(status_code=200)
    standby_resp.json.return_value = {"device": {"PowerState": "standby"}}
    monkeypatch.setattr("agents.tv_sensor.requests.get", lambda url, timeout=0.8: standby_resp)
    assert sensor._is_host_reachable("10.0.0.44", [8001]) is False

    # Samsung Tizen active returns True
    active_resp = MagicMock(status_code=200)
    active_resp.json.return_value = {"device": {"PowerState": "active"}}
    monkeypatch.setattr("agents.tv_sensor.requests.get", lambda url, timeout=0.8: active_resp)
    assert sensor._is_host_reachable("10.0.0.44", [8001]) is True

    # Roku PowerOn vs Ready standby check on port 8060
    roku_ready = MagicMock(status_code=200, text="<device-info><power-mode>Ready</power-mode></device-info>")
    monkeypatch.setattr("agents.tv_sensor.requests.get", lambda url, timeout=0.8: roku_ready)
    assert sensor._is_host_reachable("10.0.0.45", [8060]) is False

    roku_on = MagicMock(status_code=200, text="<device-info><power-mode>PowerOn</power-mode></device-info>")
    monkeypatch.setattr("agents.tv_sensor.requests.get", lambda url, timeout=0.8: roku_on)
    assert sensor._is_host_reachable("10.0.0.45", [8060]) is True


def test_tv_sensor_shared_mode_and_auto_disarm(tmp_path, monkeypatch):
    from agents.tv_sensor import SmartTVSensor

    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(
        '{"smart_tvs":[{"device_id":"tv_10_0_0_44","device_name":"Living Room TV","ip_address":"10.0.0.44","check_ports":[8001],"tracking_mode":"shared"}]}',
        encoding="utf-8",
    )

    now_box = [1000.0]
    online_box = [True]
    monkeypatch.setattr("agents.tv_sensor.time.time", lambda: now_box[0])

    sensor = SmartTVSensor(config_path=cfg_path)
    monkeypatch.setattr(sensor, "_is_host_reachable", lambda ip, ports: online_box[0])
    monkeypatch.setattr(sensor, "flush_now", lambda: 0)

    # Online in shared mode while manual_watch_active=False -> logs nothing
    sensor.check_tvs()
    now_box[0] = 1060.0
    sensor.check_tvs()
    assert sensor._completed_sessions == []
    assert sensor._tv_states["tv_10_0_0_44"]["session_start"] is None

    # Turn on "I'm Watching" -> starts session cleanly
    watch_res = sensor.set_manual_watch("tv_10_0_0_44", True)
    assert watch_res["manual_watch_active"] is True
    assert watch_res["status_label"] == "Active (Watching Now)"

    now_box[0] = 1120.0
    sensor.check_tvs()
    # TV turns OFF at t=1120 -> emits 60s session and auto-disarms manual watch
    online_box[0] = False
    now_box[0] = 1135.0
    sensor.check_tvs()

    assert len(sensor._completed_sessions) == 1
    assert sensor._completed_sessions[0]["end_ts"] - sensor._completed_sessions[0]["start_ts"] == 60.0
    assert sensor._tv_states["tv_10_0_0_44"]["manual_watch_active"] is False

    # Switch to personal mode persists to config.json
    mode_res = sensor.set_tv_tracking_mode("tv_10_0_0_44", "personal")
    assert mode_res["tracking_mode"] == "personal"
