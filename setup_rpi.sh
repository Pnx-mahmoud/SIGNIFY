#!/bin/bash
# ==============================================================================
# Signify - Raspberry Pi 4 Zero-Config mDNS Setup & Auto-Start Script (v4.0)
# ==============================================================================
set -e

BOOTSTRAP_HOST="${1:-signify-server.local}"
PORT="8000"
SERVER_URL="http://${BOOTSTRAP_HOST}:${PORT}"

echo "=========================================================="
echo "  Signify - Raspberry Pi 4 Edge Setup (v4.0 - mDNS Auto)"
echo "  Bootstrap Source : ${SERVER_URL}"
echo "  Discovery Mode   : Automatic mDNS (_signify._tcp.local.)"
echo "=========================================================="

echo "[1/6] Stopping existing streamer services and eliminating duplicate units..."
sudo systemctl stop signify-streamer.service signify-edge.service 2>/dev/null || true
sudo systemctl disable signify-edge.service 2>/dev/null || true
sudo rm -f /etc/systemd/system/signify-edge.service
sudo pkill -9 -f "rpi_edge_streamer.py" 2>/dev/null || true
sleep 1

echo "[2/6] Installing system & mDNS dependencies (avahi, zeroconf, OpenCV, websockets, psutil, Picamera2)..."
sudo apt-get update -y || true
sudo apt-get install -y avahi-daemon avahi-utils libnss-mdns python3-pip python3-opencv python3-numpy python3-psutil python3-picamera2 python3-zeroconf curl || true
sudo systemctl enable avahi-daemon 2>/dev/null || true
sudo systemctl start avahi-daemon 2>/dev/null || true
pip3 install websockets psutil zeroconf --break-system-packages 2>/dev/null || pip3 install websockets psutil zeroconf || true

# Ensure user is in video group
CURRENT_USER="${SUDO_USER:-$(whoami)}"
if [ "$CURRENT_USER" = "root" ]; then
    CURRENT_USER="pi"
fi
sudo usermod -aG video "$CURRENT_USER" || true

INSTALL_DIR="/home/${CURRENT_USER}/signify"
mkdir -p "$INSTALL_DIR"
cd "$INSTALL_DIR"

echo "[3/6] Downloading Signify edge modules and scripts..."
for fname in signify_config.py rpi_connection_manager.py rpi_edge_streamer.py setup_rpi_autostart.sh signify-camera.py signify-camera.sh; do
    if curl -fsS -O "${SERVER_URL}/${fname}"; then
        echo "      Downloaded ${fname}"
    else
        echo "      Warning: Could not download ${fname} from ${SERVER_URL}; keeping local copy if present."
    fi
done
chmod +x rpi_edge_streamer.py setup_rpi_autostart.sh signify-camera.py signify-camera.sh 2>/dev/null || true

# Install signify-camera CLI into /usr/local/bin for global SSH access
if [ -f "$INSTALL_DIR/signify-camera.sh" ]; then
    sudo cp "$INSTALL_DIR/signify-camera.sh" /usr/local/bin/signify-camera
    sudo chmod +x /usr/local/bin/signify-camera
fi

echo "[4/6] Writing zero-config mDNS streamer configuration (no hardcoded laptop IP)..."
cat <<EOF > "$INSTALL_DIR/rpi_config.json"
{
  "platform": "Signify",
  "discovery_mode": "auto",
  "service_type": "_signify._tcp.local.",
  "service_name": "Signify Main Server",
  "mdns_hostname": "signify-server.local",
  "health_endpoint": "/health",
  "ws_path": "/ws/stream",
  "server_port": ${PORT}
}
EOF
chown "$CURRENT_USER":"$CURRENT_USER" "$INSTALL_DIR/rpi_config.json" 2>/dev/null || true

sudo mkdir -p /etc/signify
cat <<EOF | sudo tee /etc/signify/streamer.conf > /dev/null
# Signify Edge Streamer Configuration (Automatic mDNS Discovery)
SIGNIFY_DISCOVERY_MODE="auto"
SIGNIFY_SERVICE_TYPE="_signify._tcp.local."
SIGNIFY_SERVICE_NAME="Signify Main Server"
SIGNIFY_MDNS_HOSTNAME="signify-server.local"
SIGNIFY_PORT="${PORT}"
EOF

echo "[5/6] Installing single canonical auto-start systemd service (signify-streamer.service)..."
SERVICE_PATH="/etc/systemd/system/signify-streamer.service"
PYTHON_BIN="$(which python3 || echo /usr/bin/python3)"
sudo bash -c "cat <<EOF > $SERVICE_PATH
[Unit]
Description=Signify - Raspberry Pi 4 Direct Camera Streamer (mDNS Auto-Discovery)
After=network-online.target avahi-daemon.service time-sync.target
Wants=network-online.target avahi-daemon.service

[Service]
Type=simple
User=${CURRENT_USER}
Group=video
WorkingDirectory=${INSTALL_DIR}
EnvironmentFile=-/etc/signify/streamer.conf
ExecStart=${PYTHON_BIN} ${INSTALL_DIR}/rpi_edge_streamer.py
Restart=always
RestartSec=3s
Environment=PYTHONUNBUFFERED=1
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
Alias=signify-edge.service
EOF"

sudo systemctl daemon-reload
sudo systemctl enable signify-streamer.service
sudo systemctl restart signify-streamer.service

echo "[6/6] Setup complete!"
echo "=========================================================="
echo "  SUCCESS! Signify Edge Streamer is active with mDNS."
echo ""
echo "  * Auto-start & zero-config mDNS discovery ACTIVE:"
echo "    The Pi will automatically discover the Signify server on"
echo "    your LAN even when the laptop's DHCP IP address changes."
echo ""
echo "  * Check service status : sudo systemctl status signify-streamer"
echo "  * View live logs       : sudo journalctl -u signify-streamer -f"
echo "  * Test mDNS visibility : avahi-browse -rt _signify._tcp"
echo "  * Stream control CLI   : sudo signify-camera [status|pause|resume|restart]"
echo "=========================================================="
