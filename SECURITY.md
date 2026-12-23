# Security Policy

## Supported Versions

OmniScreen is currently in active public beta. Security fixes are applied to `master` and included in the latest beta release:

| Version | Supported |
| :--- | :--- |
| `v0.9.5-beta` / `master` | Yes |
| `< v0.9.5-beta` | No (upgrade to latest release) |

---

## Local-First Security Guarantees

OmniScreen is architected so user behavioral data stays strictly on local hardware:

1. **Zero Cloud Telemetry:** No accounts, analytics SDKs, or external HTTP callbacks. All screen intervals live in local SQLite (`%LOCALAPPDATA%\OmniScreen\omniscreen.db` on Windows), and Android auto-backup is disabled.
2. **Host-Locked Administration:** Sensitive routes (`/api/settings`, `/api/categories/override`, `/api/device/rename`, `/api/device/delete`, `/api/tv/scan`, `/api/tv/add`, `/api/shutdown`) are restricted to loopback (`127.0.0.1`) with strict CORS checks.
3. **Verifiable Releases:** Every release ships SHA-256 checksums (`website/downloads/checksums.txt`) and VirusTotal scan links alongside public GPLv3 source code.

---

## Reporting a Vulnerability

If you discover a security issue (for example, LAN CORS bypass, localhost authorization bypass, Android exported component exposure, or SQL/XSS injection):

- **Do not open a public GitHub issue with exploit details.**
- Report privately via **GitHub Private Vulnerability Reporting** (`Security` tab -> `Report a vulnerability`) or email `aditya.h.chavan@gmail.com` with subject `[OmniScreen Security] <short summary>`.
- Include reproduction steps, affected component (`hub/server.py`, `agents/`, or `android_agent/`), and impact.

We acknowledge valid reports within **48 hours** and coordinate a fix before public disclosure.
