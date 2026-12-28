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
