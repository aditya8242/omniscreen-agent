import pytest
from hub.overlap import (
    merge_intervals,
    total_interval_seconds,
    intersect_intervals,
    compute_reality,
    format_duration
)

def test_format_duration():
    assert format_duration(0) == "0m"
    assert format_duration(29.9) == "0m"
    assert format_duration(30) == "1m"
    assert format_duration(150) == "3m"
    assert format_duration(3630) == "1h 1m"
    assert format_duration(59) == "1m"
    assert format_duration(3600) == "1h 0m"
    assert format_duration(3660) == "1h 1m"
    assert format_duration(7200) == "2h 0m"

def test_merge_intervals_disjoint():
    intervals = [(100.0, 200.0), (300.0, 400.0)]
    merged = merge_intervals(intervals)
    assert len(merged) == 2
    assert merged[0] == (100.0, 200.0)
    assert merged[1] == (300.0, 400.0)
    assert total_interval_seconds(merged) == 200.0

def test_merge_intervals_overlapping():
    # 100 to 250, and 200 to 350 -> union is 100 to 350 (250s)
    intervals = [(100.0, 250.0), (200.0, 350.0)]
    merged = merge_intervals(intervals)
    assert len(merged) == 1
    assert merged[0] == (100.0, 350.0)
    assert total_interval_seconds(merged) == 250.0

def test_merge_intervals_subset():
    # 100 to 500, and 200 to 300 -> union is 100 to 500
    intervals = [(100.0, 500.0), (200.0, 300.0)]
    merged = merge_intervals(intervals)
    assert len(merged) == 1
    assert merged[0] == (100.0, 500.0)
    assert total_interval_seconds(merged) == 400.0

def test_intersect_intervals():
    # Primary (PC): 1000 to 2000
    # Mobile (Phone): 1500 to 2500
    # Overlap should be 1500 to 2000 (500s)
    primary = [(1000.0, 2000.0)]
    mobile = [(1500.0, 2500.0)]
    intersections = intersect_intervals(primary, mobile)
    assert len(intersections) == 1
    assert intersections[0] == (1500.0, 2000.0)
    assert total_interval_seconds(intersections) == 500.0

def test_intersect_intervals_multiple():
    # Primary: [100, 200], [300, 400]
    # Mobile: [50, 150], [350, 500]
    # Intersections: [100, 150] (50s) and [350, 400] (50s) -> total 100s
    primary = [(100.0, 200.0), (300.0, 400.0)]
    mobile = [(50.0, 150.0), (350.0, 500.0)]
    intersections = intersect_intervals(primary, mobile)
    assert len(intersections) == 2
    assert intersections[0] == (100.0, 150.0)
    assert intersections[1] == (350.0, 400.0)
    assert total_interval_seconds(intersections) == 100.0

def test_compute_reality_end_to_end():
    day_start = 1000.0
    day_end = 5000.0
    
    sessions = [
        # PC: 1000 to 2000 (1000s)
        {"device_id": "pc1", "device_name": "Workstation PC", "device_type": "pc", "start_ts": 1000.0, "end_ts": 2000.0, "app_name": "VS Code"},
        # Phone: 1500 to 2500 (1000s)
        {"device_id": "phone1", "device_name": "Pixel 8", "device_type": "android", "start_ts": 1500.0, "end_ts": 2500.0, "app_name": "WhatsApp"},
        # TV: 3000 to 4000 (1000s)
        {"device_id": "tv1", "device_name": "Living Room TV", "device_type": "tv", "start_ts": 3000.0, "end_ts": 4000.0, "app_name": "Netflix"}
    ]
    
    res = compute_reality(sessions, day_start, day_end, "2026-11-17")
    
    # Raw total = 1000 (PC) + 1000 (Phone) + 1000 (TV) = 3000s
    assert res["raw_total_seconds"] == 3000.0
    
    # True exposure (union):
    # [1000, 2500] (1500s) + [3000, 4000] (1000s) = 2500s
    assert res["true_exposure_seconds"] == 2500.0
    
    # Second-screening overlap (intersection of [PC + TV] and [Phone]):
    # Primary = [1000, 2000] + [3000, 4000]
    # Mobile = [1500, 2500]
    # Intersection = [1500, 2000] = 500s
    assert res["second_screening_seconds"] == 500.0
    
    # 3 distinct devices
    assert res["device_count"] == 3

    # Timeline swimlanes should match exact normalized [0..100] percentages across [1000..5000]
    tl = res["timeline"]
    assert len(tl["pc"]) == 1
    assert tl["pc"][0]["start_pct"] == 0.0
    assert tl["pc"][0]["width_pct"] == 25.0
    assert tl["pc"][0]["duration_seconds"] == 1000.0

    assert len(tl["mobile"]) == 1
    assert tl["mobile"][0]["start_pct"] == 12.5
    assert tl["mobile"][0]["width_pct"] == 25.0

    assert len(tl["tv"]) == 1
    assert tl["tv"][0]["start_pct"] == 50.0
    assert tl["tv"][0]["width_pct"] == 25.0

    # Overlap between PC [1000..2000] and Phone [1500..2500] is [1500..2000] -> 12.5% to +12.5%
    assert len(tl["overlap"]) == 1
    assert tl["overlap"][0]["start_pct"] == 12.5
    assert tl["overlap"][0]["width_pct"] == 12.5
    assert tl["overlap"][0]["duration_seconds"] == 500.0


def test_compute_reality_timeline_merges_contiguous_blocks():
    day_start = 0.0
    day_end = 86400.0
    sessions = [
        {"device_id": "pc1", "device_name": "PC", "device_type": "pc", "start_ts": 3600.0, "end_ts": 5400.0, "app_name": "Code"},
        {"device_id": "pc1", "device_name": "PC", "device_type": "pc", "start_ts": 5400.0, "end_ts": 7200.0, "app_name": "Chrome"},
    ]
    res = compute_reality(sessions, day_start, day_end, "2026-12-04")
    pc_lane = res["timeline"]["pc"]
    assert len(pc_lane) == 1
    assert pc_lane[0]["duration_seconds"] == 3600.0
    assert pc_lane[0]["duration_formatted"] == "1h 0m"
    assert res["timeline"]["overlap"] == []


def test_compute_reality_respects_custom_ssi_alert_threshold():
    day_start = 1000.0
    day_end = 5000.0
    sessions = [
        {"device_id": "pc1", "device_name": "PC", "device_type": "pc", "start_ts": 1000.0, "end_ts": 2000.0, "app_name": "Code"},
        {"device_id": "phone1", "device_name": "Phone", "device_type": "android", "start_ts": 1500.0, "end_ts": 2500.0, "app_name": "Chat"},
    ]
    # raw = 2000s, true = 1500s -> ssi = 33.3%
    res_relaxed = compute_reality(sessions, day_start, day_end, "2026-12-07", ssi_alert_threshold=40.0)
    assert res_relaxed["ssi_percent"] == 33.3
    assert res_relaxed["ssi_status"] == "Some Overlap"
    assert res_relaxed["ssi_color"] == "#FF9F0A"

    # Strict threshold triggers High Overlap at 20.0%
    res_strict = compute_reality(sessions, day_start, day_end, "2026-12-07", ssi_alert_threshold=20.0)
    assert res_strict["ssi_status"] == "High Overlap"
    assert res_strict["ssi_color"] == "#FF453A"

    # Edge case: 0.0% SSI remains Good Focus even when threshold is 0.0%
    zero_overlap = compute_reality([sessions[0]], day_start, day_end, "2026-12-07", ssi_alert_threshold=0.0)
    assert zero_overlap["ssi_percent"] == 0.0
    assert zero_overlap["ssi_status"] == "Good Focus"
    assert zero_overlap["ssi_color"] == "#30D158"


def test_compute_app_leaderboard_aggregates_and_filters_by_device():
    from hub.overlap import compute_app_leaderboard

    day_start = 1000.0
    day_end = 10000.0
    sessions = [
        {"device_id": "pc1", "device_name": "Work PC", "device_type": "pc", "start_ts": 500.0, "end_ts": 2800.0, "app_name": "chrome.exe"},
        {"device_id": "phone1", "device_name": "Pixel", "device_type": "android", "start_ts": 3000.0, "end_ts": 4200.0, "app_name": "YouTube"},
        {"device_id": "pc1", "device_name": "Work PC", "device_type": "pc", "start_ts": 4000.0, "end_ts": 5200.0, "app_name": "YouTube"},
        {"device_id": "pc1", "device_name": "Work PC", "device_type": "pc", "start_ts": 6000.0, "end_ts": 6600.0, "app_name": "VS Code"},
    ]

    board = compute_app_leaderboard(sessions, day_start, day_end, date_str="2026-12-17")
    assert board["app_count"] == 3
    assert board["total_seconds"] == 4800.0
    assert [d["device_id"] for d in board["devices"]] == ["phone1", "pc1"]

    # Ranked by duration: YouTube (2400s, 50%), Google Chrome (1800s clamped, 37.5%), VS Code (600s, 12.5%)
    assert [a["app_name"] for a in board["apps"]] == ["YouTube", "Google Chrome", "VS Code"]
    assert [a["rank"] for a in board["apps"]] == [1, 2, 3]
    assert [a["share_percent"] for a in board["apps"]] == [50.0, 37.5, 12.5]
    assert board["apps"][0]["session_count"] == 2
    assert len(board["apps"][0]["devices"]) == 2

    # Filtering by single device preserves full available_devices list while scoping app shares
    filtered = compute_app_leaderboard(
        sessions,
        day_start,
        day_end,
        date_str="2026-12-17",
        device_id="phone1",
        category_overrides={"youtube": "Focus"},
    )
    assert filtered["device_id"] == "phone1"
    assert filtered["app_count"] == 1
    assert filtered["total_seconds"] == 1200.0
    assert filtered["apps"][0]["app_name"] == "YouTube"
    assert filtered["apps"][0]["share_percent"] == 100.0
    assert filtered["apps"][0]["category"] == "Focus"
    assert filtered["apps"][0]["is_overridden"] is True
    assert len(filtered["devices"]) == 2


def test_format_weekly_report_messages():
    from hub.overlap import format_weekly_delta_label, format_weekly_report_message

    assert format_weekly_delta_label(0) == "0 minutes"
    assert format_weekly_delta_label(60) == "1 minute"
    assert format_weekly_delta_label(45 * 60) == "45 minutes"
    assert format_weekly_delta_label(90 * 60) == "1h 30m"

    more = format_weekly_report_message(25 * 60, prev_active_days=3, subject="your phone")
    assert more["direction"] == "more"
    assert more["delta_minutes"] == 25
    assert more["notification_body"] == "You've used your phone 25 minutes more than last week"

    less = format_weekly_report_message(-40 * 60, prev_active_days=5, subject="your phone")
    assert less["direction"] == "less"
    assert less["delta_minutes"] == -40
    assert less["notification_body"] == "You've used your phone 40 minutes less than last week"

    same = format_weekly_report_message(15, prev_active_days=2, subject="your phone")
    assert same["direction"] == "same"
    assert same["notification_body"] == "Check your weekly report"

    no_base = format_weekly_report_message(3600, prev_active_days=0, subject="your phone")
    assert no_base["direction"] == "baseline_missing"
    assert no_base["notification_body"] == "Check your weekly report"


def test_compute_weekly_report_week_over_week_union():
    from datetime import datetime
    from hub.overlap import compute_weekly_report

    # Sunday 2026-12-27 -> full 7-day Mon..Sun window (Dec 21..27 vs Dec 14..20)
    prev_day = datetime(2026, 12, 16, 10, 0, 0).timestamp()
    curr_day = datetime(2026, 12, 23, 10, 0, 0).timestamp()

    sessions = [
        # Last week: 1800s combined
        {"device_id": "pc", "device_name": "PC", "device_type": "pc", "start_ts": prev_day, "end_ts": prev_day + 1800, "app_name": "code.exe"},
        # This week: overlapping PC + Android over 2700s -> merged union = 2700s (900s = 15 minutes more)
        {"device_id": "pc", "device_name": "PC", "device_type": "pc", "start_ts": curr_day, "end_ts": curr_day + 2700, "app_name": "code.exe"},
        {"device_id": "mob", "device_name": "Phone", "device_type": "android", "start_ts": curr_day + 600, "end_ts": curr_day + 1800, "app_name": "Chrome"},
    ]

    rep = compute_weekly_report(sessions, reference_date="2026-12-27")
    assert rep["week_key"] == "2026-W52"
    assert rep["compared_days"] == 7
    assert rep["is_complete_week"] is True
    assert rep["current_week"]["total_seconds"] == 2700.0
    assert rep["previous_week"]["total_seconds"] == 1800.0
    assert rep["direction"] == "more"
    assert rep["delta_minutes"] == 15
    assert rep["notification_body"] == "You've used your screens 15 minutes more than last week"
    assert [a["app_name"] for a in rep["current_week"]["top_apps"]][:2] == ["VS Code", "Chrome"]


def test_omnilock_leisure_budget_threshold():
    day_start = 1000.0
    day_end = 10000.0
    sessions = [
        {"device_id": "pc", "device_name": "PC", "device_type": "pc", "start_ts": 2000.0, "end_ts": 5600.0, "app_name": "YouTube"},  # 60m Leisure
        {"device_id": "pc", "device_name": "PC", "device_type": "pc", "start_ts": 6000.0, "end_ts": 7800.0, "app_name": "VS Code"},  # 30m Focus
    ]

    # Disabled by default (0 minutes)
    off_res = compute_reality(sessions, day_start, day_end, "2026-12-28", leisure_alert_minutes=0)
    assert off_res["leisure_seconds"] == 3600.0
    assert off_res["leisure_formatted"] == "1h 0m"
    assert off_res["leisure_alert_minutes"] == 0
    assert off_res["leisure_alert_triggered"] is False

    # Under budget (90m limit vs 60m usage)
    under_res = compute_reality(sessions, day_start, day_end, "2026-12-28", leisure_alert_minutes=90)
    assert under_res["leisure_alert_triggered"] is False

    # Reached budget (60m limit vs 60m usage)
    over_res = compute_reality(sessions, day_start, day_end, "2026-12-28", leisure_alert_minutes=60)
    assert over_res["leisure_alert_minutes"] == 60
    assert over_res["leisure_alert_triggered"] is True


def test_app_leaderboard_filters_before_limiting_and_preserves_day_shares():
    from hub.overlap import compute_app_leaderboard

    sessions = [
        {"device_id": "pc", "app_name": "YouTube", "start_ts": 0, "end_ts": 600},
        {"device_id": "pc", "app_name": "Notes", "start_ts": 600, "end_ts": 700},
        {"device_id": "pc", "app_name": "VS Code", "start_ts": 700, "end_ts": 1000},
    ]
    options = {"category_overrides": {"notes": "Focus"}, "category": "fOcUs"}
    result = compute_app_leaderboard(sessions, 0, 1000, **options)
    assert [(row["rank"], row["app_name"]) for row in result["apps"]] == [
        (1, "VS Code"), (2, "Notes")
    ]
    limited = compute_app_leaderboard(sessions, 0, 1000, **options, limit=1)
    assert limited["apps"] == result["apps"][:1]
    assert limited["app_count"] == 1
    assert limited["total_seconds"] == 1000
    assert limited["apps"][0]["share_percent"] == 30.0
    with pytest.raises(ValueError, match="category"):
        compute_app_leaderboard([], 0, 1000, category="unknown")
