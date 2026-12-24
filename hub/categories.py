from typing import Dict, Optional, Tuple

VALID_CATEGORIES: Tuple[str, ...] = ("Focus", "Communication", "Leisure", "Other")

CATEGORY_COLORS: Dict[str, str] = {
    "Focus": "#30D158",
    "Communication": "#0A84FF",
    "Leisure": "#FF9F0A",
    "Other": "#8E8E93",
}

DEFAULT_CATEGORY_MAP: Dict[str, str] = {
    # Focus / Productivity / Development / Creation
    "vs code": "Focus",
    "visual studio code": "Focus",
    "code": "Focus",
    "antigravity": "Focus",
    "visual studio": "Focus",
    "devenv": "Focus",
    "pycharm": "Focus",
    "pycharm64": "Focus",
    "intellij idea": "Focus",
    "idea64": "Focus",
    "android studio": "Focus",
    "studio64": "Focus",
    "cursor": "Focus",
    "windsurf": "Focus",
    "xcode": "Focus",
    "terminal": "Focus",
    "windows terminal": "Focus",
    "windowsterminal": "Focus",
    "powershell": "Focus",
    "pwsh": "Focus",
    "command prompt": "Focus",
    "cmd": "Focus",
    "notion": "Focus",
    "obsidian": "Focus",
    "microsoft word": "Focus",
    "winword": "Focus",
    "microsoft excel": "Focus",
    "excel": "Focus",
    "powerpoint": "Focus",
    "powerpnt": "Focus",
    "onenote": "Focus",
    "google docs": "Focus",
    "google sheets": "Focus",
    "google slides": "Focus",
    "docs": "Focus",
    "sheets": "Focus",
    "slides": "Focus",
    "figma": "Focus",
    "postman": "Focus",
    "github desktop": "Focus",
    "sublime text": "Focus",
    "sublime_text": "Focus",
    "notepad++": "Focus",
    "notepad": "Focus",
    "blender": "Focus",
    "adobe photoshop": "Focus",
    "photoshop": "Focus",
    "anki": "Focus",
    "kindle": "Focus",
    "calculator": "Focus",
    "file explorer": "Focus",
    "explorer": "Focus",

    # Communication
    "whatsapp": "Communication",
    "discord": "Communication",
    "slack": "Communication",
    "microsoft teams": "Communication",
    "teams": "Communication",
    "ms-teams": "Communication",
    "zoom": "Communication",
    "telegram": "Communication",
    "signal": "Communication",
    "gmail": "Communication",
    "outlook": "Communication",
    "thunderbird": "Communication",
    "messages": "Communication",
    "google messages": "Communication",
    "phone": "Communication",
    "google meet": "Communication",
    "meet": "Communication",
    "messenger": "Communication",
    "skype": "Communication",

    # Leisure / Social / Video / Gaming / Music
    "youtube": "Leisure",
    "youtube music": "Leisure",
    "netflix": "Leisure",
    "spotify": "Leisure",
    "instagram": "Leisure",
    "tiktok": "Leisure",
    "reddit": "Leisure",
    "x": "Leisure",
    "twitter": "Leisure",
    "facebook": "Leisure",
    "twitch": "Leisure",
    "steam": "Leisure",
    "steamwebhelper": "Leisure",
    "epic games": "Leisure",
    "prime video": "Leisure",
    "amazon prime video": "Leisure",
    "disney+": "Leisure",
    "hotstar": "Leisure",
    "jiocinema": "Leisure",
    "vlc": "Leisure",
    "roblox": "Leisure",
    "minecraft": "Leisure",
    "fc mobile": "Leisure",
    "smart tv": "Leisure",

    # Browsers & Neutral Utilities
    "microsoft edge": "Other",
    "msedge": "Other",
    "google chrome": "Other",
    "chrome": "Other",
    "brave": "Other",
    "firefox": "Other",
    "opera": "Other",
    "arc": "Other",
    "safari": "Other",
}

_KEYWORD_RULES: Tuple[Tuple[str, str], ...] = (
    ("visual studio", "Focus"),
    ("pycharm", "Focus"),
    ("intellij", "Focus"),
    ("android studio", "Focus"),
    ("notion", "Focus"),
    ("obsidian", "Focus"),
    ("powershell", "Focus"),
    ("terminal", "Focus"),
    ("whatsapp", "Communication"),
    ("discord", "Communication"),
    ("telegram", "Communication"),
    ("microsoft teams", "Communication"),
    ("slack", "Communication"),
    ("zoom", "Communication"),
    ("youtube", "Leisure"),
    ("netflix", "Leisure"),
    ("instagram", "Leisure"),
    ("spotify", "Leisure"),
    ("reddit", "Leisure"),
    ("tiktok", "Leisure"),
    ("twitch", "Leisure"),
    ("steam", "Leisure"),
)


def normalize_app_key(app_name: str) -> str:
    """Normalize an app display or executable name into a stable lookup key."""
    key = (app_name or "").strip().lower()
    if key.endswith(".exe"):
        key = key[:-4].strip()
    return key or "unknown"


def classify_app(
    app_name: str,
    dev_type: str = "pc",
    overrides: Optional[Dict[str, str]] = None,
) -> str:
    """Classify an app deterministically using local user overrides and built-in rules."""
    raw_low = (app_name or "").strip().lower()
    norm_key = normalize_app_key(app_name)

    if overrides:
        for candidate in (norm_key, raw_low):
            override_cat = overrides.get(candidate)
            if override_cat in VALID_CATEGORIES:
                return override_cat

    for candidate in (norm_key, raw_low):
        if candidate in DEFAULT_CATEGORY_MAP:
            return DEFAULT_CATEGORY_MAP[candidate]

    for needle, cat in _KEYWORD_RULES:
        if needle in norm_key:
            return cat

    if str(dev_type or "").lower() == "tv":
        return "Leisure"

    return "Other"


# Additional common apps (issue #35).
DEFAULT_CATEGORY_MAP.update(
    {
        "zed": "Focus",
        "neovim": "Focus",
        "nvim": "Focus",
        "webstorm": "Focus",
        "goland": "Focus",
        "rider": "Focus",
        "datagrip": "Focus",
        "docker desktop": "Focus",
        "insomnia": "Focus",
        "davinci resolve": "Focus",
        "resolve": "Focus",
        "affinity photo": "Focus",
        "affinity designer": "Focus",
        "krita": "Focus",
        "gimp": "Focus",
        "inkscape": "Focus",
        "audacity": "Focus",
        "obs studio": "Focus",
        "obs64": "Focus",
        "element": "Communication",
        "matrix": "Communication",
        "microsoft outlook": "Communication",
        "hulu": "Leisure",
        "disney plus": "Leisure",
        "epicgameslauncher": "Leisure",
        "gog galaxy": "Leisure",
        "galaxyclient": "Leisure",
        "ea app": "Leisure",
        "eadesktop": "Leisure",
        "ubisoft connect": "Leisure",
        "upc": "Leisure",
    }
)
