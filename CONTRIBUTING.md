# Contributing to OmniScreen

OmniScreen is local-first software licensed under GPL-3.0. Good patches are small, well-tested, preserve zero-cloud privacy, and solve one clear problem cleanly.

---

## Where to Start

- **First PR:** Check open [`good first issue`](https://github.com/aditya8242/omniscreen-agent/issues?q=is%3Aopen+label%3A%22good+first+issue%22) tickets — every starter issue specifies exact target files, constraints, and verification commands.
- **Testers (no code required):** Report Windows, macOS, Linux, or Android behavior on [Issue #2](https://github.com/aditya8242/omniscreen-agent/issues/2).
- **Bug / Feature Ideas:** Open an issue using the structured templates under `.github/ISSUE_TEMPLATE/` before writing large features.

---

## Quick Local Setup

### Python Reality Hub & Desktop Agents (`Python 3.11+`)
```bash
git clone https://github.com/<your-username>/omniscreen-agent.git
cd omniscreen-agent

python -m venv .venv
# Windows: .\.venv\Scripts\activate
# macOS / Linux: source .venv/bin/activate

pip install -r requirements.txt
pytest tests/
python main.py --check
```

### Android Agent (`JDK 17` / Android Studio)
```bash
cd android_agent
./gradlew test
./gradlew assembleDebug
```

---

## Repository Code Map

Know where every subsystem lives before modifying files:

```text
omniscreen-agent/
├── main.py                      # Entry point: CLI (--version/--check/--uninstall), OS agent selection, Tray/Headless loop
├── hub/
│   ├── server.py                # FastAPI HTTP API, CORS policy, host-locked local-only admin routes
│   ├── overlap.py               # Sweep-line interval union (A ∪ B), overlap (A ∩ B), leaderboards, Weekly Report math
│   ├── database.py              # SQLite WAL engine, idempotent session ingestion, settings, overrides
│   ├── categories.py            # Deterministic app-to-category rules (Focus, Communication, Leisure, Other)
│   ├── dashboard.py             # Single-file Obsidian UI (HTML/CSS/JS), modals, charts, Reality Card canvas export
│   ├── discovery.py             # LAN UDP discovery responder (port 8766)
│   ├── network.py               # Non-routed active LAN IPv4 probe
│   ├── paths.py                 # Source, PyInstaller (_MEIPASS/AppData), and pip/pipx runtime paths
│   └── tray.py                  # Windows system tray menu, startup registry hook, Sunday/OmniLock alerts
├── agents/
│   ├── base_desktop_agent.py    # Shared desktop polling, idle clamp, lock-screen handling, batch Hub sync
│   ├── win32_agent.py           # Windows foreground window + input idle sensor
│   ├── macos_agent.py           # macOS AppKit / osascript + ioreg sensor
│   ├── linux_agent.py           # Linux X11 (xdotool/xprop) & Wayland (swaymsg/hyprctl/gdbus) sensor
│   └── tv_sensor.py             # Local LAN SSDP / TCP presence check for Smart TVs
├── android_agent/               # Kotlin Android app: UsageEvents extractor, JobScheduler auto-sync, 4x2 widget, Share Card
└── tests/                       # Fast unit, API integration, security, and cross-platform pytest suite
```

---

## Architectural Invariants (Non-Negotiable)

All patches must preserve these boundaries:

1. **Zero Cloud Telemetry:** Data never leaves the user's machine or local network. Never introduce analytics, crash-reporting SDKs, remote APIs, or account logins.
2. **Interval Union Integrity:** Screen activity must be represented and ingested as discrete `[start_ts, end_ts]` intervals, never raw summed minute counters.
3. **Host-Locked Destructive Endpoints:** Admin actions (`/api/shutdown`, `/api/device/*` mutations, network scans, purges) must stay guarded by loopback checks (`127.0.0.1` / `::1`) and strict local CORS.
4. **No Regressions Across Packaging Modes:** Path code in `hub/paths.py` and asset lookups must work cleanly across source checkouts, `pipx` (`site-packages`), and frozen PyInstaller binaries (`--onedir`).

---

## Patch Discipline & Submission Rules

- **One Logical Change Per PR:** Keep diffs focused. Do not mix unrelated formatting or file moves with bug fixes or features.
- **Describe the "Why":** Explain the root cause or user problem in your commit message and PR body, and reference the issue (`Fixes #65`).
- **Tests Required:** Every behavioral change or bug fix must include or update focused tests in `tests/`, and `pytest tests/` must pass cleanly with zero skipped assertions on your changes.
- **AI-Assisted Code Policy:** AI tools are welcome when used responsibly — review every line yourself, verify edge cases locally, pass `pytest tests/`, and disclose AI usage in the PR template.

Commit prefix convention: `<type>(<scope>): <imperative summary>` (e.g., `fix(hub): wrap .nav-bar on narrow viewports`, `feat(api): filter exports by category`).

---

## Questions & Reviews

Open an issue or ping maintainers inside your Pull Request discussion. Keep discussion concise and concrete (`repro steps`, expected output, test results).
