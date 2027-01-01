import json
import sys

import pytest

import main

_ORIG_LAUNCH_WINDOW = main.launch_apple_desktop_window


@pytest.fixture(autouse=True)
def no_startup(monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("Diagnostic commands must not start the application")

    for name in (
        "init_db",
        "ensure_default_autostart_once",
        "launch_apple_desktop_window",
        "UvicornServerThread",
        "UDPDiscoveryResponder",
        "Win32ScreenAgent",
        "SmartTVSensor",
        "OmniScreenTray",
    ):
        monkeypatch.setattr(main, name, unexpected)


@pytest.mark.parametrize("flag", ["--version", "-V"])
def test_version_skips_port_probe(monkeypatch, capsys, flag):
    monkeypatch.setattr(sys, "argv", ["main.py", flag])
    monkeypatch.setattr(main, "is_port_in_use", lambda _: pytest.fail("unexpected port probe"))
    main.main()
    assert capsys.readouterr().out.strip() == main.app.version


@pytest.mark.parametrize("flag", ["--help", "-h"])
def test_help_prints_usage_and_exits_without_startup(monkeypatch, capsys, flag):
    monkeypatch.setattr(sys, "argv", ["main.py", flag])
    monkeypatch.setattr(main, "is_port_in_use", lambda _: pytest.fail("unexpected port probe"))
    main.main()
    output = capsys.readouterr().out
    assert "OmniScreen CLI usage:" in output
    for expected in (
        "--version", "-V", "--check", "--json", "--background", "--headless",
        "--hub-only", "--hub-url <URL>", "--uninstall", "--purge-data", "--help", "-h",
    ):
        assert expected in output


@pytest.mark.parametrize("flag", ["--help", "-h"])
def test_help_accepts_no_stdout(monkeypatch, flag):
    monkeypatch.setattr(sys, "argv", ["main.py", flag])
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(main, "is_port_in_use", lambda _: pytest.fail("unexpected port probe"))
    main.main()


@pytest.mark.parametrize(("in_use", "status"), [(False, "free"), (True, "in use")])
def test_check_reports_local_diagnostics(monkeypatch, capsys, tmp_path, in_use, status):
    def check_port(port):
        assert port == 8765
        return in_use

    monkeypatch.setattr(sys, "argv", ["main.py", "--check"])
    monkeypatch.setattr(main, "get_user_data_dir", lambda: tmp_path)
    monkeypatch.setattr(main, "is_port_in_use", check_port)
    main.main()
    output = capsys.readouterr().out
    assert f"OmniScreen version: {main.app.version}" in output
    assert f"Data directory: {tmp_path}" in output
    assert f"Port 8765: {status}" in output


@pytest.mark.parametrize("in_use", [False, True])
def test_check_json_reports_structured_diagnostics(monkeypatch, capsys, tmp_path, in_use):
    def check_port(port):
        assert port == 8765
        return in_use

    monkeypatch.setattr(sys, "argv", ["main.py", "--check", "--json"])
    monkeypatch.setattr(main, "get_user_data_dir", lambda: tmp_path)
    monkeypatch.setattr(main, "is_port_in_use", check_port)
    main.main()
    output = capsys.readouterr().out
    assert len(output.strip().splitlines()) == 1
    assert json.loads(output) == {
        "version": main.app.version,
        "data_dir": str(tmp_path),
        "port": 8765,
        "port_in_use": in_use,
    }


@pytest.mark.parametrize("args", [["--version"], ["--check"], ["--check", "--json"]])
def test_diagnostic_flags_accept_no_stdout(monkeypatch, tmp_path, args):
    monkeypatch.setattr(sys, "argv", ["main.py", *args])
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(main, "get_user_data_dir", lambda: tmp_path)
    monkeypatch.setattr(main, "is_port_in_use", lambda _: False)
    main.main()


def test_uninstall_preserves_data_by_default_and_purges_with_flag(monkeypatch, capsys, tmp_path):
    data_dir = tmp_path / "OmniScreen"
    data_dir.mkdir()
    db_file = data_dir / "omniscreen.db"
    db_file.write_text("sqlite-placeholder", encoding="utf-8")

    autostart_calls = []
    shutdown_calls = []
    port_checks = [True, False]

    monkeypatch.setattr(main, "get_user_data_dir", lambda: data_dir)
    monkeypatch.setattr(main, "set_autostart", lambda enabled: autostart_calls.append(enabled) or True)
    monkeypatch.setattr(
        main,
        "is_port_in_use",
        lambda port: port_checks.pop(0) if port_checks else False,
    )
    monkeypatch.setattr(
        main.requests,
        "post",
        lambda url, timeout=1.5: shutdown_calls.append(url),
    )

    monkeypatch.setattr(sys, "argv", ["main.py", "--uninstall"])
    main.main()
    out_keep = capsys.readouterr().out
    assert autostart_calls == [False]
    assert shutdown_calls == ["http://127.0.0.1:8765/api/shutdown"]
    assert db_file.exists()
    assert f"Local data preserved at: {data_dir}" in out_keep

    monkeypatch.setattr(main, "is_port_in_use", lambda port: False)
    monkeypatch.setattr(sys, "argv", ["main.py", "--uninstall", "--purge-data"])
    main.main()
    out_purge = capsys.readouterr().out
    assert autostart_calls == [False, False]
    assert not data_dir.exists()
    assert f"Local data purged ({data_dir}): True" in out_purge


def test_standard_window_geometry_and_launch_flags(monkeypatch, tmp_path):
    import json
    from unittest.mock import MagicMock

    profile_dir = tmp_path / "app_profile"
    prefs_file = profile_dir / "Default" / "Preferences"
    prefs_file.parent.mkdir(parents=True)
    prefs_file.write_text(
        json.dumps({"browser": {"window_placement": {"left": 0, "top": 0}, "other": 1}}),
        encoding="utf-8",
    )

    main._clear_cached_window_placement(profile_dir)
    cleaned = json.loads(prefs_file.read_text(encoding="utf-8"))
    assert "window_placement" not in cleaned["browser"]
    assert cleaned["browser"]["other"] == 1

    w, h, x, y = main._compute_standard_window_geometry()
    assert 460 <= w <= 580
    assert 620 <= h <= 840
    assert x >= 0 and y >= 0

    launched_cmds = []
    monkeypatch.setattr(main, "get_user_data_dir", lambda: tmp_path)
    monkeypatch.setattr(main, "_compute_standard_window_geometry", lambda: (580, 780, 478, 36))
    monkeypatch.setattr(main.os.path, "exists", lambda p: True)
    monkeypatch.setattr(
        main.subprocess,
        "Popen",
        lambda cmd, **kw: launched_cmds.append(cmd) or MagicMock(),
    )
    _ORIG_LAUNCH_WINDOW("http://127.0.0.1:8765/")
    assert len(launched_cmds) == 1
    assert "--window-size=580,780" in launched_cmds[0]
    assert "--window-position=478,36" in launched_cmds[0]


def test_env_overrides_for_data_dir_and_lan_ip(monkeypatch, tmp_path):
    from hub import database, network, paths

    custom_dir = tmp_path / "container_data"
    monkeypatch.setenv("OMNISCREEN_DATA_DIR", str(custom_dir))
    assert paths.get_user_data_dir() == custom_dir
    assert custom_dir.exists()
    assert database.get_db_path() == custom_dir / "omniscreen.db"

    monkeypatch.setenv("OMNISCREEN_LAN_IP", "192.168.1.77")
    assert network.get_active_lan_ip() == "192.168.1.77"

    monkeypatch.setenv("OMNISCREEN_LAN_IP", "not-an-ip")
    assert network.get_active_lan_ip() != "not-an-ip"


def test_hub_only_mode_skips_desktop_agent_and_tv_sensor(monkeypatch, tmp_path):
    from unittest.mock import MagicMock

    captured = {"init_db": 0, "autostart": 0, "uvicorn": None, "discovery": 0, "agent": 0, "tv": 0}
    monkeypatch.setattr(sys, "argv", ["main.py", "--hub-only"])
    monkeypatch.setattr(main, "is_port_in_use", lambda port: False)
    monkeypatch.setattr(main, "get_user_data_dir", lambda: tmp_path)
    monkeypatch.setattr(main, "get_active_lan_ip", lambda: "192.168.1.50")
    monkeypatch.setattr(main, "init_db", lambda: captured.__setitem__("init_db", captured["init_db"] + 1))
    monkeypatch.setattr(
        main,
        "ensure_default_autostart_once",
        lambda: captured.__setitem__("autostart", captured["autostart"] + 1),
    )
    monkeypatch.setattr(main, "wait_for_hub_ready", lambda url, timeout_sec=8.0: True)

    shutdown_cb = []
    monkeypatch.setattr(main, "set_shutdown_callback", lambda cb: shutdown_cb.append(cb))

    class FakeDiscovery:
        def __init__(self, **kw):
            captured["discovery"] += 1

        def start(self):
            pass

        def stop(self):
            pass

    class FakeUvicorn:
        def __init__(self, host, port):
            captured["uvicorn"] = (host, port)

        def start(self):
            # Trigger immediate shutdown cleanly right after startup
            if shutdown_cb:
                shutdown_cb[0]()

        def stop(self):
            pass

    monkeypatch.setattr(main, "UDPDiscoveryResponder", FakeDiscovery)
    monkeypatch.setattr(main, "UvicornServerThread", FakeUvicorn)
    monkeypatch.setattr(
        main,
        "create_desktop_agent",
        lambda **kw: captured.__setitem__("agent", captured["agent"] + 1) or MagicMock(),
    )
    monkeypatch.setattr(
        main,
        "SmartTVSensor",
        lambda **kw: captured.__setitem__("tv", captured["tv"] + 1) or MagicMock(),
    )

    main.main()
    assert captured["init_db"] == 1
    assert captured["discovery"] == 1
    assert captured["uvicorn"] == ("0.0.0.0", 8765)
    assert captured["autostart"] == 0
    assert captured["agent"] == 0
    assert captured["tv"] == 0


def test_remote_hub_url_runs_desktop_agent_only(monkeypatch, capsys):
    agent_calls = []

    class FakeAgent:
        def start_background(self):
            agent_calls.append("start")

        def flush_now(self):
            agent_calls.append("flush")

        def stop(self):
            agent_calls.append("stop")

    monkeypatch.setattr(main, "_install_stop_signals", lambda ev, on_stop=None: ev.set())
    monkeypatch.setattr(main, "create_desktop_agent", lambda **kw: agent_calls.append(kw["hub_url"]) or FakeAgent())
    monkeypatch.setattr(sys, "argv", ["main.py", "--hub-url=http://192.168.1.50:8765/"])
    main.main()
    assert agent_calls == ["http://192.168.1.50:8765", "start", "stop"]

    monkeypatch.setattr(sys, "argv", ["main.py", "--hub-url", "ftp://bad"])
    main.main()
    assert "[ERROR] Invalid --hub-url" in capsys.readouterr().out
