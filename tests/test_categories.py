import os
import sqlite3
import tempfile
import pytest

from hub.categories import classify_app, normalize_app_key
from hub.database import (
    init_db,
    get_app_category_overrides,
    set_app_category_override,
    delete_app_category_override,
)
from hub.overlap import compute_reality


def test_default_app_classification():
    assert normalize_app_key("Code.exe") == "code"
    assert classify_app("VS Code", "pc") == "Focus"
    assert classify_app("code.exe", "pc") == "Focus"
    assert classify_app("Obsidian", "pc") == "Focus"
    assert classify_app("WhatsApp", "android") == "Communication"
    assert classify_app("Discord", "pc") == "Communication"
    assert classify_app("YouTube", "android") == "Leisure"
    assert classify_app("Steam", "pc") == "Leisure"
    assert classify_app("HDMI 1", "tv") == "Leisure"
    assert classify_app("Google Chrome", "pc") == "Other"
    assert classify_app("RandomInternalTool", "pc") == "Other"


def test_category_overrides_database_lifecycle():
    with tempfile.TemporaryDirectory() as tmp:
        db_path = os.path.join(tmp, "cats.db")
        # Legacy DB without app_categories table falls back safely
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE devices (device_id TEXT PRIMARY KEY)")
        conn.commit()
        conn.close()
        assert get_app_category_overrides(db_path=db_path) == {}

        init_db(db_path=db_path)
        overrides = set_app_category_override("Google Chrome", "Focus", db_path=db_path)
        assert overrides == {"google chrome": "Focus"}
        assert get_app_category_overrides(db_path=db_path) == {"google chrome": "Focus"}

        # Updating an override overwrites cleanly
        set_app_category_override("Google Chrome", "Leisure", db_path=db_path)
        assert get_app_category_overrides(db_path=db_path) == {"google chrome": "Leisure"}

        # Deleting removes override
        assert delete_app_category_override("Google Chrome", db_path=db_path) is True
        assert get_app_category_overrides(db_path=db_path) == {}

        with pytest.raises(ValueError):
            set_app_category_override("Chrome", "InvalidBucket", db_path=db_path)
        with pytest.raises(ValueError):
            set_app_category_override("   ", "Focus", db_path=db_path)


def test_compute_reality_focus_score_and_overrides():
    day_start = 1000.0
    day_end = 10000.0
    sessions = [
        {"device_id": "pc1", "device_name": "PC", "device_type": "pc", "start_ts": 1000.0, "end_ts": 2800.0, "app_name": "VS Code"},
        {"device_id": "pc1", "device_name": "PC", "device_type": "pc", "start_ts": 3000.0, "end_ts": 4800.0, "app_name": "Google Chrome"},
        {"device_id": "mob1", "device_name": "Phone", "device_type": "android", "start_ts": 5000.0, "end_ts": 6800.0, "app_name": "Instagram"},
        {"device_id": "mob1", "device_name": "Phone", "device_type": "android", "start_ts": 7000.0, "end_ts": 7900.0, "app_name": "WhatsApp"},
    ]
    # 1800s Focus + 1800s Other + 1800s Leisure + 900s Communication = 6300s -> Focus = 28.6%
    res = compute_reality(sessions, day_start, day_end, "2026-12-10")
    assert res["focus_seconds"] == 1800.0
    assert res["focus_score_percent"] == 28.6
    cat_map = {c["category"]: c for c in res["categories"]}
    assert cat_map["Focus"]["seconds"] == 1800.0
    assert cat_map["Other"]["seconds"] == 1800.0
    assert cat_map["Leisure"]["seconds"] == 1800.0
    assert cat_map["Communication"]["seconds"] == 900.0

    # Reclassifying Google Chrome -> Focus increases Focus to 3600s / 6300s = 57.1%
    res_overridden = compute_reality(
        sessions,
        day_start,
        day_end,
        "2026-12-10",
        category_overrides={"google chrome": "Focus"},
    )
    assert res_overridden["focus_seconds"] == 3600.0
    assert res_overridden["focus_score_percent"] == 57.1
    chrome_row = next(a for a in res_overridden["classified_apps"] if a["app_name"] == "Google Chrome")
    assert chrome_row["category"] == "Focus"
    assert chrome_row["is_overridden"] is True


@pytest.mark.parametrize(
    "app_name,device_type,expected",
    [
        ("Zed", "pc", "Focus"),
        ("Neovim", "pc", "Focus"),
        ("nvim.exe", "pc", "Focus"),
        ("WebStorm", "pc", "Focus"),
        ("Docker Desktop", "pc", "Focus"),
        ("Insomnia", "pc", "Focus"),
        ("DaVinci Resolve", "pc", "Focus"),
        ("GIMP", "pc", "Focus"),
        ("OBS Studio", "pc", "Focus"),
        ("Element", "android", "Communication"),
        ("Microsoft Outlook", "pc", "Communication"),
        ("Hulu", "android", "Leisure"),
        ("EpicGamesLauncher.exe", "pc", "Leisure"),
        ("GOG Galaxy", "pc", "Leisure"),
        ("Ubisoft Connect", "pc", "Leisure"),
    ],
)
def test_expanded_default_app_classification(app_name, device_type, expected):
    assert classify_app(app_name, device_type) == expected

def test_expanded_creative_apps():
    assert classify_app("Affinity Photo", "pc") == "Focus"
    assert classify_app("Krita", "pc") == "Focus"



