import pytest

import main


@pytest.fixture(autouse=True)
def prevent_startup(monkeypatch):
    monkeypatch.setattr(main, "_configure_logging", lambda: pytest.fail("entered hub startup"))


@pytest.mark.parametrize("flag", ["--version", "-V"])
def test_version(monkeypatch, capsys, flag):
    monkeypatch.setattr(main.sys, "argv", ["main.py", flag])
    monkeypatch.setattr(main, "is_port_in_use", lambda _: pytest.fail("probed port"))
    main.main()
    assert capsys.readouterr().out.strip() == main.app.version


@pytest.mark.parametrize(("busy", "status"), [(False, "free"), (True, "in use")])
def test_check(monkeypatch, capsys, tmp_path, busy, status):
    def probe(port):
        assert port == 8765
        return busy

    monkeypatch.setattr(main.sys, "argv", ["main.py", "--check"])
    monkeypatch.setattr(main, "get_user_data_dir", lambda: tmp_path)
    monkeypatch.setattr(main, "is_port_in_use", probe)
    main.main()
    assert capsys.readouterr().out.splitlines() == [
        f"OmniScreen {main.app.version}",
        f"Data directory: {tmp_path}",
        f"Port 8765: {status}",
    ]


def test_check_without_console(monkeypatch, tmp_path):
    monkeypatch.setattr(main.sys, "argv", ["main.py", "--check"])
    monkeypatch.setattr(main.sys, "stdout", None)
    monkeypatch.setattr(main, "get_user_data_dir", lambda: tmp_path)
    monkeypatch.setattr(main, "is_port_in_use", lambda _: False)
    main.main()
