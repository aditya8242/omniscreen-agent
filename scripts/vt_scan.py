"""Upload or look up a release binary on VirusTotal v3 using VT_API_KEY env."""
import hashlib
import os
import sys
import time
from pathlib import Path
import requests

VT_BASE = "https://www.virustotal.com/api/v3"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _format_stats(stats: dict) -> tuple[int, int]:
    malicious = int(stats.get("malicious", 0)) + int(stats.get("suspicious", 0))
    total = sum(int(stats.get(k, 0)) for k in ("harmless", "undetected", "malicious", "suspicious"))
    return malicious, total


def scan_file(path: Path, api_key: str, poll_seconds: int = 90) -> dict:
    digest = sha256_file(path)
    headers = {"x-apikey": api_key}
    gui_url = f"https://www.virustotal.com/gui/file/{digest}/detection"

    res = requests.get(f"{VT_BASE}/files/{digest}", headers=headers, timeout=20)
    if res.status_code == 200:
        stats = res.json().get("data", {}).get("attributes", {}).get("last_analysis_stats", {})
        flagged, total = _format_stats(stats)
        if total > 0:
            return {"sha256": digest, "url": gui_url, "flagged": flagged, "total": total, "status": "existing"}

    if res.status_code not in (200, 404):
        raise RuntimeError(f"VirusTotal lookup failed ({res.status_code}): {res.text[:200]}")

    with path.open("rb") as f:
        up = requests.post(f"{VT_BASE}/files", headers=headers, files={"file": (path.name, f)}, timeout=120)
    if up.status_code not in (200, 201):
        raise RuntimeError(f"VirusTotal upload failed ({up.status_code}): {up.text[:200]}")

    analysis_id = up.json().get("data", {}).get("id")
    deadline = time.time() + max(15, poll_seconds)
    while analysis_id and time.time() < deadline:
        time.sleep(10)
        ar = requests.get(f"{VT_BASE}/analyses/{analysis_id}", headers=headers, timeout=20)
        if ar.status_code == 200:
            attrs = ar.json().get("data", {}).get("attributes", {})
            if attrs.get("status") == "completed":
                stats = attrs.get("stats", {})
                flagged, total = _format_stats(stats)
                return {"sha256": digest, "url": gui_url, "flagged": flagged, "total": total, "status": "completed"}

    return {"sha256": digest, "url": gui_url, "flagged": None, "total": None, "status": "queued"}


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python scripts/vt_scan.py <file_path>")
        return 2
    api_key = (os.environ.get("VT_API_KEY") or "").strip()
    if not api_key:
        print("VT_API_KEY not set; skipping VirusTotal scan.")
        return 0
    target = Path(sys.argv[1])
    if not target.is_file():
        print(f"File not found: {target}", file=sys.stderr)
        return 1

    result = scan_file(target, api_key)
    if result["total"]:
        clean = result["total"] - result["flagged"]
        summary = f"VirusTotal ({target.name}): {clean}/{result['total']} clean ({result['flagged']} flagged) -> {result['url']}"
    else:
        summary = f"VirusTotal ({target.name}): scan queued -> {result['url']}"
    print(summary)

    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as f:
            f.write(f"### VirusTotal Scan (`{target.name}`)\n- SHA-256: `{result['sha256']}`\n- {summary}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
