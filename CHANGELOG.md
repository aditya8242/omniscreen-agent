# Changelog

All notable changes to OmniScreen are documented in this file.

## Unreleased

### Added
- `Personal` vs `Shared` Smart TV tracking mode (`POST /api/tv/mode`, `POST /api/tv/watch`) and localhost-only single-day session cleanup (`POST /api/device/clear-day` + `Clear Day` UI button, `#67`).
- Optional `--json` structured diagnostics output on `main.py --check` (`#70`, `@nourddinak`).
- Exit-only `--help` and `-h` CLI usage output in `main.py` (`#72`, `@wuqi296441342`).

---

## v0.9.8-beta (2027-01-01)

### Added
- **On-Demand Android Smart TV Monitor (`Track TV Session`):** Phone-side Foreground Service (`TvMonitorService.kt`, `SmartTvHelper.kt`) allowing TV watch sessions to be recorded accurately every 15s over Wi-Fi or Phone Hotspot when your PC Hub is off, auto-stopping after ~60s of standby/off and backfilling on next Hub sync without overwriting PC TV intervals.
- **Unified Android TV / Google TV Support:** Automatic Leanback/TV hardware detection (`device_type = "tv"`, `tv_` device ID) with safe Usage Access Settings fallback.
- **Automated Multi-Platform Release & VirusTotal CI:** Unified Windows `--onedir` EXE + Signed Android APK build, `checksums.txt`, VirusTotal API v3 scans (`scripts/vt_scan.py`), and PyPI publishing in `.github/workflows/release_apk.yml`.

### Fixed
- **Samsung Tizen & Roku Standby Over-Counting:** `SmartTVSensor` (`agents/tv_sensor.py`) and `SmartTvHelper` now inspect `http://<ip>:8001/api/v2/` (`PowerState == "active"`) and `http://<ip>:8060/query/device-info` (`<power-mode>PowerOn</power-mode>`) so Network Standby / Ready modes do not count as active TV time.

---

## v0.9.7-beta (2027-01-01)

### Added
- Native Linux (`agents/linux_agent.py`: X11 `xdotool`/`xprop`, Wayland `swaymsg`/`hyprctl`/`gdbus`, idle and lock detection) and macOS (`agents/macos_agent.py`: `AppKit`/`osascript` + `ioreg` idle/lock) foreground agents with shared `BaseDesktopScreenAgent` and automatic OS routing in `main.py` (`#36`).
- Clean uninstallation support across Windows CLI (`main.py --uninstall [--purge-data]`), `uninstall.bat`, and Scoop (`pre_uninstall` / `--purge` hooks).
- Gentle `OmniLock` daily Leisure Budget alerts (`leisure_alert_minutes` in local SQLite settings, subtle `#leisureBudgetBanner` status indicator in the dashboard, and once-per-day Windows System Tray notification).
- Optional case-insensitive `category` and `limit` filters on `GET /api/apps` while preserving full-day share denominators (`#60`, `@hdphuc201`).
- Optional case-insensitive `category` query filter (`Focus`, `Leisure`, `Other`) on `GET /api/export` across CSV and JSON outputs (`#62`, `@hdphuc201`).
- Dashboard Export filter modal allowing date-range (`Selected day`, `7 days`, `30 days`, `All time`) and category selection directly before downloading CSV/JSON (`#64`, `@flaviomartil`).
- Python packaging (`pyproject.toml` -> `omniscreen-agent` on PyPI, `omniscreen` CLI entry point, and `site-packages` user-data/asset path resolution in `hub/paths.py`).
- Self-hosted headless Docker Hub (`Dockerfile`, `docker-compose.yml`, `--hub-only`, `OMNISCREEN_DATA_DIR`, `OMNISCREEN_LAN_IP`) and remote desktop usage forwarding (`--hub-url`).
- Automatic PC Hub LAN re-discovery fallback on manual `Sync to PC Now` and background Wi-Fi `AutoSyncJobService` in Android when the PC's DHCP IP rotates (`HubSyncWorker.syncWithHubOrRediscover`).
- Android 4x2 Home Screen Widget `Refresh` pill now triggers a background Wi-Fi PC sync via `goAsync()` alongside immediate local usage updates (`OmniScreenWidgetProvider.kt`).
- Automatic chronological 6-day missed-day Android backfill (`HubSyncWorker.syncWithHub`) so weekend/travel/late-night phone usage fills the 7-day trend and Weekly Report once back on Wi-Fi.
- Optional opt-in Desktop Floating Mini-Widget (`hub/widget.py`), toggleable via **Show Floating Widget** in the System Tray menu or Dashboard pill, plus standardized centered desktop launch geometry (`main.py`).
- F-Droid / IzzyOnDroid Fastlane `phoneScreenshots/` (`1.jpg`–`3.jpg`), pinned Gradle `8.2` `distributionSha256Sum`, `README.md` live demo walkthrough (`website/demo.gif`), `CONTRIBUTING.md` Code Map, and Winget publishing (`winget install omniscreen`, `microsoft/winget-pkgs#484718`).

### Changed
- Shifted Sunday Weekly Report notifications to `08:00` local time across Windows Tray (`hub/tray.py`) and Android (`WeeklyReportHelper.kt` with fair `elapsedTodayMs` prior-week comparison and `BootReceiver` reboot persistence).
- Removed tracked release binaries from git (`website/downloads/` ZIP/APK) with Vercel `307` redirects to GitHub Releases.

## v0.9.6-beta (2026-12-28)

### Added
- Digital Wellbeing-style Sunday Weekly Report summaries, desktop dashboard card, Sunday tray alerts, and Android weekly delta notifications (`#43`).
- Periodic background Wi-Fi auto-sync for Android backed by `JobScheduler` with UI toggle (`AutoSyncJobService.kt`).
- 1-tap `Share Reality Card` PNG export and native share chooser in the Android app (`ShareCardHelper.kt`).
- Fastlane store metadata (`fastlane/metadata/android/en-US/`) and disabled `dependenciesInfo` for clean F-Droid / IzzyOnDroid builds.
- Exit-only CLI diagnostics (`--version`, `-V`, `--check`) on `main.py` (`#37`, `@ketpatil77`).
- Expanded default desktop and Android app categorization rules (`#38`, `@dantebo3010`).
- Keyboard shortcuts in the desktop dashboard (`ArrowLeft`, `ArrowRight`, `R`, `T`, plus editable-field/modal guards) (`#51`, `@Rewaskc02-lang`).
- Optional `device_id` query filter, sanitized CSV filename suffixes, and inverted date-range (`400`) validation on `GET /api/export` (`#54`, `@moaedsamer`).
- Focus Score and weekly comparison status displayed inside the Windows System Tray menu (`#57`, `@moaedsamer`).
- Hub version field exposed on `GET /api/status` (`#56`, `@Lazorisnotgood`).
- Automated test coverage for packaged runtime paths and LAN detection (`#45`, `@Rewaskc02-lang`).
- GitHub repository community standards: PR verification/AI disclosure template (`#42`) and `Star on GitHub` showcase updates.

### Fixed
- UTF-8 BOM (`utf-8-sig`) and spreadsheet formula-injection sanitization on CSV exports (`#50`, `@Aryanxp1`).
- Consistent half-minute rounding between the desktop Reality Hub and Android (`#41`, `@srinath-712`).
- Excluded sessions ending exactly at midnight start of a requested export range (`#40`, `@srinath-712`).
- Improved contrast on the Android Wi-Fi auto-sync toggle switch (`808a9c2`).
- Added OpenGraph `og:image` social preview metadata to `website/index.html` (`#46`).

---

## v0.9.5-beta (2026-12-24)

- Portable Windows `--onedir` bundle (`OmniScreen.exe` with PE version metadata + `--noupx`) and signed Android APK (`versionCode = 4`), verified with public SHA-256 checksums and Microsoft WDSI submission (`3ad13939`).
- Strict `GetLastInputInfo` mouse/keyboard idle enforcement (`180s` default) and monotonic tick-gap sleep clamping across Windows tracking.
- Interactive Obsidian dark showcase website (`getomniscreen.vercel.app`) with live overlap simulator.
- Smart TV SSDP multicast presence discovery and test coverage (`#20`, `#22`, `@charanreddy0006`).
- Unified cross-device app leaderboard (`GET /api/apps`), local app category overrides (`#16`), 24-hour overlap timeline swimlanes (`#12`), persistent settings & daily exposure goals (`#13`, `@pavan-charan`), and 7-day history trend navigation (`#10`).

---

## v0.9-beta (2026-11-19)

- Initial public beta of the local-first Windows Reality Hub (FastAPI + SQLite WAL + pystray) and native Android companion app (`UsageEvents` + 4x2 home screen widget + LAN UDP/TCP auto-discovery).
- Early community bug fixes and polish (`#1`, `@RishabhIIITD`).
