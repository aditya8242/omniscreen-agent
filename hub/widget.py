import gc
import json
import logging
import math
import sys
import threading
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

from hub.paths import get_user_data_dir

logger = logging.getLogger("OmniWidget")


def _prefs_file_path() -> Path:
    return get_user_data_dir() / "widget_prefs.json"


def _get_work_area() -> Tuple[int, int, int, int]:
    """Return usable screen bounds (left, top, right, bottom) excluding taskbar when on Windows."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            rect = wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
                return (int(rect.left), int(rect.top), int(rect.right), int(rect.bottom))
        except Exception:
            pass
    return (0, 0, 1280, 720)


def _apply_win32_round_corners(hwnd: int, width: int, height: int, radius: int = 24) -> None:
    """Apply smooth rounded corners on Windows borderless Tk windows."""
    if sys.platform != "win32" or hwnd <= 0:
        return
    try:
        import ctypes

        rgn = ctypes.windll.gdi32.CreateRoundRectRgn(0, 0, width + 1, height + 1, radius, radius)
        if rgn:
            ctypes.windll.user32.SetWindowRgn(hwnd, rgn, True)
    except Exception:
        pass


def load_widget_prefs() -> Dict[str, Any]:
    """Load persisted floating mini-widget visibility and screen coordinates."""
    path = _prefs_file_path()
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {"enabled": False, "x": None, "y": None}


def save_widget_prefs(enabled: Optional[bool] = None, x: Optional[int] = None, y: Optional[int] = None) -> Dict[str, Any]:
    """Persist floating mini-widget visibility and optional coordinates atomically."""
    current = load_widget_prefs()
    if enabled is not None:
        current["enabled"] = bool(enabled)
    if x is not None:
        current["x"] = int(x)
    if y is not None:
        current["y"] = int(y)
    path = _prefs_file_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(current), encoding="utf-8")
    except Exception as e:
        logger.debug(f"Could not save widget prefs: {e}")
    return current


def format_widget_display(stats: Optional[Dict[str, Any]]) -> Tuple[str, str]:
    """Format primary combined exposure text and compact secondary overlap/focus line."""
    if not isinstance(stats, dict) or "true_exposure_formatted" not in stats:
        return ("--", "Syncing reality...")

    primary = str(stats.get("true_exposure_formatted") or "0m").strip() or "0m"
    ssi_raw = stats.get("ssi_percent")
    focus_raw = stats.get("focus_score_percent")

    parts = []
    if isinstance(ssi_raw, (int, float)) and not isinstance(ssi_raw, bool) and math.isfinite(ssi_raw):
        parts.append(f"{round(ssi_raw)}% overlap")
    if isinstance(focus_raw, (int, float)) and not isinstance(focus_raw, bool) and math.isfinite(focus_raw):
        parts.append(f"{round(focus_raw)}% focus")

    if not parts:
        count = int(stats.get("device_count") or 1)
        parts.append(f"{count} device" if count == 1 else f"{count} devices")

    return (primary, " · ".join(parts))


class DesktopMiniWidget:
    """
    Optional, lightweight draggable Obsidian pill widget for desktop OSes.
    Off by default so users who prefer a quiet System Tray keep zero screen clutter,
    and toggleable in 1 click from either the Dashboard or the System Tray menu.
    """

    MIN_WIDTH = 256
    MIN_HEIGHT = 60

    def __init__(
        self,
        on_open_dashboard: Callable[[], None],
        on_visibility_change: Optional[Callable[[bool], None]] = None,
    ):
        self._on_open_dashboard = on_open_dashboard
        self._on_visibility_change = on_visibility_change
        self._lock = threading.Lock()
        self._display: Tuple[str, str] = ("--", "Syncing reality...")
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._enabled = bool(load_widget_prefs().get("enabled", False))

    def is_enabled(self) -> bool:
        with self._lock:
            return self._enabled

    def update_stats(self, stats: Optional[Dict[str, Any]]) -> None:
        formatted = format_widget_display(stats)
        with self._lock:
            self._display = formatted

    def set_enabled(self, enabled: bool) -> bool:
        target = bool(enabled)
        with self._lock:
            self._enabled = target
        save_widget_prefs(enabled=target)
        if target:
            self.start()
        else:
            self.stop_window()
        if self._on_visibility_change:
            try:
                self._on_visibility_change(target)
            except Exception:
                pass
        return target

    def start(self) -> bool:
        with self._lock:
            if not self._enabled:
                return False
            if self._thread is not None and self._thread.is_alive():
                return True
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._run_tk_loop, daemon=True)
            self._thread.start()
            return True

    def stop_window(self) -> None:
        self._stop_event.set()
        t = self._thread
        if t is not None and t.is_alive() and t is not threading.current_thread():
            t.join(timeout=1.5)
        self._thread = None

    def stop(self) -> None:
        self.stop_window()

    def _run_tk_loop(self) -> None:
        try:
            import tkinter as tk
        except Exception as e:
            logger.debug(f"Desktop mini-widget disabled (tkinter unavailable): {e}")
            return

        try:
            root = tk.Tk()
        except Exception as e:
            logger.debug(f"Desktop mini-widget skipped (no display available): {e}")
            return

        root.overrideredirect(True)
        root.attributes("-topmost", True)
        try:
            root.attributes("-alpha", 0.96)
        except Exception:
            pass
        root.configure(bg="#2E2E38")

        inner = tk.Frame(root, bg="#151519", padx=12, pady=8)
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        # Miniature interlocking OmniScreen rings mark
        badge = tk.Canvas(inner, width=26, height=22, bg="#151519", highlightthickness=0)
        badge.create_oval(2, 4, 16, 18, outline="#0A84FF", width=2)
        badge.create_oval(10, 4, 24, 18, outline="#BF5AF2", width=2)
        badge.create_oval(11, 9, 15, 13, fill="#30D158", outline="")
        badge.pack(side="left", padx=(0, 10))

        text_box = tk.Frame(inner, bg="#151519")
        text_box.pack(side="left", fill="both", expand=True)

        top_line = tk.Frame(text_box, bg="#151519")
        top_line.pack(fill="x", anchor="w")

        primary_lbl = tk.Label(
            top_line,
            text=self._display[0],
            fg="#FFFFFF",
            bg="#151519",
            font=("Segoe UI", 11, "bold"),
            anchor="w",
        )
        primary_lbl.pack(side="left")

        tag_lbl = tk.Label(
            top_line,
            text="  COMBINED",
            fg="#0A84FF",
            bg="#151519",
            font=("Segoe UI", 7, "bold"),
            anchor="w",
        )
        tag_lbl.pack(side="left", pady=(2, 0))

        secondary_lbl = tk.Label(
            text_box,
            text=self._display[1],
            fg="#A1A1AA",
            bg="#151519",
            font=("Segoe UI", 8),
            anchor="w",
            pady=1,
        )
        secondary_lbl.pack(fill="x", anchor="w", pady=(1, 0))

        actions_box = tk.Frame(inner, bg="#151519")
        actions_box.pack(side="right", padx=(10, 0))

        open_btn = tk.Label(
            actions_box,
            text="↗",
            fg="#8E8E93",
            bg="#151519",
            font=("Segoe UI", 10, "bold"),
            cursor="hand2",
            padx=4,
        )
        open_btn.pack(side="left")

        close_btn = tk.Label(
            actions_box,
            text="×",
            fg="#8E8E93",
            bg="#151519",
            font=("Segoe UI", 11, "bold"),
            cursor="hand2",
            padx=4,
        )
        close_btn.pack(side="left")

        # Measure true DPI-scaled dimensions before positioning so text never clips
        root.update_idletasks()
        w = max(self.MIN_WIDTH, root.winfo_reqwidth() + 10)
        h = max(self.MIN_HEIGHT, root.winfo_reqheight() + 4)

        wa_left, wa_top, wa_right, wa_bottom = _get_work_area()
        default_x = max(wa_left + 12, wa_right - w - 18)
        default_y = max(wa_top + 12, wa_bottom - h - 18)

        prefs = load_widget_prefs()
        raw_x = prefs.get("x")
        raw_y = prefs.get("y")
        pos_x = int(raw_x) if isinstance(raw_x, int) and wa_left <= raw_x <= wa_right - 80 else default_x
        pos_y = int(raw_y) if isinstance(raw_y, int) and wa_top <= raw_y <= wa_bottom - 40 else default_y

        root.geometry(f"{w}x{h}+{pos_x}+{pos_y}")
        root.update_idletasks()
        _apply_win32_round_corners(root.winfo_id(), w, h, radius=24)

        drag_state = {"offset_x": 0, "offset_y": 0, "moved": False}

        def on_press(event):
            drag_state["offset_x"] = event.x_root - root.winfo_x()
            drag_state["offset_y"] = event.y_root - root.winfo_y()
            drag_state["moved"] = False

        def on_drag(event):
            nx = max(wa_left, min(wa_right - w, event.x_root - drag_state["offset_x"]))
            ny = max(wa_top, min(wa_bottom - h, event.y_root - drag_state["offset_y"]))
            drag_state["moved"] = True
            root.geometry(f"+{nx}+{ny}")

        def on_release(_event):
            if drag_state["moved"]:
                save_widget_prefs(x=root.winfo_x(), y=root.winfo_y())

        def on_open(_event):
            try:
                self._on_open_dashboard()
            except Exception:
                pass
            return "break"

        def on_hide(_event):
            self.set_enabled(False)
            try:
                root.quit()
            except Exception:
                pass
            return "break"

        for w_item in (inner, badge, text_box, top_line, primary_lbl, tag_lbl, secondary_lbl):
            w_item.bind("<ButtonPress-1>", on_press)
            w_item.bind("<B1-Motion>", on_drag)
            w_item.bind("<ButtonRelease-1>", on_release)
            w_item.bind("<Double-Button-1>", on_open)
        open_btn.bind("<Button-1>", on_open)
        open_btn.bind("<Enter>", lambda _e: open_btn.config(fg="#FFFFFF"))
        open_btn.bind("<Leave>", lambda _e: open_btn.config(fg="#8E8E93"))
        close_btn.bind("<Button-1>", on_hide)
        close_btn.bind("<Enter>", lambda _e: close_btn.config(fg="#FF453A"))
        close_btn.bind("<Leave>", lambda _e: close_btn.config(fg="#8E8E93"))

        last_rendered = ("", "")

        def tick():
            nonlocal last_rendered
            if self._stop_event.is_set() or not self.is_enabled():
                try:
                    root.quit()
                except Exception:
                    pass
                return
            with self._lock:
                cur = self._display
            if cur != last_rendered:
                primary_lbl.config(text=cur[0])
                secondary_lbl.config(text=cur[1])
                last_rendered = cur
            root.after(400, tick)

        root.after(150, tick)
        try:
            root.mainloop()
        except Exception as e:
            logger.debug(f"Desktop mini-widget loop ended: {e}")
        finally:
            try:
                root.destroy()
            except Exception:
                pass
            del (
                primary_lbl,
                tag_lbl,
                secondary_lbl,
                open_btn,
                close_btn,
                badge,
                top_line,
                text_box,
                actions_box,
                inner,
                root,
            )
            gc.collect()
