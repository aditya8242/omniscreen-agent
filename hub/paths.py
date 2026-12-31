import os
import sys
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def is_installed_package() -> bool:
    """True when running from an installed Python wheel/egg rather than a source checkout."""
    if is_frozen():
        return False
    parts = {p.lower() for p in Path(__file__).resolve().parts}
    return "site-packages" in parts or "dist-packages" in parts


def get_project_root() -> Path:
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_bundle_assets_dir() -> Path:
    """Returns read-only bundled assets folder across source, PyInstaller, and pip/pipx installs."""
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        meipass_assets = Path(sys._MEIPASS) / "assets"
        if meipass_assets.exists():
            return meipass_assets
    repo_assets = get_project_root() / "assets"
    if repo_assets.exists():
        return repo_assets
    shared_assets = Path(sys.prefix) / "share" / "omniscreen" / "assets"
    if shared_assets.exists():
        return shared_assets
    return repo_assets


def _os_user_data_dir() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if sys.platform == "win32" or local_app_data:
        base = local_app_data or str(Path.home() / "AppData" / "Local")
        return Path(base) / "OmniScreen"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "OmniScreen"
    xdg_data = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(xdg_data) / "omniscreen"


def get_user_data_dir() -> Path:
    """
    Returns persistent user data directory for SQLite DB, config.json, logs, and browser profile.
    - Respects OMNISCREEN_DATA_DIR when explicitly set (used in containers / custom installs).
    - When packaged as OmniScreen.exe or installed via pip/pipx: OS-standard app data directory.
    - When running from Python source checkout: <project_root>/data.
    """
    custom_dir = (os.environ.get("OMNISCREEN_DATA_DIR") or "").strip()
    if custom_dir:
        data_dir = Path(custom_dir).expanduser()
    elif is_frozen() or is_installed_package():
        data_dir = _os_user_data_dir()
    else:
        data_dir = get_project_root() / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir
