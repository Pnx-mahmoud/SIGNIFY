"""
Execution entry point for Smart ASL Learning Platform.
Starts the FastAPI application via Uvicorn ASGI server on port 8000.
"""

import os
import uvicorn
from signify_config import get_primary_lan_ip, load_network_config

if __name__ == "__main__":
    cfg = load_network_config()
    host = cfg.bind_host
    port = cfg.server_port
    os.environ["HOST"] = str(host)
    os.environ["PORT"] = str(port)
    lan_ip = get_primary_lan_ip()

    print("=" * 64)
    print("  Signify Platform - Production Ready Stack (mDNS Auto-Discovery)")
    print(f"  Local Browser:     http://localhost:{port}")
    print(f"  Wi-Fi / LAN Edge:  ws://{lan_ip}:{port}{cfg.ws_path}")
    print(f"  mDNS Service:      {cfg.service_name} ({cfg.service_type})")
    print(f"  Binding:           {host}:{port}")
    print("=" * 64)
    uvicorn.run("app.main:app", host=host, port=port, reload=True)
