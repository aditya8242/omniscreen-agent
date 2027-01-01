<p align="center">
  <img src="https://raw.githubusercontent.com/aditya8242/omniscreen-agent/master/assets/icon-192.png" alt="OmniScreen Logo" width="84" />
</p>

<h1 align="center">OmniScreen</h1>

<p align="center">
  <strong>True cross-device screen time for Windows, macOS, Linux, and Android — computed locally with interval union math.</strong><br>
  Zero double-counting. Zero cloud telemetry. 100% open source under GPL-3.0.
</p>

<p align="center">
  <a href="https://github.com/aditya8242/omniscreen-agent/stargazers"><img src="https://img.shields.io/github/stars/aditya8242/omniscreen-agent?style=flat&color=0A84FF&label=Stars" alt="GitHub Stars"></a>
  <a href="https://github.com/aditya8242/omniscreen-agent/releases"><img src="https://img.shields.io/github/downloads/aditya8242/omniscreen-agent/total?color=30D158&label=Downloads" alt="GitHub Downloads"></a>
  <a href="https://github.com/aditya8242/omniscreen-agent/releases/latest"><img src="https://img.shields.io/github/v/release/aditya8242/omniscreen-agent?color=0A84FF&label=Release" alt="Latest Release"></a>
  <a href="https://pypi.org/project/omniscreen-agent/"><img src="https://img.shields.io/pypi/v/omniscreen-agent?color=0A84FF&label=PyPI" alt="PyPI Version"></a>
  <a href="https://github.com/aditya8242/omniscreen-agent/actions"><img src="https://img.shields.io/github/actions/workflow/status/aditya8242/omniscreen-agent/test_hub.yml?branch=master&label=CI" alt="Build Status"></a>
  <a href="https://github.com/aditya8242/omniscreen-agent/blob/master/LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-30D158.svg" alt="License: GPL-3.0"></a>
</p>

<p align="center">
  <a href="https://getomniscreen.vercel.app"><strong>Interactive Demo</strong></a>
  &nbsp;&middot;&nbsp;
  <a href="#downloads-public-beta-v096"><strong>Download Beta</strong></a>
  &nbsp;&middot;&nbsp;
  <a href="https://github.com/aditya8242/omniscreen-agent/issues/2"><strong>Test on Your Devices</strong></a>
  &nbsp;&middot;&nbsp;
  <a href="https://github.com/aditya8242/omniscreen-agent/issues?q=is%3Aopen+label%3A%22good+first+issue%22"><strong>Good First Issues</strong></a>
  &nbsp;&middot;&nbsp;
  <a href="https://github.com/aditya8242/omniscreen-agent/blob/master/CONTRIBUTING.md"><strong>Contribute</strong></a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/aditya8242/omniscreen-agent/master/website/demo.gif" alt="OmniScreen Reality Hub live walkthrough: Combined Screen Time, 24h Overlap Timeline, Weekly Report, Focus Score, Export Filter Modal, and Daily Reality Card" width="420" />
</p>

<p align="center">
  <a href="https://getomniscreen.vercel.app">
    <img src="https://raw.githubusercontent.com/aditya8242/omniscreen-agent/master/website/og-image.png" alt="OmniScreen combined screen time and overlap mathematics overview" width="840" />
  </a>
</p>

<p align="center">
  <a href="https://alternativeto.net/software/omniscreen/about/?utm_source=badge&utm_medium=referral" target="_blank">
    <img src="https://alternativeto.net/static/badges/badge-compact-dark.svg" alt="OmniScreen on AlternativeTo" width="171" height="58" />
  </a>
</p>

---

## Install in 10 Seconds

**Cross-platform (Windows, macOS & Linux via [PyPI](https://pypi.org/project/omniscreen-agent/)):**
```bash
pipx install omniscreen-agent && omniscreen
```

**Windows ([Winget](https://github.com/microsoft/winget-pkgs/pull/484718) / [Scoop](https://scoop.sh)) or [Direct ZIP + Signed Android APK](#downloads-public-beta-v098):**
```powershell
winget install omniscreen
```
Or via Scoop:
```powershell
scoop bucket add omniscreen https://github.com/aditya8242/scoop-omniscreen && scoop install omniscreen
```

---

## Why OmniScreen vs. Existing Trackers

| Capability | OmniScreen | ActivityWatch | RescueTime / Rize | Digital Wellbeing / OS |
| :--- | :--- | :--- | :--- | :--- |
| **True Cross-Device Union** ($A \cup B$) | Native LAN sync | Separate buckets | Cloud merge only | Siloed per device |
| **Attention Fragmentation** ($A \cap B$) | Exact overlap math | No | No | No |
| **Desktop + Android Experience** | Built together | Android lags behind | Desktop-first SaaS | Single-OS only |
| **Data Ownership & Privacy** | 100% Local SQLite | 100% Local | Cloud subscription | Vendor-locked |
| **Weekly Usage Delta Reports** | Local Sunday digest | Manual inspection | Paywalled / naggy | Siloed mobile-only |

---

## The Problem With Modern Screen Time

Operating systems track your screen time in complete isolation:
- Your smartphone records when you look at your phone.
- Your PC records when you use your desktop.
- Your Smart TV records when the TV is on.

When you glance at your phone while sitting at your laptop, **naive screen time tools add the clocks together**, double-counting your day and hiding when your attention was fragmented.

OmniScreen collects verified UNIX timestamp intervals `[start_ts, end_ts]` from your operating systems and projects them into a continuous timeline over your private local Wi-Fi:
1. **True Combined Exposure:** The exact mathematical interval union ($A \cup B$) across all devices.
2. **Attention Fragmentation Index:** The exact overlap ($A \cap B$) where your attention was divided between multiple screens simultaneously.

All computed on your local machine. No cloud accounts. No external telemetry. No subscriptions.

---

## Downloads (Public Beta v0.9.8)

Pre-compiled standalone binaries are available directly on the [**Latest GitHub Release**](https://github.com/aditya8242/omniscreen-agent/releases/latest) or on our [**Official Website**](https://getomniscreen.vercel.app):

| Platform | Download Link | Type | Notes |
| :--- | :--- | :--- | :--- |
| **Windows 10 / 11** | [**OmniScreen-Windows-Beta.zip**](https://github.com/aditya8242/omniscreen-agent/releases/latest/download/OmniScreen-Windows-Beta.zip) | Portable ZIP (`--onedir`) | Samsung/Roku `PowerState` standby filter, Floating mini-widget, Sunday 8 AM alerts, `--hub-url`, CSV/JSON filters |
| **Windows / macOS / Linux** | [**`omniscreen-agent` on PyPI**](https://pypi.org/project/omniscreen-agent/) | `pipx install` / `pip` | Runs `omniscreen` CLI + Reality Hub + native Windows/macOS/Linux sensors (`Python 3.11+`) or `--hub-url` |
| **Docker (Self-Hosted)** | [**`Dockerfile` + `docker-compose.yml`**](https://github.com/aditya8242/omniscreen-agent/blob/master/docker-compose.yml) | Container (`--hub-only`) | 24/7 LAN Reality Hub on port `8765` with persistent SQLite `/data` volume |
| **Android 8.0 – 15** | [**OmniScreenAgent-release.apk**](https://github.com/aditya8242/omniscreen-agent/releases/latest/download/OmniScreenAgent-release.apk) | Signed APK | Unified Android TV mode, on-demand Hotspot/PC-off `Track TV Session`, LAN auto-rediscovery, 6-day backfill |
| **Checksums** | [**checksums.txt**](https://github.com/aditya8242/omniscreen-agent/releases/latest/download/checksums.txt) | SHA-256 | Cryptographic integrity digests (`90d440ea...` EXE, `2f19fc89...` APK) |

> **Binary Verification (`v0.9.8-beta`):** Verify downloads against [`checksums.txt`](https://github.com/aditya8242/omniscreen-agent/releases/latest/download/checksums.txt). Signed APK `2f19fc89...` is [**`0 / 67` clean on VirusTotal**](https://www.virustotal.com/gui/file/2f19fc89b8119c7bc78b75b7606c3cc896fb25a0afa0893457527a94dc3c5797/detection); CI-built Windows EXE `90d440ea...` is [**`66 / 70` clean on VirusTotal**](https://www.virustotal.com/gui/file/90d440ea0371c61eecad456b8ce171893c49f73c7251f6014d2d5bc5a1ab8952/detection) (prior `v0.9.7-beta` [`70d1858b`](https://www.microsoft.com/en-us/wdsi/submission/70d1858b-1afd-4fae-8ca3-ddd9720e1203) completed: `No malware detected`; `v0.9.6-beta` [`2ffb0cbe`](https://www.microsoft.com/en-us/wdsi/submission/2ffb0cbe-3c70-4d10-b5e2-d5dadf1c0fa0) cleared `Not malware`).

**Install cross-platform via [PyPI](https://pypi.org/project/omniscreen-agent/) (Windows, macOS & Linux):**
```bash
pipx install omniscreen-agent
omniscreen
```

**Or install on Windows via [Winget](https://github.com/microsoft/winget-pkgs/pull/484718) or [Scoop](https://scoop.sh):**
```powershell
winget install omniscreen
# or via Scoop:
scoop bucket add omniscreen https://github.com/aditya8242/scoop-omniscreen
scoop install omniscreen
```

**Or self-host 24/7 via Docker (`Raspberry Pi / NAS / Home Server`):**
```bash
docker compose up -d
# Forward desktop laptop usage from Windows, macOS, or Linux to your self-hosted Hub:
omniscreen --hub-url http://<SERVER_LAN_IP>:8765
```

---

## Architectural Principles

```text
+-----------------------+     +------------------------+     +------------------------+
| Engine A: Windows PC  |     | Engine B: Android App  |     | Engine C: Smart TV     |
| ctypes & psutil polls |     | Native UsageEvents API |     | SSDP Multicast & Ports |
+-----------+-----------+     +-----------+------------+     +-----------+------------+
            |                             |                              |
            | (Loopback HTTP)             | (Local Wi-Fi POST)           | (LAN UDP / TCP)
            +----------------------+      |      +-----------------------+
                                   |      |      |
                                   v      v      v
                       +---------------------------------------+
                       |   OmniScreen Reality Hub (Port 8765)  |
                       | - FastAPI Engine (127.0.0.1:8765)     |
                       | - UDP Discovery Beacon (Port 8766)    |
                       | - SQLite WAL Database (omniscreen.db) |
                       | - Sweep-Line Interval Union Engine    |
                       | - Attention Fragmentation Intersector |
                       | - On-Device Dynamic QR Generator      |
                       +-------------------+-------------------+
                                           |
                                           v
                       +---------------------------------------+
                       |      Obsidian Instrument UI           |
                       | - System Tray Daemon (pystray)        |
                       | - Hardware-Accelerated Webview        |
                       | - Monotonic Tick Gap Sleep Clamp      |
                       | - Windows Lock Screen (Win+L) Pause   |
                       +---------------------------------------+
```

- **Zero Fake Data:** No simulated profiles, synthetic seed records, or guesswork. Telemetry derives strictly from operating system kernel events.
- **Local Network Isolation:** Synchronization occurs directly between devices on your local Wi-Fi network (or mobile hotspot) over LAN HTTP. No data ever leaves your room.
- **Host-Locked Administration:** Destructive API routes (device removal, database purge, TV scans, hub shutdown) are cryptographically restricted to `127.0.0.1` with strict CORS enforcement.
- **Full Data Portability:** Download your entire cross-device session history in RFC 4180 CSV or structured JSON anytime via the dashboard or `/api/export`.

<p align="center">
  <img src="https://raw.githubusercontent.com/aditya8242/omniscreen-agent/master/website/tv-monitor-preview.png" alt="OmniScreen Connected Devices showing Android Phone, Samsung Smart TV streaming status, and Windows PC together" width="440" />
</p>

---

## Quick Setup (2 Minutes)

### 1. Windows Setup
1. **Via Scoop:** `scoop bucket add omniscreen https://github.com/aditya8242/scoop-omniscreen && scoop install omniscreen`
2. **Or Portable ZIP:** Extract `OmniScreen-Windows-Beta.zip` keeping the folder structure intact (`OmniScreen\OmniScreen.exe` alongside `_internal\`), then double-click `OmniScreen\OmniScreen.exe`.
3. On first launch, Windows SmartScreen may show an unknown publisher prompt (unsigned open-source beta; `v0.9.7-beta` submitted to WDSI [`70d1858b`](https://www.microsoft.com/en-us/wdsi/submission/70d1858b-1afd-4fae-8ca3-ddd9720e1203), prior `v0.9.6-beta` [`2ffb0cbe`](https://www.microsoft.com/en-us/wdsi/submission/2ffb0cbe-3c70-4d10-b5e2-d5dadf1c0fa0) cleared Not malware). Click **More info &rarr; Run anyway**.
4. OmniScreen opens the Reality Hub dashboard and docks quietly into your Windows System Tray (next to your taskbar clock).

#### Clean Removal (Windows)
- **Scoop install:** Run `scoop uninstall omniscreen` (automatically stops running processes and clears the Windows startup registry entry; add `--purge` to delete persisted data).
- **Portable / Source:** Run `OmniScreen.exe --uninstall` (or `python main.py --uninstall`, add `--purge-data` to wipe `%LOCALAPPDATA%\OmniScreen`), or run [`uninstall.bat`](https://github.com/aditya8242/omniscreen-agent/blob/master/uninstall.bat), then delete the extracted folder.

### 2. Android Setup
1. Download and install `OmniScreenAgent-release.apk` on your phone (allow **Install unknown apps**).
2. Tap **Grant Usage Access**:
   - On Android 13/14, if the system shows *Restricted setting*: Open phone **Settings &rarr; Apps &rarr; OmniScreen Agent &rarr; tap the 3 dots (top right) &rarr; Allow restricted settings**, enter your PIN, and grant Usage Access.
3. Tap **Auto-Detect PC Hub** (or tap **+ Pair Mobile** on your PC to scan the local QR code).
4. Tap **Sync Reality to PC Now** anytime to update your timeline.
5. Long-press your phone's home screen and add the **OmniScreen 4x2 Widget** for live daily metrics.

---

## Running From Source (For Developers)

### Prerequisites
- Python 3.11+
- Android Studio / JDK 17 (for Android agent builds)
- Git

### 1. Clone the Repository
```bash
git clone https://github.com/aditya8242/omniscreen-agent.git
cd omniscreen-agent
```

### 2. Setup Python Environment
```bash
python -m venv .venv
# On Windows:
.\.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Run the Automated Test Suite
```bash
pytest tests/
```

### 4. Start the Development Hub
```bash
python main.py
```

### 5. Build the Android Agent
```bash
cd android_agent
./gradlew assembleRelease
```

---

## Mathematical Foundation

$$\text{True Exposure} = \mu\left(\bigcup_{i=1}^{n} I_i\right)$$

$$\text{Attention Fragmentation Index} = \frac{\sum_{i=1}^{n} \text{Duration}(I_i) - \text{True Exposure}}{\text{True Exposure}} \times 100\%$$

- **Optimal Focus (< 10%):** Screens are consumed sequentially. Single-task cognitive focus.
- **Moderate Multitasking (10% – 25%):** Occasional simultaneous mobile and primary screen use.
- **High Attention Fragmentation (> 25%):** Chronic second-screening (e.g. social scrolling while attending meetings or consuming desktop media).

---

## Security & Independent Verification

Every binary distributed in releases is cryptographically hashed and scanned across independent antivirus engines:

- **Android APK (`v0.9.8-beta`):** 0/67 Detections on VirusTotal (100% clean, `2f19fc89...`).
- **Windows Executable (`v0.9.8-beta`):** 66/70 Clean on VirusTotal (`90d440ea...`; prior `v0.9.6-beta` cleared `Not malware` under [`2ffb0cbe`](https://www.microsoft.com/en-us/wdsi/submission/2ffb0cbe-3c70-4d10-b5e2-d5dadf1c0fa0), `v0.9.7-beta` [`70d1858b`](https://www.microsoft.com/en-us/wdsi/submission/70d1858b-1afd-4fae-8ca3-ddd9720e1203) completed: `No malware detected`).
- **Source Code Integrity:** Reviewable by anyone under the GNU General Public License v3.0.

---

## Roadmap

- [x] Windows 10/11 Win32 background agent with sleep and lock-screen detection
- [x] Android raw `UsageEvents` extractor matching Digital Wellbeing
- [x] Native 4x2 Obsidian Home Screen Widget for Android
- [x] SSDP Multicast and local port Smart TV presence sensor
- [x] Fast sweep-line interval union and fragmentation mathematics
- [x] Idempotent local SQLite storage with WAL mode
- [x] CSV and JSON raw session export engine with date range filtering (#3)
- [x] Windows system tray live True Exposure tooltip and status monitor (#6)
- [x] 1-click shareable Daily Reality Card visual export (high-DPI PNG and clipboard) (#7)
- [x] Multi-day history navigation and 7-day True Exposure trend chart
- [x] 24-hour cross-device overlap timeline swimlanes
- [x] Local app categorization and Focus Score engine
- [x] Unified cross-device app leaderboard breakdown
- [x] Persistent daily screen exposure goal and local preferences API (#9)
- [x] Sunday Weekly Report delta notifications across PC Tray and Android (#43)
- [x] Background Wi-Fi auto-sync (`JobScheduler`) for hands-free Android pairing
- [x] **OmniLock:** Gentle local leisure-budget thresholds and single-per-day tray notifications
- [x] Native macOS foreground agent (`AppKit` / `osascript` + `ioreg` idle/lock) ([#36](https://github.com/aditya8242/omniscreen-agent/issues/36))
- [x] Native Linux foreground agent (X11 `xdotool`/`xprop` & Wayland `swaymsg`/`hyprctl`/`gdbus`) ([#36](https://github.com/aditya8242/omniscreen-agent/issues/36))
- [ ] IzzyOnDroid / F-Droid repository distribution for Android

---

## FAQ & Platform Boundaries

<details>
<summary><strong>Does Android OEM battery optimization (MIUI, OneUI, OxygenOS) cause missing screen time?</strong></summary>

No. Android itself records `UsageEvents` at the OS level even if an OEM delays our background `JobScheduler` wake-up. Whenever your phone reconnects to your LAN or you tap **Sync Reality to PC Now**, OmniScreen reads the OS event log cleanly with zero lost intervals.

</details>

<details>
<summary><strong>Can devices sync outside home Wi-Fi?</strong></summary>

Yes, if both devices can reach each other over a private mesh VPN (such as **Tailscale** or **WireGuard**) — enter your Hub's tunnel IP in the Android app alongside port `8765`, keeping zero cloud servers in the loop.

</details>

<details>
<summary><strong>Why is iOS not supported?</strong></summary>

Apple's iOS `DeviceActivity` sandbox isolates system-wide per-app screen time inside system extensions and does not permit third-party apps to export raw interval timestamps over LAN.

</details>

---

## Contributing & Testing

OmniScreen grows directly through community testers and contributors:
- **Multi-Device Testers:** Share setup logs or Windows/macOS/Linux/Android feedback in [Issue #2 (Looking for Testers)](https://github.com/aditya8242/omniscreen-agent/issues/2).
- **Starter Issues:** Pick up an open [`good first issue`](https://github.com/aditya8242/omniscreen-agent/issues?q=is%3Aopen+label%3A%22good+first+issue%22) (`#68`, `#73`, `#65`, `#47`).
- **Developers:** Read [`CONTRIBUTING.md`](https://github.com/aditya8242/omniscreen-agent/blob/master/CONTRIBUTING.md) for the **Code Map**, architectural invariants, and exact `pytest` / Gradle checks.

### Contributors

<a href="https://github.com/aditya8242/omniscreen-agent/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=aditya8242/omniscreen-agent" alt="OmniScreen Contributors" />
</a>

If OmniScreen gave you a clearer view of your real screen time, consider **starring the repository** so more users and open-source contributors can discover it.

---

## License

This project is licensed under the **GNU General Public License v3.0 (GPL-3.0)**.  
See the [`LICENSE`](https://github.com/aditya8242/omniscreen-agent/blob/master/LICENSE) file for details.
