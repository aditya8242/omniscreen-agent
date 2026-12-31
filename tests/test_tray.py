import sys
import pytest
from unittest.mock import MagicMock, patch
from pathlib import Path
from PIL import Image

from hub.tray import (
    OmniScreenTray,
    _get_autostart_command,
    is_autostart_enabled,
    set_autostart,
    ensure_default_autostart_once,
    _load_tray_image,
)


def test_tray_tooltip_formatting():
    tray = OmniScreenTray(on_open_dashboard=lambda: None, on_quit=lambda: None)

    # 1. Default fallback when no stats available
    assert tray._format_tooltip(None) == "OmniScreen Reality Hub (Active)"
    assert tray._format_tooltip({}) == "OmniScreen Reality Hub (Active)"

    # 2. Formatted with 1 device
    stats_single = {
        "true_exposure_formatted": "1h 45m",
        "second_screening_formatted": "0m",
        "device_count": 1,
    }
    assert tray._format_tooltip(stats_single) == "OmniScreen: 1h 45m Screen Time (1 device)"

    # 3. Formatted with multiple devices
    stats_multi = {
        "true_exposure_formatted": "4h 12m",
        "second_screening_formatted": "1h 30m",
        "device_count": 3,
    }
    assert tray._format_tooltip(stats_multi) == "OmniScreen: 4h 12m Screen Time (3 devices)"


def test_tray_tooltip_truncation_and_edge_cases():
    """Elite boundary test: Windows Shell_NotifyIcon szTip has a strict 128-char limit (max 127 + null terminator)."""
    tray = OmniScreenTray(on_open_dashboard=lambda: None, on_quit=lambda: None)

    # Massive exposure string exceeding 127 characters
    oversized_stats = {
        "true_exposure_formatted": "9999999999 hours 59 minutes and 59 seconds of continuous intense multi-screening across fifty synchronized workstation displays",
        "device_count": 42,
    }
    tip = tray._format_tooltip(oversized_stats)
    assert len(tip) <= 127
    assert tip.startswith("OmniScreen:")

    # 0 devices boundary
    stats_zero = {
        "true_exposure_formatted": "0m",
        "device_count": 0,
    }
    assert tray._format_tooltip(stats_zero) == "OmniScreen: 0m Screen Time (0 devices)"

    # Null / missing fields handled gracefully without KeyError
    stats_empty_fields = {
        "true_exposure_formatted": "12m",
    }
    assert tray._format_tooltip(stats_empty_fields) == "OmniScreen: 12m Screen Time (1 device)"


def test_tray_menu_status_formatting():
    tray = OmniScreenTray(on_open_dashboard=lambda: None, on_quit=lambda: None)

    # 1. Fallback menu text
    assert tray._format_menu_status(None) == "Today: Calculating Screen Time..."

    # 2. Formatted menu text
    stats = {
        "true_exposure_formatted": "3h 20m",
        "second_screening_formatted": "45m",
        "device_count": 2,
    }
    assert tray._format_menu_status(stats) == "Today: 3h 20m Screen Time (45m Overlap)"

    # 3. Fallback when second_screening_formatted is omitted
    stats_no_overlap = {
        "true_exposure_formatted": "1h 00m",
    }
    assert tray._format_menu_status(stats_no_overlap) == "Today: 1h 00m Screen Time (0m Overlap)"


def test_tray_fetch_stats_resilience(monkeypatch):
    tray = OmniScreenTray(
        on_open_dashboard=lambda: None,
        on_quit=lambda: None,
        hub_url="http://127.0.0.1:8765",
    )

    # Simulate network failure -> returns None cleanly, zero uncaught exceptions
    monkeypatch.setattr("requests.get", MagicMock(side_effect=Exception("Connection refused")))
    assert tray._fetch_stats() is None

    # Simulate successful response -> returns parsed json
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"true_exposure_formatted": "2h"}
    monkeypatch.setattr("requests.get", MagicMock(return_value=mock_resp))
    assert tray._fetch_stats() == {"true_exposure_formatted": "2h"}


def test_tray_stop_lifecycle():
    tray = OmniScreenTray(on_open_dashboard=lambda: None, on_quit=lambda: None)
    mock_icon = MagicMock()
    tray._icon = mock_icon
    tray._running = True

    tray.stop()
    assert tray._running is False
    mock_icon.stop.assert_called_once()


def test_tray_action_handlers():
    """Verify that tray menu callbacks invoke user callbacks and stop signals accurately."""
    mock_open = MagicMock()
    mock_quit = MagicMock()
    tray = OmniScreenTray(on_open_dashboard=mock_open, on_quit=mock_quit)
    mock_icon = MagicMock()
    tray._icon = mock_icon
    tray._running = True

    # 1. Open dashboard callback
    tray._handle_open(mock_icon, None)
    mock_open.assert_called_once()

    # 2. Quit callback triggers both on_quit and stop()
    tray._handle_quit(mock_icon, None)
    mock_quit.assert_called_once()
    assert tray._running is False
    mock_icon.stop.assert_called_once()


def test_tray_toggle_autostart(monkeypatch):
    """Verify autostart toggle flips registry state and refreshes tray menu."""
    tray = OmniScreenTray(on_open_dashboard=lambda: None, on_quit=lambda: None)
    mock_icon = MagicMock()

    # Mock autostart enabled -> disabled
    monkeypatch.setattr("hub.tray.is_autostart_enabled", lambda: True)
    mock_set = MagicMock()
    monkeypatch.setattr("hub.tray.set_autostart", mock_set)

    tray._toggle_autostart(mock_icon, None)
    mock_set.assert_called_once_with(False)
    mock_icon.update_menu.assert_called_once()


def test_autostart_command_resolution(monkeypatch):
    """Test autostart command string generation for frozen and source environments."""
    # 1. When frozen as OmniScreen.exe
    monkeypatch.setattr("hub.tray.is_frozen", lambda: True)
    cmd_frozen = _get_autostart_command()
    assert cmd_frozen.endswith('--background"') or cmd_frozen.endswith("--background'") or '--background' in cmd_frozen
    assert str(sys.executable) in cmd_frozen

    # 2. When running from Python source
    monkeypatch.setattr("hub.tray.is_frozen", lambda: False)
    cmd_source = _get_autostart_command()
    assert "main.py" in cmd_source
    assert "--background" in cmd_source


def test_autostart_registry_operations(monkeypatch):
    """Verify safe winreg handling, including exceptions and missing keys."""
    if sys.platform != "win32":
        pytest.skip("Windows only test")

    import winreg

    # 1. is_autostart_enabled: Value found
    mock_key = MagicMock()
    monkeypatch.setattr(winreg, "OpenKey", MagicMock(return_value=mock_key))
    monkeypatch.setattr(winreg, "QueryValueEx", MagicMock(return_value=('"C:\\OmniScreen.exe" --background', 1)))
    assert is_autostart_enabled() is True

    # 2. is_autostart_enabled: Key not found / exception
    monkeypatch.setattr(winreg, "OpenKey", MagicMock(side_effect=FileNotFoundError("Key not found")))
    assert is_autostart_enabled() is False

    # 3. set_autostart(True): Sets value in registry
    mock_set_val = MagicMock()
    monkeypatch.setattr(winreg, "OpenKey", MagicMock(return_value=mock_key))
    monkeypatch.setattr(winreg, "SetValueEx", mock_set_val)
    assert set_autostart(True) is True
    assert mock_set_val.called

    # 4. set_autostart(False): Deletes value safely
    mock_del_val = MagicMock()
    monkeypatch.setattr(winreg, "DeleteValue", mock_del_val)
    assert set_autostart(False) is True
    assert mock_del_val.called


def test_ensure_default_autostart_once(tmp_path, monkeypatch):
    """Verify first-run autostart initialization creates marker file and only runs once."""
    monkeypatch.setattr("sys.platform", "win32")
    monkeypatch.setattr("hub.tray.is_frozen", lambda: True)
    monkeypatch.setattr("hub.tray.get_user_data_dir", lambda: tmp_path)
    mock_set = MagicMock(return_value=True)
    monkeypatch.setattr("hub.tray.set_autostart", mock_set)

    # First run: marker does not exist -> enables autostart and creates marker
    marker = tmp_path / ".autostart_initialized"
    assert not marker.exists()
    ensure_default_autostart_once()
    assert mock_set.call_count == 1
    assert marker.exists()

    # Second run: marker exists -> no-op, set_autostart not called again
    ensure_default_autostart_once()
    assert mock_set.call_count == 1


def test_load_tray_image_asset_and_fallback(tmp_path, monkeypatch):
    """Verify that _load_tray_image loads the PNG asset when present and falls back to generated RGBA."""
    # 1. Normal asset present
    img = _load_tray_image()
    assert isinstance(img, Image.Image)
    assert img.mode == "RGBA"

    # 2. Asset missing fallback
    monkeypatch.setattr("hub.tray.get_bundle_assets_dir", lambda: tmp_path)
    fallback_img = _load_tray_image()
    assert isinstance(fallback_img, Image.Image)
    assert fallback_img.mode == "RGBA"
    assert fallback_img.size == (64, 64)


def test_tray_weekly_report_notification_sunday_only(monkeypatch):
    """Verify Sunday morning (from 08:00) tray alert fires once per ISO week when enabled."""
    from datetime import datetime
    from unittest.mock import MagicMock

    tray = OmniScreenTray(on_open_dashboard=lambda: None, on_quit=lambda: None)
    tray._icon = MagicMock()
    saved_weeks = []

    monkeypatch.setattr(
        "hub.tray.update_weekly_report_prefs",
        lambda **kw: saved_weeks.append(kw.get("last_notified_week")) or {"enabled": True, "last_notified_week": kw.get("last_notified_week", "")},
    )

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "week_key": "2026-W52",
        "notifications_enabled": True,
        "last_notified_week": "",
        "notification_title": "OmniScreen Weekly Report",
        "notification_body": "You've used your screens 20 minutes less than last week",
    }
    monkeypatch.setattr("hub.tray.requests.get", lambda *a, **kw: mock_resp)

    # Not Sunday -> skips
    assert tray.maybe_notify_weekly_report(now=datetime(2026, 12, 24, 9, 0)) is False
    # Sunday early morning (< 08:00) -> skips
    assert tray.maybe_notify_weekly_report(now=datetime(2026, 12, 27, 7, 30)) is False
    # Sunday morning (>= 08:00) -> fires once
    assert tray.maybe_notify_weekly_report(now=datetime(2026, 12, 27, 8, 30)) is True
    tray._icon.notify.assert_called_once_with(
        "You've used your screens 20 minutes less than last week",
        title="OmniScreen Weekly Report",
    )
    assert saved_weeks == ["2026-W52"]

    # Already notified for this week -> deduplicated
    mock_resp.json.return_value["last_notified_week"] = "2026-W52"
    assert tray.maybe_notify_weekly_report(now=datetime(2026, 12, 27, 9, 0)) is False
    assert tray._icon.notify.call_count == 1


def test_tray_menu_status_with_focus_score():
    tray = OmniScreenTray(on_open_dashboard=lambda: None, on_quit=lambda: None)

    stats = {
        "true_exposure_formatted": "4h 12m",
        "second_screening_formatted": "18m",
        "focus_score_percent": 62.4,
    }
    assert tray._format_menu_status(stats) == "Today: 4h 12m (18m Overlap, 62% Focus)"

    # Rounding up and 0% edge case
    assert tray._format_menu_status({
        "true_exposure_formatted": "1h 05m",
        "second_screening_formatted": "0m",
        "focus_score_percent": 74.6,
    }) == "Today: 1h 05m (0m Overlap, 75% Focus)"
    assert tray._format_menu_status({
        "true_exposure_formatted": "30m",
        "second_screening_formatted": "0m",
        "focus_score_percent": 0,
    }) == "Today: 30m (0m Overlap, 0% Focus)"

    # Non-numeric / None / NaN / bool focus_score_percent safely falls back
    for bad_focus in (None, "62%", True, float("nan")):
        assert tray._format_menu_status({
            "true_exposure_formatted": "2h 00m",
            "second_screening_formatted": "10m",
            "focus_score_percent": bad_focus,
        }) == "Today: 2h 00m Screen Time (10m Overlap)"

    # Reads from cached _latest_stats when stats argument is omitted
    tray._latest_stats = stats
    assert tray._format_menu_status() == "Today: 4h 12m (18m Overlap, 62% Focus)"


def test_tray_weekly_menu_status_and_fetch_fallback(monkeypatch):
    tray = OmniScreenTray(on_open_dashboard=lambda: None, on_quit=lambda: None)

    # Default fallback when unavailable or missing/empty notification_body
    assert tray._format_weekly_menu_status() == "Weekly: Calculating..."
    assert tray._format_weekly_menu_status({}) == "Weekly: Calculating..."
    assert tray._format_weekly_menu_status({"notification_body": "   "}) == "Weekly: Calculating..."
    assert tray._format_weekly_menu_status({"notification_body": None}) == "Weekly: Calculating..."

    # Formatted when notification_body is present
    report = {"notification_body": "You've used your screens 15m less than last week"}
    assert (
        tray._format_weekly_menu_status(report)
        == "Weekly: You've used your screens 15m less than last week"
    )
    tray._latest_weekly = report
    assert (
        tray._format_weekly_menu_status()
        == "Weekly: You've used your screens 15m less than last week"
    )

    # _fetch_weekly_report handles network failure and non-200 safely
    monkeypatch.setattr("hub.tray.requests.get", MagicMock(side_effect=Exception("Connection refused")))
    assert tray._fetch_weekly_report() is None

    bad_resp = MagicMock(status_code=500)
    monkeypatch.setattr("hub.tray.requests.get", MagicMock(return_value=bad_resp))
    assert tray._fetch_weekly_report() is None

    ok_resp = MagicMock(status_code=200)
    ok_resp.json.return_value = report
    monkeypatch.setattr("hub.tray.requests.get", MagicMock(return_value=ok_resp))
    assert tray._fetch_weekly_report() == report


def test_tray_menu_includes_today_and_weekly_status_rows(monkeypatch):
    created_items = []

    class FakeMenuItem:
        def __init__(self, text, action=None, enabled=True, default=False, checked=None):
            self.text = text
            self.action = action
            self.enabled = enabled
            self.default = default
            self.checked = checked
            created_items.append(self)

    class FakeMenu:
        SEPARATOR = object()

        def __init__(self, *items):
            self.items = items

    class FakeIcon:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def run(self):
            pass

        def stop(self):
            pass

    fake_pystray = MagicMock(Menu=FakeMenu, MenuItem=FakeMenuItem, Icon=FakeIcon)
    monkeypatch.setitem(sys.modules, "pystray", fake_pystray)

    tray = OmniScreenTray(on_open_dashboard=lambda: None, on_quit=lambda: None)
    tray._latest_stats = {
        "true_exposure_formatted": "2h 15m",
        "second_screening_formatted": "12m",
        "focus_score_percent": 68,
    }
    tray._latest_weekly = {
        "notification_body": "You've used your screens 10m less than last week",
    }
    monkeypatch.setattr(tray, "_stats_update_worker", lambda: None)

    assert tray.run_blocking() is True
    assert created_items[0].enabled is False
    assert created_items[0].text(created_items[0]) == "Today: 2h 15m (12m Overlap, 68% Focus)"
    assert created_items[1].enabled is False
    assert (
        created_items[1].text(created_items[1])
        == "Weekly: You've used your screens 10m less than last week"
    )


def test_tray_omnilock_leisure_budget_notifies_once_per_day():
    from datetime import datetime
    tray = OmniScreenTray(on_open_dashboard=lambda: None, on_quit=lambda: None)
    tray._icon = MagicMock()

    under_stats = {
        "leisure_alert_minutes": 60,
        "leisure_alert_triggered": False,
        "leisure_formatted": "30m",
    }
    assert tray.maybe_notify_leisure_budget(under_stats, now=datetime(2026, 12, 28, 12, 0)) is False
    tray._icon.notify.assert_not_called()

    over_stats = {
        "leisure_alert_minutes": 60,
        "leisure_alert_triggered": True,
        "leisure_formatted": "1h 05m",
    }
    assert tray.maybe_notify_leisure_budget(over_stats, now=datetime(2026, 12, 28, 13, 0)) is True
    assert tray._icon.notify.call_count == 1
    assert "1h 05m" in tray._icon.notify.call_args[0][0]

    # Duplicate check on same calendar date stays silent
    assert tray.maybe_notify_leisure_budget(over_stats, now=datetime(2026, 12, 28, 15, 0)) is False
    assert tray._icon.notify.call_count == 1

    # Next calendar day triggers cleanly again
    assert tray.maybe_notify_leisure_budget(over_stats, now=datetime(2026, 12, 29, 11, 0)) is True
    assert tray._icon.notify.call_count == 2


def test_tray_toggle_floating_widget(tmp_path, monkeypatch):
    monkeypatch.setattr("hub.widget.get_user_data_dir", lambda: tmp_path)
    monkeypatch.setattr("hub.widget.DesktopMiniWidget.start", lambda self: True)
    monkeypatch.setattr("hub.widget.DesktopMiniWidget.stop_window", lambda self: None)

    tray = OmniScreenTray(on_open_dashboard=lambda: None, on_quit=lambda: None)
    mock_icon = MagicMock()
    tray._icon = mock_icon

    assert tray._widget.is_enabled() is False
    tray._toggle_widget(mock_icon, None)
    assert tray._widget.is_enabled() is True
    assert mock_icon.update_menu.called

    tray._toggle_widget(mock_icon, None)
    assert tray._widget.is_enabled() is False
