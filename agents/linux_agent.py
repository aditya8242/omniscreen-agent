import os
import re
import json
import logging
from typing import Optional

from agents.base_desktop_agent import (
    BaseDesktopScreenAgent,
    resolve_friendly_app_name,
    run_quiet_command,
)

logger = logging.getLogger("LinuxAgent")

LOCK_SCREEN_CLASSES = {
    "i3lock",
    "swaylock",
    "xscreensaver",
    "gnome-screensaver",
    "kscreenlocker",
}


def _find_focused_sway_node(node: object) -> Optional[dict]:
    """Depth-first walk of swaymsg tree JSON to locate the focused window."""
    if not isinstance(node, dict):
        return None
    if node.get("focused") is True and node.get("type") in ("con", "floating_con"):
        return node
    for key in ("nodes", "floating_nodes"):
        children = node.get(key)
        if isinstance(children, list):
            for child in children:
                hit = _find_focused_sway_node(child)
                if hit:
                    return hit
    return None


class LinuxScreenAgent(BaseDesktopScreenAgent):
    """
    Native Linux foreground window sensor supporting X11 (xdotool / xprop)
    and Wayland (swaymsg / hyprctl / gdbus) plus idle and lock-screen pauses.
    """

    AGENT_LABEL = "Linux Screen Agent"

    def _is_wayland(self) -> bool:
        return bool(os.environ.get("WAYLAND_DISPLAY")) or (
            os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"
        )

    def _get_idle_seconds(self) -> float:
        # 1. X11 xprintidle returns idle milliseconds
        out = run_quiet_command(["xprintidle"])
        if out and out.isdigit():
            return max(0.0, int(out) / 1000.0)

        # 2. GNOME Mutter IdleMonitor returns UInt64 milliseconds in GVariant tuple: (uint64 1234,)
        gdbus_out = run_quiet_command([
            "gdbus", "call", "--session",
            "--dest", "org.gnome.Mutter.IdleMonitor",
            "--object-path", "/org/gnome/Mutter/IdleMonitor/Core",
            "--method", "org.gnome.Mutter.IdleMonitor.GetIdletime",
        ])
        if gdbus_out:
            m = re.search(r"\b(\d+)\b", gdbus_out)
            if m:
                return max(0.0, int(m.group(1)) / 1000.0)

        # 3. Freedesktop ScreenSaver GetSessionIdleTime returns seconds: (uint32 45,)
        ss_out = run_quiet_command([
            "gdbus", "call", "--session",
            "--dest", "org.freedesktop.ScreenSaver",
            "--object-path", "/org/freedesktop/ScreenSaver",
            "--method", "org.freedesktop.ScreenSaver.GetSessionIdleTime",
        ])
        if ss_out:
            m = re.search(r"\b(\d+)\b", ss_out)
            if m:
                return max(0.0, float(m.group(1)))

        return 0.0

    def _is_workstation_locked(self) -> bool:
        ss_locked = run_quiet_command([
            "gdbus", "call", "--session",
            "--dest", "org.freedesktop.ScreenSaver",
            "--object-path", "/org/freedesktop/ScreenSaver",
            "--method", "org.freedesktop.ScreenSaver.GetActive",
        ])
        if ss_locked and "true" in ss_locked.lower():
            return True

        session_id = os.environ.get("XDG_SESSION_ID", "").strip()
        if session_id:
            hint = run_quiet_command(["loginctl", "show-session", session_id, "-p", "LockedHint", "--value"])
            if hint and hint.strip().lower() == "yes":
                return True

        return False

    def _get_wayland_app_raw(self) -> str:
        if os.environ.get("SWAYSOCK"):
            sway_raw = run_quiet_command(["swaymsg", "-t", "get_tree"])
            if sway_raw:
                try:
                    tree = json.loads(sway_raw)
                    node = _find_focused_sway_node(tree)
                    if node:
                        app_id = node.get("app_id")
                        if app_id:
                            return str(app_id)
                        wp = node.get("window_properties") or {}
                        if isinstance(wp, dict) and wp.get("class"):
                            return str(wp["class"])
                        if node.get("name"):
                            return str(node["name"])
                except ValueError:
                    pass

        if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
            hypr_raw = run_quiet_command(["hyprctl", "activewindow", "-j"])
            if hypr_raw:
                try:
                    win = json.loads(hypr_raw)
                    if isinstance(win, dict):
                        val = win.get("class") or win.get("initialClass") or win.get("title")
                        if val:
                            return str(val)
                except ValueError:
                    pass

        gnome_out = run_quiet_command([
            "gdbus", "call", "--session",
            "--dest", "org.gnome.Shell",
            "--object-path", "/org/gnome/Shell",
            "--method", "org.gnome.Shell.Eval",
            "global.display.focus_window ? (global.display.focus_window.get_wm_class() || '') : ''",
        ])
        if gnome_out and gnome_out.startswith("(true,"):
            quoted = re.findall(r"'([^']+)'|\"([^\"]+)\"", gnome_out)
            for g1, g2 in quoted:
                candidate = (g1 or g2).strip()
                if candidate:
                    return candidate

        return ""

    def _get_x11_app_raw(self) -> str:
        win_class = run_quiet_command(["xdotool", "getwindowfocus", "getwindowclassname"])
        if win_class:
            return win_class.splitlines()[-1].strip()

        win_name = run_quiet_command(["xdotool", "getwindowfocus", "getwindowname"])
        if win_name:
            if "omniscreen reality hub" in win_name.lower():
                return "OmniScreen"
            return win_name.splitlines()[-1].strip()

        root_prop = run_quiet_command(["xprop", "-root", "_NET_ACTIVE_WINDOW"])
        if root_prop:
            m = re.search(r"0x[0-9a-fA-F]+", root_prop)
            if m and m.group(0) != "0x0":
                wm_class = run_quiet_command(["xprop", "-id", m.group(0), "WM_CLASS"])
                if wm_class:
                    classes = re.findall(r'"([^"]+)"', wm_class)
                    if classes:
                        return classes[-1].strip()
        return ""

    def _get_active_app_raw(self) -> str:
        if self._is_wayland():
            app = self._get_wayland_app_raw()
            if app:
                return app
        return self._get_x11_app_raw()

    def _is_lock_app(self, raw_name: str) -> bool:
        return raw_name.strip().lower() in LOCK_SCREEN_CLASSES

    def _format_app_name(self, raw_name: str) -> str:
        if "omniscreen reality hub" in (raw_name or "").lower():
            return "OmniScreen"
        return resolve_friendly_app_name(raw_name) if raw_name else "Desktop"


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [LinuxAgent] %(message)s")
    agent = LinuxScreenAgent()
    try:
        agent.run_loop()
    except KeyboardInterrupt:
        agent.stop()
