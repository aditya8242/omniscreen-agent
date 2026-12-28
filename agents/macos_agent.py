import re
import sys
import logging
from typing import Optional

from agents.base_desktop_agent import (
    BaseDesktopScreenAgent,
    resolve_friendly_app_name,
    run_quiet_command,
)

logger = logging.getLogger("MacOSAgent")

IS_MACOS = sys.platform == "darwin"

LOCK_SCREEN_APPS = {
    "loginwindow",
    "screensaverengine",
}


class MacOSScreenAgent(BaseDesktopScreenAgent):
    """
    Native macOS foreground window sensor using AppKit (if available) or osascript,
    HIDIdleTime from ioreg for idle detection, and lock/screensaver pauses.
    """

    AGENT_LABEL = "macOS Screen Agent"

    def _get_idle_seconds(self) -> float:
        out = run_quiet_command(["ioreg", "-c", "IOHIDSystem", "-d", "4"])
        if not out:
            return 0.0
        m = re.search(r'"HIDIdleTime"\s*=\s*(\d+)', out)
        if m:
            try:
                return max(0.0, int(m.group(1)) / 1_000_000_000.0)
            except ValueError:
                pass
        return 0.0

    def _is_workstation_locked(self) -> bool:
        out = run_quiet_command(["ioreg", "-n", "Root", "-d1"])
        if out and '"CGSSessionScreenIsLocked" = Yes' in out:
            return True
        return False

    def _get_active_app_raw(self) -> str:
        if IS_MACOS:
            try:
                from AppKit import NSWorkspace
                app = NSWorkspace.sharedWorkspace().frontmostApplication()
                if app:
                    name = app.localizedName()
                    if name:
                        return str(name).strip()
            except Exception:
                pass

        out = run_quiet_command([
            "osascript", "-e",
            'tell application "System Events" to get name of first application process whose frontmost is true',
        ])
        if out:
            return out.splitlines()[-1].strip()
        return ""

    def _is_lock_app(self, raw_name: str) -> bool:
        return raw_name.strip().lower() in LOCK_SCREEN_APPS

    def _format_app_name(self, raw_name: str) -> str:
        if "omniscreen reality hub" in (raw_name or "").lower():
            return "OmniScreen"
        return resolve_friendly_app_name(raw_name) if raw_name else "Desktop"


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [MacOSAgent] %(message)s")
    agent = MacOSScreenAgent()
    try:
        agent.run_loop()
    except KeyboardInterrupt:
        agent.stop()
