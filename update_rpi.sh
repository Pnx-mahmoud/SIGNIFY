#!/usr/bin/env bash
# ==============================================================================
# Signify - Safe Self-Validating Raspberry Pi Edge Streamer Updater
# Usage: curl -fsSL http://signify-server.local:8000/update_rpi.sh | bash
# ==============================================================================
set -e

BOOTSTRAP_HOST="${1:-signify-server.local}"
PORT="${SIGNIFY_PORT:-8000}"
SERVER_URL="http://${BOOTSTRAP_HOST}:${PORT}"

CURRENT_USER="${SUDO_USER:-$(whoami)}"
if [ "$CURRENT_USER" = "root" ]; then
    CURRENT_USER="pi"
fi
INSTALL_DIR="/home/${CURRENT_USER}/signify"
BACKUP_DIR="${INSTALL_DIR}/.backup_prev"
mkdir -p "$INSTALL_DIR" "$BACKUP_DIR"
cd "$INSTALL_DIR"

echo "[Signify] Backing up current edge scripts to ${BACKUP_DIR}..."
for fname in signify_config.py rpi_connection_manager.py rpi_edge_streamer.py; do
    if [ -f "${INSTALL_DIR}/${fname}" ]; then
        cp "${INSTALL_DIR}/${fname}" "${BACKUP_DIR}/${fname}"
    fi
done

echo "[Signify] Downloading latest edge modules from ${SERVER_URL}..."
for fname in signify_config.py rpi_connection_manager.py rpi_edge_streamer.py; do
    curl -fsSL "${SERVER_URL}/${fname}" -o "${INSTALL_DIR}/${fname}.tmp"
    mv "${INSTALL_DIR}/${fname}.tmp" "${INSTALL_DIR}/${fname}"
    echo "  -> Downloaded ${fname}"
done
chmod +x "${INSTALL_DIR}/rpi_edge_streamer.py"

echo "[Signify] Verifying Python imports on Raspberry Pi before service restart..."
if ! python3 -c "import signify_config, rpi_connection_manager, rpi_edge_streamer; print('EDGE_IMPORTS_OK')"; then
    echo "[Signify][ERROR] Import validation failed! Automatically reverting to previous working scripts..."
    for fname in signify_config.py rpi_connection_manager.py rpi_edge_streamer.py; do
        if [ -f "${BACKUP_DIR}/${fname}" ]; then
            cp "${BACKUP_DIR}/${fname}" "${INSTALL_DIR}/${fname}"
        fi
    done
    exit 1
fi

echo "[Signify] Restarting signify-streamer.service..."
SERVICE_NAME=""
if systemctl list-unit-files | grep -q signify-streamer.service; then
    SERVICE_NAME="signify-streamer.service"
    sudo systemctl restart signify-streamer.service
elif systemctl list-unit-files | grep -q signify-edge.service; then
    SERVICE_NAME="signify-edge.service"
    sudo systemctl restart signify-edge.service
else
    sudo pkill -f "rpi_edge_streamer.py" 2>/dev/null || true
    nohup python3 "${INSTALL_DIR}/rpi_edge_streamer.py" > /tmp/signify_streamer.log 2>&1 &
fi

sleep 4
if [ -n "$SERVICE_NAME" ]; then
    if sudo systemctl is-active --quiet "$SERVICE_NAME"; then
        echo "[Signify] ${SERVICE_NAME} is RUNNING cleanly."
        journalctl -u "$SERVICE_NAME" -n 25 --no-pager 2>/dev/null | grep -E "DIM_AUDIT|SENSOR_FOV|CONNECTED|Picamera2 initialized" || true
    else
        echo "[Signify][ERROR] ${SERVICE_NAME} failed to stay active! Recent service logs:"
        journalctl -u "$SERVICE_NAME" -n 30 --no-pager || true
        exit 1
    fi
fi
echo "[Signify] Update complete! Check http://${BOOTSTRAP_HOST}:${PORT}/api/camera/fov"
