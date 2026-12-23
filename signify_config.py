"""
Signify Centralized Network & Discovery Configuration
=====================================================
Single source of truth shared between the Windows laptop server and the
Raspberry Pi 4 edge client. Uses only the Python standard library (with
optional ifaddr/psutil/dotenv enhancements) so it runs identically on
Windows and Raspberry Pi OS without hardcoding any server IP address.
"""

from __future__ import annotations

import ipaddress
import json
import os
import socket
from dataclasses import dataclass
from typing import Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Canonical Defaults (no hardcoded server IP)
APP_NAME = "Signify"
APP_VERSION = "3.0.0"
SERVICE_TYPE = "_signify._tcp.local."
SERVICE_NAME = "Signify Main Server"
MDNS_HOSTNAME = "signify-server.local"
DEFAULT_BIND_HOST = "0.0.0.0"
DEFAULT_PORT = 8000
DEFAULT_WS_PATH = "/ws/stream"
DEFAULT_HEALTH_ENDPOINT = "/health"
DEFAULT_UDP_BEACON_PORT = 8001

DEFAULT_DISCOVERY_TIMEOUT_SEC = 3.5
DEFAULT_CONNECT_TIMEOUT_SEC = 5.0
DEFAULT_HEALTH_TIMEOUT_SEC = 2.5
DEFAULT_HEALTH_CHECK_INTERVAL_SEC = 10.0

DEFAULT_RETRY_INITIAL_DELAY_SEC = 1.0
DEFAULT_RETRY_MAX_DELAY_SEC = 30.0
DEFAULT_RETRY_BACKOFF_FACTOR = 2.0
DEFAULT_RETRY_JITTER_RATIO = 0.25
DEFAULT_INTERFACE_POLL_INTERVAL_SEC = 3.0

# Streaming Pipeline Defaults (Optimal Latency / Bandwidth / Hand-Tracking Clarity)
DEFAULT_STREAM_WIDTH = 640
DEFAULT_STREAM_HEIGHT = 480
DEFAULT_STREAM_FPS = 20
DEFAULT_JPEG_QUALITY = 70
DEFAULT_MAX_IN_FLIGHT_FRAMES = 2
DEFAULT_FRAME_ACK_TIMEOUT_SEC = 0.25
DEFAULT_WS_SEND_TIMEOUT_SEC = 1.5


def _strip_quotes(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
        return val[1:-1].strip()
    return val


def _load_key_value_file(path: str) -> Dict[str, str]:
    """Reads simple KEY=VALUE lines from .env or /etc/signify/streamer.conf safely."""
    values: Dict[str, str] = {}
    if not path or not os.path.exists(path):
        return values
    try:
        with open(path, "r", encoding="utf-8") as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                key = k.strip()
                if key:
                    values[key] = _strip_quotes(v)
    except Exception:
        pass
    return values


def _load_json_file(path: str) -> Dict[str, object]:
    if not path or not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def normalize_mdns_hostname(hostname: str) -> str:
    """Returns canonical hostname ending in .local (without trailing dot for display/HTTP)."""
    host = (hostname or MDNS_HOSTNAME).strip().rstrip(".")
    if not host.endswith(".local"):
        host = f"{host}.local"
    return host


def is_valid_lan_ipv4(ip: str) -> bool:
    """Returns True for usable non-loopback, non-APIPA IPv4 LAN addresses."""
    if not ip:
        return False
    try:
        addr = ipaddress.IPv4Address(ip.strip())
    except ValueError:
        return False
    if addr.is_unspecified or addr.is_loopback or addr.is_link_local or addr.is_multicast:
        return False
    return True


def _probe_outbound_ipv4() -> Optional[str]:
    """Finds the primary OS-routed IPv4 address via non-sending UDP socket connect."""
    for target in ("10.254.254.254", "192.0.2.1", "192.168.1.1"):
        sock = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(0.2)
            sock.connect((target, 1))
            local_ip = sock.getsockname()[0]
            if is_valid_lan_ipv4(local_ip):
                return local_ip
        except Exception:
            continue
        finally:
            if sock:
                try:
                    sock.close()
                except Exception:
                    pass
    return None


def get_active_lan_ipv4s() -> List[str]:
    """
    Enumerates active IPv4 LAN addresses across active host interfaces.
    Excludes loopback (127.0.0.0/8) and APIPA/link-local (169.254.0.0/16) addresses.
    The primary default-route LAN IP (when available) is always placed first.
    """
    ordered: List[str] = []
    seen = set()

    def _add(ip: Optional[str]):
        if ip and is_valid_lan_ipv4(ip) and ip not in seen:
            seen.add(ip)
            ordered.append(ip)

    _add(_probe_outbound_ipv4())

    # Prefer psutil when available because it checks interface up/down status accurately.
    try:
        import psutil  # type: ignore

        stats = psutil.net_if_stats()
        addrs = psutil.net_if_addrs()
        for iface_name, addr_list in addrs.items():
            st = stats.get(iface_name)
            if st is not None and not st.isup:
                continue
            for addr in addr_list:
                if addr.family == socket.AF_INET:
                    _add(addr.address)
    except Exception:
        pass

    # Cross-check with ifaddr (bundled with zeroconf)
    try:
        import ifaddr  # type: ignore

        for adapter in ifaddr.get_adapters():
            for ip_info in adapter.ips:
                if isinstance(ip_info.ip, str):
                    _add(ip_info.ip)
    except Exception:
        pass

    # Stdlib hostname fallback
    try:
        hostname = socket.gethostname()
        for ip in socket.gethostbyname_ex(hostname)[2]:
            _add(ip)
    except Exception:
        pass

    return ordered


def get_primary_lan_ip() -> str:
    """Returns the best current LAN IPv4 address, or '127.0.0.1' if offline."""
    ips = get_active_lan_ipv4s()
    return ips[0] if ips else "127.0.0.1"


@dataclass
class SignifyNetworkConfig:
    app_name: str = APP_NAME
    app_version: str = APP_VERSION
    service_type: str = SERVICE_TYPE
    service_name: str = SERVICE_NAME
    mdns_hostname: str = MDNS_HOSTNAME
    bind_host: str = DEFAULT_BIND_HOST
    server_port: int = DEFAULT_PORT
    ws_path: str = DEFAULT_WS_PATH
    health_endpoint: str = DEFAULT_HEALTH_ENDPOINT
    udp_beacon_port: int = DEFAULT_UDP_BEACON_PORT

    discovery_timeout_sec: float = DEFAULT_DISCOVERY_TIMEOUT_SEC
    connect_timeout_sec: float = DEFAULT_CONNECT_TIMEOUT_SEC
    health_timeout_sec: float = DEFAULT_HEALTH_TIMEOUT_SEC
    health_check_interval_sec: float = DEFAULT_HEALTH_CHECK_INTERVAL_SEC

    retry_initial_delay_sec: float = DEFAULT_RETRY_INITIAL_DELAY_SEC
    retry_max_delay_sec: float = DEFAULT_RETRY_MAX_DELAY_SEC
    retry_backoff_factor: float = DEFAULT_RETRY_BACKOFF_FACTOR
    retry_jitter_ratio: float = DEFAULT_RETRY_JITTER_RATIO
    interface_poll_interval_sec: float = DEFAULT_INTERFACE_POLL_INTERVAL_SEC

    # Fallback host (hostname only by default; never hardcodes a static IP)
    fallback_host: Optional[str] = None
    last_known_hostname: Optional[str] = None
    discovery_mode: str = "auto"

    # Video Streaming Pipeline Tuning
    stream_width: int = DEFAULT_STREAM_WIDTH
    stream_height: int = DEFAULT_STREAM_HEIGHT
    stream_fps: int = DEFAULT_STREAM_FPS
    jpeg_quality: int = DEFAULT_JPEG_QUALITY
    max_in_flight_frames: int = DEFAULT_MAX_IN_FLIGHT_FRAMES
    frame_ack_timeout_sec: float = DEFAULT_FRAME_ACK_TIMEOUT_SEC
    ws_send_timeout_sec: float = DEFAULT_WS_SEND_TIMEOUT_SEC

    @property
    def fqdn_service_name(self) -> str:
        svc_type = self.service_type if self.service_type.endswith(".") else f"{self.service_type}."
        base = self.service_name.rstrip(".")
        if base.endswith(svc_type):
            return base
        return f"{base}.{svc_type}"

    @property
    def mdns_server_fqdn(self) -> str:
        return f"{normalize_mdns_hostname(self.mdns_hostname)}."


def load_network_config(config_path: Optional[str] = None) -> SignifyNetworkConfig:
    """
    Loads centralized network & discovery configuration from:
    1. Built-in defaults
    2. Optional JSON config file (signify_config.json)
    3. /etc/signify/streamer.conf (on Raspberry Pi OS) and local .env
    4. Process environment variables (highest precedence)
    """
    file_env: Dict[str, str] = {}
    for candidate_env in (
        os.path.join(BASE_DIR, ".env"),
        "/etc/signify/streamer.conf",
    ):
        file_env.update(_load_key_value_file(candidate_env))

    json_cfg: Dict[str, object] = {}
    json_candidates = [config_path] if config_path else [
        os.path.join(BASE_DIR, "signify_network.json"),
        "/etc/signify/network.json",
    ]
    for jp in json_candidates:
        if jp and os.path.exists(jp):
            json_cfg = _load_json_file(jp)
            break

    def _get_val(env_keys, json_key: str, default):
        for ek in env_keys:
            if ek in os.environ and os.environ[ek].strip() != "":
                return os.environ[ek].strip()
        if json_key in json_cfg and json_cfg[json_key] not in (None, ""):
            return json_cfg[json_key]
        for ek in env_keys:
            if ek in file_env and file_env[ek].strip() != "":
                return file_env[ek].strip()
        return default

    def _as_int(val, default: int) -> int:
        try:
            return int(val)
        except Exception:
            return default

    def _as_float(val, default: float) -> float:
        try:
            return float(val)
        except Exception:
            return default

    svc_type = str(_get_val(["SIGNIFY_SERVICE_TYPE"], "service_type", SERVICE_TYPE)).strip()
    if not svc_type.endswith("."):
        svc_type += "."

    ws_path = str(_get_val(["SIGNIFY_WS_PATH"], "ws_path", DEFAULT_WS_PATH)).strip()
    if not ws_path.startswith("/"):
        ws_path = "/" + ws_path

    health_ep = str(_get_val(["SIGNIFY_HEALTH_ENDPOINT"], "health_endpoint", DEFAULT_HEALTH_ENDPOINT)).strip()
    if not health_ep.startswith("/"):
        health_ep = "/" + health_ep

    fallback_host = _get_val(["SIGNIFY_FALLBACK_HOST", "SIGNIFY_SERVER_HOST"], "fallback_host", None)
    if isinstance(fallback_host, str):
        fallback_host = fallback_host.strip() or None
        if fallback_host and fallback_host.upper() == "AUTO":
            fallback_host = None

    last_known_hostname = _get_val(["SIGNIFY_LAST_KNOWN_HOST"], "last_known_hostname", None)
    if isinstance(last_known_hostname, str):
        last_known_hostname = last_known_hostname.strip() or None

    return SignifyNetworkConfig(
        app_name=str(_get_val(["SIGNIFY_APP_NAME"], "app_name", APP_NAME)),
        app_version=str(_get_val(["SIGNIFY_APP_VERSION"], "app_version", APP_VERSION)),
        service_type=svc_type,
        service_name=str(_get_val(["SIGNIFY_SERVICE_NAME"], "service_name", SERVICE_NAME)),
        mdns_hostname=normalize_mdns_hostname(str(_get_val(["SIGNIFY_MDNS_HOSTNAME"], "mdns_hostname", MDNS_HOSTNAME))),
        bind_host=str(_get_val(["HOST", "SIGNIFY_BIND_HOST"], "bind_host", DEFAULT_BIND_HOST)),
        server_port=_as_int(_get_val(["SIGNIFY_PORT", "PORT"], "server_port", DEFAULT_PORT), DEFAULT_PORT),
        ws_path=ws_path,
        health_endpoint=health_ep,
        udp_beacon_port=_as_int(_get_val(["SIGNIFY_UDP_BEACON_PORT"], "udp_beacon_port", DEFAULT_UDP_BEACON_PORT), DEFAULT_UDP_BEACON_PORT),
        discovery_timeout_sec=_as_float(_get_val(["SIGNIFY_DISCOVERY_TIMEOUT"], "discovery_timeout_sec", DEFAULT_DISCOVERY_TIMEOUT_SEC), DEFAULT_DISCOVERY_TIMEOUT_SEC),
        connect_timeout_sec=_as_float(_get_val(["SIGNIFY_CONNECT_TIMEOUT"], "connect_timeout_sec", DEFAULT_CONNECT_TIMEOUT_SEC), DEFAULT_CONNECT_TIMEOUT_SEC),
        health_timeout_sec=_as_float(_get_val(["SIGNIFY_HEALTH_TIMEOUT"], "health_timeout_sec", DEFAULT_HEALTH_TIMEOUT_SEC), DEFAULT_HEALTH_TIMEOUT_SEC),
        health_check_interval_sec=_as_float(_get_val(["SIGNIFY_HEALTH_CHECK_INTERVAL"], "health_check_interval_sec", DEFAULT_HEALTH_CHECK_INTERVAL_SEC), DEFAULT_HEALTH_CHECK_INTERVAL_SEC),
        retry_initial_delay_sec=_as_float(_get_val(["SIGNIFY_RETRY_INITIAL_DELAY"], "retry_initial_delay_sec", DEFAULT_RETRY_INITIAL_DELAY_SEC), DEFAULT_RETRY_INITIAL_DELAY_SEC),
        retry_max_delay_sec=_as_float(_get_val(["SIGNIFY_RETRY_MAX_DELAY"], "retry_max_delay_sec", DEFAULT_RETRY_MAX_DELAY_SEC), DEFAULT_RETRY_MAX_DELAY_SEC),
        retry_backoff_factor=_as_float(_get_val(["SIGNIFY_RETRY_BACKOFF_FACTOR"], "retry_backoff_factor", DEFAULT_RETRY_BACKOFF_FACTOR), DEFAULT_RETRY_BACKOFF_FACTOR),
        retry_jitter_ratio=_as_float(_get_val(["SIGNIFY_RETRY_JITTER_RATIO"], "retry_jitter_ratio", DEFAULT_RETRY_JITTER_RATIO), DEFAULT_RETRY_JITTER_RATIO),
        interface_poll_interval_sec=_as_float(_get_val(["SIGNIFY_INTERFACE_POLL_INTERVAL"], "interface_poll_interval_sec", DEFAULT_INTERFACE_POLL_INTERVAL_SEC), DEFAULT_INTERFACE_POLL_INTERVAL_SEC),
        fallback_host=fallback_host,
        last_known_hostname=last_known_hostname,
        discovery_mode=str(_get_val(["SIGNIFY_DISCOVERY_MODE"], "discovery_mode", "auto")).lower(),
        stream_width=_as_int(_get_val(["SIGNIFY_STREAM_WIDTH"], "stream_width", DEFAULT_STREAM_WIDTH), DEFAULT_STREAM_WIDTH),
        stream_height=_as_int(_get_val(["SIGNIFY_STREAM_HEIGHT"], "stream_height", DEFAULT_STREAM_HEIGHT), DEFAULT_STREAM_HEIGHT),
        stream_fps=_as_int(_get_val(["SIGNIFY_STREAM_FPS"], "stream_fps", DEFAULT_STREAM_FPS), DEFAULT_STREAM_FPS),
        jpeg_quality=_as_int(_get_val(["SIGNIFY_JPEG_QUALITY"], "jpeg_quality", DEFAULT_JPEG_QUALITY), DEFAULT_JPEG_QUALITY),
        max_in_flight_frames=_as_int(_get_val(["SIGNIFY_MAX_IN_FLIGHT"], "max_in_flight_frames", DEFAULT_MAX_IN_FLIGHT_FRAMES), DEFAULT_MAX_IN_FLIGHT_FRAMES),
        frame_ack_timeout_sec=_as_float(_get_val(["SIGNIFY_FRAME_ACK_TIMEOUT"], "frame_ack_timeout_sec", DEFAULT_FRAME_ACK_TIMEOUT_SEC), DEFAULT_FRAME_ACK_TIMEOUT_SEC),
        ws_send_timeout_sec=_as_float(_get_val(["SIGNIFY_WS_SEND_TIMEOUT"], "ws_send_timeout_sec", DEFAULT_WS_SEND_TIMEOUT_SEC), DEFAULT_WS_SEND_TIMEOUT_SEC),
    )
