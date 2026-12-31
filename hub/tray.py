import sys
import math
import time
import logging
import threading
from datetime import datetime
from typing import Callable, Optional, Dict, Any
from PIL import Image, ImageDraw
import requests

from hub.paths import is_frozen, get_bundle_assets_dir, get_user_data_dir
from hub.database import update_weekly_report_prefs
from hub.widget import DesktopMiniWidget

logger = logging.getLogger("OmniTray")

AUTOSTART_REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
AUTOSTART_VALUE_NAME = "OmniScreen"


def _get_autostart_command() -> str:
    if is_frozen():
        return f'"{sys.executable}" --background'
    # When running from source, prefer pythonw.exe (no terminal window) if available
    py_exe = sys.executable
    if py_exe.lower().endswith("python.exe"):
        pyw = py_exe[:-10] + "pythonw.exe"
        import os
        if os.path.exists(pyw):
            py_exe = pyw
    from hub.paths import get_project_root
    main_py = get_project_root() / "main.py"
    return f'"{py_exe}" "{main_py}" --background'


def is_autostart_enabled() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTOSTART_REG_KEY, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, AUTOSTART_VALUE_NAME)
            return bool(val)
    except Exception:
        return False


def set_autostart(enabled: bool) -> bool:
    if sys.platform != "win32":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTOSTART_REG_KEY, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                winreg.SetValueEx(key, AUTOSTART_VALUE_NAME, 0, winreg.REG_SZ, _get_autostart_command())
            else:
                try:
                    winreg.DeleteValue(key, AUTOSTART_VALUE_NAME)
                except FileNotFoundError:
                    pass
        logger.info(f"Windows startup auto-launch set to: {enabled}")
        return True
    except Exception as e:
        logger.warning(f"Could not update Windows startup setting: {e}")
        return False


def ensure_default_autostart_once():
    """
    On first run of packaged OmniScreen.exe, enables Start with Windows so PC tracking
    continues seamlessly after shutdown/reboot. Respects the user's choice if toggled off later.
    """
    if not is_frozen() or sys.platform != "win32":
        return
    marker = get_user_data_dir() / ".autostart_initialized"
    if not marker.exists():
        if set_autostart(True):
            try:
                marker.write_text("1", encoding="utf-8")
            except Exception:
                pass


def _load_tray_image() -> Image.Image:
    icon_path = get_bundle_assets_dir() / "icon-192.png"
    if icon_path.exists():
        try:
            return Image.open(icon_path).convert("RGBA")
        except Exception:
            pass
    # Crisp fallback icon matching official OmniScreen rings
    img = Image.new("RGBA", (64, 64), (14, 14, 18, 255))
    d = ImageDraw.Draw(img)
    d.ellipse([10, 16, 42, 48], outline=(10, 132, 255, 255), width=5)
    d.ellipse([22, 16, 54, 48], outline=(191, 90, 242, 255), width=5)
    d.ellipse([28, 28, 36, 36], fill=(48, 209, 88, 255))
    return img


class OmniScreenTray:
    """
    Native Windows System Tray controller.
    Keeps OmniScreen Reality Hub + Win32 PC tracking alive silently in the background
    when the user closes the dashboard window, with live metrics tooltip, startup toggle, and clean quit.
    """

    def __init__(
        self,
        on_open_dashboard: Callable[[], None],
        on_quit: Callable[[], None],
        hub_url: str = "http://127.0.0.1:8765",
        refresh_interval_sec: float = 15.0,
    ):
        self._on_open_dashboard = on_open_dashboard
        self._on_quit = on_quit
        self._hub_url = hub_url.rstrip("/")
        self._refresh_interval_sec = refresh_interval_sec
        self._icon = None
        self._latest_stats: Optional[Dict[str, Any]] = None
        self._latest_weekly: Optional[Dict[str, Any]] = None
        self._running = False
        self._worker_thread: Optional[threading.Thread] = None
        self._last_weekly_check_ts: float = 0.0
        self._last_leisure_notified_date: str = ""
        self._widget = DesktopMiniWidget(
            on_open_dashboard=on_open_dashboard,
            on_visibility_change=lambda _enabled: self._refresh_menu_safely(),
        )

    def _refresh_menu_safely(self, icon=None):
        target = icon or self._icon
        if target:
            try:
                target.update_menu()
            except Exception:
                pass

    def _fetch_stats(self) -> Optional[Dict[str, Any]]:
        try:
            res = requests.get(f"{self._hub_url}/api/reality", timeout=1.5)
            if res.status_code == 200:
                return res.json()
        except Exception:
            pass
        return None

    def _fetch_weekly_report(self) -> Optional[Dict[str, Any]]:
        try:
            res = requests.get(f"{self._hub_url}/api/weekly-report", timeout=1.5)
            if res.status_code == 200:
                data = res.json()
                return data if isinstance(data, dict) else None
        except Exception:
            pass
        return None

    def _format_tooltip(self, stats: Optional[Dict[str, Any]] = None) -> str:
        s = stats or self._latest_stats
        if not s or "true_exposure_formatted" not in s:
            return "OmniScreen Reality Hub (Active)"
        exposure = s.get("true_exposure_formatted", "0m")
        count = s.get("device_count", 1)
        device_str = f"{count} device" if count == 1 else f"{count} devices"
        tip = f"OmniScreen: {exposure} Screen Time ({device_str})"
        return tip[:127]

    def _format_menu_status(self, stats: Optional[Dict[str, Any]] = None) -> str:
        s = stats if stats is not None else self._latest_stats
        if not s or "true_exposure_formatted" not in s:
            return "Today: Calculating Screen Time..."
        exposure = s.get("true_exposure_formatted", "0m")
        overlap = s.get("second_screening_formatted", "0m")
        focus_raw = s.get("focus_score_percent")
        if (
            isinstance(focus_raw, (int, float))
            and not isinstance(focus_raw, bool)
            and math.isfinite(focus_raw)
        ):
            focus_pct = round(focus_raw)
            return f"Today: {exposure} ({overlap} Overlap, {focus_pct}% Focus)"
        return f"Today: {exposure} Screen Time ({overlap} Overlap)"

    def _format_weekly_menu_status(self, report: Optional[Dict[str, Any]] = None) -> str:
        r = report if report is not None else self._latest_weekly
        if not isinstance(r, dict):
            return "Weekly: Calculating..."
        body = r.get("notification_body")
        if isinstance(body, str) and body.strip():
            return f"Weekly: {body.strip()}"
        return "Weekly: Calculating..."

    def maybe_notify_leisure_budget(
        self,
        stats: Optional[Dict[str, Any]] = None,
        now: Optional[datetime] = None,
    ) -> bool:
        """Fire at most one gentle daily tray alert when the Leisure budget is reached."""
        s = stats if stats is not None else self._latest_stats
        if not isinstance(s, dict) or not s.get("leisure_alert_triggered"):
            return False
        limit_mins = int(s.get("leisure_alert_minutes") or 0)
        if limit_mins <= 0:
            return False
        if not self._icon or not hasattr(self._icon, "notify"):
            return False
        today_key = (now or datetime.now()).strftime("%Y-%m-%d")
        if today_key == self._last_leisure_notified_date:
            return False
        leisure_fmt = str(s.get("leisure_formatted") or "0m")
        body = f"Leisure screen time reached {leisure_fmt} (daily budget: {limit_mins}m)."
        try:
            self._icon.notify(body, title="OmniLock Focus Guard")
            self._last_leisure_notified_date = today_key
            return True
        except Exception as e:
            logger.debug(f"Could not show leisure budget notification: {e}")
            return False

    def maybe_notify_weekly_report(self, now: Optional[datetime] = None) -> bool:
        """Fire a single Sunday-morning tray notification (from 08:00 local) once per ISO week when enabled."""
        current = now or datetime.now()
        if current.weekday() != 6 or current.hour < 8:
            return False
        if not self._icon or not hasattr(self._icon, "notify"):
            return False
        report = self._fetch_weekly_report()
        if not report:
            return False
        self._latest_weekly = report
        if not report.get("notifications_enabled", True):
            return False
        week_key = str(report.get("week_key") or "")
        if not week_key or week_key == str(report.get("last_notified_week") or ""):
            return False
        body = str(report.get("notification_body") or "Check your weekly report")
        title = str(report.get("notification_title") or "OmniScreen Weekly Report")
        try:
            self._icon.notify(body, title=title)
            update_weekly_report_prefs(last_notified_week=week_key)
            return True
        except Exception as e:
            logger.debug(f"Could not show weekly report notification: {e}")
            return False

    def _stats_update_worker(self):
        time.sleep(1.5)
        while self._running:
            menu_dirty = False
            stats = self._fetch_stats()
            if stats:
                self._latest_stats = stats
                self._widget.update_stats(stats)
                menu_dirty = True
                if self._icon:
                    try:
                        self._icon.title = self._format_tooltip(stats)
                    except Exception:
                        pass
                self.maybe_notify_leisure_budget(stats)
            if time.time() - self._last_weekly_check_ts >= 300.0:
                self._last_weekly_check_ts = time.time()
                weekly = self._fetch_weekly_report()
                if weekly:
                    self._latest_weekly = weekly
                    menu_dirty = True
                self.maybe_notify_weekly_report()
            if menu_dirty and self._icon:
                try:
                    self._icon.update_menu()
                except Exception:
                    pass
            time.sleep(self._refresh_interval_sec)

    def _toggle_autostart(self, icon, item):
        current = is_autostart_enabled()
        set_autostart(not current)
        self._refresh_menu_safely(icon)

    def _toggle_widget(self, icon, item):
        self._widget.set_enabled(not self._widget.is_enabled())
        self._refresh_menu_safely(icon)

    def set_widget_enabled(self, enabled: bool):
        self._widget.set_enabled(enabled)
        self._refresh_menu_safely()

    def _handle_open(self, icon, item):
        self._on_open_dashboard()

    def _handle_quit(self, icon, item):
        self._on_quit()
        self.stop()

    def run_blocking(self) -> bool:
        try:
            import pystray
        except Exception as e:
            logger.warning(f"System tray unavailable (pystray import failed): {e}")
            return False

        menu = pystray.Menu(
            pystray.MenuItem(lambda item: self._format_menu_status(), action=None, enabled=False),
            pystray.MenuItem(lambda item: self._format_weekly_menu_status(), action=None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Open OmniScreen Dashboard", self._handle_open, default=True),
            pystray.MenuItem(
                "Start with Windows",
                self._toggle_autostart,
                checked=lambda item: is_autostart_enabled(),
            ),
            pystray.MenuItem(
                "Show Floating Widget",
                self._toggle_widget,
                checked=lambda item: self._widget.is_enabled(),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit OmniScreen", self._handle_quit),
        )

        initial_title = self._format_tooltip()
        self._icon = pystray.Icon(
            name="OmniScreen",
            icon=_load_tray_image(),
            title=initial_title,
            menu=menu,
        )

        self._running = True
        if self._widget.is_enabled():
            self._widget.start()
        self._worker_thread = threading.Thread(target=self._stats_update_worker, daemon=True)
        self._worker_thread.start()

        self._icon.run()
        return True

    def stop(self):
        self._running = False
        self._widget.stop()
        if self._icon:
            try:
                self._icon.stop()
            except Exception:
                pass
