#!/usr/bin/env bash
# ==============================================================================
# Signify - Raspberry Pi Auto-Start on Power-on Setup Script (v4.0 - mDNS)
# ==============================================================================
# Configures a single canonical systemd service (signify-streamer.service)
# with automatic mDNS (_signify._tcp.local.) server discovery.
#
# Usage:
#   sudo bash setup_rpi_autostart.sh
#   sudo bash setup_rpi_autostart.sh [OPTIONAL_FALLBACK_HOSTNAME]
# ==============================================================================

set -e

if [ "$EUID" -ne 0 ]; then
  echo "[ERROR] Please run this setup script with sudo:"
  echo "  sudo bash setup_rpi_autostart.sh"
  exit 1
fi

echo "======================================================================"
echo "  Signify - Raspberry Pi 4 Auto-Start Setup (mDNS Auto-Discovery)"
echo "======================================================================"

ACTUAL_USER="${SUDO_USER:-$(whoami)}"
if [ "$ACTUAL_USER" = "root" ]; then
  ACTUAL_USER="pi"
fi
USER_HOME=$(eval echo "~$ACTUAL_USER")

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_DIR="$SCRIPT_DIR"

if [ ! -f "$TARGET_DIR/rpi_edge_streamer.py" ]; then
  TARGET_DIR="$USER_HOME/signify"
fi

mkdir -p "$TARGET_DIR"
for fname in signify_config.py rpi_connection_manager.py rpi_edge_streamer.py signify-camera.py signify-camera.sh; do
  if [ -f "$SCRIPT_DIR/$fname" ] && [ "$SCRIPT_DIR" != "$TARGET_DIR" ]; then
    cp "$SCRIPT_DIR/$fname" "$TARGET_DIR/"
  fi
done
chmod +x "$TARGET_DIR/rpi_edge_streamer.py" "$TARGET_DIR/signify-camera.py" "$TARGET_DIR/signify-camera.sh" 2>/dev/null || true

if [ -f "$TARGET_DIR/signify-camera.sh" ]; then
  cp "$TARGET_DIR/signify-camera.sh" /usr/local/bin/signify-camera
  chmod +x /usr/local/bin/signify-camera
fi

echo "[INFO] Stopping old/duplicate streamer services..."
systemctl stop signify-streamer.service signify-edge.service 2>/dev/null || true
systemctl disable signify-edge.service 2>/dev/null || true
rm -f /etc/systemd/system/signify-edge.service
pkill -9 -f "rpi_edge_streamer.py" 2>/dev/null || true
sleep 1

usermod -aG video "$ACTUAL_USER" || true

OPTIONAL_FALLBACK_HOST="${1:-}"
mkdir -p /etc/signify
CONF_FILE="/etc/signify/streamer.conf"

cat <<EOF > "$CONF_FILE"
# Signify Edge Streamer Configuration (mDNS Auto-Discovery)
SIGNIFY_DISCOVERY_MODE="auto"
SIGNIFY_SERVICE_TYPE="_signify._tcp.local."
SIGNIFY_SERVICE_NAME="Signify Main Server"
SIGNIFY_MDNS_HOSTNAME="signify-server.local"
SIGNIFY_PORT="8000"
EOF

if [ -n "$OPTIONAL_FALLBACK_HOST" ]; then
  CLEAN_HOST="${OPTIONAL_FALLBACK_HOST#ws://}"
  CLEAN_HOST="${CLEAN_HOST#wss://}"
  CLEAN_HOST="${CLEAN_HOST#http://}"
  CLEAN_HOST="${CLEAN_HOST#https://}"
  CLEAN_HOST="${CLEAN_HOST%%/*}"
  CLEAN_HOST="${CLEAN_HOST%%:*}"
  echo "SIGNIFY_FALLBACK_HOST=\"$CLEAN_HOST\"" >> "$CONF_FILE"
  echo "[INFO] Configured optional fallback host: $CLEAN_HOST (mDNS remains primary)"
else
  echo "[INFO] Zero-config mDNS auto-discovery configured (no static IP stored)."
fi

cat <<EOF > "$TARGET_DIR/rpi_config.json"
{
  "platform": "Signify",
  "discovery_mode": "auto",
  "service_type": "_signify._tcp.local.",
  "service_name": "Signify Main Server",
  "mdns_hostname": "signify-server.local",
  "health_endpoint": "/health",
  "ws_path": "/ws/stream",
  "server_port": 8000,
  "autostart": true
}
EOF
chown "$ACTUAL_USER":"$ACTUAL_USER" "$TARGET_DIR/rpi_config.json" 2>/dev/null || true

echo "[INFO] Checking Python & mDNS (Avahi/zeroconf) dependencies..."
apt-get update -y || true
apt-get install -y avahi-daemon avahi-utils libnss-mdns python3-pip python3-opencv python3-psutil python3-picamera2 python3-zeroconf || true
systemctl enable avahi-daemon 2>/dev/null || true
systemctl start avahi-daemon 2>/dev/null || true
python3 -c "import websockets, cv2, psutil, zeroconf" 2>/dev/null || {
  pip3 install websockets psutil zeroconf --break-system-packages 2>/dev/null || pip3 install websockets psutil zeroconf || true
}

SERVICE_PATH="/etc/systemd/system/signify-streamer.service"
PYTHON_BIN="$(which python3 || echo /usr/bin/python3)"

echo "[INFO] Installing single canonical systemd service at $SERVICE_PATH..."
cat <<EOF > "$SERVICE_PATH"
[Unit]
Description=Signify - Raspberry Pi 4 Direct Camera Streamer (mDNS Auto-Discovery)
After=network-online.target avahi-daemon.service time-sync.target
Wants=network-online.target avahi-daemon.service

[Service]
Type=simple
User=$ACTUAL_USER
Group=video
WorkingDirectory=$TARGET_DIR
EnvironmentFile=-/etc/signify/streamer.conf
ExecStart=$PYTHON_BIN $TARGET_DIR/rpi_edge_streamer.py
Restart=always
RestartSec=3s
Environment=PYTHONUNBUFFERED=1
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
Alias=signify-edge.service
EOF

systemctl daemon-reload
systemctl enable signify-streamer.service
systemctl restart signify-streamer.service

sleep 2
if systemctl is-active --quiet signify-streamer.service; then
  echo "  [SUCCESS] signify-streamer.service is ACTIVE and discovering server via mDNS!"
else
  echo "  [NOTE] Service registered and enabled. Will auto-discover and stream upon boot."
fi

echo ""
echo "======================================================================"
echo "  SUCCESS! Raspberry Pi 4 configured for Zero-Config Auto-Streaming!"
echo "======================================================================"
echo "  Useful commands:"
echo "    Check stream status : sudo systemctl status signify-streamer"
echo "    View live logs      : sudo journalctl -u signify-streamer -f"
echo "    Test mDNS browse    : avahi-browse -rt _signify._tcp"
echo "    CLI control         : sudo signify-camera [status|pause|resume|restart]"
echo "======================================================================"
