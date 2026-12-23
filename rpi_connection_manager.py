"""
Signify Raspberry Pi Automatic Discovery & Connection Manager
=============================================================
Implements:
- Primary mDNS / DNS-SD server discovery (_signify._tcp.local.) via Python zeroconf
- Lightweight local fallback discovery (UDP beacon + dynamic hostname resolution)
- Strict HTTP /health endpoint validation before WebSocket connection
- Periodic background health checking while connected
- 9-state connection lifecycle state machine independent of camera capture
- Exponential backoff with random jitter and zero stale-IP caching
"""

from __future__ import annotations

import asyncio
import json
import logging
import random
import socket
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from signify_config import (
    SignifyNetworkConfig,
    get_active_lan_ipv4s,
    is_valid_lan_ipv4,
    load_network_config,
)

try:
    from zeroconf import (
        IPVersion,
        InterfaceChoice,
        ServiceBrowser,
        ServiceInfo,
        ServiceListener,
        Zeroconf,
    )
    HAS_ZEROCONF = True
except ImportError:
    HAS_ZEROCONF = False


class ConnectionState(str, Enum):
    DISCONNECTED = "DISCONNECTED"
    DISCOVERING_SERVER = "DISCOVERING_SERVER"
    SERVER_FOUND = "SERVER_FOUND"
    VALIDATING_SERVER = "VALIDATING_SERVER"
    CONNECTING = "CONNECTING"
    CONNECTED = "CONNECTED"
    CONNECTION_LOST = "CONNECTION_LOST"
    RECONNECTING = "RECONNECTING"
    SERVER_UNAVAILABLE = "SERVER_UNAVAILABLE"


@dataclass
class DiscoveredServer:
    ip: str
    port: int
    hostname: str = ""
    service_name: str = ""
    ws_path: str = "/ws/stream"
    health_path: str = "/health"
    discovery_method: str = "mdns"
    properties: Dict[str, str] = field(default_factory=dict)
    instance_id: Optional[str] = None
    app_version: Optional[str] = None

    @property
    def ws_url(self) -> str:
        path = self.ws_path if self.ws_path.startswith("/") else f"/{self.ws_path}"
        return f"ws://{self.ip}:{self.port}{path}"

    @property
    def health_url(self) -> str:
        path = self.health_path if self.health_path.startswith("/") else f"/{self.health_path}"
        return f"http://{self.ip}:{self.port}{path}"


class RetryBackoff:
    """Computes bounded exponential backoff intervals with symmetric jitter."""

    def __init__(
        self,
        initial_delay: float = 1.0,
        max_delay: float = 30.0,
        factor: float = 2.0,
        jitter_ratio: float = 0.25,
    ):
        self.initial_delay = max(0.2, float(initial_delay))
        self.max_delay = max(self.initial_delay, float(max_delay))
        self.factor = max(1.1, float(factor))
        self.jitter_ratio = max(0.0, min(0.5, float(jitter_ratio)))
        self.attempt = 0

    def next_delay(self) -> float:
        base = min(self.max_delay, self.initial_delay * (self.factor ** self.attempt))
        self.attempt += 1
        jitter_span = base * self.jitter_ratio
        delay = base + random.uniform(-jitter_span, jitter_span)
        return round(max(0.2, min(self.max_delay, delay)), 2)

    def reset(self):
        self.attempt = 0


def _decode_txt_properties(raw_props: Optional[Dict[Any, Any]]) -> Dict[str, str]:
    decoded: Dict[str, str] = {}
    if not raw_props:
        return decoded
    for k, v in raw_props.items():
        key = k.decode("utf-8", errors="replace") if isinstance(k, bytes) else str(k)
        if v is None:
            val = ""
        elif isinstance(v, bytes):
            val = v.decode("utf-8", errors="replace")
        else:
            val = str(v)
        decoded[key] = val
    return decoded


def validate_server_health(
    server: DiscoveredServer,
    expected_app: str = "Signify",
    timeout_sec: float = 2.5,
) -> Tuple[bool, Dict[str, Any], str]:
    """
    Validates that the discovered endpoint is a live, healthy Signify server
    by querying GET /health directly (bypassing any system HTTP proxy).
    """
    url = server.health_url
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": "Signify-RPi-Discovery/3.0"},
        method="GET",
    )
    try:
        with opener.open(req, timeout=timeout_sec) as resp:
            status_code = getattr(resp, "status", 200)
            body = resp.read(65536).decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return False, {}, f"HTTP {e.code} from {url}"
    except urllib.error.URLError as e:
        return False, {}, f"Unreachable {url}: {e.reason}"
    except Exception as e:
        return False, {}, f"Health request failed for {url}: {e}"

    if status_code != 200:
        return False, {}, f"Unexpected HTTP status {status_code} from {url}"

    try:
        data = json.loads(body)
    except Exception as e:
        return False, {}, f"Malformed JSON from {url}: {e}"

    if not isinstance(data, dict):
        return False, {}, f"Unexpected JSON payload type from {url}"

    status = str(data.get("status", "")).lower()
    if status != "healthy":
        return False, data, f"Server reported non-healthy status={status!r}"

    app_id = str(data.get("application") or data.get("platform") or data.get("service") or "").strip()
    if expected_app.lower() not in app_id.lower():
        return False, data, f"Unexpected application identity {app_id!r} (expected {expected_app!r})"

    if data.get("service_available") is False:
        return False, data, "Server reported service_available=False"

    return True, data, "ok"


class SignifyMDNSDiscoveryClient:
    """
    Fresh DNS-SD browser for `_signify._tcp.local.`.
    Creates a clean Zeroconf session per scan to prevent stale cached IP addresses.
    """

    def __init__(
        self,
        config: Optional[SignifyNetworkConfig] = None,
        logger: Optional[logging.Logger] = None,
        allow_loopback: bool = False,
    ):
        self.config = config or load_network_config()
        self.logger = logger or logging.getLogger("signify.discovery")
        self.allow_loopback = allow_loopback

    def _is_usable_ip(self, ip: str) -> bool:
        if is_valid_lan_ipv4(ip):
            return True
        if self.allow_loopback and ip == "127.0.0.1":
            return True
        return False

    def discover(self, timeout_sec: Optional[float] = None) -> List[DiscoveredServer]:
        if not HAS_ZEROCONF:
            self.logger.warning("[DISCOVERY] Python 'zeroconf' package not installed; cannot perform mDNS discovery.")
            return []

        scan_timeout = float(timeout_sec if timeout_sec is not None else self.config.discovery_timeout_sec)
        found_event = threading.Event()
        candidates_lock = threading.Lock()
        candidates: List[DiscoveredServer] = []
        seen_endpoints = set()

        svc_type = self.config.service_type if self.config.service_type.endswith(".") else f"{self.config.service_type}."
        expected_app = self.config.app_name.lower()

        zc = None
        browser = None
        try:
            active_ips = get_active_lan_ipv4s()
            if self.allow_loopback and "127.0.0.1" not in active_ips:
                active_ips = active_ips + ["127.0.0.1"]

            try:
                if active_ips:
                    zc = Zeroconf(interfaces=active_ips, ip_version=IPVersion.V4Only)
                else:
                    zc = Zeroconf(interfaces=InterfaceChoice.Default, ip_version=IPVersion.V4Only)
            except Exception:
                zc = Zeroconf(interfaces=InterfaceChoice.All, ip_version=IPVersion.V4Only)

            outer = self

            class _Listener(ServiceListener):
                def _inspect(self, zeroconf_obj: Zeroconf, service_type: str, name: str):
                    try:
                        info = zeroconf_obj.get_service_info(service_type, name, timeout=1500)
                        if info is None or not info.port:
                            return
                        props = _decode_txt_properties(info.properties)
                        app_prop = props.get("app", "").lower()
                        svc_prop = props.get("service", "").lower()
                        if app_prop and expected_app not in app_prop:
                            return
                        if not app_prop and expected_app not in name.lower() and expected_app not in svc_prop:
                            return

                        raw_addrs = info.parsed_addresses(IPVersion.V4Only)
                        valid_addrs = [ip for ip in raw_addrs if outer._is_usable_ip(ip)]
                        if not valid_addrs:
                            return

                        ws_path = props.get("ws_path") or outer.config.ws_path
                        health_path = props.get("health_path") or outer.config.health_endpoint
                        hostname = (info.server or props.get("hostname") or outer.config.mdns_hostname).rstrip(".")

                        with candidates_lock:
                            for ip in valid_addrs:
                                key = (ip, int(info.port))
                                if key in seen_endpoints:
                                    continue
                                seen_endpoints.add(key)
                                candidates.append(
                                    DiscoveredServer(
                                        ip=ip,
                                        port=int(info.port),
                                        hostname=hostname,
                                        service_name=name,
                                        ws_path=ws_path,
                                        health_path=health_path,
                                        discovery_method="mdns",
                                        properties=props,
                                        instance_id=props.get("instance_id"),
                                        app_version=props.get("version"),
                                    )
                                )
                            if candidates:
                                found_event.set()
                    except Exception as ex:
                        outer.logger.debug(f"[DISCOVERY] Error inspecting mDNS service {name}: {ex}")

                def add_service(self, zeroconf_obj: Zeroconf, service_type: str, name: str) -> None:
                    self._inspect(zeroconf_obj, service_type, name)

                def update_service(self, zeroconf_obj: Zeroconf, service_type: str, name: str) -> None:
                    self._inspect(zeroconf_obj, service_type, name)

                def remove_service(self, zeroconf_obj: Zeroconf, service_type: str, name: str) -> None:
                    pass

            browser = ServiceBrowser(zc, svc_type, _Listener())
            if found_event.wait(timeout=scan_timeout):
                # Short grace period to collect multiple interface addresses if present
                time.sleep(0.15)

            with candidates_lock:
                return list(candidates)
        except Exception as e:
            self.logger.warning(f"[DISCOVERY] mDNS browse failed: {e}")
            return []
        finally:
            if browser is not None:
                try:
                    browser.cancel()
                except Exception:
                    pass
            if zc is not None:
                try:
                    zc.close()
                except Exception:
                    pass


class SignifyConnectionManager:
    """
    Manages the full 9-state Signify server discovery, validation, connection,
    and automatic IP-change recovery lifecycle on the Raspberry Pi.
    Operates independently of camera initialization and MediaPipe capture.
    """

    def __init__(
        self,
        config: Optional[SignifyNetworkConfig] = None,
        logger: Optional[logging.Logger] = None,
        manual_server_url: Optional[str] = None,
        allow_loopback: bool = False,
        on_state_change: Optional[Callable[[ConnectionState, ConnectionState, str], None]] = None,
    ):
        self.config = config or load_network_config()
        self.logger = logger or logging.getLogger("signify.connection")
        self.manual_server_url = self._normalize_manual_override(manual_server_url)
        self.allow_loopback = allow_loopback
        self.on_state_change = on_state_change

        self.state: ConnectionState = ConnectionState.DISCONNECTED
        self.active_server: Optional[DiscoveredServer] = None
        self.last_known_hostname: Optional[str] = self.config.last_known_hostname or self.config.fallback_host
        self.last_error: str = ""
        self.backoff = RetryBackoff(
            initial_delay=self.config.retry_initial_delay_sec,
            max_delay=self.config.retry_max_delay_sec,
            factor=self.config.retry_backoff_factor,
            jitter_ratio=self.config.retry_jitter_ratio,
        )
        self._mdns_client = SignifyMDNSDiscoveryClient(
            config=self.config,
            logger=self.logger,
            allow_loopback=self.allow_loopback,
        )
        self._stop_requested = False

    @staticmethod
    def _normalize_manual_override(raw: Optional[str]) -> Optional[str]:
        if not raw:
            return None
        val = raw.strip()
        if not val or val.upper() == "AUTO":
            return None
        return val

    def request_stop(self):
        self._stop_requested = True

    def transition(self, new_state: ConnectionState, detail: str = ""):
        old_state = self.state
        if old_state == new_state and not detail:
            return
        self.state = new_state
        msg = f"[CONN_STATE] {old_state.value} -> {new_state.value}"
        if detail:
            msg += f" | {detail}"
        if new_state in (ConnectionState.CONNECTION_LOST, ConnectionState.SERVER_UNAVAILABLE):
            self.logger.warning(msg)
        else:
            self.logger.info(msg)
        if self.on_state_change:
            try:
                self.on_state_change(old_state, new_state, detail)
            except Exception:
                pass

    def invalidate_cached_server(self, reason: str = ""):
        if self.active_server is not None:
            self.logger.info(
                f"[CACHE_INVALIDATE] Clearing cached server {self.active_server.ip}:{self.active_server.port}"
                + (f" ({reason})" if reason else "")
            )
        self.active_server = None

    def _build_manual_candidate(self, raw_url: str) -> DiscoveredServer:
        raw = raw_url.strip()
        if raw.startswith("http://"):
            raw = "ws://" + raw[7:]
        elif raw.startswith("https://"):
            raw = "wss://" + raw[8:]
        elif not raw.startswith("ws://") and not raw.startswith("wss://"):
            raw = "ws://" + raw
        parsed = urlparse(raw)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or self.config.server_port
        path = parsed.path if parsed.path and parsed.path != "/" else self.config.ws_path
        resolved_ip = host
        try:
            infos = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
            if infos:
                resolved_ip = infos[0][4][0]
        except Exception:
            pass
        return DiscoveredServer(
            ip=resolved_ip,
            port=int(port),
            hostname=host,
            service_name="Manual Override",
            ws_path=path,
            health_path=self.config.health_endpoint,
            discovery_method="manual",
        )

    def _discover_via_udp_fallback(self, timeout_sec: float = 1.5) -> List[DiscoveredServer]:
        """Lightweight UDP broadcast fallback when mDNS multicast is unavailable."""
        found: List[DiscoveredServer] = []
        seen = set()
        targets = ["255.255.255.255"]
        for local_ip in get_active_lan_ipv4s():
            if "." in local_ip:
                targets.append(local_ip.rsplit(".", 1)[0] + ".255")

        sock = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.settimeout(timeout_sec)
            for tgt in dict.fromkeys(targets):
                try:
                    sock.sendto(b"SIGNIFY_DISCOVER", (tgt, self.config.udp_beacon_port))
                except Exception:
                    continue

            deadline = time.time() + timeout_sec
            while time.time() < deadline:
                remaining = max(0.1, deadline - time.time())
                sock.settimeout(remaining)
                try:
                    data, addr = sock.recvfrom(4096)
                except socket.timeout:
                    break
                try:
                    info = json.loads(data.decode("utf-8", errors="replace"))
                except Exception:
                    continue
                if not isinstance(info, dict):
                    continue
                app_name = str(info.get("application") or info.get("platform") or "")
                if self.config.app_name.lower() not in app_name.lower():
                    continue
                ip = str(info.get("server_ip") or addr[0]).strip()
                port = int(info.get("server_port") or self.config.server_port)
                if not (is_valid_lan_ipv4(ip) or (self.allow_loopback and ip == "127.0.0.1")):
                    continue
                if (ip, port) in seen:
                    continue
                seen.add((ip, port))
                found.append(
                    DiscoveredServer(
                        ip=ip,
                        port=port,
                        hostname=str(info.get("hostname") or ""),
                        service_name=str(info.get("service") or self.config.service_name),
                        ws_path=str(info.get("ws_path") or self.config.ws_path),
                        health_path=str(info.get("health_path") or self.config.health_endpoint),
                        discovery_method="udp_fallback",
                        instance_id=info.get("instance_id"),
                        app_version=info.get("version"),
                    )
                )
                break
        except Exception as e:
            self.logger.debug(f"[FALLBACK] UDP fallback discovery error: {e}")
        finally:
            if sock:
                try:
                    sock.close()
                except Exception:
                    pass
        return found

    def _discover_via_hostname_fallback(self) -> List[DiscoveredServer]:
        """Dynamically resolves configured or previously discovered hostnames (never a permanent IP)."""
        hostnames: List[str] = []
        for candidate in (self.config.fallback_host, self.last_known_hostname, self.config.mdns_hostname):
            if candidate:
                clean = candidate.strip().rstrip(".")
                if clean and clean not in hostnames:
                    hostnames.append(clean)
                if clean and "." not in clean:
                    local_alias = f"{clean}.local"
                    if local_alias not in hostnames:
                        hostnames.append(local_alias)

        results: List[DiscoveredServer] = []
        seen = set()
        for host in hostnames:
            try:
                infos = socket.getaddrinfo(host, self.config.server_port, socket.AF_INET, socket.SOCK_STREAM)
                for info in infos:
                    ip = info[4][0]
                    if not (is_valid_lan_ipv4(ip) or (self.allow_loopback and ip == "127.0.0.1")):
                        continue
                    key = (ip, self.config.server_port)
                    if key in seen:
                        continue
                    seen.add(key)
                    results.append(
                        DiscoveredServer(
                            ip=ip,
                            port=self.config.server_port,
                            hostname=host,
                            service_name=self.config.service_name,
                            ws_path=self.config.ws_path,
                            health_path=self.config.health_endpoint,
                            discovery_method="hostname_fallback",
                        )
                    )
            except Exception:
                continue
        return results

    def _validate_candidates(self, candidates: List[DiscoveredServer]) -> Optional[DiscoveredServer]:
        for cand in candidates:
            self.transition(
                ConnectionState.SERVER_FOUND,
                f"method={cand.discovery_method} host={cand.hostname or 'unknown'} ip={cand.ip} port={cand.port}",
            )
            self.transition(
                ConnectionState.VALIDATING_SERVER,
                f"Checking health endpoint {cand.health_url}",
            )
            ok, health_data, reason = validate_server_health(
                cand,
                expected_app=self.config.app_name,
                timeout_sec=self.config.health_timeout_sec,
            )
            if ok:
                cand.instance_id = health_data.get("instance_id") or cand.instance_id
                cand.app_version = health_data.get("version") or cand.app_version
                if health_data.get("hostname"):
                    cand.hostname = str(health_data["hostname"])
                self.logger.info(
                    f"[HEALTH_PASS] Validated Signify server at {cand.ip}:{cand.port} "
                    f"(app={health_data.get('application')}, version={cand.app_version}, "
                    f"instance={cand.instance_id}, method={cand.discovery_method})"
                )
                return cand
            else:
                self.last_error = reason
                self.logger.warning(f"[HEALTH_FAIL] Rejected {cand.ip}:{cand.port}: {reason}")
        return None

    async def discover_and_validate_once(self) -> Optional[DiscoveredServer]:
        """Executes one complete discovery + validation pass (mDNS primary, lightweight fallback secondary)."""
        if self.manual_server_url:
            self.transition(ConnectionState.DISCOVERING_SERVER, f"Resolving manual target {self.manual_server_url}")
            manual_cand = await asyncio.to_thread(self._build_manual_candidate, self.manual_server_url)
            return await asyncio.to_thread(self._validate_candidates, [manual_cand])

        # 1. Primary Discovery: mDNS (_signify._tcp.local.)
        self.transition(
            ConnectionState.DISCOVERING_SERVER,
            f"Searching for mDNS service '{self.config.service_type}' (timeout={self.config.discovery_timeout_sec}s)...",
        )
        mdns_candidates = await asyncio.to_thread(self._mdns_client.discover, self.config.discovery_timeout_sec)
        if mdns_candidates:
            validated = await asyncio.to_thread(self._validate_candidates, mdns_candidates)
            if validated:
                return validated
        else:
            self.logger.info(f"[DISCOVERY] No active '{self.config.service_type}' mDNS service responded within {self.config.discovery_timeout_sec}s.")

        # 2. Fallback Discovery (UDP local beacon + dynamic hostname resolution)
        self.logger.info("[FALLBACK] Trying local UDP beacon & dynamic hostname fallback discovery...")
        udp_candidates = await asyncio.to_thread(self._discover_via_udp_fallback, 1.5)
        if udp_candidates:
            validated = await asyncio.to_thread(self._validate_candidates, udp_candidates)
            if validated:
                return validated

        host_candidates = await asyncio.to_thread(self._discover_via_hostname_fallback)
        if host_candidates:
            validated = await asyncio.to_thread(self._validate_candidates, host_candidates)
            if validated:
                return validated

        return None

    async def acquire_server(self) -> Optional[DiscoveredServer]:
        """
        Continuously discovers and validates a Signify server with exponential backoff + jitter
        until a valid server is found or shutdown is requested.
        """
        while not self._stop_requested:
            server = await self.discover_and_validate_once()
            if server is not None:
                self.active_server = server
                return server

            delay = self.backoff.next_delay()
            self.transition(
                ConnectionState.SERVER_UNAVAILABLE,
                f"No validated Signify server available. Retrying discovery in {delay:.2f}s (attempt #{self.backoff.attempt})...",
            )
            await self._interruptible_sleep(delay)
            if self._stop_requested:
                break
            self.transition(ConnectionState.RECONNECTING, "Starting fresh discovery cycle...")
        return None

    async def _interruptible_sleep(self, seconds: float):
        end_at = time.time() + seconds
        while not self._stop_requested:
            remaining = end_at - time.time()
            if remaining <= 0:
                break
            await asyncio.sleep(min(0.25, remaining))

    def mark_connecting(self, server: DiscoveredServer):
        self.transition(ConnectionState.CONNECTING, f"Opening WebSocket to {server.ws_url}")

    def mark_connected(self, server: DiscoveredServer):
        self.active_server = server
        if server.hostname and not is_valid_lan_ipv4(server.hostname):
            self.last_known_hostname = server.hostname
        self.backoff.reset()
        self.transition(
            ConnectionState.CONNECTED,
            f"Connected to {server.hostname or server.ip} ({server.ws_url}) via {server.discovery_method}",
        )

    def mark_connection_lost(self, reason: str):
        self.last_error = reason
        self.transition(ConnectionState.CONNECTION_LOST, reason)
        self.invalidate_cached_server(reason)
        self.transition(ConnectionState.RECONNECTING, "Preparing fresh server rediscovery")

    async def wait_before_retry(self):
        delay = self.backoff.next_delay()
        self.logger.info(f"[BACKOFF] Waiting {delay:.2f}s before rediscovery attempt #{self.backoff.attempt}...")
        await self._interruptible_sleep(delay)

    async def check_active_server_health(self) -> Tuple[bool, str]:
        """Periodically verifies the currently connected server is still healthy and the same instance."""
        server = self.active_server
        if server is None:
            return False, "No active server"
        ok, data, reason = await asyncio.to_thread(
            validate_server_health,
            server,
            self.config.app_name,
            self.config.health_timeout_sec,
        )
        if not ok:
            return False, reason
        new_instance = data.get("instance_id")
        if server.instance_id and new_instance and new_instance != server.instance_id:
            return False, f"Server restarted (instance {server.instance_id} -> {new_instance})"
        return True, "ok"
