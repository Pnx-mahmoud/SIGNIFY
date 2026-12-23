"""
Signify Server mDNS / DNS-SD Advertiser & Dynamic Fallback Responder
=====================================================================
Advertises the Signify FastAPI/WebSocket server on the local LAN via mDNS
(_signify._tcp.local.) using Python zeroconf, automatically tracks DHCP/Wi-Fi
interface IP changes and re-registers without restarting Uvicorn, and
unregisters cleanly on shutdown.
"""

from __future__ import annotations

import json
import socket
import threading
import time
import uuid
from typing import Callable, List, Optional

from app.logger import log_step, logger_server
from signify_config import (
    SignifyNetworkConfig,
    get_active_lan_ipv4s,
    get_primary_lan_ip,
    load_network_config,
)

try:
    from zeroconf import (
        IPVersion,
        InterfaceChoice,
        NonUniqueNameException,
        ServiceInfo,
        Zeroconf,
    )
    HAS_ZEROCONF = True
except ImportError:
    HAS_ZEROCONF = False


def _select_matching_interface_ip(remote_ip: str, candidate_ips: List[str]) -> str:
    """Picks the local IP sharing a /24 prefix with remote_ip when possible."""
    if not candidate_ips:
        return "127.0.0.1"
    if remote_ip and "." in remote_ip:
        prefix = remote_ip.rsplit(".", 1)[0] + "."
        for ip in candidate_ips:
            if ip.startswith(prefix):
                return ip
    return candidate_ips[0]


class SignifyMDNSAdvertiser:
    """
    Manages DNS-SD registration of `_signify._tcp.local.` across active LAN
    interfaces and monitors for DHCP / Wi-Fi interface changes.
    """

    def __init__(
        self,
        config: Optional[SignifyNetworkConfig] = None,
        on_ips_changed: Optional[Callable[[List[str]], None]] = None,
    ):
        self.config = config or load_network_config()
        self.on_ips_changed = on_ips_changed
        self.instance_id = uuid.uuid4().hex[:12]

        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._monitor_thread: Optional[threading.Thread] = None

        self._zeroconf: Optional["Zeroconf"] = None
        self._service_info: Optional["ServiceInfo"] = None
        self._advertised_ips: List[str] = []
        self._registered = False

    @property
    def is_registered(self) -> bool:
        with self._lock:
            return self._registered

    @property
    def advertised_ips(self) -> List[str]:
        with self._lock:
            return list(self._advertised_ips)

    def _build_service_info(self, ips: List[str]) -> "ServiceInfo":
        addresses = [socket.inet_aton(ip) for ip in ips]
        properties = {
            b"app": self.config.app_name.encode("utf-8"),
            b"version": self.config.app_version.encode("utf-8"),
            b"service": self.config.service_name.encode("utf-8"),
            b"protocol": b"ws+http",
            b"ws_path": self.config.ws_path.encode("utf-8"),
            b"health_path": self.config.health_endpoint.encode("utf-8"),
            b"hostname": socket.gethostname().encode("utf-8"),
            b"instance_id": self.instance_id.encode("utf-8"),
        }
        return ServiceInfo(
            type_=self.config.service_type,
            name=self.config.fqdn_service_name,
            addresses=addresses,
            port=self.config.server_port,
            properties=properties,
            server=self.config.mdns_server_fqdn,
        )

    def _unregister_locked(self):
        zc = self._zeroconf
        info = self._service_info
        was_registered = self._registered

        self._zeroconf = None
        self._service_info = None
        self._registered = False

        if zc and info and was_registered:
            try:
                zc.unregister_service(info)
                log_step(
                    "server",
                    "MDNS_UNREGISTER",
                    f"Unregistered mDNS service '{info.name}' (hostname={self.config.mdns_hostname}, port={self.config.server_port})",
                )
            except Exception as e:
                logger_server.warning(f"[MDNS_UNREGISTER] Warning while unregistering mDNS service: {e}")

        if zc:
            try:
                zc.close()
            except Exception as e:
                logger_server.debug(f"Zeroconf close note: {e}")

    def _register_for_ips_locked(self, ips: List[str]) -> bool:
        if not HAS_ZEROCONF:
            log_step(
                "server",
                "MDNS_UNAVAILABLE",
                "Python 'zeroconf' package is not installed; mDNS advertisement disabled. Install with: pip install zeroconf",
                level="WARNING",
            )
            return False

        if not ips:
            log_step(
                "server",
                "MDNS_WAIT_NET",
                "No active LAN IPv4 interface detected yet; waiting for network interface before mDNS registration.",
                level="WARNING",
            )
            return False

        self._unregister_locked()

        zc = None
        try:
            try:
                zc = Zeroconf(interfaces=ips, ip_version=IPVersion.V4Only)
            except Exception as bind_err:
                logger_server.warning(
                    f"[MDNS_INIT] Interface-specific bind failed ({bind_err}); falling back to default interface choice."
                )
                zc = Zeroconf(interfaces=InterfaceChoice.Default, ip_version=IPVersion.V4Only)

            info = self._build_service_info(ips)
            try:
                zc.register_service(info, allow_name_change=False)
            except NonUniqueNameException:
                # Handle lingering cache after fast server restart
                try:
                    zc.unregister_service(info)
                except Exception:
                    pass
                time.sleep(0.35)
                zc.register_service(info, allow_name_change=True)

            self._zeroconf = zc
            self._service_info = info
            self._advertised_ips = list(ips)
            self._registered = True

            log_step(
                "server",
                "MDNS_REGISTER",
                f"Registered mDNS service '{info.name}' | hostname={self.config.mdns_hostname} | "
                f"ips={ips} | port={self.config.server_port} | ws={self.config.ws_path} | health={self.config.health_endpoint}",
            )
            return True
        except Exception as e:
            logger_server.error(f"[MDNS_ERROR] Failed to register mDNS service: {e}")
            if zc:
                try:
                    zc.close()
                except Exception:
                    pass
            return False

    def start(self) -> bool:
        """Starts mDNS advertisement and background network interface change monitor."""
        self._stop_event.clear()
        ips = get_active_lan_ipv4s()
        with self._lock:
            ok = self._register_for_ips_locked(ips)

        if self._monitor_thread is None or not self._monitor_thread.is_alive():
            self._monitor_thread = threading.Thread(
                target=self._interface_monitor_loop,
                daemon=True,
                name="SignifyMDNSMonitor",
            )
            self._monitor_thread.start()
        return ok

    def _interface_monitor_loop(self):
        poll_sec = max(1.0, self.config.interface_poll_interval_sec)
        while not self._stop_event.wait(poll_sec):
            try:
                current_ips = get_active_lan_ipv4s()
                changed = False
                with self._lock:
                    if current_ips != self._advertised_ips or (current_ips and not self._registered):
                        prev_ips = list(self._advertised_ips)
                        log_step(
                            "server",
                            "MDNS_NET_CHANGE",
                            f"Network interface change detected: {prev_ips or ['none']} -> {current_ips or ['none']}. Re-advertising mDNS service...",
                        )
                        if current_ips:
                            self._register_for_ips_locked(current_ips)
                        else:
                            self._unregister_locked()
                            self._advertised_ips = []
                        changed = True

                if changed and self.on_ips_changed:
                    try:
                        self.on_ips_changed(current_ips)
                    except Exception as cb_err:
                        logger_server.debug(f"mDNS IP change callback warning: {cb_err}")
            except Exception as e:
                logger_server.debug(f"mDNS interface monitor warning: {e}")

    def stop(self):
        """Stops the monitor thread and unregisters the mDNS service cleanly."""
        self._stop_event.set()
        if self._monitor_thread and self._monitor_thread.is_alive():
            self._monitor_thread.join(timeout=2.0)
        with self._lock:
            self._unregister_locked()
            self._advertised_ips = []


class SignifyUdpFallbackBeacon:
    """
    Lightweight local-network UDP fallback responder (port 8001).
    Dynamically resolves live interface IPs on every request so it never
    advertises a stale cached IP if DHCP changes.
    """

    def __init__(self, config: Optional[SignifyNetworkConfig] = None, instance_id: str = ""):
        self.config = config or load_network_config()
        self.instance_id = instance_id or uuid.uuid4().hex[:12]
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._sock: Optional[socket.socket] = None

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_loop,
            daemon=True,
            name="SignifyUdpFallbackBeacon",
        )
        self._thread.start()

    def _run_loop(self):
        sock = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.settimeout(1.0)
            sock.bind(("0.0.0.0", self.config.udp_beacon_port))
            self._sock = sock
            log_step(
                "server",
                "UDP_FALLBACK_START",
                f"UDP fallback discovery beacon listening on 0.0.0.0:{self.config.udp_beacon_port}",
            )
            while not self._stop_event.is_set():
                try:
                    data, addr = sock.recvfrom(1024)
                except socket.timeout:
                    continue
                except OSError:
                    break
                if b"SIGNIFY_DISCOVER" in data:
                    active_ips = get_active_lan_ipv4s()
                    server_ip = _select_matching_interface_ip(addr[0], active_ips) if active_ips else get_primary_lan_ip()
                    reply = json.dumps({
                        "platform": self.config.app_name,
                        "application": self.config.app_name,
                        "version": self.config.app_version,
                        "service": self.config.service_name,
                        "service_type": self.config.service_type,
                        "hostname": self.config.mdns_hostname,
                        "instance_id": self.instance_id,
                        "server_ip": server_ip,
                        "server_port": self.config.server_port,
                        "ws_path": self.config.ws_path,
                        "health_path": self.config.health_endpoint,
                        "ws_url": f"ws://{server_ip}:{self.config.server_port}{self.config.ws_path}",
                        "timestamp": time.time(),
                    }).encode("utf-8")
                    try:
                        sock.sendto(reply, addr)
                    except Exception:
                        pass
        except OSError as e:
            log_step(
                "server",
                "UDP_FALLBACK_WARN",
                f"Could not bind UDP fallback beacon on port {self.config.udp_beacon_port}: {e}",
                level="WARNING",
            )
        finally:
            self._sock = None
            if sock:
                try:
                    sock.close()
                except Exception:
                    pass

    def stop(self):
        self._stop_event.set()
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
