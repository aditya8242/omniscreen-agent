import sys

import pytest

import main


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


@pytest.mark.parametrize("flag", ["--version", "--check"])
def test_diagnostic_flags_accept_no_stdout(monkeypatch, tmp_path, flag):
    monkeypatch.setattr(sys, "argv", ["main.py", flag])
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(main, "get_user_data_dir", lambda: tmp_path)
    monkeypatch.setattr(main, "is_port_in_use", lambda _: False)
    main.main()
