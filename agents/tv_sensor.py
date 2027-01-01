import json
import re
import socket
import time
import logging
import threading
from pathlib import Path
from typing import List, Dict, Any, Optional
import requests
from concurrent.futures import ThreadPoolExecutor
from hub.paths import is_frozen, get_user_data_dir, get_project_root

logger = logging.getLogger("TVSensor")

DEFAULT_CONFIG_PATH = (get_user_data_dir() / "config.json") if is_frozen() else (get_project_root() / "config.json")

TV_PORT_PROFILES = {
    8001: "Samsung Smart TV",
    8002: "Samsung Smart TV (SSL)",
    3000: "LG webOS Smart TV",
    3001: "LG webOS Smart TV (SSL)",
    8060: "Roku TV / Player",
    7000: "Apple TV (AirPlay)",
    5000: "Apple TV (AirTunes)",
    8008: "Android TV / Chromecast",
    8009: "Android TV / Chromecast (SSL)",
    6466: "Android TV Remote",
    80: "Smart TV / Media Player (DLNA)"
}

def load_or_create_config(path: Path = DEFAULT_CONFIG_PATH) -> Dict[str, Any]:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        default_cfg = {"smart_tvs": []}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(default_cfg, f, indent=2)
        return default_cfg
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error reading TV config: {e}. Using empty.")
        return {"smart_tvs": []}

def save_config(config_data: Dict[str, Any], path: Path = DEFAULT_CONFIG_PATH):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(config_data, f, indent=2)
    except Exception as e:
        logger.error(f"Error saving TV config: {e}")

class SmartTVSensor:
    def __init__(
        self,
        hub_url: str = "http://127.0.0.1:8765",
        config_path: Path = DEFAULT_CONFIG_PATH,
        check_interval_seconds: float = 15.0
    ):
        self.hub_url = hub_url.rstrip("/")
        self.config_path = config_path
        self.check_interval_sec = check_interval_seconds
        
        self._running = False
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._http = requests.Session()
        self._cached_cfg: Optional[Dict[str, Any]] = None
        self._cached_cfg_mtime: float = -1.0

        # State tracking: device_id -> {"device_name": str, "ip_address": str, "is_online": bool, "session_start": float, "last_seen": float}
        self._tv_states: Dict[str, Dict[str, Any]] = {}
        self._completed_sessions: List[Dict[str, Any]] = []

    def _get_cached_config(self) -> Dict[str, Any]:
        try:
            if self.config_path.exists():
                mtime = self.config_path.stat().st_mtime
                if self._cached_cfg is not None and mtime == self._cached_cfg_mtime:
                    return self._cached_cfg
                self._cached_cfg = load_or_create_config(self.config_path)
                self._cached_cfg_mtime = mtime
                return self._cached_cfg
        except Exception:
            pass
        self._cached_cfg = load_or_create_config(self.config_path)
        return self._cached_cfg

    def _probe_tv_active(self, ip: str, port: int, timeout: float = 0.8) -> bool:
        """
        Verifies both TCP reachability and active screen state when exposed by the TV protocol.
        Prevents Samsung Tizen network standby (`PowerState: standby`) and Roku Ready mode
        from counting as active screen time.
        """
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(timeout)
                if s.connect_ex((ip, port)) != 0:
                    return False
        except Exception:
            return False

        if port == 8001:
            try:
                res = requests.get(f"http://{ip}:8001/api/v2/", timeout=timeout)
                if res.status_code == 200:
                    power_state = res.json().get("device", {}).get("PowerState")
                    if isinstance(power_state, str) and power_state.strip():
                        return power_state.strip().lower() == "active"
            except Exception:
                pass
        elif port == 8060:
            try:
                res = requests.get(f"http://{ip}:8060/query/device-info", timeout=timeout)
                if res.status_code == 200:
                    m = re.search(r"<power-mode>\s*([^<]+?)\s*</power-mode>", res.text, re.IGNORECASE)
                    if m:
                        return m.group(1).strip().lower() == "poweron"
            except Exception:
                pass

        return True

    def _is_host_reachable(self, ip: str, ports: List[int], timeout: float = 0.8) -> bool:
        for port in ports:
            if self._probe_tv_active(ip, port, timeout=timeout):
                return True
        return False

    def check_tvs(self) -> int:
        config = self._get_cached_config()
        tvs = config.get("smart_tvs", [])
        if not tvs:
            return 0
        now = time.time()
        
        for tv in tvs:
            dev_id = tv.get("device_id")
            dev_name = tv.get("device_name", dev_id)
            ip = tv.get("ip_address")
            ports = tv.get("check_ports", [8001, 3000, 8060, 8008, 7000, 80])
            mode = str(tv.get("tracking_mode", "personal")).strip().lower()
            if mode not in ("personal", "shared"):
                mode = "personal"

            if not dev_id or not ip:
                continue

            is_online = self._is_host_reachable(ip, ports)

            with self._lock:
                state = self._tv_states.get(dev_id)
                if state is None:
                    should_log = mode == "personal"
                    self._tv_states[dev_id] = {
                        "device_name": dev_name,
                        "ip_address": ip,
                        "tracking_mode": mode,
                        "manual_watch_active": False,
                        "is_online": is_online,
                        "session_start": now if (is_online and should_log) else None,
                        "last_seen": now if is_online else None
                    }
                    if is_online:
                        logger.info(f"Smart TV detected online: {dev_name} ({ip}) [{mode}]")
                    continue

                state["tracking_mode"] = mode
                should_log = (mode == "personal") or bool(state.get("manual_watch_active", False))
                prev_online = state["is_online"]
                if is_online:
                    state["last_seen"] = now
                    state["is_online"] = True
                    if should_log and state.get("session_start") is None:
                        state["session_start"] = now
                        if not prev_online:
                            logger.info(f"Smart TV powered ON: {dev_name} ({ip})")
                    elif not should_log and state.get("session_start") is not None:
                        start = state["session_start"]
                        if now > start + 5.0:
                            self._completed_sessions.append({
                                "device_id": dev_id,
                                "device_name": dev_name,
                                "device_type": "tv",
                                "start_ts": round(start, 2),
                                "end_ts": round(now, 2),
                                "app_name": "Smart TV Streaming",
                                "category": "screen_on"
                            })
                        state["session_start"] = None
                else:
                    if prev_online:
                        state["is_online"] = False
                        start = state.get("session_start")
                        last = state.get("last_seen") or now
                        if start and last > start + 5.0:
                            self._completed_sessions.append({
                                "device_id": dev_id,
                                "device_name": dev_name,
                                "device_type": "tv",
                                "start_ts": round(start, 2),
                                "end_ts": round(last, 2),
                                "app_name": "Smart TV Streaming",
                                "category": "screen_on"
                            })
                            logger.info(f"Smart TV powered OFF: {dev_name} (Duration: {last - start:.0f}s)")
                        state["session_start"] = None
                        state["manual_watch_active"] = False

        return len(tvs)

    def _ssdp_discover_tvs(self, timeout: float = 1.6) -> List[Dict[str, Any]]:
        """
        Sends an SSDP M-SEARCH multicast probe for DIAL/Smart TV services on the LAN.
        Finds Samsung, LG, Sony Bravia, Fire TV, Roku, and Android TV devices that advertise UPnP.
        """
        found: Dict[str, Dict[str, Any]] = {}
        msg = (
            "M-SEARCH * HTTP/1.1\r\n"
            "HOST: 239.255.255.250:1900\r\n"
            "MAN: \"ssdp:discover\"\r\n"
            "MX: 1\r\n"
            "ST: urn:dial-multiscreen-org:service:dial:1\r\n\r\n"
        ).encode("utf-8")

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP) as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.settimeout(timeout)
                sock.sendto(msg, ("239.255.255.250", 1900))
                deadline = time.time() + timeout
                while time.time() < deadline:
                    try:
                        data, addr = sock.recvfrom(2048)
                        ip = addr[0]
                        if ip in found or ip.startswith("127."):
                            continue
                        text = data.decode("utf-8", errors="ignore")
                        server_line = ""
                        for line in text.splitlines():
                            if line.lower().startswith("server:"):
                                server_line = line.split(":", 1)[1].strip()
                                break
                        label = "Smart TV"
                        low = (server_line + " " + text).lower()
                        if "samsung" in low or "tizen" in low:
                            label = "Samsung Smart TV"
                        elif "webos" in low or "lge" in low:
                            label = "LG webOS Smart TV"
                        elif "roku" in low:
                            label = "Roku TV"
                        elif "android" in low or "chromecast" in low or "google" in low or "bravia" in low:
                            label = "Android TV / Cast"
                        elif "fire" in low or "amazon" in low:
                            label = "Fire TV"
                        found[ip] = {
                            "device_id": f"tv_{ip.replace('.', '_')}",
                            "device_name": f"{label} ({ip})",
                            "ip_address": ip,
                            "check_ports": [8001, 8002, 3000, 8060, 8008, 8009, 7000, 80]
                        }
                    except socket.timeout:
                        break
        except Exception as e:
            logger.debug(f"SSDP discovery skipped or unavailable: {e}")
        return list(found.values())

    def add_manual_tv(self, device_name: str, ip_address: str) -> Dict[str, Any]:
        clean_ip = ip_address.strip()
        clean_name = (device_name or "").strip() or f"Smart TV ({clean_ip})"
        entry = {
            "device_id": f"tv_{clean_ip.replace('.', '_')}",
            "device_name": clean_name,
            "ip_address": clean_ip,
            "check_ports": [8001, 8002, 3000, 3001, 8060, 8008, 8009, 7000, 80]
        }
        cfg = load_or_create_config(self.config_path)
        tvs = cfg.setdefault("smart_tvs", [])
        tvs = [t for t in tvs if t.get("ip_address") != clean_ip]
        tvs.append(entry)
        cfg["smart_tvs"] = tvs
        save_config(cfg, self.config_path)
        self.check_tvs()
        return entry

    def scan_network_for_tvs(self, lan_ip: str) -> List[Dict[str, Any]]:
        """
        Actively probes the local Wi-Fi subnet via SSDP multicast + Smart TV TCP ports.
        Returns a list of discovered TV candidates.
        """
        parts = lan_ip.split(".")
        if len(parts) != 4 or lan_ip.startswith("127."):
            return []

        discovered_by_ip: Dict[str, Dict[str, Any]] = {}

        # 1. SSDP DIAL Multicast Discovery
        for tv in self._ssdp_discover_tvs():
            if tv["ip_address"] != lan_ip:
                discovered_by_ip[tv["ip_address"]] = tv

        # 2. Subnet Smart TV Port Sweep
        subnet_prefix = f"{parts[0]}.{parts[1]}.{parts[2]}."
        common_ports = [8001, 8002, 3000, 3001, 8060, 8008, 8009, 7000]

        def probe_ip(host_num: int):
            target_ip = f"{subnet_prefix}{host_num}"
            if target_ip == lan_ip or target_ip in discovered_by_ip:
                return None
            for port in common_ports:
                try:
                    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                        s.settimeout(0.22)
                        if s.connect_ex((target_ip, port)) == 0:
                            brand = TV_PORT_PROFILES.get(port, "Smart TV")
                            return {
                                "device_id": f"tv_{target_ip.replace('.', '_')}",
                                "device_name": f"{brand} ({target_ip})",
                                "ip_address": target_ip,
                                "check_ports": [port, 80]
                            }
                except Exception:
                    continue
            return None

        with ThreadPoolExecutor(max_workers=48) as executor:
            results = executor.map(probe_ip, range(1, 255))
            for res in results:
                if res:
                    discovered_by_ip[res["ip_address"]] = res

        discovered = list(discovered_by_ip.values())

        # Auto-merge discovered TVs into config.json and refresh status immediately
        if discovered:
            cfg = load_or_create_config(self.config_path)
            existing_ips = {tv.get("ip_address") for tv in cfg.get("smart_tvs", [])}
            added = False
            for disc in discovered:
                if disc["ip_address"] not in existing_ips:
                    cfg.setdefault("smart_tvs", []).append(disc)
                    added = True
            if added:
                save_config(cfg, self.config_path)
                logger.info(f"Auto-registered {len(discovered)} Smart TVs to configuration.")
            self.check_tvs()

        return discovered

    def set_tv_tracking_mode(self, device_id: str, tracking_mode: str) -> Optional[Dict[str, Any]]:
        """Switch a configured TV between 'personal' (auto) and 'shared' (manual/prompted)."""
        mode = (tracking_mode or "").strip().lower()
        if mode not in ("personal", "shared"):
            raise ValueError("tracking_mode must be 'personal' or 'shared'")

        cfg = load_or_create_config(self.config_path)
        tvs = cfg.get("smart_tvs", [])
        target_cfg = None
        for tv in tvs:
            if tv.get("device_id") == device_id:
                tv["tracking_mode"] = mode
                target_cfg = tv
                break
        if target_cfg is None:
            return None

        save_config(cfg, self.config_path)
        self._cached_cfg = cfg
        now = time.time()
        should_flush = False
        with self._lock:
            st = self._tv_states.get(device_id)
            if st is None:
                st = {
                    "device_name": target_cfg.get("device_name", device_id),
                    "ip_address": target_cfg.get("ip_address", "Unknown"),
                    "tracking_mode": mode,
                    "manual_watch_active": False,
                    "is_online": False,
                    "session_start": None,
                    "last_seen": None,
                }
                self._tv_states[device_id] = st
            st["tracking_mode"] = mode
            if mode == "shared":
                st["manual_watch_active"] = False
                start = st.get("session_start")
                if start is not None and now > start + 5.0:
                    self._completed_sessions.append({
                        "device_id": device_id,
                        "device_name": st["device_name"],
                        "device_type": "tv",
                        "start_ts": round(start, 2),
                        "end_ts": round(now, 2),
                        "app_name": "Smart TV Streaming",
                        "category": "screen_on",
                    })
                    should_flush = True
                st["session_start"] = None
            elif st.get("is_online") and st.get("session_start") is None:
                st["session_start"] = now
        if should_flush:
            self.flush_now()
        return self._format_tv_summary(device_id, st)

    def set_manual_watch(self, device_id: str, watching: bool) -> Optional[Dict[str, Any]]:
        """Start or stop an explicit 'I'm watching' session for a Shared Smart TV."""
        cfg = self._get_cached_config()
        target_cfg = next((tv for tv in cfg.get("smart_tvs", []) if tv.get("device_id") == device_id), None)
        if target_cfg is None and device_id not in self._tv_states:
            return None

        now = time.time()
        should_flush = False
        with self._lock:
            st = self._tv_states.get(device_id)
            if st is None and target_cfg is not None:
                st = {
                    "device_name": target_cfg.get("device_name", device_id),
                    "ip_address": target_cfg.get("ip_address", "Unknown"),
                    "tracking_mode": str(target_cfg.get("tracking_mode", "shared")),
                    "manual_watch_active": False,
                    "is_online": self._is_host_reachable(
                        target_cfg.get("ip_address", ""),
                        target_cfg.get("check_ports", [8001, 3000, 8060, 8008, 7000, 80]),
                    ),
                    "session_start": None,
                    "last_seen": None,
                }
                self._tv_states[device_id] = st
            st["manual_watch_active"] = bool(watching)
            if watching and st.get("is_online"):
                if st.get("session_start") is None:
                    st["session_start"] = now
                st["last_seen"] = now
            elif not watching:
                start = st.get("session_start")
                if start is not None and now > start + 5.0:
                    self._completed_sessions.append({
                        "device_id": device_id,
                        "device_name": st["device_name"],
                        "device_type": "tv",
                        "start_ts": round(start, 2),
                        "end_ts": round(now, 2),
                        "app_name": "Smart TV Streaming",
                        "category": "screen_on",
                    })
                    should_flush = True
                st["session_start"] = None
        if should_flush:
            self.flush_now()
        return self._format_tv_summary(device_id, st)

    def _format_tv_summary(self, did: str, st: Dict[str, Any]) -> Dict[str, Any]:
        mode = st.get("tracking_mode", "personal")
        manual = bool(st.get("manual_watch_active", False))
        online = bool(st.get("is_online", False))
        if online:
            if mode == "shared" and not manual:
                label = "Active (Shared - Paused)"
            elif mode == "shared" and manual:
                label = "Active (Watching Now)"
            else:
                label = "Active (Streaming)"
        else:
            label = "Standby (Screen Off)"
        return {
            "device_id": did,
            "device_name": st["device_name"],
            "ip_address": st.get("ip_address", "Unknown"),
            "is_online": online,
            "tracking_mode": mode,
            "manual_watch_active": manual,
            "status_label": label,
        }

    def get_status_summary(self) -> List[Dict[str, Any]]:
        cfg = self._get_cached_config()
        with self._lock:
            for tv in cfg.get("smart_tvs", []):
                did = tv.get("device_id")
                if did and did not in self._tv_states:
                    mode = str(tv.get("tracking_mode", "personal")).strip().lower()
                    self._tv_states[did] = {
                        "device_name": tv.get("device_name", did),
                        "ip_address": tv.get("ip_address", "Unknown"),
                        "tracking_mode": mode if mode in ("personal", "shared") else "personal",
                        "manual_watch_active": False,
                        "is_online": False,
                        "session_start": None,
                        "last_seen": None,
                    }
            return [self._format_tv_summary(did, st) for did, st in self._tv_states.items()]

    def flush_now(self) -> int:
        now = time.time()
        sessions_to_push = []
        
        with self._lock:
            for dev_id, state in self._tv_states.items():
                if state["is_online"] and state.get("session_start"):
                    start = state["session_start"]
                    if now > start + 5.0:
                        sessions_to_push.append({
                            "device_id": dev_id,
                            "device_name": state["device_name"],
                            "device_type": "tv",
                            "start_ts": round(start, 2),
                            "end_ts": round(now, 2),
                            "app_name": "Smart TV Streaming",
                            "category": "screen_on"
                        })
                        state["session_start"] = now
                        
            sessions_to_push.extend(self._completed_sessions)
            self._completed_sessions.clear()

        if not sessions_to_push:
            return 0

        grouped: Dict[str, Dict[str, Any]] = {}
        for s in sessions_to_push:
            did = s["device_id"]
            if did not in grouped:
                grouped[did] = {
                    "device_id": did,
                    "device_name": s["device_name"],
                    "device_type": "tv",
                    "sessions": []
                }
            grouped[did]["sessions"].append({
                "start_ts": s["start_ts"],
                "end_ts": s["end_ts"],
                "app_name": s["app_name"],
                "category": s["category"]
            })

        total_synced = 0
        for did, payload in grouped.items():
            try:
                res = self._http.post(f"{self.hub_url}/api/sync", json=payload, timeout=2.5)
                if res.status_code == 200:
                    total_synced += len(payload["sessions"])
            except Exception as e:
                logger.warning(f"Failed to sync TV sessions for {did}: {e}")

        return total_synced

    def run_loop(self):
        logger.info(f"Smart TV Sensor started. Checking network presence every {self.check_interval_sec}s")
        self._running = True
        self._stop_event.clear()
        try:
            while self._running and not self._stop_event.is_set():
                tv_count = self.check_tvs()
                self.flush_now()
                # Sleep longer (60s) when no Smart TVs are configured to avoid needless wakeups
                wait_sec = self.check_interval_sec if tv_count else max(60.0, self.check_interval_sec)
                self._stop_event.wait(wait_sec)
        finally:
            self.flush_now()
            try:
                self._http.close()
            except Exception:
                pass
            logger.info("Smart TV Sensor stopped.")

    def start_background(self):
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self.run_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=1.5)
