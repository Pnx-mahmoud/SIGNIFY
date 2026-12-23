#!/usr/bin/env bash
# ==============================================================================
# Signify Camera CLI Wrapper
# ==============================================================================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="$(which python3 || echo /usr/bin/python3)"

# Try finding signify-camera.py
if [ -f "$SCRIPT_DIR/signify-camera.py" ]; then
    exec "$PYTHON_BIN" "$SCRIPT_DIR/signify-camera.py" "$@"
elif [ -f "/home/pi/signify/signify-camera.py" ]; then
    exec "$PYTHON_BIN" "/home/pi/signify/signify-camera.py" "$@"
elif [ -f "$(dirname "$SCRIPT_DIR")/signify/signify-camera.py" ]; then
    exec "$PYTHON_BIN" "$(dirname "$SCRIPT_DIR")/signify/signify-camera.py" "$@"
else
    # Fallback to direct signal/FIFO control
    CMD="${1:-status}"
    if [ "$CMD" = "pause" ]; then
        pkill -USR1 -f "rpi_edge_streamer.py" && echo "Paused Signify stream." || echo "Streamer not running."
    elif [ "$CMD" = "resume" ]; then
        pkill -USR2 -f "rpi_edge_streamer.py" && echo "Resumed Signify stream." || sudo systemctl start signify-edge || sudo systemctl start signify-streamer
    elif [ "$CMD" = "status" ]; then
        systemctl status signify-edge --no-pager 2>/dev/null || systemctl status signify-streamer --no-pager
    elif [ "$CMD" = "restart" ]; then
        sudo systemctl restart signify-edge 2>/dev/null || sudo systemctl restart signify-streamer
    fi
fi
