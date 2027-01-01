import sys
import os
import json
import time
import atexit
import signal
import socket
import logging
from logging.handlers import RotatingFileHandler
import threading
from typing import Optional
import subprocess
from pathlib import Path
import shutil
import webbrowser
import requests
import uvicorn

# Add omniscreen_v2 root to sys.path when running from source
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from hub.paths import get_user_data_dir, is_frozen
from hub.database import init_db, get_settings
from hub.network import get_active_lan_ip
from hub.server import app, set_tv_sensor, set_lan_ip, set_shutdown_callback, set_settings_callback, set_widget_callback
from hub.discovery import UDPDiscoveryResponder
from hub.tray import OmniScreenTray, ensure_default_autostart_once, set_autostart
from hub.widget import save_widget_prefs
from agents.win32_agent import Win32ScreenAgent
from agents.linux_agent import LinuxScreenAgent
from agents.macos_agent import MacOSScreenAgent
from agents.tv_sensor import SmartTVSensor


def create_desktop_agent(hub_url: str, idle_threshold_seconds: float):
    """Select the native foreground screen sensor for the current desktop OS."""
    if sys.platform == "win32":
        return Win32ScreenAgent(
            hub_url=hub_url,
            idle_threshold_seconds=idle_threshold_seconds,
        )
    if sys.platform == "darwin":
        return MacOSScreenAgent(
            hub_url=hub_url,
            idle_threshold_seconds=idle_threshold_seconds,
        )
    return LinuxScreenAgent(
        hub_url=hub_url,
        idle_threshold_seconds=idle_threshold_seconds,
    )


def _configure_logging():
    handlers = []
    try:
        log_file = get_user_data_dir() / "omniscreen.log"
        handlers.append(RotatingFileHandler(str(log_file), maxBytes=1_000_000, backupCount=2, encoding="utf-8"))
    except Exception:
        pass
    if sys.stdout is not None:
        handlers.append(logging.StreamHandler(sys.stdout))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(message)s",
        handlers=handlers or None,
    )


_configure_logging()
logger = logging.getLogger("OmniScreen")


def _safe_print(msg: str):
    if sys.stdout is not None:
        try:
            print(msg, flush=True)
        except Exception:
            pass


def is_port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def wait_for_hub_ready(url: str, timeout_sec: float = 6.0) -> bool:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            res = requests.get(f"{url}/api/status", timeout=0.5)
            if res.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.15)
    return False


class UvicornServerThread(threading.Thread):
    def __init__(self, host: str = "0.0.0.0", port: int = 8765):
        super().__init__(daemon=True)
        # CRITICAL for PyInstaller --noconsole: Uvicorn's default log_config calls
        # sys.stderr.isatty() which crashes when stdout/stderr are None.
        use_log_config = None if (sys.stderr is None or is_frozen()) else uvicorn.config.LOGGING_CONFIG
        self.config = uvicorn.Config(
            app=app,
            host=host,
            port=port,
            log_level="warning",
            log_config=use_log_config,
        )
        self.server = uvicorn.Server(self.config)

    def run(self):
        self.server.run()

    def stop(self):
        self.server.should_exit = True


def _compute_standard_window_geometry(target_w: int = 580, target_h: int = 840) -> tuple[int, int, int, int]:
    """Return clamped (width, height, x, y) centered within the usable screen work area."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            rect = wintypes.RECT()
            # SPI_GETWORKAREA = 0x0030 excludes taskbar/docked bars cleanly
            if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
                work_w = max(460, rect.right - rect.left)
                work_h = max(620, rect.bottom - rect.top)
                w = min(target_w, max(460, work_w - 32))
                h = min(target_h, max(620, work_h - 48))
                x = rect.left + max(0, (work_w - w) // 2)
                y = rect.top + max(0, (work_h - h) // 2)
                return (w, h, x, y)
        except Exception:
            pass
    return (target_w, target_h, 120, 48)


def _clear_cached_window_placement(profile_dir: Path) -> None:
    """Clear stale Chromium/Edge window bounds so --window-size and --window-position apply cleanly."""
    prefs_path = profile_dir / "Default" / "Preferences"
    try:
        if not prefs_path.exists():
            return
        data = json.loads(prefs_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("browser"), dict):
            changed = False
            for key in ("window_placement", "window_placement_popup"):
                if key in data["browser"]:
                    del data["browser"][key]
                    changed = True
            if changed:
                prefs_path.write_text(json.dumps(data), encoding="utf-8")
    except Exception:
        pass


def launch_apple_desktop_window(url: str):
    """
    Launches Edge/Chrome in standalone App Mode with a standardized centered window geometry.
    """
    profile_dir = get_user_data_dir() / "app_profile"
    profile_dir.mkdir(parents=True, exist_ok=True)
    _clear_cached_window_placement(profile_dir)
    win_w, win_h, win_x, win_y = _compute_standard_window_geometry()

    if sys.platform == "win32":
        browser_candidates = [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        ]
    elif sys.platform == "darwin":
        browser_candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ]
    else:
        browser_candidates = [
            p for p in (
                shutil.which("google-chrome"),
                shutil.which("chromium"),
                shutil.which("chromium-browser"),
                shutil.which("microsoft-edge"),
            ) if p
        ]

    creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    for exe in browser_candidates:
        if os.path.exists(exe):
            try:
                cmd = [
                    exe,
                    f"--app={url}",
                    f"--user-data-dir={profile_dir}",
                    f"--window-size={win_w},{win_h}",
                    f"--window-position={win_x},{win_y}",
                    "--no-first-run",
                    "--no-default-browser-check",
                ]
                proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=creationflags,
                )
                logger.info(f"Launched standalone desktop app window via {os.path.basename(exe)}")
                return proc
            except Exception as e:
                logger.debug(f"Failed to launch with {exe}: {e}")
    try:
        webbrowser.open(url)
    except Exception:
        pass
    return None


def cleanup_local_installation(port: int = 8765, purge_data: bool = False) -> dict:
    """Stop any running Hub, remove Windows startup entry, and optionally remove local data."""
    stopped_hub = False
    if is_port_in_use(port):
        try:
            requests.post(f"http://127.0.0.1:{port}/api/shutdown", timeout=1.5)
            deadline = time.time() + 2.5
            while time.time() < deadline and is_port_in_use(port):
                time.sleep(0.15)
            stopped_hub = not is_port_in_use(port)
        except Exception:
            stopped_hub = False

    autostart_cleared = set_autostart(False)
    data_dir = get_user_data_dir()
    purged_data = False
    if purge_data and data_dir.exists():
        shutil.rmtree(str(data_dir), ignore_errors=True)
        purged_data = not data_dir.exists()

    return {
        "stopped_hub": stopped_hub,
        "autostart_cleared": autostart_cleared,
        "purged_data": purged_data,
        "data_dir": str(data_dir),
    }


def _parse_hub_url(argv: list[str]) -> Optional[str]:
    """Extract optional remote Hub URL from --hub-url CLI flag or OMNISCREEN_HUB_URL env."""
    raw = None
    for idx, arg in enumerate(argv):
        if arg.startswith("--hub-url="):
            raw = arg.split("=", 1)[1]
            break
        if arg == "--hub-url" and idx + 1 < len(argv):
            raw = argv[idx + 1]
            break
    if raw is None:
        raw = os.environ.get("OMNISCREEN_HUB_URL", "")
    cleaned = raw.strip().rstrip("/")
    return cleaned or None


def _install_stop_signals(stop_event: threading.Event, on_stop=None) -> None:
    """Translate SIGINT/SIGTERM into clean shutdown event triggers (used in headless/Docker)."""
    def _handle(_signum, _frame):
        stop_event.set()
        if on_stop is not None:
            on_stop()

    for sig_name in ("SIGINT", "SIGTERM"):
        sig = getattr(signal, sig_name, None)
        if sig is not None:
            try:
                signal.signal(sig, _handle)
            except Exception:
                pass


def _run_remote_agent_only(hub_url: str, headless: bool) -> None:
    """Run only Engine A (desktop usage agent) forwarding sessions to a remote LAN/Docker Hub."""
    if not hub_url.startswith(("http://", "https://")):
        raise ValueError(f"Invalid --hub-url '{hub_url}'; expected http:// or https://")

    shutdown_event = threading.Event()
    _install_stop_signals(shutdown_event)

    desktop_agent = create_desktop_agent(
        hub_url=hub_url,
        idle_threshold_seconds=180.0,
    )
    atexit.register(desktop_agent.flush_now)
    desktop_agent.start_background()
    _safe_print(f"[AGENT ACTIVE] Forwarding desktop usage to remote Hub: {hub_url}")
    logger.info(f"Remote desktop agent started -> {hub_url}")

    try:
        while not shutdown_event.is_set():
            shutdown_event.wait(0.5)
    except KeyboardInterrupt:
        logger.info("Shutdown signal received.")
    finally:
        desktop_agent.stop()
        _safe_print("[SHUTDOWN] Remote desktop agent stopped cleanly.")


def main():
    port = 8765
    if "--help" in sys.argv or "-h" in sys.argv:
        _safe_print("OmniScreen CLI usage:")
        _safe_print("  --version, -V                Print version and exit")
        _safe_print("  --check [--json]             Show local diagnostics and exit")
        _safe_print("  --background                 Start in background")
        _safe_print("  --headless                   Start without desktop window")
        _safe_print("  --hub-only                   Start only the Reality Hub")
        _safe_print("  --hub-url <URL>              Run desktop agent against a remote Hub")
        _safe_print("  --uninstall [--purge-data]   Remove local install (optionally delete data)")
        _safe_print("  --help, -h                   Show this usage and exit")
        return
    if "--version" in sys.argv or "-V" in sys.argv:
        _safe_print(app.version)
        return
    if "--check" in sys.argv:
        port_in_use = is_port_in_use(port)
        if "--json" in sys.argv:
            _safe_print(json.dumps({
                "version": app.version,
                "data_dir": str(get_user_data_dir()),
                "port": port,
                "port_in_use": port_in_use,
            }))
            return
        _safe_print(f"OmniScreen version: {app.version}")
        _safe_print(f"Data directory: {get_user_data_dir()}")
        status = "in use" if port_in_use else "free"
        _safe_print(f"Port {port}: {status}")
        return
    if "--uninstall" in sys.argv:
        purge = "--purge-data" in sys.argv
        summary = cleanup_local_installation(port=port, purge_data=purge)
        _safe_print(f"Autostart cleared: {summary['autostart_cleared']}")
        _safe_print(f"Running Hub stopped: {summary['stopped_hub']}")
        if purge:
            _safe_print(f"Local data purged ({summary['data_dir']}): {summary['purged_data']}")
        else:
            _safe_print(f"Local data preserved at: {summary['data_dir']} (pass --purge-data to remove)")
        return

    local_url = f"http://127.0.0.1:{port}"
    background_only = "--background" in sys.argv
    hub_only = "--hub-only" in sys.argv or os.environ.get("OMNISCREEN_HUB_ONLY") == "1"
    headless = hub_only or "--headless" in sys.argv or os.environ.get("OMNISCREEN_HEADLESS") == "1"
    remote_hub_url = _parse_hub_url(sys.argv[1:])

    if remote_hub_url:
        try:
            _run_remote_agent_only(remote_hub_url, headless=headless)
        except ValueError as e:
            _safe_print(f"[ERROR] {e}")
        return

    # Single-instance behavior: if OmniScreen is already running in the tray,
    # simply open the Dashboard window cleanly instead of erroring out!
    if is_port_in_use(port):
        if not background_only and not headless:
            logger.info("OmniScreen Hub is already running. Opening Dashboard window.")
            launch_apple_desktop_window(f"{local_url}/")
        return

    _safe_print("=" * 72)
    _safe_print("      OMNISCREEN: CROSS-DEVICE SCREEN TIME INTELLIGENCE")
    _safe_print("      Architecture: Three Independent Engines + Reality Hub")
    _safe_print("      Design: Apple macOS Sequoia & iOS Screen Time")
    _safe_print("=" * 72)

    # 1. Initialize persistent SQLite storage & optional first-run Windows startup entry
    init_db()
    if not headless:
        ensure_default_autostart_once()
    if sys.platform == "win32":
        try:
            import psutil
            psutil.Process(os.getpid()).nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
        except Exception:
            pass
    logger.info(f"Local SQLite Reality Hub initialized in {get_user_data_dir()}")

    set_lan_ip(None)
    lan_ip = get_active_lan_ip()

    shutdown_event = threading.Event()
    tray_ref = [None]

    def trigger_shutdown():
        shutdown_event.set()
        if tray_ref[0] is not None:
            tray_ref[0].stop()

    set_shutdown_callback(trigger_shutdown)
    set_widget_callback(
        lambda enabled: tray_ref[0].set_widget_enabled(enabled)
        if tray_ref[0] is not None
        else save_widget_prefs(enabled=enabled)
    )

    # 2. Start UDP Auto-Discovery Responder (Port 8766)
    discovery_responder = UDPDiscoveryResponder(hub_port=port, discovery_port=8766, lan_ip=None)
    discovery_responder.start()

    # 3. Start FastAPI Server in background
    server_thread = UvicornServerThread(host="0.0.0.0", port=port)
    server_thread.start()

    if not wait_for_hub_ready(local_url, timeout_sec=8.0):
        logger.error("Reality Hub API server failed to start on port 8765.")
        discovery_responder.stop()
        server_thread.stop()
        return

    logger.info(f"Reality Hub API server ready on 0.0.0.0:{port} (LAN: {lan_ip})")

    _safe_print(f"\n[HUB ACTIVE] Local URL:   {local_url}")
    _safe_print(f"[HUB ACTIVE] Network LAN: http://{lan_ip}:{port}")
    _safe_print(f"[PAIRING]    QR Handoff:  http://{lan_ip}:{port}/pair")
    if hub_only:
        _safe_print("--> Running Hub-only server mode (remote devices sync via LAN /api/sync).\n")
    else:
        _safe_print("--> Running quietly in System Tray. Right-click tray icon to open or quit.\n")

    desktop_agent = None
    tv_sensor = None

    if not hub_only:
        # 4. Start Engine A: Desktop OS Agent (Windows / macOS / Linux)
        initial_settings = get_settings()
        idle_mins = max(1, int(initial_settings.get("idle_timeout_minutes", 3)))
        desktop_agent = create_desktop_agent(
            hub_url=local_url,
            idle_threshold_seconds=float(idle_mins * 60),
        )
        set_settings_callback(
            lambda s: desktop_agent.set_idle_threshold_seconds(
                max(1, int(s.get("idle_timeout_minutes", 3))) * 60.0
            )
        )
        desktop_agent.start_background()

        # 5. Start Engine C: Smart TV Network Presence Sensor
        tv_sensor = SmartTVSensor(hub_url=local_url)
        set_tv_sensor(tv_sensor)
        tv_sensor.start_background()

        # Ensure final flush happens even on sudden desktop shutdown/logoff
        def _emergency_flush():
            try:
                desktop_agent.flush_now()
                tv_sensor.flush_now()
            except Exception:
                pass

        atexit.register(_emergency_flush)

    def open_dashboard():
        launch_apple_desktop_window(f"{local_url}/")

    # 6. Headless server mode vs. End-User System Tray Background Mode
    if headless:
        _install_stop_signals(shutdown_event, on_stop=trigger_shutdown)
        _safe_print("[HUB RUNNING] Headless mode active. Press Ctrl+C to stop OmniScreen.")
        try:
            while not shutdown_event.is_set():
                shutdown_event.wait(0.5)
        except KeyboardInterrupt:
            logger.info("Shutdown signal received.")
    else:
        if not background_only:
            open_dashboard()

        tray = OmniScreenTray(on_open_dashboard=open_dashboard, on_quit=trigger_shutdown)
        tray_ref[0] = tray
        tray_started = tray.run_blocking()

        # Fallback wait loop if system tray is unavailable on a headless OS
        if not tray_started:
            try:
                while not shutdown_event.is_set():
                    shutdown_event.wait(0.5)
            except KeyboardInterrupt:
                logger.info("Shutdown signal received.")

    # Graceful shutdown
    _safe_print("\n[SHUTDOWN] Gracefully stopping OmniScreen services...")
    logger.info("Gracefully stopping OmniScreen services...")
    discovery_responder.stop()
    if desktop_agent is not None:
        desktop_agent.stop()
    if tv_sensor is not None:
        tv_sensor.stop()
    server_thread.stop()
    time.sleep(0.4)
    _safe_print("[SHUTDOWN] All services stopped. Port 8765 & 8766 freed. Goodbye.")


if __name__ == "__main__":
    main()
