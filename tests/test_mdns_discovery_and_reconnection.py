"""
Comprehensive Test Suite: Signify mDNS Discovery, Health Validation,
Automatic Reconnection, IP-Change Recovery, and Duplicate Prevention.
"""

import asyncio
import http.server
import json
import os
import socket
import sys
import threading
import time
import unittest
from unittest.mock import patch

import uvicorn

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from signify_config import (
    get_active_lan_ipv4s,
    is_valid_lan_ipv4,
    load_network_config,
)
from app.mdns_advertiser import SignifyMDNSAdvertiser, SignifyUdpFallbackBeacon
from rpi_connection_manager import (
    ConnectionState,
    DiscoveredServer,
    RetryBackoff,
    SignifyConnectionManager,
    SignifyMDNSDiscoveryClient,
    validate_server_health,
)
from rpi_edge_streamer import EdgeCameraStreamer


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class _LiveSignifyTestServer:
    """Runs the real FastAPI app inside an isolated Uvicorn thread on a chosen host:port."""

    def __init__(self, host: str, port: int, service_type: str, udp_port: int, disable_mdns: bool = False):
        self.host = host
        self.port = port
        self.service_type = service_type
        self.udp_port = udp_port
        self.disable_mdns = disable_mdns
        self.server = None
        self.thread = None

    def start(self):
        os.environ["HOST"] = self.host
        os.environ["PORT"] = str(self.port)
        os.environ["SIGNIFY_SERVICE_TYPE"] = self.service_type
        os.environ["SIGNIFY_UDP_BEACON_PORT"] = str(self.udp_port)
        os.environ["SIGNIFY_DISABLE_MDNS"] = "1" if self.disable_mdns else "0"

        from app.main import app

        cfg = uvicorn.Config(app=app, host=self.host, port=self.port, log_level="warning")
        self.server = uvicorn.Server(cfg)
        self.server.install_signal_handlers = lambda: None
        self.thread = threading.Thread(target=self.server.run, daemon=True)
        self.thread.start()

        deadline = time.time() + 15.0
        probe_host = "127.0.0.1" if self.host == "0.0.0.0" else self.host
        while time.time() < deadline:
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.settimeout(0.3)
                    if s.connect_ex((probe_host, self.port)) == 0:
                        time.sleep(0.3)
                        return
            except Exception:
                pass
            time.sleep(0.1)
        raise RuntimeError(f"Test Uvicorn server failed to start on {self.host}:{self.port}")

    def stop(self):
        if self.server:
            self.server.should_exit = True
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=8.0)


class TestSignifyDiscoveryAndReconnection(unittest.TestCase):

    def test_01_centralized_config_and_ip_validation(self):
        cfg = load_network_config()
        self.assertEqual(cfg.app_name, "Signify")
        self.assertEqual(cfg.service_type, "_signify._tcp.local.")
        self.assertEqual(cfg.service_name, "Signify Main Server")
        self.assertEqual(cfg.mdns_hostname, "signify-server.local")
        self.assertEqual(cfg.health_endpoint, "/health")
        self.assertEqual(cfg.ws_path, "/ws/stream")
        self.assertTrue(is_valid_lan_ipv4("192.168.1.116"))
        self.assertFalse(is_valid_lan_ipv4("127.0.0.1"))
        self.assertFalse(is_valid_lan_ipv4("169.254.28.171"))
        self.assertFalse(is_valid_lan_ipv4("0.0.0.0"))
        active_ips = get_active_lan_ipv4s()
        for ip in active_ips:
            self.assertFalse(ip.startswith("169.254."), f"APIPA leaked into active IPs: {ip}")
            self.assertFalse(ip.startswith("127."), f"Loopback leaked into active IPs: {ip}")

    def test_02_connection_states_and_exponential_backoff_jitter(self):
        expected_states = {
            "DISCONNECTED",
            "DISCOVERING_SERVER",
            "SERVER_FOUND",
            "VALIDATING_SERVER",
            "CONNECTING",
            "CONNECTED",
            "CONNECTION_LOST",
            "RECONNECTING",
            "SERVER_UNAVAILABLE",
        }
        self.assertEqual({s.value for s in ConnectionState}, expected_states)

        backoff = RetryBackoff(initial_delay=1.0, max_delay=10.0, factor=2.0, jitter_ratio=0.25)
        delays = [backoff.next_delay() for _ in range(6)]
        self.assertTrue(0.75 <= delays[0] <= 1.25)
        self.assertTrue(1.5 <= delays[1] <= 2.5)
        self.assertTrue(3.0 <= delays[2] <= 5.0)
        self.assertTrue(delays[-1] <= 10.0)
        backoff.reset()
        reset_delay = backoff.next_delay()
        self.assertTrue(0.75 <= reset_delay <= 1.25)

    def test_03_health_validation_rejects_non_signify_and_malformed(self):
        class _Handler(http.server.BaseHTTPRequestHandler):
            mode = "wrong_app"

            def do_GET(self):
                if self.mode == "wrong_app":
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"status": "healthy", "application": "RandomPrinter"}).encode())
                elif self.mode == "malformed":
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b"<html>not json</html>")
                else:
                    self.send_response(503)
                    self.end_headers()

            def log_message(self, format, *args):
                pass

        port = _find_free_port()
        srv = http.server.HTTPServer(("127.0.0.1", port), _Handler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            cand = DiscoveredServer(ip="127.0.0.1", port=port)
            for mode in ("wrong_app", "malformed", "unavailable"):
                _Handler.mode = mode
                ok, _, reason = validate_server_health(cand, expected_app="Signify", timeout_sec=1.5)
                self.assertFalse(ok, f"Expected health check to reject mode={mode}, reason={reason}")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_04_live_mdns_registration_discovery_and_health_check(self):
        active_ips = get_active_lan_ipv4s()
        if not active_ips:
            self.skipTest("No active non-loopback LAN interface available for multicast mDNS test.")

        test_port = _find_free_port()
        udp_port = _find_free_port()
        test_svc_type = "_signifytest._tcp.local."
        live_srv = _LiveSignifyTestServer("0.0.0.0", test_port, test_svc_type, udp_port)
        live_srv.start()
        try:
            cfg = load_network_config()
            cfg.service_type = test_svc_type
            cfg.discovery_timeout_sec = 4.0

            client = SignifyMDNSDiscoveryClient(config=cfg)
            candidates = client.discover()
            self.assertGreaterEqual(len(candidates), 1, "mDNS client did not discover live Signify server")

            match = next((c for c in candidates if c.port == test_port), None)
            self.assertIsNotNone(match, f"Advertised port {test_port} not found in {candidates}")
            self.assertIn(match.ip, active_ips)
            self.assertEqual(match.discovery_method, "mdns")

            ok, health_data, reason = validate_server_health(match, expected_app="Signify", timeout_sec=2.5)
            self.assertTrue(ok, f"Health validation failed: {reason}")
            self.assertEqual(health_data["application"], "Signify")
            self.assertEqual(health_data["port"], test_port)
            self.assertTrue(health_data["service_available"])
        finally:
            live_srv.stop()

    def test_05_udp_and_hostname_fallback_when_mdns_absent(self):
        test_port = _find_free_port()
        udp_port = _find_free_port()
        live_srv = _LiveSignifyTestServer("0.0.0.0", test_port, "_signifynone._tcp.local.", udp_port, disable_mdns=True)
        live_srv.start()

        cfg = load_network_config()
        cfg.service_type = "_signifynone._tcp.local."
        cfg.server_port = test_port
        cfg.udp_beacon_port = udp_port
        cfg.discovery_timeout_sec = 0.6

        # 1. Start isolated UDP fallback responder (as server has disable_mdns=True)
        beacon = SignifyUdpFallbackBeacon(config=cfg, instance_id="fallbacktest01")
        beacon.start()
        try:
            active_ips = get_active_lan_ipv4s()
            if active_ips:
                mgr = SignifyConnectionManager(config=cfg, allow_loopback=True)
                srv = asyncio.run(mgr.discover_and_validate_once())
                self.assertIsNotNone(srv)
                self.assertEqual(srv.discovery_method, "udp_fallback")
                self.assertEqual(srv.port, test_port)
            beacon.stop()

            # 2. Test dynamic hostname fallback (localhost)
            cfg.fallback_host = "localhost"
            cfg.mdns_hostname = "nonexistent-signify-host.local"
            mgr2 = SignifyConnectionManager(config=cfg, allow_loopback=True)
            srv2 = asyncio.run(mgr2.discover_and_validate_once())
            self.assertIsNotNone(srv2)
            self.assertEqual(srv2.discovery_method, "hostname_fallback")
            self.assertEqual(srv2.ip, "127.0.0.1")
            self.assertEqual(srv2.port, test_port)
        finally:
            beacon.stop()
            live_srv.stop()

    def test_06_server_restart_and_ip_change_reconnection_without_camera_restart(self):
        active_ips = get_active_lan_ipv4s()
        if not active_ips:
            self.skipTest("No active LAN IP available to simulate IP address change.")
        lan_ip = active_ips[0]

        port1 = _find_free_port()
        port2 = _find_free_port()
        udp1 = _find_free_port()
        udp2 = _find_free_port()
        svc_type = "_signifysim._tcp.local."

        cfg = load_network_config()
        cfg.service_type = svc_type
        cfg.discovery_timeout_sec = 2.5
        cfg.retry_initial_delay_sec = 0.3
        cfg.retry_max_delay_sec = 1.5
        cfg.health_check_interval_sec = 2.0
        cfg.udp_beacon_port = udp1

        # Start Server 1 bound to 127.0.0.1 (Address A) with mDNS advertising 127.0.0.1:port1
        srv1 = _LiveSignifyTestServer("127.0.0.1", port1, svc_type, udp1, disable_mdns=True)
        srv1.start()

        # Advertise Server 1 explicitly on loopback/LAN using SignifyMDNSAdvertiser
        cfg_adv1 = load_network_config()
        cfg_adv1.service_type = svc_type
        cfg_adv1.server_port = port1
        adv1 = SignifyMDNSAdvertiser(config=cfg_adv1)
        with patch("app.mdns_advertiser.get_active_lan_ipv4s", return_value=["127.0.0.1"]):
            adv1.start()

        state_history = []
        streamer = EdgeCameraStreamer(
            server_url=None,
            width=320,
            height=240,
            fps=10,
            quality=50,
            allow_loopback=True,
            network_config=cfg,
        )
        # Stub physical camera init so test runs fast with synthetic capture frames without grabbing webcam
        streamer.initialize_camera = lambda: setattr(streamer, "camera_type", "TestSyntheticCamera")
        streamer.connection_manager.on_state_change = lambda old, new, d: state_history.append(new)

        async def _scenario():
            task = asyncio.create_task(streamer.run_stream())
            try:
                # 1. Wait for initial mDNS discovery & connection to Server 1 (127.0.0.1:port1)
                deadline = time.time() + 12.0
                while time.time() < deadline:
                    if streamer.connection_manager.state == ConnectionState.CONNECTED and streamer.frames_transmitted >= 3:
                        break
                    await asyncio.sleep(0.1)

                self.assertEqual(streamer.connection_manager.state, ConnectionState.CONNECTED)
                self.assertEqual(streamer.connection_manager.active_server.ip, "127.0.0.1")
                self.assertEqual(streamer.connection_manager.active_server.port, port1)
                initial_capture_thread_id = streamer._capture_thread.ident
                frames_before_drop = streamer.frames_transmitted

                # 2. Simulate DHCP IP Change + Server Move: Stop Server 1 (127.0.0.1:port1),
                #    Start Server 2 on LAN IP (lan_ip:port2) with updated mDNS!
                adv1.stop()
                srv1.stop()

                srv2 = _LiveSignifyTestServer(lan_ip, port2, svc_type, udp2, disable_mdns=True)
                srv2.start()
                cfg_adv2 = load_network_config()
                cfg_adv2.service_type = svc_type
                cfg_adv2.server_port = port2
                adv2 = SignifyMDNSAdvertiser(config=cfg_adv2)
                with patch("app.mdns_advertiser.get_active_lan_ipv4s", return_value=[lan_ip]):
                    adv2.start()

                try:
                    # 3. Wait for automatic detection -> rediscovery -> validation -> reconnection to lan_ip:port2
                    deadline2 = time.time() + 15.0
                    while time.time() < deadline2:
                        if (
                            streamer.connection_manager.state == ConnectionState.CONNECTED
                            and streamer.connection_manager.active_server is not None
                            and streamer.connection_manager.active_server.ip == lan_ip
                            and streamer.connection_manager.active_server.port == port2
                            and streamer.frames_transmitted > frames_before_drop + 2
                        ):
                            break
                        await asyncio.sleep(0.15)

                    self.assertEqual(streamer.connection_manager.state, ConnectionState.CONNECTED)
                    self.assertEqual(streamer.connection_manager.active_server.ip, lan_ip)
                    self.assertEqual(streamer.connection_manager.active_server.port, port2)
                    self.assertGreaterEqual(streamer.reconnect_count, 1)
                    self.assertGreater(streamer.frames_transmitted, frames_before_drop + 2)
                    # Camera capture worker must NOT have restarted!
                    self.assertEqual(streamer._capture_thread.ident, initial_capture_thread_id)
                    self.assertIn(ConnectionState.CONNECTION_LOST, state_history)
                    self.assertIn(ConnectionState.DISCOVERING_SERVER, state_history)
                    self.assertIn(ConnectionState.VALIDATING_SERVER, state_history)
                finally:
                    adv2.stop()
                    srv2.stop()
            finally:
                streamer.close()
                await asyncio.wait_for(task, timeout=5.0)

        try:
            asyncio.run(_scenario())
        finally:
            try:
                adv1.stop()
            except Exception:
                pass
            try:
                srv1.stop()
            except Exception:
                pass

    def test_07_edge_tracker_prevents_stale_socket_clobbering_new_connection(self):
        from app.main import edge_tracker, EdgeStreamState

        ws_old = object()
        ws_new = object()
        edge_tracker.on_connect("192.168.1.50", websocket=ws_old)
        self.assertEqual(edge_tracker.state, EdgeStreamState.CONNECTED)

        # New connection supersedes old connection
        edge_tracker.on_connect("192.168.1.51", websocket=ws_new)
        # Old connection's delayed cleanup must NOT disconnect the active new session
        did_disconnect = edge_tracker.on_disconnect("192.168.1.50", unexpected=True, websocket=ws_old)
        self.assertFalse(did_disconnect)
        self.assertTrue(edge_tracker.is_connected)
        self.assertEqual(edge_tracker.client_host, "192.168.1.51")

        # Cleanup
        did_disconnect_new = edge_tracker.on_disconnect("192.168.1.51", unexpected=False, websocket=ws_new)
        self.assertTrue(did_disconnect_new)
        self.assertFalse(edge_tracker.is_connected)

    def test_08_mdns_advertiser_rebinds_on_interface_ip_change(self):
        active_ips = get_active_lan_ipv4s()
        if not active_ips:
            self.skipTest("No active LAN IP available for interface-change mDNS rebind test.")
        lan_ip = active_ips[0]

        port = _find_free_port()
        svc_type = "_signifyrebind._tcp.local."
        cfg = load_network_config()
        cfg.service_type = svc_type
        cfg.server_port = port
        cfg.interface_poll_interval_sec = 0.25

        ip_sequence = iter([["127.0.0.1"], ["127.0.0.1"], [lan_ip], [lan_ip], [lan_ip], [lan_ip]])

        def _fake_ips():
            try:
                return next(ip_sequence)
            except StopIteration:
                return [lan_ip]

        adv = SignifyMDNSAdvertiser(config=cfg)
        with patch("app.mdns_advertiser.get_active_lan_ipv4s", side_effect=_fake_ips):
            adv.start()
            try:
                self.assertEqual(adv.advertised_ips, ["127.0.0.1"])
                deadline = time.time() + 4.0
                while time.time() < deadline and adv.advertised_ips != [lan_ip]:
                    time.sleep(0.1)
                self.assertEqual(adv.advertised_ips, [lan_ip])
                self.assertTrue(adv.is_registered)
            finally:
                adv.stop()
                self.assertFalse(adv.is_registered)

    def test_09_duplicate_run_stream_and_single_camera_worker_guard(self):
        cfg = load_network_config()
        streamer = EdgeCameraStreamer(server_url="ws://127.0.0.1:8000/ws/stream", fps=10, network_config=cfg)
        init_calls = 0

        def _count_init():
            nonlocal init_calls
            init_calls += 1
            streamer.camera_type = "TestCam"

        streamer.initialize_camera = _count_init
        streamer.is_running = True
        streamer.ensure_camera_pipeline_started()
        first_thread = streamer._capture_thread
        streamer.ensure_camera_pipeline_started()
        second_thread = streamer._capture_thread
        self.assertEqual(init_calls, 1)
        self.assertIs(first_thread, second_thread)

        # Calling run_stream when already running must exit immediately without spawning duplicates
        asyncio.run(streamer.run_stream())
        streamer.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
