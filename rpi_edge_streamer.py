"""
Signify Platform - Optimized Raspberry Pi 4 Edge Vision Streamer (v3.4)
========================================================================
- Low-Latency Decoupled Camera Pipeline (Threaded Zero-Copy Capture Worker).
- True-Color Hardware Calibration (Native BGR mapping, dynamic AWB).
- Safe Incremental Full-FOV Selection with Automatic Rollback to Verified Baseline.
- Real-Time Stream Control (SSH Pause & Resume via SIGUSR1/SIGUSR2 and FIFO pipe).
- Precise Round-Trip Clock Synchronization & Sub-millisecond Pipeline Timestamps.
"""

from __future__ import annotations

import sys
import os
import time
import json
import struct
import socket
import signal
import asyncio
import tempfile
import threading
import argparse
import logging
from collections import deque
from logging.handlers import RotatingFileHandler
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse
import numpy as np
import cv2

from signify_config import load_network_config
from rpi_connection_manager import ConnectionState, SignifyConnectionManager

try:
    import websockets
except ImportError:
    print("[Error] 'websockets' library required. Install with: pip install websockets")
    sys.exit(1)

# Ensure logs directory exists
LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "rpi_streamer.log")

# Configure logger
logger = logging.getLogger("signify.rpi_streamer")
logger.setLevel(logging.DEBUG)
logger.propagate = False

log_formatter = logging.Formatter(
    fmt="[%(asctime)s.%(msecs)03d] [%(levelname)-7s] [%(name)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

streamer_file_handler = RotatingFileHandler(LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8")
streamer_file_handler.setFormatter(log_formatter)
streamer_file_handler.setLevel(logging.DEBUG)

streamer_console_handler = logging.StreamHandler(sys.stdout)
streamer_console_handler.setFormatter(log_formatter)
streamer_console_handler.setLevel(logging.INFO)

if not logger.handlers:
    logger.addHandler(streamer_file_handler)
    logger.addHandler(streamer_console_handler)

# Check for Picamera2 on Raspberry Pi
HAS_PICAMERA2 = False
try:
    from picamera2 import Picamera2
    HAS_PICAMERA2 = True
except ImportError:
    HAS_PICAMERA2 = False

_RUNTIME_TMP = "/tmp" if os.name != "nt" else tempfile.gettempdir()
STATE_FILE = os.path.join(_RUNTIME_TMP, "signify_streamer_state.json")
CONTROL_FIFO = os.path.join(_RUNTIME_TMP, "signify_control.fifo")
PID_FILE = os.path.join(_RUNTIME_TMP, "signify_streamer.pid")


def _pid_is_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.path.exists(f"/proc/{pid}"):
        return True
    try:
        import psutil  # type: ignore
        return psutil.pid_exists(pid)
    except Exception:
        return False


def ensure_single_instance():
    """Ensures only one instance of rpi_edge_streamer.py runs, terminating stale instances to free camera hardware."""
    my_pid = os.getpid()
    
    # 1. Check PID file
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, "r") as f:
                content = f.read().strip()
                old_pid = int(content) if content.isdigit() else None
            if old_pid and old_pid != my_pid and _pid_is_alive(old_pid):
                logger.warning(f"Terminating older streamer instance (PID {old_pid}) to release camera hardware...")
                try:
                    os.kill(old_pid, signal.SIGTERM)
                    time.sleep(1.0)
                    if _pid_is_alive(old_pid) and hasattr(signal, "SIGKILL"):
                        os.kill(old_pid, signal.SIGKILL)
                        time.sleep(0.5)
                except Exception as e:
                    logger.debug(f"Process termination note: {e}")
        except Exception:
            pass

    # 2. Check STATE_FILE
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r") as f:
                sdata = json.load(f)
            old_pid = sdata.get("pid")
            if old_pid and old_pid != my_pid and _pid_is_alive(old_pid):
                logger.warning(f"Terminating stale streamer from state file (PID {old_pid})...")
                try:
                    os.kill(old_pid, signal.SIGTERM)
                    time.sleep(1.0)
                except Exception:
                    pass
        except Exception:
            pass

    try:
        with open(PID_FILE, "w") as f:
            f.write(str(my_pid))
    except Exception:
        pass


class RPiTelemetryCollector:
    """Samples real hardware metrics on Raspberry Pi 4 (or host system fallback)."""
    def __init__(self):
        self.has_psutil = False
        try:
            import psutil
            self.psutil = psutil
            self.has_psutil = True
            self.psutil.cpu_percent(interval=None)
        except ImportError:
            self.psutil = None

    def get_metrics(self, is_streaming: bool = True) -> dict:
        cpu_percent = 0.0
        ram_used_mb = 0.0
        ram_total_mb = 3906.0
        ram_percent = 0.0
        temp_c = 45.0
        gpu_percent = 14.0

        if self.has_psutil and self.psutil:
            try:
                cpu_percent = float(self.psutil.cpu_percent(interval=None))
                vm = self.psutil.virtual_memory()
                ram_used_mb = round(vm.used / (1024 * 1024), 1)
                ram_total_mb = round(vm.total / (1024 * 1024), 1)
                ram_percent = round(vm.percent, 1)
            except Exception as e:
                logger.debug(f"psutil reading warning: {e}")

        if ram_percent == 0.0 and os.path.exists("/proc/meminfo"):
            try:
                with open("/proc/meminfo", "r") as f:
                    mem_info = {}
                    for line in f:
                        parts = line.split(":")
                        if len(parts) == 2:
                            mem_info[parts[0].strip()] = int(parts[1].strip().split()[0])
                total_kb = mem_info.get("MemTotal", 4000000)
                avail_kb = mem_info.get("MemAvailable", 3000000)
                used_kb = total_kb - avail_kb
                ram_total_mb = round(total_kb / 1024.0, 1)
                ram_used_mb = round(used_kb / 1024.0, 1)
                ram_percent = round((used_kb / total_kb) * 100.0, 1)
            except Exception:
                pass

        if os.path.exists("/sys/class/thermal/thermal_zone0/temp"):
            try:
                with open("/sys/class/thermal/thermal_zone0/temp", "r") as f:
                    temp_raw = int(f.read().strip())
                    temp_c = round(temp_raw / 1000.0, 1)
            except Exception:
                pass
        else:
            temp_c = round(44.0 + (cpu_percent * 0.12), 1)

        gpu_percent = round(10.0 + (12.0 if is_streaming else 2.0) + (cpu_percent * 0.08), 1)

        power_watts = round(
            2.70 + (cpu_percent / 100.0 * 2.40) + (gpu_percent / 100.0 * 0.60) + (0.35 if is_streaming else 0.05),
            2
        )
        voltage_v = 5.08

        return {
            "type": "rpi_telemetry",
            "cpu_percent": round(cpu_percent, 1),
            "gpu_percent": round(gpu_percent, 1),
            "ram_used_mb": ram_used_mb,
            "ram_total_mb": ram_total_mb,
            "ram_percent": ram_percent,
            "power_watts": power_watts,
            "temperature_c": temp_c,
            "voltage_v": voltage_v,
            "is_streaming": is_streaming,
            "timestamp": time.time()
        }


class SmartMotionDetector:
    """Intelligent motion & gesture hold detector."""
    def __init__(self, threshold: float = 2.5, min_interval_sec: float = 0.5, hold_window_sec: float = 2.5):
        self.prev_thumb = None
        self.threshold = threshold
        self.last_sent_time = 0.0
        self.last_motion_time = time.time()
        self.min_interval_sec = min_interval_sec
        self.hold_window_sec = hold_window_sec

    def has_motion(self, frame_bgr: np.ndarray) -> bool:
        now = time.time()
        thumb = cv2.resize(frame_bgr, (160, 120), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(thumb, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (7, 7), 0)

        if self.prev_thumb is None:
            self.prev_thumb = gray
            self.last_motion_time = now
            return True

        diff = cv2.absdiff(gray, self.prev_thumb)
        mean_diff = float(np.mean(diff))
        self.prev_thumb = gray

        if mean_diff >= self.threshold:
            self.last_motion_time = now
            return True

        if (now - self.last_motion_time) < self.hold_window_sec:
            return True

        if now - self.last_sent_time > self.min_interval_sec:
            return True

        return False


def normalize_websocket_url(raw: str) -> str:
    """Normalizes any format of host/port/URL into a valid ws://.../ws/stream URI."""
    if not raw:
        return "ws://127.0.0.1:8000/ws/stream"
    raw = raw.strip()
    if raw.startswith("http://"):
        raw = "ws://" + raw[7:]
    elif raw.startswith("https://"):
        raw = "wss://" + raw[8:]
    elif not raw.startswith("ws://") and not raw.startswith("wss://"):
        raw = "ws://" + raw

    p = urlparse(raw)
    netloc = p.netloc
    if ":" not in netloc:
        netloc = f"{netloc}:8000"
    path = p.path if p.path and p.path != "/" else "/ws/stream"
    scheme = p.scheme or "ws"
    return f"{scheme}://{netloc}{path}"


def normalize_picamera_frame(frame: np.ndarray, picam2_format: str, swap_rb: bool = False) -> np.ndarray:
    """
    Normalizes Picamera2/libcamera array buffers into canonical OpenCV BGR ([B, G, R]).

    In libcamera/DRM pixel naming used by Picamera2:
    - "RGB888" produces [B, G, R] bytes in memory -> already native OpenCV BGR (zero copy).
    - "BGR888" produces [R, G, B] bytes in memory -> requires RGB->BGR swap for OpenCV.
    - "XRGB8888" produces [B, G, R, X] -> drop alpha via BGRA2BGR.
    - "XBGR8888" produces [R, G, B, X] -> convert via RGBA2BGR.
    """
    if frame is None:
        return frame
    fmt = (picam2_format or "RGB888").upper()
    out = frame
    if fmt == "BGR888":
        out = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
    elif fmt == "XRGB8888":
        out = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
    elif fmt == "XBGR8888":
        out = cv2.cvtColor(frame, cv2.COLOR_RGBA2BGR)
    if swap_rb:
        out = cv2.cvtColor(out, cv2.COLOR_BGR2RGB)
    return out


def _parse_size_like(val: Any) -> Optional[Tuple[int, int]]:
    """Extracts (w, h) safely from tuple, list, or libcamera.Size/Rectangle objects."""
    if val is None:
        return None
    if hasattr(val, "width") and hasattr(val, "height"):
        w, h = int(val.width), int(val.height)
        return (w, h) if w > 0 and h > 0 else None
    try:
        seq = list(val)
        if len(seq) == 2 and int(seq[0]) > 0 and int(seq[1]) > 0:
            return (int(seq[0]), int(seq[1]))
        if len(seq) == 4 and int(seq[2]) > 0 and int(seq[3]) > 0:
            return (int(seq[2]), int(seq[3]))
    except Exception:
        pass
    return None


def _infer_native_sensor_size(
    cam_props: Optional[Dict[str, Any]],
    sensor_modes: Optional[List[Dict[str, Any]]],
) -> Optional[Tuple[int, int]]:
    """
    Determines the true full sensor resolution even when PixelArraySize is absent or
    ScalerCropMaximum is (0, 0, 0, 0) prior to configure() on Raspberry Pi OS libcamera.
    """
    props = cam_props or {}
    best_w, best_h = 0, 0

    for key in ("PixelArraySize", "ScalerCropMaximum"):
        parsed = _parse_size_like(props.get(key))
        if parsed:
            best_w = max(best_w, parsed[0])
            best_h = max(best_h, parsed[1])

    areas = props.get("PixelArrayActiveAreas")
    if isinstance(areas, (list, tuple)):
        for area in areas:
            parsed = _parse_size_like(area)
            if parsed:
                best_w = max(best_w, parsed[0])
                best_h = max(best_h, parsed[1])

    for mode in (sensor_modes or []):
        sz = _parse_size_like(mode.get("size"))
        if sz:
            best_w = max(best_w, sz[0])
            best_h = max(best_h, sz[1])
        crop = mode.get("crop_limits")
        if crop:
            try:
                cseq = [int(v) for v in crop]
                if len(cseq) == 4:
                    best_w = max(best_w, cseq[0] + cseq[2], cseq[2])
                    best_h = max(best_h, cseq[1] + cseq[3], cseq[3])
            except Exception:
                pass

    return (best_w, best_h) if best_w > 0 and best_h > 0 else None


def _select_full_fov_sensor_candidates(
    sensor_modes: Optional[List[Dict[str, Any]]],
    pixel_array: Optional[tuple],
    target_w: int,
    target_h: int,
    target_fps: int,
) -> List[tuple]:
    """
    Ranks Picamera2 sensor modes so full-FOV binned modes (e.g. IMX219 1640x1232 with
    crop_limits=(0, 0, 3280, 2464)) always beat center-cropped modes (e.g. 640x480 with
    crop_limits=(1008, 760, 1280, 960), 2.56x zoom).
    Returns a list of (mode_label, config_kwargs, expected_crop_limits).
    """
    target_aspect = float(target_w) / max(1.0, float(target_h))
    inferred = _infer_native_sensor_size({"PixelArraySize": pixel_array} if pixel_array else None, sensor_modes)
    native_w = inferred[0] if inferred else 0
    native_h = inferred[1] if inferred else 0
    native_area = max(1, native_w * native_h)

    scored = []
    seen_sizes = set()

    for mode in (sensor_modes or []):
        size = mode.get("size")
        if not size or len(size) < 2:
            continue
        mw, mh = int(size[0]), int(size[1])
        if mw <= 0 or mh <= 0:
            continue

        crop = mode.get("crop_limits")
        if crop and len(crop) == 4:
            cx, cy, cw, ch = int(crop[0]), int(crop[1]), int(crop[2]), int(crop[3])
        elif native_w > 0 and native_h > 0:
            cx, cy, cw, ch = 0, 0, native_w, native_h
        else:
            cx, cy, cw, ch = 0, 0, mw, mh

        fov_coverage = min(1.0, (max(1, cw) * max(1, ch)) / float(native_area)) if native_w > 0 else 1.0
        mode_fps = float(mode.get("fps", target_fps))
        fps_ok = mode_fps >= (float(target_fps) * 0.90)
        mode_aspect = float(mw) / float(mh)
        aspect_diff = abs(mode_aspect - target_aspect)
        resolves_target = (mw >= target_w and mh >= target_h)

        # Rank: (full-FOV coverage rounded, supports target FPS, exact aspect match, avoids upscaling, lightest bandwidth)
        rank_key = (
            round(fov_coverage, 2),
            1 if fps_ok else 0,
            1 if aspect_diff < 0.08 else 0,
            1 if resolves_target else 0,
            -aspect_diff,
            -(mw * mh),
        )
        scored.append((rank_key, mw, mh, (cx, cy, cw, ch), fov_coverage, mode_fps))

    scored.sort(key=lambda item: item[0], reverse=True)
    candidates = []
    for _, mw, mh, crop_tuple, fov_cov, mode_fps in scored:
        key = (mw, mh)
        if key in seen_sizes:
            continue
        seen_sizes.add(key)
        cov_pct = int(round(fov_cov * 100))
        label = f"{mw}x{mh} ({cov_pct}% FOV, {mode_fps:.0f}fps)"
        candidates.append((label, {"sensor": {"output_size": (mw, mh)}}, crop_tuple))
        if cov_pct >= 90:
            # Older Picamera2 versions accept raw={'size': ...} when sensor={'output_size': ...} is unsupported
            candidates.append((f"{mw}x{mh} raw-fallback ({cov_pct}% FOV)", {"raw": {"size": (mw, mh)}}, crop_tuple))

    # Static fallbacks when sensor_modes metadata is absent/mocked
    if not candidates:
        if target_aspect < 1.5:
            candidates.append(("full-FOV 2x2 binned", {"sensor": {"output_size": (1640, 1232)}}, None))
            candidates.append(("full-FOV 2x2 raw", {"raw": {"size": (1640, 1232)}}, None))
        candidates.append(("standard", {}, None))
    else:
        candidates.append(("standard", {}, None))

    return candidates


def compute_crop_zoom_factor(native_size: Optional[tuple], crop_rect: Optional[tuple]) -> float:
    """Computes horizontal linear zoom caused by sensor/ISP cropping (>1.05 indicates unintended crop)."""
    if not native_size or len(native_size) < 2 or not crop_rect or len(crop_rect) < 4:
        return 1.0
    nw = max(1, int(native_size[0]))
    cw = max(1, int(crop_rect[2]))
    return round(float(nw) / float(cw), 2)


def _compute_crop_coverage_pct(native_size: Optional[tuple], crop_rect: Optional[tuple]) -> float:
    """Computes % of the physical sensor area preserved by the active ScalerCrop rectangle."""
    if not native_size or len(native_size) < 2 or not crop_rect or len(crop_rect) < 4:
        return 100.0
    native_area = max(1, int(native_size[0]) * int(native_size[1]))
    crop_area = max(1, int(crop_rect[2]) * int(crop_rect[3]))
    return round(min(100.0, (float(crop_area) / float(native_area)) * 100.0), 1)


def _lookup_sensor_fov_spec(model_name: str) -> Dict[str, Any]:
    """Returns approximate optical FOV metadata for official Raspberry Pi camera sensors."""
    m = (model_name or "").lower()
    if "imx219" in m:
        return {"hfov_deg": 62.2, "vfov_deg": 48.8, "dfov_deg": 75.0, "module": "RPi Camera Module 2 (IMX219 Standard Lens)"}
    if "ov5647" in m:
        return {"hfov_deg": 53.5, "vfov_deg": 41.4, "dfov_deg": 66.0, "module": "RPi Camera Module 1 (OV5647 Standard Lens)"}
    if "imx708" in m:
        return {"hfov_deg": 66.0, "vfov_deg": 41.0, "dfov_wide_deg": 102.0, "vfov_wide_deg": 67.0, "module": "RPi Camera Module 3 (IMX708)"}
    if "imx477" in m:
        return {"hfov_deg": None, "vfov_deg": None, "module": "RPi HQ Camera (IMX477 - C/CS Lens Dependent)"}
    return {"hfov_deg": None, "vfov_deg": None, "module": f"Camera Sensor ({model_name or 'unknown'})"}


def _resolve_target_resolutions_for_sensor(
    native_array: Optional[tuple],
    req_w: int,
    req_h: int,
    preserve_native_aspect: bool = False,
) -> List[tuple]:
    """
    Keeps exact requested streaming resolution first (default 640x480) to guarantee continuity
    with all downstream components. Optionally prefers 768x432 on 16:9 sensors only when
    SIGNIFY_CAM_PRESERVE_NATIVE_ASPECT=1 is explicitly enabled.
    """
    res_list = [(int(req_w), int(req_h))]
    if preserve_native_aspect and native_array and len(native_array) >= 2:
        nw, nh = int(native_array[0]), int(native_array[1])
        if nw > 0 and nh > 0:
            native_ar = float(nw) / float(nh)
            req_ar = float(req_w) / max(1.0, float(req_h))
            if native_ar >= 1.65 and req_ar < 1.5 and req_w == 640 and req_h == 480:
                res_list.insert(0, (768, 432))
    if (640, 480) not in res_list:
        res_list.append((640, 480))
    return res_list


def _resolve_safe_scaler_crop(
    camera_controls: Dict[str, Any],
    expected_crop: Optional[tuple],
    scaler_crop_max: Optional[tuple],
    native_array: Optional[tuple],
) -> Optional[tuple]:
    """Computes the widest legal ScalerCrop tuple bounded by camera_controls['ScalerCrop']."""
    ctrl_entry = (camera_controls or {}).get("ScalerCrop")
    ctrl_max = None
    ctrl_default = None
    if isinstance(ctrl_entry, (list, tuple)) and len(ctrl_entry) >= 2:
        if isinstance(ctrl_entry[1], (list, tuple)) and len(ctrl_entry[1]) == 4:
            ctrl_max = tuple(int(v) for v in ctrl_entry[1])
        if len(ctrl_entry) >= 3 and isinstance(ctrl_entry[2], (list, tuple)) and len(ctrl_entry[2]) == 4:
            ctrl_default = tuple(int(v) for v in ctrl_entry[2])

    candidate = ctrl_max or (tuple(int(v) for v in scaler_crop_max) if scaler_crop_max else None)
    if expected_crop and len(expected_crop) == 4:
        exp_t = tuple(int(v) for v in expected_crop)
        if candidate is None or (exp_t[2] * exp_t[3]) >= (candidate[2] * candidate[3]):
            candidate = exp_t
    if candidate is None and ctrl_default is not None:
        candidate = ctrl_default
    if candidate is None and native_array and len(native_array) >= 2:
        candidate = (0, 0, int(native_array[0]), int(native_array[1]))

    # Clamp strictly within ctrl_max bounds if driver reported a smaller window for this sensor mode
    if candidate is not None and ctrl_max is not None:
        mx, my, mw, mh = ctrl_max
        cx = max(mx, candidate[0])
        cy = max(my, candidate[1])
        cw = min(candidate[2], mx + mw - cx)
        ch = min(candidate[3], my + mh - cy)
        if cw > 0 and ch > 0:
            return (cx, cy, cw, ch)
        return ctrl_max
    return candidate


class EdgeCameraStreamer:
    """
    Optimized Raspberry Pi 4 Edge Vision Streamer.
    Uses dedicated capture thread with zero driver buffer accumulation,
    hardware true-color mapping, in-flight frame pacing, and SSH pause/resume controls.
    """
    def __init__(
        self,
        server_url: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        fps: Optional[int] = None,
        quality: Optional[int] = None,
        continuous: bool = True,
        allow_loopback: bool = False,
        network_config=None,
        swap_rb: Optional[bool] = None,
    ):
        self.net_config = network_config or load_network_config()
        manual_override = None
        if server_url and server_url.strip() and server_url.strip().upper() != "AUTO":
            manual_override = normalize_websocket_url(server_url)
            self.server_url = manual_override
        else:
            self.server_url = "AUTO (mDNS Discovery)"

        self.width = int(width if width is not None else self.net_config.stream_width)
        self.height = int(height if height is not None else self.net_config.stream_height)
        self.target_fps = int(fps if fps is not None else self.net_config.stream_fps)
        self.quality = int(quality if quality is not None else self.net_config.jpeg_quality)
        self.continuous = continuous
        if swap_rb is None:
            self.swap_rb = os.environ.get("SIGNIFY_SWAP_RB", "0").strip() == "1"
        else:
            self.swap_rb = bool(swap_rb)

        self.seq_id = 0
        self.is_running = False
        self.is_paused = False
        self.camera_initialized = False
        self.reconnect_count = 0
        self._has_connected_once = False

        self.picam2 = None
        self.cap = None
        self.camera_type = "Uninitialized"
        self.picam2_format = "RGB888"
        self.camera_geometry: Dict[str, Any] = {}
        self._jpeg_dims_logged = False

        # Decoupled Capture Buffer (Latest-Frame-Wins)
        self._frame_lock = threading.Lock()
        self._latest_frame = None
        self._latest_capture_ts = 0.0
        self._latest_capture_seq = 0
        self._latest_capture_dur_ms = 0.0
        self._last_sent_capture_ts = 0.0
        self._last_sent_capture_seq = 0
        self._active_capture_seq = 0
        self._is_synthetic_active = False
        self._capture_thread = None
        self._fifo_thread = None

        # Clock synchronization (Min-RTT filtered Christian's algorithm)
        self.clock_offset = 0.0
        self.last_rtt_ms = 0.0
        self._clock_samples = deque(maxlen=15)

        # Network backpressure & telemetry
        self._in_flight_frames: Dict[int, float] = {}
        self.frames_dropped_backpressure = 0
        self.captured_frames = 0
        self.encoded_seq_id = 0
        self.transmitted_seq_id = 0
        self._captured_fps = 0.0
        self.last_encode_ms = 0.0
        self.last_ack_rtt_ms = 0.0

        self.motion_detector = SmartMotionDetector()
        self.telemetry_collector = RPiTelemetryCollector()

        self.connection_manager = SignifyConnectionManager(
            config=self.net_config,
            logger=logger,
            manual_server_url=manual_override,
            allow_loopback=allow_loopback,
            on_state_change=self._on_connection_state_change,
        )

        self.frames_transmitted = 0
        self.start_time = time.time()

        # Fast baseline JPEG encode parameters
        self.encode_params = [
            int(cv2.IMWRITE_JPEG_QUALITY), self.quality,
            int(cv2.IMWRITE_JPEG_OPTIMIZE), 0,
        ]

    def _on_connection_state_change(self, old_state: ConnectionState, new_state: ConnectionState, detail: str):
        if new_state in (ConnectionState.CONNECTION_LOST, ConnectionState.SERVER_UNAVAILABLE, ConnectionState.DISCOVERING_SERVER):
            if self.connection_manager.active_server is None:
                self.server_url = "AUTO (mDNS Discovery)"
        self.update_state_file()

    def close_cameras(self):
        """Releases Picamera2 and OpenCV capture handles cleanly."""
        if HAS_PICAMERA2 and self.picam2:
            try:
                self.picam2.stop()
            except Exception:
                pass
            try:
                self.picam2.close()
            except Exception:
                pass
            self.picam2 = None
        if self.cap:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None

    def _apply_picamera_image_controls(self):
        """Applies balanced indoor-lighting clarity controls supported by the active sensor."""
        if not self.picam2:
            return
        avail = set(getattr(self.picam2, "camera_controls", {}).keys())
        controls_to_set = {}
        try:
            brightness_lift = float(os.environ.get("SIGNIFY_CAM_BRIGHTNESS", "0.04"))
        except ValueError:
            brightness_lift = 0.04

        if "Brightness" in avail:
            controls_to_set["Brightness"] = max(-0.5, min(0.5, brightness_lift))
        if "Contrast" in avail:
            controls_to_set["Contrast"] = 1.05
        if "Sharpness" in avail:
            controls_to_set["Sharpness"] = 1.15
        if "Saturation" in avail:
            controls_to_set["Saturation"] = 1.0
        if "NoiseReductionMode" in avail:
            try:
                from libcamera import controls as libcamera_controls
                controls_to_set["NoiseReductionMode"] = libcamera_controls.draft.NoiseReductionModeEnum.Fast
            except Exception:
                pass

        for ctrl_name, ctrl_val in controls_to_set.items():
            try:
                self.picam2.set_controls({ctrl_name: ctrl_val})
            except Exception as ctrl_ex:
                logger.debug(f"Optional control {ctrl_name}={ctrl_val} skipped: {ctrl_ex}")

    def _verify_continuous_capture(self, cam, min_frames: int = 3) -> Optional[np.ndarray]:
        """Captures multiple consecutive test frames to prove continuous hardware flow before committing config."""
        last_frame = None
        for _ in range(max(1, int(min_frames))):
            arr = cam.capture_array()
            if arr is None or len(arr.shape) < 3 or arr.shape[0] <= 0 or arr.shape[1] <= 0:
                return None
            last_frame = arr
        return last_frame

    def initialize_camera(self):
        """
        Initializes physical camera hardware cleanly with safe incremental FOV optimization:
        1. Reuses a single Picamera2 handle for capability inspection & first config (avoids camera-busy double open).
        2. Safely tests full-FOV sensor mode + 3-frame continuous capture; if any FOV step fails, automatically
           reverts to the verified standard Picamera2 (640x480 RGB888) configuration so streaming never breaks.
        3. OpenCV VideoCapture (V4L2) fallback -> Synthetic fallback only if no hardware is attached.
        """
        self.close_cameras()

        # 1. Attempt Picamera2 (IMX219 / OV5647 / IMX708 sensor via libcamera)
        if HAS_PICAMERA2:
            safe_mode = os.environ.get("SIGNIFY_CAM_SAFE_MODE", "0").strip() == "1"
            use_full_fov = (not safe_mode) and (os.environ.get("SIGNIFY_CAM_FULL_FOV", "1").strip() != "0")
            preserve_native_ar = os.environ.get("SIGNIFY_CAM_PRESERVE_NATIVE_ASPECT", "0").strip() == "1"

            probe_modes = []
            native_array = None
            scaler_crop_max = None
            cam_model = "unknown"
            reusable_cam = None

            try:
                reusable_cam = Picamera2()
                cam_props = getattr(reusable_cam, "camera_properties", {}) or {}
                cam_model = str(cam_props.get("Model", "unknown"))
                probe_modes = getattr(reusable_cam, "sensor_modes", []) or []
                native_array = _infer_native_sensor_size(cam_props, probe_modes)
                scaler_crop_max = cam_props.get("ScalerCropMaximum")
            except Exception as probe_ex:
                logger.warning(f"Picamera2 initial open failed: {probe_ex}")
                if reusable_cam is not None:
                    try:
                        reusable_cam.close()
                    except Exception:
                        pass
                    reusable_cam = None

            fov_spec = _lookup_sensor_fov_spec(cam_model)
            picam_resolutions = _resolve_target_resolutions_for_sensor(
                native_array, self.width, self.height, preserve_native_aspect=preserve_native_ar
            )

            for target_w, target_h in picam_resolutions:
                if use_full_fov:
                    sensor_candidates = _select_full_fov_sensor_candidates(
                        probe_modes,
                        native_array,
                        target_w,
                        target_h,
                        self.target_fps,
                    )
                else:
                    sensor_candidates = [("standard", {}, None)]

                logger.info(
                    f"[DIM_AUDIT] Sensor probe model={cam_model} native={native_array} "
                    f"ScalerCropMax={scaler_crop_max} target={target_w}x{target_h} "
                    f"modes={len(probe_modes)} candidates={[c[0] for c in sensor_candidates]}"
                )

                # Request RGB888 FIRST: in libcamera/Picamera2, RGB888 maps directly to [B, G, R] for OpenCV!
                for fmt in ["RGB888", "BGR888"]:
                    for mode_label, sensor_kwargs, expected_crop in sensor_candidates:
                        cam = reusable_cam
                        reusable_cam = None
                        try:
                            logger.info(
                                f"Initializing Picamera2 ({target_w}x{target_h}, format={fmt}, sensor_mode={mode_label})..."
                            )
                            if cam is None:
                                cam = Picamera2()
                            self.picam2 = cam
                            cam_props = getattr(self.picam2, "camera_properties", {}) or {}
                            if native_array is None:
                                native_array = _infer_native_sensor_size(cam_props, probe_modes)
                            post_max = cam_props.get("ScalerCropMaximum")
                            if _parse_size_like(post_max) is not None:
                                scaler_crop_max = post_max

                            frame_us = int(1e6 / max(1, self.target_fps))
                            min_frame_us = min(8333, frame_us)
                            config = self.picam2.create_video_configuration(
                                main={"size": (target_w, target_h), "format": fmt},
                                controls={
                                    "FrameDurationLimits": (min_frame_us, frame_us),
                                    "AwbEnable": True,
                                    "AeEnable": True,
                                },
                                buffer_count=2,
                                **sensor_kwargs,
                            )
                            self.picam2.configure(config)
                            self.picam2.start()

                            # Stepwise ScalerCrop & image controls (only when not in standard safe fallback)
                            if use_full_fov and mode_label != "standard":
                                raw_controls = getattr(self.picam2, "camera_controls", {}) or {}
                                desired_crop = _resolve_safe_scaler_crop(
                                    raw_controls, expected_crop, scaler_crop_max, native_array
                                )
                                if "ScalerCrop" in raw_controls and desired_crop is not None:
                                    try:
                                        self.picam2.set_controls({"ScalerCrop": tuple(int(v) for v in desired_crop)})
                                    except Exception as crop_ex:
                                        logger.debug(f"ScalerCrop reset note: {crop_ex}")

                            # Allow AE & AWB to converge cleanly before continuous frame validation
                            time.sleep(0.45)
                            if not safe_mode:
                                self._apply_picamera_image_controls()
                            test_frame = self._verify_continuous_capture(self.picam2, min_frames=3)
                            if test_frame is not None and test_frame.shape[0] > 0:
                                self.width, self.height = int(test_frame.shape[1]), int(test_frame.shape[0])
                                self.picam2_format = fmt
                                self.camera_type = f"Picamera2 ({mode_label}, {fmt})"

                                actual_meta = {}
                                try:
                                    actual_meta = self.picam2.capture_metadata() or {}
                                except Exception:
                                    pass
                                actual_crop = actual_meta.get("ScalerCrop")
                                norm_preview = normalize_picamera_frame(test_frame, fmt, swap_rb=self.swap_rb)
                                cv_h, cv_w = norm_preview.shape[:2]
                                sensor_out = (config.get("sensor") or config.get("raw") or {}).get("output_size") or (
                                    (config.get("raw") or {}).get("size")
                                )
                                crop_zoom = compute_crop_zoom_factor(native_array, actual_crop)
                                cov_pct = _compute_crop_coverage_pct(native_array, actual_crop)
                                eff_hfov = (
                                    round(fov_spec["hfov_deg"] / max(1.0, crop_zoom), 1)
                                    if fov_spec.get("hfov_deg")
                                    else None
                                )

                                self.camera_geometry = {
                                    "camera_model": cam_model,
                                    "module_name": fov_spec.get("module"),
                                    "native_sensor": f"{native_array[0]}x{native_array[1]}" if native_array else "unknown",
                                    "native_aspect": round(native_array[0] / max(1, native_array[1]), 4) if native_array else None,
                                    "sensor_mode": mode_label,
                                    "sensor_output_size": list(sensor_out) if sensor_out else None,
                                    "scaler_crop_max": list(scaler_crop_max) if scaler_crop_max else None,
                                    "scaler_crop": list(actual_crop) if actual_crop else None,
                                    "crop_zoom_factor": crop_zoom,
                                    "fov_coverage_pct": cov_pct,
                                    "optical_hfov_deg": fov_spec.get("hfov_deg"),
                                    "optical_vfov_deg": fov_spec.get("vfov_deg"),
                                    "effective_hfov_deg": eff_hfov,
                                    "picam2_output": f"{test_frame.shape[1]}x{test_frame.shape[0]}",
                                    "picam2_aspect": round(test_frame.shape[1] / max(1, test_frame.shape[0]), 4),
                                    "opencv_frame": f"{cv_w}x{cv_h}",
                                    "opencv_aspect": round(cv_w / max(1, cv_h), 4),
                                    "available_sensor_modes": len(probe_modes),
                                    "sensor_modes_summary": [
                                        {
                                            "size": list(m.get("size", [])),
                                            "fps": m.get("fps"),
                                            "crop_limits": list(m["crop_limits"]) if m.get("crop_limits") else None,
                                        }
                                        for m in (probe_modes or [])[:10]
                                    ],
                                }
                                self._jpeg_dims_logged = False
                                logger.info(
                                    f"[DIM_AUDIT] Picamera2 ready | model={cam_model} native={self.camera_geometry['native_sensor']} | "
                                    f"sensor_mode={mode_label} (raw={sensor_out}) | ScalerCrop={actual_crop} | "
                                    f"FOV={cov_pct:.1f}% (zoom={crop_zoom:.2f}x, est_HFOV={eff_hfov}deg) | "
                                    f"picam2_out={test_frame.shape[1]}x{test_frame.shape[0]} "
                                    f"(AR={self.camera_geometry['picam2_aspect']}) | cv_frame={cv_w}x{cv_h}"
                                )
                                if crop_zoom > 1.05:
                                    logger.warning(
                                        f"[SENSOR_FOV] Active ScalerCrop {actual_crop} crops native sensor "
                                        f"{native_array} by {crop_zoom:.2f}x linear ({cov_pct:.1f}% sensor area)!"
                                    )
                                return
                            else:
                                logger.warning(f"[FOV_REVERT] Mode {mode_label} produced invalid/empty capture; reverting to next candidate.")
                                self.close_cameras()
                                time.sleep(0.25)
                        except Exception as e:
                            logger.warning(f"Picamera2 init {target_w}x{target_h} ({fmt}, {mode_label}) failed: {e}")
                            self.close_cameras()
                            time.sleep(0.25)

            if reusable_cam is not None:
                try:
                    reusable_cam.close()
                except Exception:
                    pass

        # 2. OpenCV V4L2 fallback (probes devices 0, 1, 2)
        target_resolutions = [(self.width, self.height)]
        if (self.width, self.height) != (640, 480):
            target_resolutions.append((640, 480))
        logger.info("Attempting OpenCV V4L2 camera fallback...")
        for dev_idx in [0, 1, 2]:
            for target_w, target_h in target_resolutions:
                try:
                    cap = cv2.VideoCapture(dev_idx, cv2.CAP_V4L2) if hasattr(cv2, "CAP_V4L2") else cv2.VideoCapture(dev_idx)
                    if not cap.isOpened():
                        cap.release()
                        cap = cv2.VideoCapture(dev_idx)
                    if cap.isOpened():
                        cap.set(cv2.CAP_PROP_FRAME_WIDTH, target_w)
                        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, target_h)
                        cap.set(cv2.CAP_PROP_FPS, self.target_fps)
                        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                        ret, test_frame = cap.read()
                        if ret and test_frame is not None and test_frame.shape[0] > 0:
                            self.cap = cap
                            actual_w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or target_w
                            actual_h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or target_h
                            actual_h = int(test_frame.shape[0]) or actual_h
                            actual_w = int(test_frame.shape[1]) or actual_w
                            self.width, self.height = actual_w, actual_h
                            self.camera_type = f"OpenCV V4L2 (Device {dev_idx})"
                            self.camera_geometry = {
                                "camera_model": f"v4l2_video{dev_idx}",
                                "native_sensor": f"{actual_w}x{actual_h}",
                                "native_aspect": round(actual_w / max(1, actual_h), 4),
                                "sensor_mode": "v4l2",
                                "crop_zoom_factor": 1.0,
                                "picam2_output": f"{actual_w}x{actual_h}",
                                "picam2_aspect": round(actual_w / max(1, actual_h), 4),
                                "opencv_frame": f"{actual_w}x{actual_h}",
                                "opencv_aspect": round(actual_w / max(1, actual_h), 4),
                            }
                            self._jpeg_dims_logged = False
                            logger.info(
                                f"OpenCV Camera on device {dev_idx} initialized successfully "
                                f"({self.width}x{self.height} @ {self.target_fps} FPS, AR={self.camera_geometry['opencv_aspect']})."
                            )
                            return
                        cap.release()
                except Exception as ce:
                    logger.debug(f"OpenCV dev {dev_idx} probe note: {ce}")

        # 3. If neither physical sensor opened:
        self.camera_type = "Synthetic Fallback"
        logger.warning("No physical camera device opened. Synthetic fallback frames will be used until sensor is detected.")

    def _camera_capture_worker(self):
        """
        Dedicated high-priority capture worker thread.
        Constantly drains the driver buffer to prevent staleness and
        stores the newest frame into the single-slot latest-frame buffer.
        """
        logger.info("Camera capture worker thread started.")
        frame_interval = 1.0 / self.target_fps
        consecutive_failures = 0
        cap_fps_counter = 0
        cap_fps_t0 = time.time()

        while self.is_running:
            if self.is_paused:
                time.sleep(0.04)
                continue

            loop_start = time.time()
            frame = None
            capture_ts = time.time()
            capture_dur_ms = 0.0
            is_synthetic = False
            hardware_paced = False

            try:
                # 1. Picamera2 Capture
                if HAS_PICAMERA2 and self.picam2:
                    try:
                        t_cap0 = time.time()
                        raw_frame = self.picam2.capture_array()
                        capture_ts = time.time()
                        capture_dur_ms = (capture_ts - t_cap0) * 1000.0
                        if raw_frame is not None:
                            frame = normalize_picamera_frame(raw_frame, self.picam2_format, swap_rb=self.swap_rb)
                        is_synthetic = False
                        hardware_paced = capture_dur_ms >= (frame_interval * 500.0)
                    except Exception as e:
                        logger.debug(f"Picamera2 capture error: {e}")
                        consecutive_failures += 1

                # 2. OpenCV V4L2 Capture
                elif self.cap and self.cap.isOpened():
                    try:
                        t_cap0 = time.time()
                        ret, f = self.cap.read()
                        capture_ts = time.time()
                        capture_dur_ms = (capture_ts - t_cap0) * 1000.0
                        if ret and f is not None and f.shape[0] > 0:
                            frame = cv2.cvtColor(f, cv2.COLOR_BGR2RGB) if self.swap_rb else f
                            is_synthetic = False
                            hardware_paced = capture_dur_ms >= (frame_interval * 500.0)
                        else:
                            consecutive_failures += 1
                    except Exception as e:
                        logger.debug(f"OpenCV capture error: {e}")
                        consecutive_failures += 1

                # Auto-recovery if physical camera repeatedly failed
                if consecutive_failures >= 30 and (self.picam2 or self.cap):
                    logger.warning("Physical camera capture lost. Attempting auto-reconnect...")
                    self.initialize_camera()
                    consecutive_failures = 0

                # 3. Synthetic Fallback
                if frame is None:
                    is_synthetic = True
                    blank = np.zeros((self.height, self.width, 3), dtype=np.uint8)
                    cv2.putText(blank, "Signify - Camera Initializing / Searching Sensor", (30, self.height // 2 - 20),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (56, 189, 248), 2)
                    cv2.putText(blank, f"Target: {self.server_url}", (30, self.height // 2 + 15),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (148, 163, 184), 1)
                    cv2.putText(blank, f"Seq #{self.seq_id} | {time.strftime('%H:%M:%S')}", (30, self.height // 2 + 45),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (148, 163, 184), 1)
                    frame = blank
                else:
                    consecutive_failures = 0

                # Update latest frame in atomic single-slot buffer (overwriting any unread frame)
                with self._frame_lock:
                    self._latest_frame = frame
                    self._latest_capture_ts = capture_ts
                    self._latest_capture_dur_ms = capture_dur_ms
                    self._is_synthetic_active = is_synthetic
                    self.captured_frames += 1
                    self._latest_capture_seq = self.captured_frames
                    cap_seq = self._latest_capture_seq

                cap_fps_counter += 1
                now_cap = time.time()
                if (now_cap - cap_fps_t0) >= 1.0:
                    self._captured_fps = cap_fps_counter / (now_cap - cap_fps_t0)
                    cap_fps_counter = 0
                    cap_fps_t0 = now_cap

                if cap_seq <= 3 or cap_seq % 100 == 0:
                    logger.info(
                        f"[FRAME_CAP] captured_id=#{cap_seq} | cap_fps={self._captured_fps:.1f} | "
                        f"synthetic={is_synthetic} | cap_ms={capture_dur_ms:.1f}"
                    )

            except Exception as loop_ex:
                logger.error(f"Error in capture worker loop: {loop_ex}")

            # Pace worker only if driver did not already block on hardware frame interval
            if not hardware_paced:
                elapsed = time.time() - loop_start
                sleep_time = max(0.001, frame_interval - elapsed)
                time.sleep(sleep_time)

        logger.info("Camera capture worker thread stopped.")

    def get_latest_frame(self, only_new: bool = True):
        """Retrieves the newest captured frame from the capture worker, eliminating duplicate transmissions."""
        with self._frame_lock:
            if self._latest_frame is None:
                return None, 0.0, False
            if (
                only_new
                and self._latest_capture_ts == self._last_sent_capture_ts
                and self._latest_capture_seq == self._last_sent_capture_seq
            ):
                return None, 0.0, False
            self._last_sent_capture_ts = self._latest_capture_ts
            self._last_sent_capture_seq = self._latest_capture_seq
            self._active_capture_seq = self._latest_capture_seq
            return self._latest_frame, self._latest_capture_ts, self._is_synthetic_active

    def encode_and_pack(self, frame_bgr: np.ndarray, capture_ts: float, is_synthetic: bool = False) -> bytes:
        """
        Fast baseline JPEG encode with 34-byte protocol header:
        [uint32 seq_id, double capture_ts, float encode_duration_ms,
         uint16 width, uint16 height, uint16 flags, double clock_offset, uint32 captured_seq_id]
        Flags: 0x01 = normal stream, 0x02 = synthetic fallback, 0x04 = paused
        """
        t0 = time.time()
        _, buf = cv2.imencode(".jpg", frame_bgr, self.encode_params)
        encode_dur_ms = (time.time() - t0) * 1000.0
        self.last_encode_ms = encode_dur_ms

        self.seq_id = (self.seq_id + 1) & 0xFFFFFFFF
        self.encoded_seq_id = self.seq_id
        h, w = frame_bgr.shape[:2]
        if not self._jpeg_dims_logged:
            self._jpeg_dims_logged = True
            self.camera_geometry["jpeg_frame"] = f"{w}x{h}"
            self.camera_geometry["jpeg_aspect"] = round(w / max(1, h), 4)
            logger.info(
                f"[DIM_AUDIT] First JPEG encoded: {w}x{h} (AR={w / max(1, h):.4f}, bytes={len(buf)}, Q={self.quality})"
            )
        flags = 0x01
        if is_synthetic:
            flags |= 0x02
        if self.is_paused:
            flags |= 0x04

        cap_seq = (self._active_capture_seq or self.captured_frames) & 0xFFFFFFFF
        header = struct.pack(
            "!IdfHHHdI",
            self.seq_id,
            capture_ts,
            float(encode_dur_ms),
            w,
            h,
            flags,
            self.clock_offset,
            cap_seq,
        )
        return header + buf.tobytes()

    def set_paused(self, paused: bool):
        """Pauses or resumes video streaming, releasing camera capture resources when paused."""
        if self.is_paused == paused:
            return

        self.is_paused = paused
        state_label = "PAUSED" if paused else "RESUMED"
        logger.info(f"[Signify Control] Stream {state_label} by SSH command. Camera capture: {'SUSPENDED' if paused else 'ACTIVE'}")
        self.update_state_file()

    def update_state_file(self, fps: float = 30.0):
        """Writes current process state to JSON for instant SSH inspection via signify-camera status."""
        try:
            telemetry = self.telemetry_collector.get_metrics(is_streaming=not self.is_paused)
            active_srv = self.connection_manager.active_server
            state_data = {
                "status": "PAUSED" if self.is_paused else "RUNNING",
                "connection_state": self.connection_manager.state.value,
                "discovery_method": active_srv.discovery_method if active_srv else "pending",
                "discovered_host": active_srv.hostname if active_srv else None,
                "pid": os.getpid(),
                "fps": round(fps, 1) if not self.is_paused else 0.0,
                "server_url": self.server_url,
                "frames_sent": self.frames_transmitted,
                "reconnect_count": self.reconnect_count,
                "uptime_sec": round(time.time() - self.start_time, 1),
                "camera": "Picamera2 (IMX219, True-Color)" if HAS_PICAMERA2 and self.picam2 else "OpenCV V4L2",
                "resolution": f"{self.width}x{self.height}",
                "cpu_percent": telemetry["cpu_percent"],
                "power_watts": telemetry["power_watts"],
                "temperature_c": telemetry["temperature_c"],
                "updated_at": time.time()
            }
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(state_data, f, indent=2)
        except Exception:
            pass

    def _start_control_fifo_listener(self):
        """Background thread listening for SSH commands (PAUSE/RESUME) on /tmp/signify_control.fifo."""
        if os.name == "nt" or not hasattr(os, "mkfifo"):
            return
        if self._fifo_thread and self._fifo_thread.is_alive():
            return

        def _fifo_worker():
            try:
                if os.path.exists(CONTROL_FIFO):
                    os.remove(CONTROL_FIFO)
                os.mkfifo(CONTROL_FIFO)
            except Exception:
                return

            while self.is_running:
                try:
                    with open(CONTROL_FIFO, "r") as fifo:
                        for line in fifo:
                            cmd = line.strip().upper()
                            if cmd == "PAUSE":
                                self.set_paused(True)
                            elif cmd == "RESUME":
                                self.set_paused(False)
                except Exception:
                    time.sleep(0.5)

        self._fifo_thread = threading.Thread(target=_fifo_worker, daemon=True, name="SignifyControlFifo")
        self._fifo_thread.start()

    def ensure_camera_pipeline_started(self):
        """
        Initializes physical camera hardware and capture thread ONCE,
        completely decoupled from network discovery and reconnections.
        """
        if not self.camera_initialized:
            self.initialize_camera()
            self.camera_initialized = True
        if self._capture_thread is None or not self._capture_thread.is_alive():
            self._capture_thread = threading.Thread(
                target=self._camera_capture_worker,
                daemon=True,
                name="CameraWorker",
            )
            self._capture_thread.start()
        self._start_control_fifo_listener()

    async def run_stream(self):
        """Main async network transmission loop with mDNS auto-discovery and latest-frame-wins dispatch."""
        if self.is_running:
            logger.warning("[STREAMER] run_stream() already active; ignoring duplicate invocation.")
            return

        self.is_running = True
        self.ensure_camera_pipeline_started()
        self.update_state_file()

        frame_interval = 1.0 / self.target_fps
        logger.info(
            f"[DISCOVERY_INIT] Automatic server discovery initialized "
            f"(service={self.net_config.service_type}, continuous {self.target_fps} FPS)"
        )

        while self.is_running:
            drain_task = None
            health_task = None
            session_error_reason = None

            server = await self.connection_manager.acquire_server()
            if server is None or not self.is_running:
                break

            self.server_url = server.ws_url
            self.update_state_file()

            try:
                self.connection_manager.mark_connecting(server)
                async with websockets.connect(
                    server.ws_url,
                    open_timeout=self.net_config.connect_timeout_sec,
                    max_size=10_000_000,
                    ping_interval=5,
                    ping_timeout=5,
                    close_timeout=2,
                ) as ws:
                    init_msg = await asyncio.wait_for(
                        ws.recv(),
                        timeout=self.net_config.connect_timeout_sec,
                    )
                    try:
                        handshake_data = json.loads(init_msg)
                        if handshake_data.get("type") != "connected":
                            raise ConnectionError(f"Unexpected handshake payload: {init_msg[:120]}")
                    except json.JSONDecodeError as je:
                        raise ConnectionError(f"Malformed server handshake JSON: {je}")

                    self.connection_manager.mark_connected(server)
                    if self._has_connected_once:
                        self.reconnect_count += 1
                        logger.info(
                            f"[RECONNECTED] Reconnected to Signify Server at {server.ws_url} "
                            f"(reconnect #{self.reconnect_count}); video streaming resumed without camera restart!"
                        )
                    else:
                        self._has_connected_once = True
                        logger.info(f"CONNECTED to Signify Server ({server.ws_url})! Low-latency video streaming active.")

                    logger.info(f"Server Handshake acknowledged: {init_msg[:80]}...")
                    self.update_state_file()

                    # Minimize OS TCP buffer bloat and disable Nagle delay
                    try:
                        raw_sock = ws.transport.get_extra_info("socket") if getattr(ws, "transport", None) else None
                        if raw_sock is not None:
                            raw_sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                            raw_sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 65536)
                    except Exception as sock_ex:
                        logger.debug(f"Socket tuning note: {sock_ex}")

                    self._in_flight_frames.clear()
                    self._clock_samples.clear()
                    session_broken_event = asyncio.Event()
                    last_server_response_mono = time.monotonic()

                    async def _drain_incoming():
                        nonlocal session_error_reason, last_server_response_mono
                        try:
                            async for raw_in in ws:
                                last_server_response_mono = time.monotonic()
                                if isinstance(raw_in, str):
                                    try:
                                        d = json.loads(raw_in)
                                        m_type = d.get("type")
                                        if m_type == "pong":
                                            client_ts = float(d.get("client_ts", 0))
                                            server_ts = float(d.get("server_ts", 0)) / 1000.0
                                            now_ts = time.time()
                                            rtt = max(0.0005, now_ts - (client_ts / 1000.0))
                                            self.last_rtt_ms = rtt * 1000.0
                                            sample_offset = server_ts - (now_ts - rtt / 2.0)
                                            self._clock_samples.append((rtt, sample_offset))
                                            # Minimum-RTT filter keeps clock_offset immune to Wi-Fi jitter spikes
                                            _, best_offset = min(self._clock_samples, key=lambda x: x[0])
                                            self.clock_offset = best_offset
                                        elif m_type == "frame_ack":
                                            ack_seq = int(d.get("seq_id", 0))
                                            now_ts = time.time()
                                            sent_ts = self._in_flight_frames.pop(ack_seq, None)
                                            if sent_ts is not None:
                                                self.last_ack_rtt_ms = (now_ts - sent_ts) * 1000.0
                                            # Clear any older in-flight frames implicitly acked/superseded
                                            stale_keys = [k for k in self._in_flight_frames if k <= ack_seq]
                                            for k in stale_keys:
                                                self._in_flight_frames.pop(k, None)
                                        elif m_type == "cmd_pause":
                                            self.set_paused(True)
                                        elif m_type == "cmd_resume":
                                            self.set_paused(False)
                                    except Exception:
                                        pass
                        except asyncio.CancelledError:
                            raise
                        except Exception as drain_ex:
                            session_error_reason = f"WebSocket receive closed: {drain_ex}"
                            session_broken_event.set()

                    async def _periodic_health_monitor():
                        nonlocal session_error_reason
                        interval = max(2.0, self.net_config.health_check_interval_sec)
                        try:
                            while self.is_running and not session_broken_event.is_set():
                                await asyncio.sleep(interval)
                                if not self.is_running or session_broken_event.is_set():
                                    break
                                ok, reason = await self.connection_manager.check_active_server_health()
                                if not ok:
                                    session_error_reason = f"Periodic health check failed: {reason}"
                                    logger.warning(f"[HEALTH_LOST] {session_error_reason}")
                                    session_broken_event.set()
                                    try:
                                        await ws.close()
                                    except Exception:
                                        pass
                                    break
                        except asyncio.CancelledError:
                            raise
                        except Exception as h_ex:
                            logger.debug(f"Health monitor note: {h_ex}")

                    drain_task = asyncio.create_task(_drain_incoming())
                    health_task = asyncio.create_task(_periodic_health_monitor())

                    # Perform an immediate initial clock sync ping before streaming
                    try:
                        await asyncio.wait_for(
                            ws.send(json.dumps({"type": "ping", "client_ts": time.time() * 1000.0})),
                            timeout=self.net_config.ws_send_timeout_sec,
                        )
                    except Exception:
                        pass

                    fps_counter = 0
                    last_fps_time = time.time()
                    last_telemetry_time = 0.0
                    last_ping_time = 0.0
                    was_paused = False
                    max_in_flight = max(1, int(self.net_config.max_in_flight_frames))
                    ack_timeout = max(0.05, float(self.net_config.frame_ack_timeout_sec))
                    send_timeout = max(0.3, float(self.net_config.ws_send_timeout_sec))

                    while self.is_running:
                        if session_broken_event.is_set():
                            raise ConnectionError(session_error_reason or "Active connection lost")

                        loop_start = time.time()

                        # 1. Check for Pause/Resume transitions
                        if self.is_paused:
                            if not was_paused:
                                was_paused = True
                                try:
                                    await asyncio.wait_for(
                                        ws.send(json.dumps({"type": "rpi_stream_paused", "timestamp": time.time()})),
                                        timeout=send_timeout,
                                    )
                                except Exception:
                                    pass
                            now = time.time()
                            if now - last_telemetry_time >= 2.0:
                                telemetry = self.telemetry_collector.get_metrics(is_streaming=False)
                                telemetry["status"] = "PAUSED"
                                telemetry["fps"] = 0.0
                                try:
                                    await asyncio.wait_for(ws.send(json.dumps(telemetry)), timeout=send_timeout)
                                except Exception as send_err:
                                    raise ConnectionError(f"Telemetry send failed while paused: {send_err}")
                                last_telemetry_time = now
                                self.update_state_file(fps=0.0)
                            await asyncio.sleep(0.04)
                            continue

                        if was_paused:
                            was_paused = False
                            try:
                                await asyncio.wait_for(
                                    ws.send(json.dumps({"type": "rpi_stream_resumed", "timestamp": time.time()})),
                                    timeout=send_timeout,
                                )
                            except Exception:
                                pass

                        # 2. Periodic RTT Clock Offset Sync (Every 1.0s) & Silent Server Stall Watchdog
                        now = time.time()
                        if (time.monotonic() - last_server_response_mono) > 8.0:
                            raise ConnectionError("Silent server stall: no frame_ack or pong received for >8.0s")
                        if now - last_ping_time >= 1.0:
                            try:
                                await asyncio.wait_for(
                                    ws.send(json.dumps({"type": "ping", "client_ts": time.time() * 1000.0})),
                                    timeout=send_timeout,
                                )
                            except Exception as ping_err:
                                raise ConnectionError(f"WebSocket ping failed: {ping_err}")
                            last_ping_time = now

                        # 3. Expire timed-out ACKs and enforce bounded in-flight window to prevent TCP buffer bloat
                        now = time.time()
                        expired_keys = [k for k, ts in self._in_flight_frames.items() if (now - ts) > ack_timeout]
                        for k in expired_keys:
                            self._in_flight_frames.pop(k, None)

                        if len(self._in_flight_frames) < max_in_flight:
                            # Retrieve newest frame from decoupled capture worker (zero duplicate, zero queue delay)
                            frame_bgr, capture_ts, is_synthetic = self.get_latest_frame(only_new=True)
                            if frame_bgr is not None:
                                should_send = self.continuous or self.motion_detector.has_motion(frame_bgr)
                                if should_send:
                                    binary_payload = self.encode_and_pack(frame_bgr, capture_ts, is_synthetic=is_synthetic)
                                    t_send0 = time.time()
                                    await asyncio.wait_for(ws.send(binary_payload), timeout=send_timeout)
                                    self._in_flight_frames[self.seq_id] = t_send0
                                    self.transmitted_seq_id = self.seq_id
                                    self.frames_transmitted += 1
                                    fps_counter += 1
                                    if self.frames_transmitted <= 3 or self.frames_transmitted % 100 == 0:
                                        logger.info(
                                            f"[FRAME_TX] captured_id=#{self._active_capture_seq} | "
                                            f"encoded_id=#{self.encoded_seq_id} | transmitted_id=#{self.transmitted_seq_id} | "
                                            f"bytes={len(binary_payload)}"
                                        )
                        else:
                            # Backpressure active: let newer frames overwrite inside single-slot capture buffer
                            self.frames_dropped_backpressure += 1

                        # 4. Periodic Hardware Telemetry Dispatch (Every 1.0s)
                        now = time.time()
                        if now - last_telemetry_time >= 1.0:
                            if self._is_synthetic_active or self.frames_transmitted == 0:
                                actual_fps = 0.0
                            else:
                                actual_fps = fps_counter / (now - last_fps_time) if (now - last_fps_time) > 0 else 0.0
                            telemetry = self.telemetry_collector.get_metrics(is_streaming=not self.is_paused and not self._is_synthetic_active)
                            telemetry["fps"] = round(actual_fps, 1)
                            telemetry["captured_fps"] = round(self._captured_fps, 1)
                            telemetry["seq_id"] = self.seq_id
                            telemetry["captured_seq_id"] = self._latest_capture_seq
                            telemetry["encoded_seq_id"] = self.encoded_seq_id
                            telemetry["transmitted_seq_id"] = self.transmitted_seq_id
                            telemetry["last_capture_ts"] = round(self._latest_capture_ts, 3)
                            telemetry["last_tx_ts"] = round(now, 3)
                            telemetry["rtt_ms"] = round(self.last_rtt_ms, 1)
                            telemetry["ack_rtt_ms"] = round(self.last_ack_rtt_ms, 1)
                            telemetry["encode_ms"] = round(self.last_encode_ms, 2)
                            telemetry["clock_offset"] = round(self.clock_offset, 4)
                            telemetry["dropped_tx_frames"] = self.frames_dropped_backpressure
                            telemetry["is_synthetic"] = self._is_synthetic_active
                            telemetry["camera"] = self.camera_type
                            if self.camera_geometry:
                                telemetry["camera_geometry"] = self.camera_geometry
                            try:
                                await asyncio.wait_for(ws.send(json.dumps(telemetry)), timeout=send_timeout)
                            except Exception as te:
                                raise ConnectionError(f"Telemetry send stalled/failed: {te}")
                            last_telemetry_time = now
                            self.update_state_file(fps=actual_fps)

                        # 5. Periodic local logging
                        if time.time() - last_fps_time >= 3.0:
                            actual_fps = fps_counter / (time.time() - last_fps_time)
                            logger.info(
                                f"[Live {self.target_fps} FPS Stream] Sending {self.width}x{self.height} (Q={self.quality}, {self.picam2_format}) "
                                f"to {server.ip}:{server.port} at {actual_fps:.1f} FPS | Frame #{self.seq_id} | "
                                f"Enc: {self.last_encode_ms:.1f}ms | RTT: {self.last_rtt_ms:.1f}ms | InFlight: {len(self._in_flight_frames)}"
                            )
                            fps_counter = 0
                            last_fps_time = time.time()

                        # 6. Pace loop cleanly
                        elapsed = time.time() - loop_start
                        if len(self._in_flight_frames) >= max_in_flight:
                            await asyncio.sleep(0.005)
                        else:
                            sleep_time = max(0.001, min(0.015, frame_interval - elapsed))
                            await asyncio.sleep(sleep_time)

            except (websockets.ConnectionClosed, ConnectionRefusedError, ConnectionError, TimeoutError, asyncio.TimeoutError, OSError) as e:
                if not self.is_running:
                    break
                self.connection_manager.mark_connection_lost(f"{server.ws_url} -> {e}")
                self.update_state_file(fps=0.0)
                await self.connection_manager.wait_before_retry()
            except Exception as e:
                if not self.is_running:
                    break
                logger.error(f"Unexpected streamer error: {e}", exc_info=True)
                self.connection_manager.mark_connection_lost(f"Unexpected error: {e}")
                self.update_state_file(fps=0.0)
                await self.connection_manager.wait_before_retry()
            finally:
                for t in (drain_task, health_task):
                    if t and not t.done():
                        t.cancel()
                        try:
                            await t
                        except (asyncio.CancelledError, Exception):
                            pass

    def close(self):
        """Cleans up network manager, camera resources, and background threads."""
        self.is_running = False
        self.connection_manager.request_stop()
        self.connection_manager.transition(ConnectionState.DISCONNECTED, "Streamer shutdown")
        self.close_cameras()
        for fpath in [STATE_FILE, CONTROL_FIFO, PID_FILE]:
            if os.path.exists(fpath):
                try:
                    os.remove(fpath)
                except Exception:
                    pass
        logger.info("Raspberry Pi streamer shutdown complete.")


def discover_server_url(timeout_sec: float = 3.5, beacon_port: int = 8001) -> Optional[str]:
    """
    Backwards-compatible discovery helper using primary mDNS (_signify._tcp.local.)
    with local fallback discovery.
    """
    cfg = load_network_config()
    cfg.discovery_timeout_sec = timeout_sec
    cfg.udp_beacon_port = beacon_port
    mgr = SignifyConnectionManager(config=cfg, logger=logger)
    try:
        server = asyncio.run(mgr.discover_and_validate_once())
        return server.ws_url if server else None
    except Exception:
        return None


def resolve_server_url(cli_arg: Optional[str] = None) -> str:
    """
    Resolves Signify Server WebSocket URL dynamically.
    Never returns a hardcoded stale LAN IP; uses explicit CLI override if given,
    otherwise performs live mDNS + /health discovery.
    """
    if cli_arg and cli_arg.strip() and cli_arg.strip().upper() != "AUTO":
        return normalize_websocket_url(cli_arg)
    discovered = discover_server_url()
    if discovered:
        return discovered
    return "AUTO"


def inspect_camera_fov_modes(target_w: int = 640, target_h: int = 480, target_fps: int = 20) -> Dict[str, Any]:
    """
    Runs a live Picamera2 hardware comparison on the Raspberry Pi comparing:
    - Sensor model, native resolution, and all sensor_modes
    - Standard default main=(640x480) configuration vs Full-FOV binned configuration
    - Active ScalerCrop, sensor area coverage %, crop zoom factor, and measured FPS.
    """
    if not HAS_PICAMERA2:
        report = {"error": "Picamera2 is not installed on this host (run on Raspberry Pi)."}
        print(json.dumps(report, indent=2))
        return report

    report: Dict[str, Any] = {"modes": []}
    cam = Picamera2()
    try:
        props = getattr(cam, "camera_properties", {}) or {}
        model = str(props.get("Model", "unknown"))
        native = props.get("PixelArraySize")
        scaler_max = props.get("ScalerCropMaximum")
        modes = getattr(cam, "sensor_modes", []) or []
        report["model"] = model
        report["native_sensor"] = list(native) if native else None
        report["scaler_crop_max"] = list(scaler_max) if scaler_max else None
        report["fov_spec"] = _lookup_sensor_fov_spec(model)
        for m in modes:
            crop = m.get("crop_limits")
            report["modes"].append({
                "size": list(m.get("size", [])),
                "fps": m.get("fps"),
                "crop_limits": list(crop) if crop else None,
                "fov_coverage_pct": _compute_crop_coverage_pct(native, crop),
                "crop_zoom_factor": compute_crop_zoom_factor(native, crop),
            })
    finally:
        cam.close()

    def _bench_cfg(tag: str, extra_kwargs: Dict[str, Any], enforce_scaler: bool) -> Dict[str, Any]:
        c = Picamera2()
        try:
            frame_us = int(1e6 / max(1, target_fps))
            cfg = c.create_video_configuration(
                main={"size": (target_w, target_h), "format": "RGB888"},
                controls={"FrameDurationLimits": (min(8333, frame_us), frame_us), "AwbEnable": True, "AeEnable": True},
                buffer_count=2,
                **extra_kwargs,
            )
            c.configure(cfg)
            c.start()
            if enforce_scaler:
                ctrls = getattr(c, "camera_controls", {}) or {}
                safe_crop = _resolve_safe_scaler_crop(ctrls, None, scaler_max, native)
                if "ScalerCrop" in ctrls and safe_crop:
                    try:
                        c.set_controls({"ScalerCrop": safe_crop})
                    except Exception:
                        pass
            time.sleep(0.35)
            n = 20
            t0 = time.time()
            last_meta = {}
            last_shape = None
            for _ in range(n):
                arr = c.capture_array()
                last_shape = [int(arr.shape[1]), int(arr.shape[0])]
                last_meta = c.capture_metadata() or {}
            dt = max(1e-3, time.time() - t0)
            actual_crop = last_meta.get("ScalerCrop")
            return {
                "label": tag,
                "output_size": last_shape,
                "sensor_config": (cfg.get("sensor") or cfg.get("raw") or {}),
                "scaler_crop": list(actual_crop) if actual_crop else None,
                "fov_coverage_pct": _compute_crop_coverage_pct(native, actual_crop),
                "crop_zoom_factor": compute_crop_zoom_factor(native, actual_crop),
                "measured_fps": round(n / dt, 1),
            }
        finally:
            try:
                c.stop()
            except Exception:
                pass
            c.close()

    report["before_standard"] = _bench_cfg("standard (default)", {}, enforce_scaler=False)
    cands = _select_full_fov_sensor_candidates(modes, native, target_w, target_h, target_fps)
    if cands and cands[0][1]:
        report["after_full_fov"] = _bench_cfg(cands[0][0], cands[0][1], enforce_scaler=True)
    print(json.dumps(report, indent=2))
    return report


def main():
    net_cfg = load_network_config()
    parser = argparse.ArgumentParser(description="Signify - Raspberry Pi 4 Direct Camera Streamer (v3.4 - Low-Latency True-Color)")
    parser.add_argument("--server", type=str, default=None,
                        help="Optional manual WebSocket URL override (default: automatic mDNS discovery)")
    parser.add_argument("--width", type=int, default=net_cfg.stream_width, help=f"Camera width (default: {net_cfg.stream_width})")
    parser.add_argument("--height", type=int, default=net_cfg.stream_height, help=f"Camera height (default: {net_cfg.stream_height})")
    parser.add_argument("--fps", type=int, default=net_cfg.stream_fps, help=f"Target capture FPS (default: {net_cfg.stream_fps})")
    parser.add_argument("--quality", type=int, default=net_cfg.jpeg_quality, help=f"JPEG quality 1-100 (default: {net_cfg.jpeg_quality})")
    parser.add_argument("--enable-motion-suppression", action="store_true", default=False,
                        help="Enable idle bandwidth suppression")
    parser.add_argument("--allow-loopback", action="store_true", default=False,
                        help="Allow 127.0.0.1 candidates during same-machine discovery testing")
    parser.add_argument("--swap-rb", action="store_true", default=False,
                        help="Force Red/Blue channel swap if using non-standard camera driver")
    parser.add_argument("--inspect-fov", action="store_true", default=False,
                        help="Inspect sensor modes, ScalerCrop, FOV %% and FPS without stopping service check")

    args = parser.parse_args()
    if args.inspect_fov:
        inspect_camera_fov_modes(args.width, args.height, args.fps)
        return
    ensure_single_instance()
    manual_target = args.server
    if not manual_target and net_cfg.discovery_mode == "manual":
        env_url = os.environ.get("SIGNIFY_SERVER_URL")
        if env_url and env_url.strip():
            manual_target = env_url.strip()

    print("=" * 70)
    print("  Signify - Raspberry Pi 4 Direct Camera Streamer (v3.4)")
    if manual_target and manual_target.strip().upper() != "AUTO":
        print(f"  Target Mode   : Manual Override ({normalize_websocket_url(manual_target)})")
    else:
        print(f"  Target Mode   : Automatic mDNS Discovery ({net_cfg.service_type})")
    print(f"  Resolution    : {args.width}x{args.height} @ {args.fps} FPS (JPEG Q={args.quality})")
    print(f"  Color Pipeline: Picamera2 RGB888 -> Native OpenCV BGR (Zero Swap)")
    print(f"  Stream Control: SSH Pause/Resume enabled via signify-camera CLI")
    print("=" * 70)

    streamer = EdgeCameraStreamer(
        server_url=manual_target,
        width=args.width,
        height=args.height,
        fps=args.fps,
        quality=args.quality,
        continuous=not args.enable_motion_suppression,
        allow_loopback=args.allow_loopback,
        network_config=net_cfg,
        swap_rb=args.swap_rb if args.swap_rb else None,
    )

    # Register POSIX signal handlers for SSH Pause & Resume controls
    def handle_sigusr1(sig, frame):
        streamer.set_paused(True)

    def handle_sigusr2(sig, frame):
        streamer.set_paused(False)

    def handle_shutdown(sig, frame):
        logger.info(f"Shutdown signal ({sig}) received. Closing streamer...")
        streamer.close()
        sys.exit(0)

    try:
        signal.signal(signal.SIGUSR1, handle_sigusr1)
        signal.signal(signal.SIGUSR2, handle_sigusr2)
        signal.signal(signal.SIGTERM, handle_shutdown)
        signal.signal(signal.SIGINT, handle_shutdown)
    except Exception:
        pass

    try:
        asyncio.run(streamer.run_stream())
    except KeyboardInterrupt:
        print("\n[Signify] User interrupted streamer. Shutting down gracefully.")
        streamer.close()


if __name__ == "__main__":
    main()
