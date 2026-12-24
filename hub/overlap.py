from datetime import datetime
from typing import List, Tuple, Dict, Any, Optional
from hub.categories import VALID_CATEGORIES, CATEGORY_COLORS, classify_app, normalize_app_key

_LEGACY_EXE_MAP = {
    "msedge.exe": "Microsoft Edge",
    "chrome.exe": "Google Chrome",
    "brave.exe": "Brave",
    "firefox.exe": "Firefox",
    "code.exe": "VS Code",
    "antigravity.exe": "Antigravity",
    "windowsterminal.exe": "Terminal",
    "powershell.exe": "PowerShell",
    "pwsh.exe": "PowerShell",
    "cmd.exe": "Command Prompt",
    "explorer.exe": "File Explorer",
    "spotify.exe": "Spotify",
    "discord.exe": "Discord",
    "whatsapp.exe": "WhatsApp",
}

def _clean_app_display_name(app_name: str, dev_type: str) -> str:
    clean = (app_name or "Unknown").strip()
    if dev_type == "pc":
        low = clean.lower()
        if low in _LEGACY_EXE_MAP:
            return _LEGACY_EXE_MAP[low]
        if low.endswith(".exe"):
            stripped = clean[:-4]
            return stripped.capitalize() if stripped.islower() else stripped
    return clean or "Unknown"

def format_duration(seconds: float) -> str:
    s = max(0.0, float(seconds or 0.0))
    if s < 30.0:
        return "0m"
    total_minutes = int((s + 30.0) // 60.0)
    hours = total_minutes // 60
    minutes = total_minutes % 60
    if hours > 0:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"

def merge_intervals(intervals: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
    if not intervals:
        return []
    
    # Filter invalid intervals and sort by start timestamp
    valid = [(s, e) for s, e in intervals if e > s]
    if not valid:
        return []
        
    sorted_intervals = sorted(valid, key=lambda x: x[0])
    merged = [sorted_intervals[0]]
    
    for curr_start, curr_end in sorted_intervals[1:]:
        prev_start, prev_end = merged[-1]
        if curr_start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, curr_end))
        else:
            merged.append((curr_start, curr_end))
            
    return merged

def total_interval_seconds(intervals: List[Tuple[float, float]]) -> float:
    return sum(end - start for start, end in intervals)

def intersect_intervals(
    intervals_a: List[Tuple[float, float]],
    intervals_b: List[Tuple[float, float]]
) -> List[Tuple[float, float]]:
    merged_a = merge_intervals(intervals_a)
    merged_b = merge_intervals(intervals_b)
    
    intersections: List[Tuple[float, float]] = []
    i = 0
    j = 0
    
    while i < len(merged_a) and j < len(merged_b):
        a_start, a_end = merged_a[i]
        b_start, b_end = merged_b[j]
        
        start = max(a_start, b_start)
        end = min(a_end, b_end)
        
        if start < end:
            intersections.append((start, end))
            
        if a_end < b_end:
            i += 1
        else:
            j += 1
            
    return intersections

def _serialize_timeline_segments(
    intervals: List[Tuple[float, float]],
    day_start_ts: float,
    day_end_ts: float
) -> List[Dict[str, Any]]:
    """
    Merge raw intervals and project them onto normalized [0..100] daily timeline percentages.
    """
    merged = merge_intervals(intervals)
    if not merged:
        return []

    day_span = max(1.0, float(day_end_ts) - float(day_start_ts))
    segments: List[Dict[str, Any]] = []
    for s, e in merged:
        clamped_s = max(float(day_start_ts), s)
        clamped_e = min(float(day_end_ts), e)
        if clamped_e <= clamped_s:
            continue
        dur = clamped_e - clamped_s
        segments.append({
            "start_ts": clamped_s,
            "end_ts": clamped_e,
            "start_pct": round(((clamped_s - float(day_start_ts)) / day_span) * 100.0, 2),
            "width_pct": round((dur / day_span) * 100.0, 2),
            "start_time": datetime.fromtimestamp(clamped_s).strftime("%H:%M"),
            "end_time": datetime.fromtimestamp(clamped_e).strftime("%H:%M"),
            "duration_seconds": round(dur, 1),
            "duration_formatted": format_duration(dur),
        })
    return segments


def compute_reality(
    sessions: List[Dict[str, Any]],
    day_start_ts: float,
    day_end_ts: float,
    date_str: str = "",
    ssi_alert_threshold: float = 25.0,
    category_overrides: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    device_data: Dict[str, Dict[str, Any]] = {}
    all_intervals: List[Tuple[float, float]] = []
    primary_intervals: List[Tuple[float, float]] = []
    pc_intervals: List[Tuple[float, float]] = []
    tv_intervals: List[Tuple[float, float]] = []
    mobile_intervals: List[Tuple[float, float]] = []
    
    for s in sessions:
        s_start = float(s["start_ts"])
        s_end = float(s["end_ts"])
        
        # Clamp to day boundary
        start = max(day_start_ts, s_start)
        end = min(day_end_ts, s_end)
        
        if end <= start:
            continue
            
        dev_id = str(s["device_id"])
        dev_type = str(s.get("device_type", "pc")).lower()
        dev_name = str(s.get("device_name", dev_id))
        app_name = _clean_app_display_name(str(s.get("app_name", "Unknown")), dev_type)
        
        if dev_id not in device_data:
            device_data[dev_id] = {
                "device_id": dev_id,
                "device_name": dev_name,
                "device_type": dev_type,
                "intervals": [],
                "app_durations": {}
            }
            
        device_data[dev_id]["intervals"].append((start, end))
        dur = end - start
        current_app_sec = device_data[dev_id]["app_durations"].get(app_name, 0.0)
        device_data[dev_id]["app_durations"][app_name] = current_app_sec + dur
        
        all_intervals.append((start, end))
        if dev_type == "pc":
            pc_intervals.append((start, end))
            primary_intervals.append((start, end))
        elif dev_type == "tv":
            tv_intervals.append((start, end))
            primary_intervals.append((start, end))
        elif dev_type in ("android", "ios"):
            mobile_intervals.append((start, end))

    # 1. Per-device merged totals, top apps, and category aggregation
    devices_summary = []
    raw_total_seconds = 0.0
    category_totals: Dict[str, float] = {cat: 0.0 for cat in VALID_CATEGORIES}
    app_totals_map: Dict[str, Dict[str, Any]] = {}

    for dev_id, d in sorted(device_data.items(), key=lambda x: x[1]["device_name"]):
        merged_dev = merge_intervals(d["intervals"])
        dev_active_sec = total_interval_seconds(merged_dev)
        raw_total_seconds += dev_active_sec

        sorted_apps = sorted(d["app_durations"].items(), key=lambda x: x[1], reverse=True)
        for app, sec in sorted_apps:
            cat = classify_app(app, d["device_type"], category_overrides)
            category_totals[cat] = category_totals.get(cat, 0.0) + sec
            app_key = normalize_app_key(app)
            if app_key not in app_totals_map:
                is_override = bool(
                    category_overrides and (
                        app_key in category_overrides or app.strip().lower() in category_overrides
                    )
                )
                app_totals_map[app_key] = {
                    "app_name": app,
                    "category": cat,
                    "seconds": 0.0,
                    "is_overridden": is_override,
                }
            app_totals_map[app_key]["seconds"] += sec

        top_apps = [
            {
                "app_name": app,
                "seconds": sec,
                "formatted": format_duration(sec),
                "category": classify_app(app, d["device_type"], category_overrides),
            }
            for app, sec in sorted_apps[:5]
        ]
        
        devices_summary.append({
            "device_id": dev_id,
            "device_name": d["device_name"],
            "device_type": d["device_type"],
            "seconds": dev_active_sec,
            "formatted": format_duration(dev_active_sec),
            "top_apps": top_apps
        })

    total_categorized_seconds = sum(category_totals.values())
    focus_seconds = round(category_totals.get("Focus", 0.0), 1)
    focus_score_percent = (
        round((focus_seconds / total_categorized_seconds) * 100.0, 1)
        if total_categorized_seconds > 0
        else 0.0
    )

    categories_breakdown = [
        {
            "category": cat,
            "seconds": round(category_totals[cat], 1),
            "formatted": format_duration(category_totals[cat]),
            "percent": (
                round((category_totals[cat] / total_categorized_seconds) * 100.0, 1)
                if total_categorized_seconds > 0
                else 0.0
            ),
            "color": CATEGORY_COLORS[cat],
        }
        for cat in VALID_CATEGORIES
    ]

    classified_apps = [
        {
            "app_name": item["app_name"],
            "category": item["category"],
            "seconds": round(item["seconds"], 1),
            "formatted": format_duration(item["seconds"]),
            "color": CATEGORY_COLORS[item["category"]],
            "is_overridden": item["is_overridden"],
        }
        for item in sorted(app_totals_map.values(), key=lambda x: x["seconds"], reverse=True)[:12]
    ]
        
    # 2. True Exposure (Interval Union across all devices)
    merged_all = merge_intervals(all_intervals)
    true_exposure_seconds = total_interval_seconds(merged_all)
    
    # 3. Second-Screening Overlap (Primary Screens vs Mobile Screens)
    second_screening_intersections = intersect_intervals(primary_intervals, mobile_intervals)
    second_screening_seconds = total_interval_seconds(second_screening_intersections)
    
    # 4. Second-Screening Index (SSI) & Cognitive Fragmentation Model (from Deep Research)
    if true_exposure_seconds > 0:
        ssi_percent = round(((raw_total_seconds - true_exposure_seconds) / true_exposure_seconds) * 100.0, 1)
    else:
        ssi_percent = 0.0

    high_cutoff = max(0.0, float(ssi_alert_threshold))
    moderate_cutoff = min(10.0, high_cutoff * 0.5)

    if ssi_percent <= 0.0 or (ssi_percent < moderate_cutoff and ssi_percent <= high_cutoff):
        ssi_status = "Good Focus"
        ssi_description = "Low screen overlap. You mostly used one device at a time."
        ssi_color = "#30D158"
    elif ssi_percent <= high_cutoff:
        ssi_status = "Some Overlap"
        ssi_description = "Occasional use of your phone while on another screen."
        ssi_color = "#FF9F0A"
    else:
        ssi_status = "High Overlap"
        ssi_description = "Lots of time spent using multiple screens at the exact same time."
        ssi_color = "#FF453A"
    
    return {
        "date": date_str,
        "true_exposure_seconds": true_exposure_seconds,
        "true_exposure_formatted": format_duration(true_exposure_seconds),
        "raw_total_seconds": raw_total_seconds,
        "raw_total_formatted": format_duration(raw_total_seconds),
        "second_screening_seconds": second_screening_seconds,
        "second_screening_formatted": format_duration(second_screening_seconds),
        "ssi_percent": ssi_percent,
        "ssi_status": ssi_status,
        "ssi_description": ssi_description,
        "ssi_color": ssi_color,
        "devices": devices_summary,
        "device_count": len(devices_summary),
        "focus_score_percent": focus_score_percent,
        "focus_seconds": focus_seconds,
        "focus_formatted": format_duration(focus_seconds),
        "categories": categories_breakdown,
        "classified_apps": classified_apps,
        "timeline": {
            "pc": _serialize_timeline_segments(pc_intervals, day_start_ts, day_end_ts),
            "mobile": _serialize_timeline_segments(mobile_intervals, day_start_ts, day_end_ts),
            "tv": _serialize_timeline_segments(tv_intervals, day_start_ts, day_end_ts),
            "overlap": _serialize_timeline_segments(second_screening_intersections, day_start_ts, day_end_ts),
        },
    }


def _preferred_app_label(existing: str, candidate: str) -> str:
    """Prefer mixed/upper-case display names over plain lowercase variants."""
    if existing.islower() and not candidate.islower():
        return candidate
    return existing


def compute_app_leaderboard(
    sessions: List[Dict[str, Any]],
    day_start_ts: float,
    day_end_ts: float,
    date_str: str = "",
    device_id: Optional[str] = None,
    category_overrides: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Aggregate ranked per-app screen time across all devices (or one device_id) for a day."""
    target_device_id = (device_id or "").strip() or None
    seen_devices: Dict[str, Dict[str, str]] = {}
    app_buckets: Dict[str, Dict[str, Any]] = {}

    for s in sessions:
        start = max(day_start_ts, float(s["start_ts"]))
        end = min(day_end_ts, float(s["end_ts"]))
        if end <= start:
            continue

        dev_id = str(s["device_id"])
        dev_type = str(s.get("device_type", "pc")).lower()
        dev_name = str(s.get("device_name", dev_id))
        if dev_id not in seen_devices:
            seen_devices[dev_id] = {
                "device_id": dev_id,
                "device_name": dev_name,
                "device_type": dev_type,
            }

        if target_device_id and dev_id != target_device_id:
            continue

        app_name = _clean_app_display_name(str(s.get("app_name", "Unknown")), dev_type)
        app_key = normalize_app_key(app_name)
        dur = end - start

        bucket = app_buckets.get(app_key)
        if bucket is None:
            is_override = bool(
                category_overrides and (
                    app_key in category_overrides or app_name.strip().lower() in category_overrides
                )
            )
            cat = classify_app(app_name, dev_type, category_overrides)
            bucket = {
                "app_key": app_key,
                "app_name": app_name,
                "category": cat,
                "color": CATEGORY_COLORS[cat],
                "is_overridden": is_override,
                "seconds": 0.0,
                "session_count": 0,
                "devices": {},
            }
            app_buckets[app_key] = bucket
        else:
            bucket["app_name"] = _preferred_app_label(bucket["app_name"], app_name)

        bucket["seconds"] += dur
        bucket["session_count"] += 1

        dev_entry = bucket["devices"].get(dev_id)
        if dev_entry is None:
            dev_entry = {
                "device_id": dev_id,
                "device_name": dev_name,
                "device_type": dev_type,
                "seconds": 0.0,
            }
            bucket["devices"][dev_id] = dev_entry
        dev_entry["seconds"] += dur

    grand_total = sum(b["seconds"] for b in app_buckets.values())
    ranked_rows = sorted(
        app_buckets.values(),
        key=lambda b: (-b["seconds"], b["app_name"].lower()),
    )

    apps: List[Dict[str, Any]] = []
    for idx, bucket in enumerate(ranked_rows, start=1):
        sec = round(bucket["seconds"], 1)
        share_pct = round((bucket["seconds"] / grand_total) * 100.0, 1) if grand_total > 0 else 0.0
        dev_breakdown = [
            {
                "device_id": d["device_id"],
                "device_name": d["device_name"],
                "device_type": d["device_type"],
                "seconds": round(d["seconds"], 1),
                "formatted": format_duration(d["seconds"]),
            }
            for d in sorted(
                bucket["devices"].values(),
                key=lambda item: (-item["seconds"], item["device_name"].lower()),
            )
        ]
        apps.append({
            "rank": idx,
            "app_key": bucket["app_key"],
            "app_name": bucket["app_name"],
            "category": bucket["category"],
            "color": bucket["color"],
            "is_overridden": bucket["is_overridden"],
            "seconds": sec,
            "formatted": format_duration(bucket["seconds"]),
            "share_percent": share_pct,
            "session_count": bucket["session_count"],
            "devices": dev_breakdown,
        })

    available_devices = sorted(
        seen_devices.values(),
        key=lambda d: (d["device_name"].lower(), d["device_id"]),
    )

    return {
        "date": date_str,
        "device_id": target_device_id,
        "total_seconds": round(grand_total, 1),
        "total_formatted": format_duration(grand_total),
        "app_count": len(apps),
        "devices": available_devices,
        "apps": apps,
    }
