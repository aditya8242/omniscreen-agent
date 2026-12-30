import json
import math
from hub import widget


def test_widget_prefs_persistence(tmp_path, monkeypatch):
    monkeypatch.setattr("hub.widget.get_user_data_dir", lambda: tmp_path)

    # Default state before any prefs file exists
    assert widget.load_widget_prefs() == {"enabled": False, "x": None, "y": None}

    saved = widget.save_widget_prefs(enabled=True, x=120, y=340)
    assert saved == {"enabled": True, "x": 120, "y": 340}
    raw = json.loads((tmp_path / "widget_prefs.json").read_text(encoding="utf-8"))
    assert raw == {"enabled": True, "x": 120, "y": 340}

    # Partial update preserves existing coordinates
    saved2 = widget.save_widget_prefs(enabled=False)
    assert saved2 == {"enabled": False, "x": 120, "y": 340}


def test_format_widget_display_variants():
    assert widget.format_widget_display(None) == ("--", "Syncing reality...")
    assert widget.format_widget_display({}) == ("--", "Syncing reality...")

    full = {
        "true_exposure_formatted": "4h 12m",
        "ssi_percent": 18.4,
        "focus_score_percent": 62.6,
    }
    assert widget.format_widget_display(full) == ("4h 12m", "18% overlap · 63% focus")

    # Missing/NaN/bool metrics fall back cleanly to device count
    bad = {
        "true_exposure_formatted": "1h 05m",
        "ssi_percent": True,
        "focus_score_percent": float("nan"),
        "device_count": 2,
    }
    assert widget.format_widget_display(bad) == ("1h 05m", "2 devices")


def test_desktop_mini_widget_toggle_and_headless_fallback(tmp_path, monkeypatch):
    monkeypatch.setattr("hub.widget.get_user_data_dir", lambda: tmp_path)
    monkeypatch.setattr(widget.DesktopMiniWidget, "start", lambda self: True)
    monkeypatch.setattr(widget.DesktopMiniWidget, "stop_window", lambda self: None)

    changes = []
    w = widget.DesktopMiniWidget(
        on_open_dashboard=lambda: None,
        on_visibility_change=lambda state: changes.append(state),
    )
    assert w.is_enabled() is False

    w.update_stats({"true_exposure_formatted": "2h 30m", "ssi_percent": 10.0, "focus_score_percent": 75.0})
    assert w._display == ("2h 30m", "10% overlap · 75% focus")

    assert w.set_enabled(True) is True
    assert w.is_enabled() is True
    assert widget.load_widget_prefs()["enabled"] is True

    assert w.set_enabled(False) is False
    assert w.is_enabled() is False
    assert changes == [True, False]
