"""
Smart ASL Learning Platform - Direct Launcher
Checks server status, starts Uvicorn ASGI server if needed, and automatically launches the web browser.
"""

import sys
import os
import time
import socket
import webbrowser
import threading
import uvicorn
from signify_config import load_network_config

_NET_CFG = load_network_config()
PORT = _NET_CFG.server_port
HOST = "127.0.0.1"
BIND_HOST = _NET_CFG.bind_host
URL = f"http://localhost:{PORT}"

def is_server_running(host: str = HOST, port: int = PORT) -> bool:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.6)
            return s.connect_ex((host, port)) == 0
    except Exception:
        return False

def open_browser_delayed():
    """Wait for server to be ready, then open the default browser."""
    start_time = time.time()
    while time.time() - start_time < 15:
        if is_server_running():
            time.sleep(0.6)  # Grace period for ASGI routing initialization
            print(f"\n[Launcher] Web server is active! Opening {URL} in your default browser...")
            webbrowser.open(URL)
            return
        time.sleep(0.3)
    # Fallback open
    print(f"\n[Launcher] Opening browser at {URL}...")
    webbrowser.open(URL)

def main():
    # Ensure current directory is the project directory
    project_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_dir)
    if project_dir not in sys.path:
        sys.path.insert(0, project_dir)

    print("=" * 64)
    print("   Smart ASL Learning Platform - One-Click Launcher")
    print("=" * 64)

    if is_server_running():
        print(f"[Launcher] Server is already running on {URL}!")
        print(f"[Launcher] Launching website in your browser right away...")
        webbrowser.open(URL)
        print("[Launcher] Done!")
        return

    print(f"[Launcher] Starting local server at {URL} ...")
    print(f"[Launcher] Your browser will open automatically once ready.")
    print("=" * 64)
    print("Keep this window open while using the platform.")
    print("To stop the server, press Ctrl+C or simply close this window.")
    print("=" * 64 + "\n")

    # Start watcher thread to pop open browser
    watcher = threading.Thread(target=open_browser_delayed, daemon=True)
    watcher.start()

    # Propagate resolved network config to Uvicorn worker process
    os.environ["HOST"] = str(BIND_HOST)
    os.environ["PORT"] = str(PORT)

    # Start ASGI server
    try:
        uvicorn.run("app.main:app", host=BIND_HOST, port=PORT, reload=False, log_level="info")
    except KeyboardInterrupt:
        print("\n[Launcher] Server stopped by user.")

if __name__ == "__main__":
    main()
