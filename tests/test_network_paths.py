import socket
import sys
from unittest.mock import MagicMock, patch

from hub import network, paths


def test_lan_probe_skips_unusable_addresses():
    probe = MagicMock()
    probe.__enter__.return_value = probe
    probe.getsockname.side_effect = [
        ("127.0.0.2", 1234), ("169.254.4.2", 1234), ("192.168.1.12", 1234),
    ]
    with patch.object(network.socket, "socket", return_value=probe) as create:
        assert network.get_active_lan_ip() == "192.168.1.12"
    assert create.call_count == 3
    create.assert_called_with(socket.AF_INET, socket.SOCK_DGRAM)
    assert probe.send.call_count == probe.sendto.call_count == 0


def test_lan_probe_falls_back_after_socket_errors():
    with patch.object(network.socket, "socket", side_effect=OSError("offline")) as create:
        assert network.get_active_lan_ip() == "127.0.0.1"
    assert create.call_count == 4


def test_source_paths(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    monkeypatch.setattr(paths, "__file__", str(tmp_path / "hub" / "paths.py"))
    assert paths.get_project_root() == tmp_path
    assert paths.get_bundle_assets_dir() == tmp_path / "assets"
    assert paths.get_user_data_dir() == tmp_path / "data"
    assert (tmp_path / "data").is_dir()


def test_frozen_paths(monkeypatch, tmp_path):
    installed = tmp_path / "installed"
    extracted = tmp_path / "extracted"
    app_data = tmp_path / "local-app-data"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(installed / "OmniScreen.exe"))
    monkeypatch.setattr(sys, "_MEIPASS", str(extracted), raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(app_data))

    assert paths.get_project_root() == installed
    assert paths.get_bundle_assets_dir() == installed / "assets"
    (extracted / "assets").mkdir(parents=True)
    assert paths.get_bundle_assets_dir() == extracted / "assets"
    assert paths.get_user_data_dir() == app_data / "OmniScreen"
    assert (app_data / "OmniScreen").is_dir()
    assert not (installed / "data").exists()


def test_installed_package_paths(monkeypatch, tmp_path):
    site_pkg = tmp_path / "venv" / "Lib" / "site-packages"
    app_data = tmp_path / "local-app-data"
    shared_assets = tmp_path / "venv" / "share" / "omniscreen" / "assets"
    shared_assets.mkdir(parents=True)

    monkeypatch.setattr(sys, "frozen", False, raising=False)
    monkeypatch.setattr(sys, "prefix", str(tmp_path / "venv"))
    monkeypatch.setattr(paths, "__file__", str(site_pkg / "hub" / "paths.py"))
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(app_data))

    assert paths.is_installed_package() is True
    assert paths.get_bundle_assets_dir() == shared_assets
    assert paths.get_user_data_dir() == app_data / "OmniScreen"
    assert (app_data / "OmniScreen").is_dir()
    assert not (site_pkg / "data").exists()


def test_installed_package_xdg_fallback(monkeypatch, tmp_path):
    site_pkg = tmp_path / "venv" / "lib" / "python3.12" / "site-packages"
    xdg_data = tmp_path / "xdg-data"

    monkeypatch.setattr(sys, "frozen", False, raising=False)
    monkeypatch.setattr(paths, "__file__", str(site_pkg / "hub" / "paths.py"))
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.setenv("XDG_DATA_HOME", str(xdg_data))

    assert paths.is_installed_package() is True
    assert paths.get_user_data_dir() == xdg_data / "omniscreen"
    assert (xdg_data / "omniscreen").is_dir()
