import sys
import time  # Preserved for existing monkeypatch targets like agents.win32_agent.time.time
import logging
from typing import Optional

from agents.base_desktop_agent import (
    BaseDesktopScreenAgent,
    FRIENDLY_APP_NAMES,
    resolve_friendly_app_name,
)

logger = logging.getLogger("Win32Agent")

IS_WINDOWS = sys.platform == "win32"

if IS_WINDOWS:
    import ctypes
    from ctypes import Structure, c_uint, sizeof, byref, c_ulong
    import psutil

    class LASTINPUTINFO(Structure):
        _fields_ = [
            ("cbSize", c_uint),
            ("dwTime", c_uint),
        ]

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    kernel32.GetTickCount.restype = c_uint
else:
    user32 = None
    kernel32 = None
    psutil = None

LOCK_SCREEN_PROCESSES = {
    "lockapp.exe",
    "logonui.exe",
    "screensaver.scr",
}

FRIENDLY_EXE_NAMES = FRIENDLY_APP_NAMES


def resolve_friendly_exe_name(raw_name: str) -> str:
    return resolve_friendly_app_name(raw_name)


class Win32ScreenAgent(BaseDesktopScreenAgent):
    AGENT_LABEL = "Win32 Screen Agent"

    def __init__(
        self,
        hub_url: str = "http://127.0.0.1:8765",
        device_id: Optional[str] = None,
        device_name: Optional[str] = None,
        poll_interval: float = 3.0,
        idle_threshold_seconds: float = 180.0,
        flush_interval_seconds: float = 60.0,
    ):
        super().__init__(
            hub_url=hub_url,
            device_id=device_id,
            device_name=device_name,
            poll_interval=poll_interval,
            idle_threshold_seconds=idle_threshold_seconds,
            flush_interval_seconds=flush_interval_seconds,
        )
        # Foreground process cache avoids repeated OpenProcess syscalls while staying in one window
        self._last_hwnd: Optional[int] = None
        self._last_pid: Optional[int] = None
        self._last_raw_exe: str = ""

    def _get_idle_seconds(self) -> float:
        if not IS_WINDOWS or not user32 or not kernel32:
            return 0.0
        try:
            info = LASTINPUTINFO()
            info.cbSize = sizeof(LASTINPUTINFO)
            if user32.GetLastInputInfo(byref(info)):
                # 32-bit unsigned difference handles uptime > 24.8 days (Fast Startup / Hibernation)
                millis = (kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF
                return max(0.0, millis / 1000.0)
        except Exception as e:
            logger.debug(f"Error checking idle: {e}")
        return 0.0

    def _is_workstation_locked(self) -> bool:
        """Detects Windows Lock Screen (Win+L) so locked PC time is never counted as active."""
        if not IS_WINDOWS or not user32:
            return False
        try:
            # OpenInputDesktop returns 0 when the secure Lock Screen desktop is active
            hdesk = user32.OpenInputDesktop(0, False, 0x0001)
            if not hdesk:
                return True
            user32.CloseDesktop(hdesk)
            return False
        except Exception:
            return False

    def _get_foreground_window_title(self, hwnd) -> str:
        if not IS_WINDOWS or not user32 or not hwnd:
            return ""
        try:
            length = user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return ""
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            return buf.value or ""
        except Exception:
            return ""

    def _get_foreground_raw_exe(self) -> str:
        if not IS_WINDOWS or not user32 or not psutil:
            return "Windows Workstation"
        try:
            hwnd = user32.GetForegroundWindow()
            if not hwnd:
                self._last_hwnd = None
                self._last_pid = None
                self._last_raw_exe = ""
                return ""
            pid = c_ulong()
            user32.GetWindowThreadProcessId(hwnd, byref(pid))
            pid_val = pid.value

            # Fast path: same window & PID -- reuse cached executable without OpenProcess syscall
            if hwnd == self._last_hwnd and pid_val == self._last_pid and self._last_raw_exe:
                return self._last_raw_exe

            title = self._get_foreground_window_title(hwnd)
            if "omniscreen reality hub" in title.lower():
                raw = "OmniScreen"
            elif pid_val:
                proc = psutil.Process(pid_val)
                raw = proc.name() or ""
            else:
                raw = ""

            self._last_hwnd = hwnd
            self._last_pid = pid_val
            self._last_raw_exe = raw
            return raw
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return "System"
        except Exception as e:
            logger.debug(f"Foreground app error: {e}")
        return ""

    def _get_active_app_raw(self) -> str:
        return self._get_foreground_raw_exe()

    def _is_lock_app(self, raw_name: str) -> bool:
        return raw_name.lower() in LOCK_SCREEN_PROCESSES

    def _format_app_name(self, raw_name: str) -> str:
        return resolve_friendly_exe_name(raw_name) if raw_name else "Desktop"


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [Win32Agent] %(message)s")
    agent = Win32ScreenAgent()
    try:
        agent.run_loop()
    except KeyboardInterrupt:
        agent.stop()
