import gc
import json
import logging
import math
import threading
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

from hub.paths import get_user_data_dir

logger = logging.getLogger("OmniWidget")


def _prefs_file_path() -> Path:
    return get_user_data_dir() / "widget_prefs.json"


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
    Stays off by default so users who prefer a quiet System Tray keep zero screen clutter,
    and runs cleanly in its own Tkinter daemon thread when toggled on.
    """

    WIDTH = 228
    HEIGHT = 44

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
            root.attributes("-alpha", 0.94)
        except Exception:
            pass
        root.configure(bg="#2A2A32")

        prefs = load_widget_prefs()
        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()
        default_x = max(12, screen_w - self.WIDTH - 24)
        default_y = max(12, screen_h - self.HEIGHT - 72)

        raw_x = prefs.get("x")
        raw_y = prefs.get("y")
        pos_x = int(raw_x) if isinstance(raw_x, int) and 0 <= raw_x <= screen_w - 60 else default_x
        pos_y = int(raw_y) if isinstance(raw_y, int) and 0 <= raw_y <= screen_h - 30 else default_y
        root.geometry(f"{self.WIDTH}x{self.HEIGHT}+{pos_x}+{pos_y}")

        # 1px crisp border effect via outer frame + Obsidian inner surface
        inner = tk.Frame(root, bg="#141417", padx=10, pady=5)
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        dot = tk.Label(inner, text="●", fg="#30D158", bg="#141417", font=("Segoe UI", 9, "bold"))
        dot.pack(side="left", padx=(0, 6))

        text_box = tk.Frame(inner, bg="#141417")
        text_box.pack(side="left", fill="both", expand=True)

        primary_lbl = tk.Label(
            text_box,
            text=self._display[0],
            fg="#FFFFFF",
            bg="#141417",
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )
        primary_lbl.pack(fill="x", anchor="w")

        secondary_lbl = tk.Label(
            text_box,
            text=self._display[1],
            fg="#8E8E93",
            bg="#141417",
            font=("Segoe UI", 7),
            anchor="w",
        )
        secondary_lbl.pack(fill="x", anchor="w")

        close_btn = tk.Label(
            inner,
            text="×",
            fg="#8E8E93",
            bg="#141417",
            font=("Segoe UI", 11, "bold"),
            cursor="hand2",
            padx=4,
        )
        close_btn.pack(side="right", padx=(4, 0))

        drag_state = {"offset_x": 0, "offset_y": 0, "moved": False}

        def on_press(event):
            drag_state["offset_x"] = event.x_root - root.winfo_x()
            drag_state["offset_y"] = event.y_root - root.winfo_y()
            drag_state["moved"] = False

        def on_drag(event):
            nx = max(0, min(screen_w - self.WIDTH, event.x_root - drag_state["offset_x"]))
            ny = max(0, min(screen_h - self.HEIGHT, event.y_root - drag_state["offset_y"]))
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

        def on_hide(_event):
            self.set_enabled(False)
            try:
                root.quit()
            except Exception:
                pass
            return "break"

        for w in (inner, dot, text_box, primary_lbl, secondary_lbl):
            w.bind("<ButtonPress-1>", on_press)
            w.bind("<B1-Motion>", on_drag)
            w.bind("<ButtonRelease-1>", on_release)
            w.bind("<Double-Button-1>", on_open)
        close_btn.bind("<Button-1>", on_hide)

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
            del primary_lbl, secondary_lbl, close_btn, dot, text_box, inner, root
            gc.collect()
