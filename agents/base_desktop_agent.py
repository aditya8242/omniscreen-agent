import time
import socket
import logging
import subprocess
import threading
from typing import Optional, List, Dict, Any
import requests

logger = logging.getLogger("DesktopAgent")


def run_quiet_command(cmd: List[str], timeout: float = 1.5) -> Optional[str]:
    """Run a short desktop sensor command cleanly without raising on missing tools."""
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if res.returncode == 0:
            return res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return None

FRIENDLY_APP_NAMES = {
    "msedge.exe": "Microsoft Edge",
    "msedge": "Microsoft Edge",
    "microsoft-edge": "Microsoft Edge",
    "microsoft edge": "Microsoft Edge",
    "chrome.exe": "Google Chrome",
    "google-chrome": "Google Chrome",
    "google chrome": "Google Chrome",
    "chromium": "Chromium",
    "chromium-browser": "Chromium",
    "brave.exe": "Brave",
    "brave-browser": "Brave",
    "brave browser": "Brave",
    "firefox.exe": "Firefox",
    "firefox": "Firefox",
    "opera.exe": "Opera",
    "arc.exe": "Arc",
    "arc": "Arc",
    "safari": "Safari",
    "code.exe": "VS Code",
    "code": "VS Code",
    "visual studio code": "VS Code",
    "antigravity.exe": "Antigravity",
    "antigravity": "Antigravity",
    "devenv.exe": "Visual Studio",
    "pycharm64.exe": "PyCharm",
    "pycharm": "PyCharm",
    "idea64.exe": "IntelliJ IDEA",
    "windowsterminal.exe": "Terminal",
    "gnome-terminal": "Terminal",
    "gnome-terminal-server": "Terminal",
    "konsole": "Terminal",
    "alacritty": "Terminal",
    "kitty": "Terminal",
    "wezterm-gui": "Terminal",
    "iterm2": "Terminal",
    "terminal": "Terminal",
    "powershell.exe": "PowerShell",
    "pwsh.exe": "PowerShell",
    "pwsh": "PowerShell",
    "cmd.exe": "Command Prompt",
    "explorer.exe": "File Explorer",
    "nautilus": "Files",
    "org.gnome.nautilus": "Files",
    "dolphin": "Dolphin",
    "finder": "Finder",
    "spotify.exe": "Spotify",
    "spotify": "Spotify",
    "discord.exe": "Discord",
    "discord": "Discord",
    "whatsapp.exe": "WhatsApp",
    "telegram.exe": "Telegram",
    "telegram-desktop": "Telegram",
    "slack.exe": "Slack",
    "slack": "Slack",
    "teams.exe": "Microsoft Teams",
    "ms-teams.exe": "Microsoft Teams",
    "zoom.exe": "Zoom",
    "zoom": "Zoom",
    "zoom.us": "Zoom",
    "notion.exe": "Notion",
    "notion": "Notion",
    "obsidian.exe": "Obsidian",
    "obsidian": "Obsidian",
    "vlc.exe": "VLC",
    "vlc": "VLC",
    "steam.exe": "Steam",
    "steamwebhelper.exe": "Steam",
    "steam": "Steam",
    "winword.exe": "Microsoft Word",
    "excel.exe": "Microsoft Excel",
    "powerpnt.exe": "PowerPoint",
    "notepad.exe": "Notepad",
    "applicationframehost.exe": "Windows App",
}


def resolve_friendly_app_name(raw_name: str) -> str:
    """Normalize OS process/bundle/window class names to clean display names."""
    clean = (raw_name or "").strip()
    if not clean:
        return "System"
    low = clean.lower()
    if low in FRIENDLY_APP_NAMES:
        return FRIENDLY_APP_NAMES[low]
    for ext in (".exe", ".app"):
        if low.endswith(ext):
            clean = clean[:-len(ext)]
            low = clean.lower()
            if low in FRIENDLY_APP_NAMES:
                return FRIENDLY_APP_NAMES[low]
    if clean.islower():
        clean = clean.capitalize()
    return clean or "System"


class BaseDesktopScreenAgent:
    """
    Shared cross-platform desktop tracking loop with sleep-gap clamping,
    idle tail holding, lock pauses, contiguous interval coalescing, and local /api/sync.
    """

    AGENT_LABEL = "Desktop Screen Agent"

    def __init__(
        self,
        hub_url: str = "http://127.0.0.1:8765",
        device_id: Optional[str] = None,
        device_name: Optional[str] = None,
        poll_interval: float = 3.0,
        idle_threshold_seconds: float = 180.0,
        flush_interval_seconds: float = 60.0,
    ):
        self.hub_url = hub_url.rstrip("/")
        hostname = socket.gethostname()
        self.device_id = device_id or f"pc_{hostname.lower()}"
        self.device_name = device_name or hostname
        self.device_type = "pc"

        self.poll_interval = poll_interval
        self.idle_threshold_sec = idle_threshold_seconds
        self.flush_interval_sec = flush_interval_seconds

        self._running = False
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._http = requests.Session()

        self._current_app: Optional[str] = None
        self._session_start_ts: Optional[float] = None
        self._is_idle: bool = False
        self._last_tick_ts: Optional[float] = None

        self._buffer: List[Dict[str, Any]] = []
        self._last_flush_ts = time.time()

    def set_idle_threshold_seconds(self, seconds: float):
        with self._lock:
            self.idle_threshold_sec = max(30.0, float(seconds))

    def _get_idle_seconds(self) -> float:
        return 0.0

    def _is_workstation_locked(self) -> bool:
        return False

    def _get_active_app_raw(self) -> str:
        return ""

    def _is_lock_app(self, raw_name: str) -> bool:
        return False

    def _format_app_name(self, raw_name: str) -> str:
        return resolve_friendly_app_name(raw_name) if raw_name else "Desktop"

    def _record_interval(self, app_name: str, start_ts: float, end_ts: float):
        if end_ts - start_ts < 1.0:
            return
        r_start = round(start_ts, 2)
        r_end = round(end_ts, 2)
        with self._lock:
            if (
                self._buffer
                and self._buffer[-1]["app_name"] == app_name
                and r_start - self._buffer[-1]["end_ts"] <= 2.0
            ):
                self._buffer[-1]["end_ts"] = max(self._buffer[-1]["end_ts"], r_end)
            else:
                self._buffer.append({
                    "start_ts": r_start,
                    "end_ts": r_end,
                    "app_name": app_name,
                    "category": "workstation",
                })
            logger.debug(f"Logged interval: {app_name} ({end_ts - start_ts:.1f}s)")

    def flush_now(self) -> int:
        now = time.time()
        idle_sec = self._get_idle_seconds()
        with self._lock:
            if self._session_start_ts and not self._is_idle and self._current_app:
                sleep_gap = bool(self._last_tick_ts and (now - self._last_tick_ts > 20.0))
                cap_end = self._last_tick_ts if sleep_gap else now
                if idle_sec > self.poll_interval:
                    confirmed_end = max(self._session_start_ts, now - idle_sec)
                    cap_end = min(cap_end, confirmed_end)
                if cap_end > self._session_start_ts + 1.0:
                    self._buffer.append({
                        "start_ts": round(self._session_start_ts, 2),
                        "end_ts": round(cap_end, 2),
                        "app_name": self._current_app,
                        "category": "workstation",
                    })
                    self._session_start_ts = None if sleep_gap else cap_end

            if not self._buffer:
                return 0

            payload = {
                "device_id": self.device_id,
                "device_name": self.device_name,
                "device_type": self.device_type,
                "sessions": list(self._buffer),
            }
            to_send = list(self._buffer)
            self._buffer.clear()
            self._last_flush_ts = now

        try:
            url = f"{self.hub_url}/api/sync"
            res = self._http.post(url, json=payload, timeout=3.0)
            if res.status_code == 200:
                logger.info(f"Flushed {len(to_send)} sessions to Hub successfully.")
                return len(to_send)
            logger.warning(f"Hub returned status {res.status_code} during flush.")
            with self._lock:
                self._buffer = to_send + self._buffer
        except Exception as e:
            logger.warning(f"Failed to connect to Hub at {self.hub_url}: {e}")
            with self._lock:
                self._buffer = to_send + self._buffer
        return 0

    def tick(self):
        now = time.time()

        sleep_gap_threshold = max(20.0, self.poll_interval * 8.0)
        if self._last_tick_ts is not None and (now - self._last_tick_ts) > sleep_gap_threshold:
            pre_sleep_end = self._last_tick_ts
            logger.info(
                f"Detected system resume from Sleep/Hibernation "
                f"(gap: {now - pre_sleep_end:.0f}s). Closing pre-sleep session cleanly."
            )
            if self._session_start_ts and self._current_app and pre_sleep_end > self._session_start_ts:
                self._record_interval(self._current_app, self._session_start_ts, pre_sleep_end)
            self._session_start_ts = None
            self._current_app = None
            self._is_idle = False
            self._last_tick_ts = now
            self.flush_now()
            return

        self._last_tick_ts = now

        idle_sec = self._get_idle_seconds()
        is_locked = self._is_workstation_locked()
        raw_app = ""
        if not is_locked and idle_sec < self.idle_threshold_sec:
            raw_app = self._get_active_app_raw()
            if raw_app and self._is_lock_app(raw_app):
                is_locked = True

        if is_locked or idle_sec >= self.idle_threshold_sec:
            if not self._is_idle:
                self._is_idle = True
                cut_ts = now if is_locked else max(self._session_start_ts or now, now - idle_sec)
                if self._session_start_ts and self._current_app and cut_ts > self._session_start_ts:
                    self._record_interval(self._current_app, self._session_start_ts, cut_ts)
                self._session_start_ts = None
                self._current_app = None
                reason = "workstation locked" if is_locked else f"idle {idle_sec:.0f}s"
                logger.info(f"Paused screen logging ({reason}).")
                self.flush_now()
            return

        if self._is_idle:
            self._is_idle = False
            logger.info("User activity detected. Resuming active tracking.")

        active_app = self._format_app_name(raw_app)

        if self._current_app is None:
            self._current_app = active_app
            self._session_start_ts = now
        elif active_app != self._current_app:
            switch_end = (
                max(self._session_start_ts or now, now - idle_sec)
                if idle_sec > self.poll_interval
                else now
            )
            if self._session_start_ts and switch_end > self._session_start_ts:
                self._record_interval(self._current_app, self._session_start_ts, switch_end)
            self._current_app = active_app
            self._session_start_ts = now

        if now - self._last_flush_ts >= self.flush_interval_sec:
            self.flush_now()

    def run_loop(self):
        logger.info(
            f"{self.AGENT_LABEL} started for device: {self.device_name} "
            f"(Polling every {self.poll_interval}s)"
        )
        self._running = True
        self._stop_event.clear()
        try:
            while self._running and not self._stop_event.is_set():
                self.tick()
                self._stop_event.wait(self.poll_interval)
        finally:
            self.flush_now()
            try:
                self._http.close()
            except Exception:
                pass
            logger.info(f"{self.AGENT_LABEL} stopped.")

    def start_background(self):
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self.run_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2.5)
