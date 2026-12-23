#!/usr/bin/env python3
"""
Signify Server Unified Launcher
===============================
Starts the Signify real-time ASL recognition and edge vision server.
- Dynamically resolves active local LAN IP addresses (no static IP dependency).
- Updates rpi_config.json with mDNS discovery metadata.
- Launches Uvicorn web and WebSocket server on 0.0.0.0:<PORT>, which automatically
  registers the `_signify._tcp.local.` mDNS service and fallback discovery beacon.
- Automatically opens default web browser to the Signify interface.
"""

import os
import sys
import time
import json
import socket
import argparse
import threading
import webbrowser
from typing import List, Tuple

# Ensure project root is in python path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from signify_config import get_active_lan_ipv4s, get_primary_lan_ip, load_network_config


def get_lan_ip_addresses() -> Tuple[str, List[str]]:
    """Resolves primary LAN IP and all active network interface IPs."""
    all_ips = get_active_lan_ipv4s()
    primary_ip = all_ips[0] if all_ips else get_primary_lan_ip()
    return primary_ip, all_ips


def write_rpi_config(lan_ip: str, port: int, output_path: str = "rpi_config.json"):
    """Writes or updates informational rpi_config.json with mDNS and endpoint details."""
    net_cfg = load_network_config()
    config_data = {
        "platform": net_cfg.app_name,
        "discovery_mode": "auto",
        "service_type": net_cfg.service_type,
        "service_name": net_cfg.service_name,
        "mdns_hostname": net_cfg.mdns_hostname,
        "health_endpoint": net_cfg.health_endpoint,
        "ws_path": net_cfg.ws_path,
        "server_ip": lan_ip,
        "server_port": port,
        "server_url": f"ws://{lan_ip}:{port}{net_cfg.ws_path}",
        "http_url": f"http://{lan_ip}:{port}",
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "autostart_instructions": "Run once on Raspberry Pi: sudo bash setup_rpi_autostart.sh (mDNS auto-discovery enabled; no IP needed)"
    }
    try:
        full_path = os.path.join(PROJECT_ROOT, output_path)
        with open(full_path, "w", encoding="utf-8") as f:
            json.dump(config_data, f, indent=2)
    except Exception as e:
        print(f"[Launcher] Warning: Could not write {output_path}: {e}")

def open_browser_delayed(url: str, delay_sec: float = 1.2):
    """Opens browser after server has bound its listening socket."""
    def _open():
        time.sleep(delay_sec)
        try:
            webbrowser.open(url)
        except Exception:
            pass

    t = threading.Thread(target=_open, daemon=True, name="BrowserOpener")
    t.start()

def print_banner(lan_ip: str, port: int, all_ips: List[str]):
    """Renders visual ASCII launch banner with direct connection info."""
    border = "=" * 74
    print("\n" + border)
    print("   ███████╗██╗ ██████╗ ███╗   ██╗██╗███████╗██╗   ██╗")
    print("   ██╔════╝██║██╔════╝ ████╗  ██║██║██╔════╝╚██╗ ██╔╝")
    print("   ███████╗██║██║  ███╗██╔██╗ ██║██║█████╗   ╚████╔╝ ")
    print("   ╚════██║██║██║   ██║██║╚██╗██║██║██╔══╝    ╚██╔╝  ")
    print("   ███████║██║╚██████╔╝██║ ╚████║██║██║        ██║   ")
    print("   ╚══════╝╚═╝ ╚═════╝ ╚═╝  ╚═══╝╚═╝╚═╝        ╚═╝   ")
    print("     Real-Time ASL Recognition & RPi 4 Edge Vision Platform (v3.0)")
    print(border)
    print("  🖥️  Web Application URL (Local):")
    print(f"      -> http://localhost:{port}")
    print(f"      -> http://127.0.0.1:{port}")
    print()
    print("  🌐 Network Access (LAN / Mobile / Tablet):")
    print(f"      -> http://{lan_ip}:{port}")
    if len(all_ips) > 1:
        for extra_ip in all_ips:
            if extra_ip != lan_ip and extra_ip != "127.0.0.1":
                print(f"         http://{extra_ip}:{port}")
    print()
    net_cfg = load_network_config()
    print("  🍓 Raspberry Pi 4 Direct Camera Streamer (Automatic mDNS):")
    print(f"      mDNS Service : {net_cfg.service_name} ({net_cfg.service_type})")
    print(f"      mDNS Host    : {net_cfg.mdns_hostname}:{port}")
    print(f"      Health Check : http://{lan_ip}:{port}{net_cfg.health_endpoint}")
    print(f"      Target WS    : ws://{lan_ip}:{port}{net_cfg.ws_path}")
    print(f"      Fallback UDP : Dynamic beacon on port {net_cfg.udp_beacon_port}")
    print()
    print("  ⚡ Zero-Config Auto-Start on Power-on:")
    print("      On your Raspberry Pi, run once (no manual IP required):")
    print("      sudo bash setup_rpi_autostart.sh")
    print("      Then, simply plug the Raspberry Pi into power to discover & stream automatically!")
    print(border)
    print("  Press Ctrl+C to stop the server gracefully.\n")

def check_environment():
    """Verifies model files, templates, and logging directory before booting."""
    model_path = os.path.join(PROJECT_ROOT, "app", "models", "asl_classifier_scratch_v2.joblib")
    if not os.path.exists(model_path):
        print(f"[Launcher] Warning: Model file not found at: {model_path}")
    
    logs_dir = os.path.join(PROJECT_ROOT, "logs")
    os.makedirs(logs_dir, exist_ok=True)

def is_port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    """Checks if a TCP port is currently occupied."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.4)
            return s.connect_ex((host, port)) == 0
    except Exception:
        return False

def reclaim_port_if_in_use(port: int):
    """
    If the requested port is currently held by a previous Python / Uvicorn instance,
    safely terminates the stale process so the server can bind cleanly without [Errno 10048].
    """
    if not is_port_in_use(port):
        return

    print(f"[Launcher] Port {port} is currently in use. Reclaiming port from previous server instance...")
    my_pid = os.getpid()

    # Strategy 1: psutil process inspection
    try:
        import psutil
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            if proc.info['pid'] == my_pid:
                continue
            try:
                conns = proc.net_connections(kind='inet') if hasattr(proc, 'net_connections') else proc.connections(kind='inet')
                for conn in conns:
                    if conn.laddr.port == port:
                        name = proc.info.get('name') or 'Process'
                        pid = proc.info['pid']
                        print(f"[Launcher] Reclaiming port {port} from {name} (PID {pid})...")
                        proc.terminate()
                        try:
                            proc.wait(timeout=3)
                        except Exception:
                            proc.kill()
                        time.sleep(1.0)
                        return
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
    except Exception:
        pass

    # Strategy 2: Windows native command fallback
    if sys.platform == "win32":
        try:
            import subprocess
            cmd = f'powershell -Command "Get-NetTCPConnection -LocalPort {port} -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess"'
            out = subprocess.check_output(cmd, shell=True, text=True).strip()
            if out:
                for line in out.splitlines():
                    pid_str = line.strip()
                    if pid_str.isdigit() and int(pid_str) != my_pid and int(pid_str) != 0 and int(pid_str) != 4:
                        print(f"[Launcher] Releasing port {port} from PID {pid_str} via taskkill...")
                        subprocess.run(f"taskkill /F /PID {pid_str}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        time.sleep(1.0)
        except Exception as e:
            print(f"[Launcher] Port check warning: {e}")

def main():
    net_cfg = load_network_config()
    parser = argparse.ArgumentParser(description="Signify Server Unified Launcher")
    parser.add_argument("--host", type=str, default=net_cfg.bind_host, help="Host interface to bind (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=net_cfg.server_port, help=f"Port to bind (default: {net_cfg.server_port})")
    parser.add_argument("--reload", action="store_true", default=False, help="Enable Uvicorn auto-reload for development")
    parser.add_argument("--no-browser", action="store_true", default=False, help="Do not open web browser automatically")
    parser.add_argument("--workers", type=int, default=1, help="Number of worker processes (default: 1)")

    args = parser.parse_args()
    os.environ["HOST"] = str(args.host)
    os.environ["PORT"] = str(args.port)

    check_environment()
    reclaim_port_if_in_use(args.port)

    lan_ip, all_ips = get_lan_ip_addresses()
    write_rpi_config(lan_ip, args.port)

    print_banner(lan_ip, args.port, all_ips)

    if not args.no_browser:
        open_browser_delayed(f"http://localhost:{args.port}", delay_sec=1.2)

    try:
        import uvicorn
        uvicorn.run(
            "app.main:app",
            host=args.host,
            port=args.port,
            reload=args.reload,
            workers=args.workers,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n[Signify Launcher] Server shutdown requested. Goodbye!")
    except Exception as e:
        print(f"\n[Signify Launcher] Fatal error while starting server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
