import sqlite3
import os
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from hub.categories import VALID_CATEGORIES, normalize_app_key
from hub.paths import get_user_data_dir

DEFAULT_DB_PATH = get_user_data_dir() / "omniscreen.db"

DEFAULT_SETTINGS: Dict[str, Any] = {
    "daily_goal_minutes": 480,
    "ssi_alert_threshold": 25.0,
    "idle_timeout_minutes": 3,
    "leisure_alert_minutes": 0,
}

def get_db_path(custom_path: Optional[str] = None) -> Path:
    if custom_path:
        p = Path(custom_path)
    elif os.environ.get("OMNISCREEN_DB_PATH"):
        p = Path(os.environ["OMNISCREEN_DB_PATH"])
    elif os.environ.get("OMNISCREEN_DATA_DIR"):
        p = get_user_data_dir() / "omniscreen.db"
    else:
        p = DEFAULT_DB_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    return p

def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    path = get_db_path(db_path)
    conn = sqlite3.connect(str(path), check_same_thread=False, timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA busy_timeout=15000")
    return conn

def init_db(db_path: Optional[str] = None):
    conn = get_connection(db_path)
    try:
        with conn:
            conn.execute("""
            CREATE TABLE IF NOT EXISTS devices (
                device_id TEXT PRIMARY KEY,
                device_name TEXT NOT NULL,
                device_type TEXT NOT NULL,
                last_sync_ts REAL NOT NULL,
                custom_name_locked INTEGER NOT NULL DEFAULT 0
            )
            """)
            # Safe schema migration for existing databases
            cols = {row[1] for row in conn.execute("PRAGMA table_info(devices)").fetchall()}
            if "custom_name_locked" not in cols:
                conn.execute("ALTER TABLE devices ADD COLUMN custom_name_locked INTEGER NOT NULL DEFAULT 0")
            conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                device_type TEXT NOT NULL,
                start_ts REAL NOT NULL,
                end_ts REAL NOT NULL,
                app_name TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'screen_on',
                FOREIGN KEY (device_id) REFERENCES devices (device_id)
            )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_device ON sessions(device_id, start_ts)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_time ON sessions(start_ts, end_ts)")
            conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """)
            conn.execute("""
            CREATE TABLE IF NOT EXISTS app_categories (
                app_key TEXT PRIMARY KEY,
                app_name TEXT NOT NULL,
                category TEXT NOT NULL,
                updated_ts REAL NOT NULL
            )
            """)
    finally:
        conn.close()

def upsert_device(device_id: str, device_name: str, device_type: str, last_sync_ts: float, db_path: Optional[str] = None):
    conn = get_connection(db_path)
    try:
        with conn:
            conn.execute("""
            INSERT INTO devices (device_id, device_name, device_type, last_sync_ts, custom_name_locked)
            VALUES (?, ?, ?, ?, 0)
            ON CONFLICT(device_id) DO UPDATE SET
                device_name = CASE
                    WHEN devices.custom_name_locked = 1 THEN devices.device_name
                    ELSE excluded.device_name
                END,
                device_type = excluded.device_type,
                last_sync_ts = excluded.last_sync_ts
            """, (device_id, device_name, device_type, last_sync_ts))
    finally:
        conn.close()

def insert_sessions_idempotent(
    device_id: str,
    device_name: str,
    device_type: str,
    sessions: List[Dict[str, Any]],
    replace_day_start_ts: Optional[float] = None,
    db_path: Optional[str] = None
) -> int:
    sync_now = time.time()
    upsert_device(device_id, device_name, device_type, sync_now, db_path=db_path)
    
    conn = get_connection(db_path)
    inserted_count = 0
    try:
        with conn:
            # Automatically deduplicate stale mobile records when an APK reinstall
            # generates a new signing-key-scoped device_id for the same phone name.
            if device_type in ("android", "ios") and device_name.strip():
                dups = conn.execute(
                    """
                    SELECT device_id FROM devices
                    WHERE device_type = ?
                      AND LOWER(TRIM(device_name)) = LOWER(TRIM(?))
                      AND device_id != ?
                    """,
                    (device_type, device_name, device_id)
                ).fetchall()
                for dup in dups:
                    old_id = dup["device_id"]
                    if replace_day_start_ts is not None:
                        conn.execute(
                            "DELETE FROM sessions WHERE device_id = ? AND start_ts >= ?",
                            (old_id, float(replace_day_start_ts))
                        )
                    conn.execute(
                        "UPDATE sessions SET device_id = ? WHERE device_id = ?",
                        (device_id, old_id)
                    )
                    conn.execute("DELETE FROM devices WHERE device_id = ?", (old_id,))

            if replace_day_start_ts is not None:
                conn.execute(
                    "DELETE FROM sessions WHERE device_id = ? AND start_ts >= ?",
                    (device_id, float(replace_day_start_ts))
                )
            
            rows = []
            for s in sessions:
                start_ts = float(s["start_ts"])
                end_ts = float(s["end_ts"])
                if end_ts <= start_ts:
                    continue
                app_name = str(s.get("app_name", "Unknown")).strip() or "Unknown"
                category = str(s.get("category", "screen_on")).strip() or "screen_on"
                rows.append((device_id, device_type, start_ts, end_ts, app_name, category))
            
            if rows:
                conn.executemany(
                    "INSERT INTO sessions (device_id, device_type, start_ts, end_ts, app_name, category) VALUES (?, ?, ?, ?, ?, ?)",
                    rows
                )
                inserted_count = len(rows)
    finally:
        conn.close()
        
    return inserted_count

def get_day_boundaries(date_str: Optional[str] = None) -> tuple[float, float, str]:
    if date_str:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
    else:
        now = datetime.now()
        dt = datetime(now.year, now.month, now.day)
        
    start_dt = datetime(dt.year, dt.month, dt.day, 0, 0, 0)
    end_dt = datetime(dt.year, dt.month, dt.day, 23, 59, 59, 999999)
    day_str = start_dt.strftime("%Y-%m-%d")
    return start_dt.timestamp(), end_dt.timestamp(), day_str

def get_sessions_for_day(date_str: Optional[str] = None, db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    start_ts, end_ts, _ = get_day_boundaries(date_str)
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT s.id, s.device_id, s.device_type, d.device_name, s.start_ts, s.end_ts, s.app_name, s.category
            FROM sessions s
            LEFT JOIN devices d ON s.device_id = d.device_id
            WHERE s.start_ts < ? AND s.end_ts > ?
            ORDER BY s.start_ts ASC
        """, (end_ts, start_ts))
        
        results = []
        for row in cur.fetchall():
            results.append({
                "id": row["id"],
                "device_id": row["device_id"],
                "device_type": row["device_type"],
                "device_name": row["device_name"] or row["device_id"],
                "start_ts": row["start_ts"],
                "end_ts": row["end_ts"],
                "app_name": row["app_name"],
                "category": row["category"]
            })
        return results
    finally:
        conn.close()

def get_sessions_for_date_range(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    device_id: Optional[str] = None,
    db_path: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Fetch all recorded sessions across devices within an optional [start_date, end_date] range,
    optionally filtered to a single device_id.
    Dates are formatted as 'YYYY-MM-DD'. If omitted, queries all available history.
    """
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        query = """
            SELECT s.id, s.device_id, s.device_type, d.device_name, s.start_ts, s.end_ts, s.app_name, s.category
            FROM sessions s
            LEFT JOIN devices d ON s.device_id = d.device_id
        """
        conditions = []
        params = []

        if start_date:
            dt_start = datetime.strptime(start_date, "%Y-%m-%d")
            start_ts = datetime(dt_start.year, dt_start.month, dt_start.day, 0, 0, 0).timestamp()
            conditions.append("s.end_ts > ?")
            params.append(start_ts)

        if end_date:
            dt_end = datetime.strptime(end_date, "%Y-%m-%d")
            end_ts = datetime(dt_end.year, dt_end.month, dt_end.day, 23, 59, 59, 999999).timestamp()
            conditions.append("s.start_ts <= ?")
            params.append(end_ts)

        if device_id and device_id.strip():
            conditions.append("s.device_id = ?")
            params.append(device_id.strip())

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY s.start_ts ASC"

        cur.execute(query, tuple(params))
        results = []
        for row in cur.fetchall():
            results.append({
                "id": row["id"],
                "device_id": row["device_id"],
                "device_type": row["device_type"],
                "device_name": row["device_name"] or row["device_id"],
                "start_ts": row["start_ts"],
                "end_ts": row["end_ts"],
                "app_name": row["app_name"],
                "category": row["category"]
            })
        return results
    finally:
        conn.close()

def get_all_devices(db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT device_id, device_name, device_type, last_sync_ts FROM devices ORDER BY device_name ASC")
        return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()

def rename_device(device_id: str, new_name: str, db_path: Optional[str] = None) -> bool:
    clean_name = new_name.strip()
    if not clean_name:
        return False
    conn = get_connection(db_path)
    try:
        with conn:
            cur = conn.execute(
                "UPDATE devices SET device_name = ?, custom_name_locked = 1 WHERE device_id = ?",
                (clean_name, device_id)
            )
            return cur.rowcount > 0
    finally:
        conn.close()

def delete_device(device_id: str, db_path: Optional[str] = None) -> bool:
    conn = get_connection(db_path)
    try:
        with conn:
            conn.execute("DELETE FROM sessions WHERE device_id = ?", (device_id,))
            cur = conn.execute("DELETE FROM devices WHERE device_id = ?", (device_id,))
            return cur.rowcount > 0
    finally:
        conn.close()


def clear_device_day_sessions(
    device_id: str,
    date_str: str,
    db_path: Optional[str] = None,
) -> Optional[int]:
    """
    Delete or trim sessions for `device_id` within `date_str` (YYYY-MM-DD) while keeping
    the device and all other dates intact. Returns None if device_id does not exist.
    """
    clean_id = (device_id or "").strip()
    if not clean_id:
        return None
    day_start_ts, day_end_ts, _ = get_day_boundaries(date_str)
    conn = get_connection(db_path)
    try:
        exists = conn.execute("SELECT 1 FROM devices WHERE device_id = ?", (clean_id,)).fetchone()
        if not exists:
            return None
        affected = 0
        with conn:
            cur_del = conn.execute(
                """
                DELETE FROM sessions
                WHERE device_id = ? AND start_ts >= ? AND end_ts <= ?
                """,
                (clean_id, day_start_ts, day_end_ts),
            )
            affected += max(0, cur_del.rowcount)

            overlapping = conn.execute(
                """
                SELECT id, start_ts, end_ts, app_name, category, device_type
                FROM sessions
                WHERE device_id = ? AND start_ts < ? AND end_ts > ?
                """,
                (clean_id, day_end_ts, day_start_ts),
            ).fetchall()
            for row in overlapping:
                s_ts = float(row["start_ts"])
                e_ts = float(row["end_ts"])
                if s_ts < day_start_ts and e_ts > day_end_ts:
                    conn.execute("UPDATE sessions SET end_ts = ? WHERE id = ?", (day_start_ts, row["id"]))
                    conn.execute(
                        """
                        INSERT INTO sessions (device_id, device_type, start_ts, end_ts, app_name, category)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (clean_id, row["device_type"], day_end_ts, e_ts, row["app_name"], row["category"]),
                    )
                    affected += 1
                elif s_ts < day_start_ts < e_ts:
                    conn.execute("UPDATE sessions SET end_ts = ? WHERE id = ?", (day_start_ts, row["id"]))
                    affected += 1
                elif s_ts < day_end_ts < e_ts:
                    conn.execute("UPDATE sessions SET start_ts = ? WHERE id = ?", (day_end_ts, row["id"]))
                    affected += 1
        return affected
    finally:
        conn.close()


def _parse_setting_value(key: str, raw_value: str) -> Any:
    """Coerce a stored string setting back to the type defined in DEFAULT_SETTINGS."""
    default_val = DEFAULT_SETTINGS.get(key)
    if isinstance(default_val, bool):
        return raw_value.strip().lower() in ("1", "true", "yes")
    if isinstance(default_val, int):
        return int(float(raw_value))
    if isinstance(default_val, float):
        return float(raw_value)
    return raw_value


def get_settings(db_path: Optional[str] = None) -> Dict[str, Any]:
    """Return persisted local preferences merged over DEFAULT_SETTINGS."""
    settings = dict(DEFAULT_SETTINGS)
    conn = get_connection(db_path)
    try:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
        for row in rows:
            key = row["key"]
            if key not in DEFAULT_SETTINGS:
                continue
            try:
                settings[key] = _parse_setting_value(key, row["value"])
            except (ValueError, TypeError):
                continue
    except sqlite3.OperationalError:
        return settings
    finally:
        conn.close()
    return settings


def update_settings(updates: Dict[str, Any], db_path: Optional[str] = None) -> Dict[str, Any]:
    """Persist known preference keys in SQLite and return the full settings dictionary."""
    rows = [
        (key, str(value))
        for key, value in updates.items()
        if key in DEFAULT_SETTINGS and value is not None
    ]
    if rows:
        conn = get_connection(db_path)
        try:
            with conn:
                conn.executemany(
                    """
                    INSERT INTO settings (key, value)
                    VALUES (?, ?)
                    ON CONFLICT(key) DO UPDATE SET value = excluded.value
                    """,
                    rows,
                )
        finally:
            conn.close()
    return get_settings(db_path=db_path)


def get_app_category_overrides(db_path: Optional[str] = None) -> Dict[str, str]:
    """Return user-defined {normalized_app_key: category} overrides from SQLite."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute("SELECT app_key, category FROM app_categories").fetchall()
        return {
            row["app_key"]: row["category"]
            for row in rows
            if row["category"] in VALID_CATEGORIES
        }
    except sqlite3.OperationalError:
        return {}
    finally:
        conn.close()


def set_app_category_override(
    app_name: str,
    category: str,
    db_path: Optional[str] = None,
) -> Dict[str, str]:
    """Save or update a local app category override and return all saved overrides."""
    clean_name = (app_name or "").strip()
    if not clean_name:
        raise ValueError("app_name cannot be empty")
    if category not in VALID_CATEGORIES:
        raise ValueError(f"Invalid category: {category}")

    app_key = normalize_app_key(clean_name)
    conn = get_connection(db_path)
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO app_categories (app_key, app_name, category, updated_ts)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(app_key) DO UPDATE SET
                    app_name = excluded.app_name,
                    category = excluded.category,
                    updated_ts = excluded.updated_ts
                """,
                (app_key, clean_name, category, time.time()),
            )
    finally:
        conn.close()
    return get_app_category_overrides(db_path=db_path)


def delete_app_category_override(app_name: str, db_path: Optional[str] = None) -> bool:
    """Remove a custom override so the app falls back to built-in categorization rules."""
    app_key = normalize_app_key(app_name)
    conn = get_connection(db_path)
    try:
        with conn:
            cur = conn.execute("DELETE FROM app_categories WHERE app_key = ?", (app_key,))
            return cur.rowcount > 0
    except sqlite3.OperationalError:
        return False
    finally:
        conn.close()


_WEEKLY_ENABLED_KEY = "_weekly_report_enabled"
_WEEKLY_LAST_KEY = "_last_weekly_report_week"


def get_weekly_report_prefs(db_path: Optional[str] = None) -> Dict[str, Any]:
    """Return weekly report notification preference and last notified ISO week."""
    prefs: Dict[str, Any] = {"enabled": True, "last_notified_week": ""}
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT key, value FROM settings WHERE key IN (?, ?)",
            (_WEEKLY_ENABLED_KEY, _WEEKLY_LAST_KEY),
        ).fetchall()
        for row in rows:
            if row["key"] == _WEEKLY_ENABLED_KEY:
                prefs["enabled"] = str(row["value"]).strip().lower() in ("1", "true", "yes")
            elif row["key"] == _WEEKLY_LAST_KEY:
                prefs["last_notified_week"] = str(row["value"] or "")
    except sqlite3.OperationalError:
        return prefs
    finally:
        conn.close()
    return prefs


def update_weekly_report_prefs(
    enabled: Optional[bool] = None,
    last_notified_week: Optional[str] = None,
    db_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Persist weekly report notification preferences in SQLite."""
    rows = []
    if enabled is not None:
        rows.append((_WEEKLY_ENABLED_KEY, "1" if enabled else "0"))
    if last_notified_week is not None:
        rows.append((_WEEKLY_LAST_KEY, str(last_notified_week)))
    if rows:
        conn = get_connection(db_path)
        try:
            with conn:
                conn.executemany(
                    """
                    INSERT INTO settings (key, value)
                    VALUES (?, ?)
                    ON CONFLICT(key) DO UPDATE SET value = excluded.value
                    """,
                    rows,
                )
        finally:
            conn.close()
    return get_weekly_report_prefs(db_path=db_path)
