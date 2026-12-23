"""
Signify Platform - FastAPI Real-Time ASL Engine.
Low-latency delivery, real-time WebSocket messaging, MediaPipe Holistic landmark recognition,
edge binary frame streaming, hardware profiling & system analytics.
"""

import time
import os
import base64
import struct
import cv2
import numpy as np
from contextlib import asynccontextmanager
from typing import Dict, Any, Optional, List, Tuple
from collections import deque
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse, StreamingResponse
from pydantic import BaseModel

import json
from app.curriculum import get_all_signs, get_sign_by_id, get_signs_by_type
from app.mock_evaluator import evaluator_instance, EvaluationResult
from app.landmark_engine import landmark_engine_instance
from app.asl_recognizer import asl_recognizer_instance, RecognitionFeedback
from app.session_manager import primary_session, ws_hub
from app.ml_classifier import ml_classifier_instance
from app.gemini_tutor import gemini_tutor_instance
from app.database import db_service
from app.logger import (
    logger_server, logger_edge, logger_recognizer, logger_telemetry,
    log_step, get_recent_logs, add_client_log, clear_system_logs, LOG_FILE
)
from app.mdns_advertiser import SignifyMDNSAdvertiser, SignifyUdpFallbackBeacon
from signify_config import (
    get_active_lan_ipv4s,
    get_primary_lan_ip,
    load_network_config,
)
import asyncio
import psutil
import socket
import uuid
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

# Active runtime discovery state (initialized inside FastAPI lifespan)
_server_instance_id = uuid.uuid4().hex[:12]
_mdns_advertiser: Optional[SignifyMDNSAdvertiser] = None
_udp_fallback_beacon: Optional[SignifyUdpFallbackBeacon] = None
_last_health_log_by_client: Dict[str, float] = {}


def resolve_lan_ip() -> str:
    """Dynamically resolves the host's current primary LAN IPv4 address."""
    forced_ip = os.getenv("SIGNIFY_FORCE_SERVER_IP")
    if forced_ip and forced_ip.strip():
        return forced_ip.strip()
    return get_primary_lan_ip()


def _sync_rpi_config_snapshot(ips: List[str]):
    """Keeps informational rpi_config.json aligned with active server settings."""
    cfg = load_network_config()
    lan_ip = ips[0] if ips else get_primary_lan_ip()
    snapshot = {
        "platform": cfg.app_name,
        "discovery_mode": "auto",
        "service_type": cfg.service_type,
        "service_name": cfg.service_name,
        "mdns_hostname": cfg.mdns_hostname,
        "health_endpoint": cfg.health_endpoint,
        "ws_path": cfg.ws_path,
        "server_ip": lan_ip,
        "server_port": cfg.server_port,
        "server_url": f"ws://{lan_ip}:{cfg.server_port}{cfg.ws_path}",
        "http_url": f"http://{lan_ip}:{cfg.server_port}",
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "autostart_instructions": "Run: sudo bash setup_rpi_autostart.sh (mDNS auto-discovery active; no manual IP required)",
    }
    try:
        out_path = os.path.join(PROJECT_ROOT, "rpi_config.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(snapshot, f, indent=2)
    except Exception as e:
        logger_server.debug(f"Could not update rpi_config.json snapshot: {e}")


@asynccontextmanager
async def lifespan(fastapi_app: FastAPI):
    global _mdns_advertiser, _udp_fallback_beacon
    net_cfg = load_network_config()
    active_ips = get_active_lan_ipv4s()
    log_step(
        "server",
        "SERVER_STARTUP",
        f"Signify server starting on {net_cfg.bind_host}:{net_cfg.server_port} "
        f"(hostname={socket.gethostname()}, mdns_host={net_cfg.mdns_hostname}, "
        f"lan_ips={active_ips or ['offline']}, instance={_server_instance_id})",
    )
    _sync_rpi_config_snapshot(active_ips)

    if os.getenv("SIGNIFY_DISABLE_MDNS", "0") != "1":
        _mdns_advertiser = SignifyMDNSAdvertiser(
            config=net_cfg,
            on_ips_changed=_sync_rpi_config_snapshot,
        )
        _mdns_advertiser.instance_id = _server_instance_id
        await asyncio.to_thread(_mdns_advertiser.start)

        _udp_fallback_beacon = SignifyUdpFallbackBeacon(
            config=net_cfg,
            instance_id=_server_instance_id,
        )
        _udp_fallback_beacon.start()
    else:
        log_step("server", "MDNS_DISABLED", "mDNS advertisement disabled via SIGNIFY_DISABLE_MDNS=1")

    watchdog_task = asyncio.create_task(_edge_stream_watchdog_loop())

    try:
        yield
    finally:
        if watchdog_task and not watchdog_task.done():
            watchdog_task.cancel()
            try:
                await watchdog_task
            except (asyncio.CancelledError, Exception):
                pass
        log_step("server", "SERVER_SHUTDOWN", f"Signify server shutting down (instance={_server_instance_id})...")
        if _udp_fallback_beacon is not None:
            _udp_fallback_beacon.stop()
            _udp_fallback_beacon = None
        if _mdns_advertiser is not None:
            await asyncio.to_thread(_mdns_advertiser.stop)
            _mdns_advertiser = None


app = FastAPI(
    title="Signify",
    description="Signify - Real-Time Low-Latency American Sign Language Learning Platform (Raspberry Pi & MediaPipe Engine)",
    version="3.0.0",
    lifespan=lifespan,
)

# Mount static files and templates
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


@app.middleware("http")
async def _prevent_stale_ui_cache(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path == "/" or path.endswith(".js") or path.endswith(".css"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response

# Active global engine mode: 'MEDIAPIPE' or 'MOCK'
active_ai_engine = "MEDIAPIPE"

@app.get("/health")
def health_check(request: Request):
    net_cfg = load_network_config()
    client_host = request.client.host if request.client else "unknown"
    now = time.time()
    last_logged = _last_health_log_by_client.get(client_host, 0.0)
    if (now - last_logged) >= 5.0:
        _last_health_log_by_client[client_host] = now
        log_step(
            "server",
            "HEALTH_CHECK",
            f"Health check from {client_host} -> status=healthy, app={net_cfg.app_name}, version={app.version}, port={net_cfg.server_port}",
        )
    return {
        "status": "healthy",
        "application": net_cfg.app_name,
        "platform": net_cfg.app_name,
        "service": net_cfg.service_name,
        "service_type": net_cfg.service_type,
        "mdns_hostname": net_cfg.mdns_hostname,
        "version": app.version,
        "service_available": True,
        "port": net_cfg.server_port,
        "ws_path": net_cfg.ws_path,
        "hostname": socket.gethostname(),
        "instance_id": _server_instance_id,
        "mdns_registered": bool(_mdns_advertiser and _mdns_advertiser.is_registered),
        "timestamp": now,
        "ai_engine": "Neuro-Symbolic (MediaPipe Tasks + MLP Neural Network + Gemini AI Tutor)",
        "language": "American Sign Language (ASL)",
        "models_loaded": {
            "hand_landmarker": True,
            "pose_landmarker": True,
            "asl_mlp_classifier": ml_classifier_instance.is_loaded,
            "active_model_version": ml_classifier_instance.active_version,
            "gemini_ai_tutor": True
        }
    }

@app.get("/", response_class=HTMLResponse)
async def get_index(request: Request):
    lan_ip = resolve_lan_ip()
    port = int(os.getenv("PORT", 8000))
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "initial_sign": primary_session.get_current_sign(),
            "all_signs": get_all_signs(),
            "stats": primary_session.get_stats(),
            "active_engine": active_ai_engine,
            "server_ip": lan_ip,
            "server_port": port,
            "server_ws_url": f"ws://{lan_ip}:{port}/ws/stream",
            "static_version": _server_instance_id,
        }
    )

@app.get("/api/curriculum")
def get_curriculum():
    return {
        "total": len(get_all_signs()),
        "signs": get_all_signs(),
        "static_count": len(get_signs_by_type("static")),
        "dynamic_count": len(get_signs_by_type("dynamic"))
    }

@app.get("/api/session/current")
def get_current_session():
    return {
        "current_sign": primary_session.get_current_sign(),
        "stats": primary_session.get_stats(),
        "evaluator_mode": evaluator_instance.mode,
        "active_ai_engine": active_ai_engine
    }

@app.get("/api/session/mode")
def get_practice_mode():
    return {
        "status": "ok",
        "mode": primary_session.practice_mode,
        "is_curriculum_active": primary_session.is_curriculum_active
    }

@app.post("/api/session/mode")
async def set_practice_mode_endpoint(payload: Dict[str, Any]):
    requested_mode = payload.get("mode", "guided")
    new_mode = primary_session.set_practice_mode(requested_mode)
    await ws_hub.broadcast_json({
        "type": "practice_mode_changed",
        "mode": new_mode,
        "is_curriculum_active": primary_session.is_curriculum_active,
        "timestamp": time.time()
    })
    return {
        "status": "ok",
        "mode": new_mode,
        "is_curriculum_active": primary_session.is_curriculum_active
    }

@app.get("/api/session/progress")
def get_session_progress():
    return {
        "status": "ok",
        "stats": primary_session.get_stats()
    }

@app.post("/api/session/progress/sync")
def sync_session_progress(payload: Dict[str, Any]):
    completed_ids = payload.get("completed_ids", [])
    in_progress_ids = payload.get("in_progress_ids", [])
    viewed_ids = payload.get("viewed_ids", [])
    primary_session.sync_client_progress(
        completed_ids=completed_ids,
        in_progress_ids=in_progress_ids,
        viewed_ids=viewed_ids
    )
    return {
        "status": "ok",
        "stats": primary_session.get_stats()
    }

@app.post("/api/session/progress/reset")
def reset_session_progress():
    primary_session.reset_session()
    asl_recognizer_instance.reset_state()
    evaluator_instance.reset_state()
    return {
        "status": "ok",
        "stats": primary_session.get_stats(),
        "current_sign": primary_session.get_current_sign()
    }

@app.get("/api/translation/vocabulary")
def get_translation_vocabulary():
    """
    Returns the grounded, curriculum-independent vocabulary supported by
    the real-time translation engine and champion MLP classifier.
    """
    vocab = asl_recognizer_instance.get_supported_translation_vocabulary()
    cats = {"alphabet": 0, "digit": 0, "conversational": 0}
    for item in vocab.values():
        c = item.get("category")
        if c in cats:
            cats[c] += 1
    return {
        "status": "ok",
        "total_signs": len(vocab),
        "categories_count": cats,
        "vocabulary": vocab
    }

@app.post("/api/ai/ask")
async def ai_ask_endpoint(payload: Dict[str, Any]):
    """
    Asks the Generative AI ASL Tutor (SignSage / Gemini).
    """
    prompt = payload.get("message", "").strip()
    sign_id = payload.get("sign_id", primary_session.active_sign_id)
    history = payload.get("history", [])
    if not prompt:
        return JSONResponse(status_code=400, content={"error": "Message is required"})
    
    resp = await gemini_tutor_instance.ask(prompt, current_sign_id=sign_id, history=history)
    return resp

@app.post("/api/ai/diagnose")
async def ai_diagnose_endpoint(payload: Dict[str, Any]):
    """
    Diagnoses learner feedback with targeted AI pedagogical coaching.
    """
    sign_id = payload.get("sign_id", primary_session.active_sign_id)
    raw_feedback = payload.get("raw_feedback", "")
    confidence = float(payload.get("confidence", 0.5))
    diagnosis = await gemini_tutor_instance.diagnose_feedback(sign_id, raw_feedback, confidence)
    return {"diagnosis": diagnosis}

class ModelSelectRequest(BaseModel):
    version: str  # 'v3_improved', 'v2_scratch', or 'v1_backup'

@app.get("/api/model/status")
def get_model_status():
    """Returns status, metadata, and available versions for the ML classifier."""
    return ml_classifier_instance.get_active_model_info()

@app.post("/api/model/select")
def select_active_model(req: ModelSelectRequest):
    """Safely switches between Improved Model v3, Scratch Model v2, and Backup Model v1."""
    success = ml_classifier_instance.set_active_model(req.version)
    return {
        "status": "ok" if success else "error",
        "active_model": ml_classifier_instance.get_active_model_info()
    }

@app.get("/api/ai/model_info")
def get_ai_model_info():
    """
    Returns architecture, metrics, and classification matrix of the currently active ML model.
    """
    if ml_classifier_instance.active_version == "v3_improved":
        metrics_name = "asl_model_metrics_improved_v3.json"
    elif ml_classifier_instance.active_version == "v2_scratch":
        metrics_name = "asl_model_metrics_scratch_v2.json"
    else:
        metrics_name = "asl_model_metrics.json"
    metrics_path = os.path.join(BASE_DIR, "models", metrics_name)
    if not os.path.exists(metrics_path):
        metrics_path = os.path.join(BASE_DIR, "models", "asl_model_metrics.json")

    if os.path.exists(metrics_path):
        with open(metrics_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "status": "model_not_found",
        "is_loaded": ml_classifier_instance.is_loaded
    }

@app.post("/api/session/select/{sign_id}")
async def select_sign(sign_id: str):
    success = primary_session.set_sign_by_id(sign_id)
    if not success:
        return JSONResponse(status_code=404, content={"error": "Sign not found"})
    
    asl_recognizer_instance.reset_state()
    current_sign = primary_session.get_current_sign()
    await ws_hub.broadcast_json({
        "type": "sign_changed",
        "sign": current_sign,
        "stats": primary_session.get_stats()
    })
    return {"status": "ok", "current_sign": current_sign}

@app.post("/api/session/next")
async def next_sign():
    asl_recognizer_instance.reset_state()
    sign = primary_session.next_sign()
    await ws_hub.broadcast_json({
        "type": "sign_changed",
        "sign": sign,
        "stats": primary_session.get_stats()
    })
    return {"status": "ok", "current_sign": sign}

@app.post("/api/session/prev")
async def prev_sign():
    asl_recognizer_instance.reset_state()
    sign = primary_session.previous_sign()
    await ws_hub.broadcast_json({
        "type": "sign_changed",
        "sign": sign,
        "stats": primary_session.get_stats()
    })
    return {"status": "ok", "current_sign": sign}

class EvaluatorModeRequest(BaseModel):
    mode: str

class TransitionDelayRequest(BaseModel):
    delay_ms: float = 1000.0

@app.post("/api/settings/transition-delay")
def set_transition_delay_endpoint(req: TransitionDelayRequest):
    asl_recognizer_instance.set_transition_delay(req.delay_ms)
    return {
        "status": "ok",
        "transition_delay_ms": asl_recognizer_instance.boundary_detector.transition_delay_ms
    }

@app.post("/api/evaluator/mode")
def set_evaluator_mode(req: EvaluatorModeRequest):
    global active_ai_engine
    if req.mode in ("MEDIAPIPE", "REAL_AI"):
        active_ai_engine = "MEDIAPIPE"
        evaluator_instance.set_mode("MEDIAPIPE")
    else:
        evaluator_instance.set_mode(req.mode)
        active_ai_engine = req.mode
    return {"status": "ok", "mode": evaluator_instance.mode, "engine": active_ai_engine}


class EdgeStreamState:
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    RECEIVING_FRAMES = "receiving_frames"
    STREAM_STALLED = "stream_stalled"
    TEMPORARILY_INTERRUPTED = "temporarily_interrupted"
    RECONNECTING = "reconnecting"
    RECOVERED = "recovered"
    ERROR = "error"
    PAUSED = "paused"


class EdgeStreamTracker:
    def __init__(self):
        self.state = EdgeStreamState.DISCONNECTED
        self.is_connected = False
        self.is_paused = False
        self.connection_epoch = 0
        self.client_host = None
        self.active_edge_ws = None
        self.last_frame_ts = 0.0
        self.last_decoded_ts = 0.0
        self.last_raw_frame_ts = 0.0
        self.last_relayed_ts = 0.0
        self.last_capture_ts = 0.0
        self.last_seq_id = 0
        self.last_captured_seq_id = 0
        self.last_relayed_seq_id = 0
        self.header_parse_errors = 0
        self.reconnect_count = 0
        self.width = 640
        self.height = 480
        self.frame_count = 0
        self.decoded_frame_count = 0
        self.decode_error_count = 0
        self.consecutive_decode_errors = 0
        self.fps = 0.0
        self.rx_fps = 0.0
        self.ai_fps = 0.0
        self.captured_fps = 0.0
        self._fps_window = []
        self._rx_fps_window = []
        self._ai_fps_window = []
        self.last_jpeg_bytes = None
        self.connected_event_sent = False
        self.is_synthetic = False
        self.laptop_cpu_percent = 0.0
        self.laptop_ram_percent = 0.0
        self._last_host_sample_ts = 0.0
        self.camera_geometry: Dict[str, Any] = {}
        self._last_geometry_log_key = None

        # Telemetry metrics (Real or modeled for Raspberry Pi 4)
        self.cpu_percent = 21.4
        self.gpu_percent = 14.8
        self.ram_used_mb = 425.0
        self.ram_total_mb = 3906.0
        self.ram_percent = 10.9
        self.power_watts = 3.42
        self.temperature_c = 46.2
        self.voltage_v = 5.08
        self.last_telemetry_ts = 0.0
        self.telemetry_history = deque(maxlen=60)

        # Sub-millisecond stage latency tracking
        self.latency_pi_ms = 8.0
        self.latency_net_ms = 8.0
        self.latency_server_ms = 14.0
        self.latency_e2e_ms = 30.0
        self.latency_history = deque(maxlen=100)
        self.clock_offset = 0.0
        self.last_rtt_ms = 8.0

        self._seed_telemetry_history()

    def set_state(self, new_state: str, reason: str = "") -> Tuple[bool, str, str]:
        """Transitions to new state if changed. Returns (changed, old_state, new_state)."""
        if self.state == new_state:
            return False, self.state, self.state
        old_state = self.state
        self.state = new_state
        log_step("edge", "STATE_CHANGE", f"RPi Edge Stream state: {old_state} -> {new_state} ({reason or 'no reason given'})")
        return True, old_state, new_state

    def on_connect(self, client_host: str, websocket: Optional[WebSocket] = None):
        was_ever_connected = self.frame_count > 0 or self.connection_epoch > 0
        self.connection_epoch += 1
        if was_ever_connected:
            self.reconnect_count += 1
        self.is_connected = True
        self.client_host = client_host
        if websocket is not None:
            self.active_edge_ws = websocket
        self.consecutive_decode_errors = 0
        if not self.is_paused:
            self.set_state(EdgeStreamState.CONNECTED, f"WebSocket connected from {client_host} (epoch={self.connection_epoch})")

    def on_raw_frame(self, seq_id: int, width: int, height: int, jpeg_bytes: bytes,
                     capture_ts: float = 0.0, encode_dur_ms: float = 0.0, clock_offset: float = 0.0,
                     captured_seq_id: int = 0):
        now = time.time()
        self.last_raw_frame_ts = now
        if capture_ts > 0:
            self.last_capture_ts = capture_ts
        self.last_seq_id = seq_id
        if captured_seq_id > 0:
            self.last_captured_seq_id = captured_seq_id
        self.width = width
        self.height = height
        self.frame_count += 1
        self.clock_offset = clock_offset
        self._rx_fps_window.append(now)
        if len(self._rx_fps_window) > 30:
            self._rx_fps_window.pop(0)
        if len(self._rx_fps_window) >= 2:
            dt = self._rx_fps_window[-1] - self._rx_fps_window[0]
            if dt > 0:
                self.rx_fps = round((len(self._rx_fps_window) - 1) / dt, 1)

    def on_frame_relayed(self, seq_id: int, width: int, height: int, jpeg_bytes: bytes, epoch: Optional[int] = None):
        """Updates live video relay FPS and latest frame immediately without waiting for MediaPipe."""
        if epoch is not None and (not self.is_connected or epoch != self.connection_epoch):
            return
        now = time.time()
        self.last_frame_ts = now
        self.last_relayed_ts = now
        self.last_relayed_seq_id = seq_id
        self.last_jpeg_bytes = jpeg_bytes

        self._fps_window.append(now)
        if len(self._fps_window) > 30:
            self._fps_window.pop(0)
        if len(self._fps_window) >= 2:
            dt = self._fps_window[-1] - self._fps_window[0]
            if dt > 0:
                self.fps = round((len(self._fps_window) - 1) / dt, 1)

        if not self.is_paused and self.is_connected:
            self.set_state(EdgeStreamState.RECEIVING_FRAMES, f"Streaming frame #{seq_id}")

    def on_frame_decoded(self, seq_id: int, width: int, height: int, jpeg_bytes: bytes, epoch: Optional[int] = None):
        # Guard against stale in-flight MediaPipe frames completing after disconnect/reconnect
        if epoch is not None and (not self.is_connected or epoch != self.connection_epoch):
            return
        now = time.time()
        self.last_decoded_ts = now
        self.last_frame_ts = now
        self.decoded_frame_count += 1
        self.consecutive_decode_errors = 0
        self.last_jpeg_bytes = jpeg_bytes
        if width > 0 and height > 0:
            self.width = int(width)
            self.height = int(height)
            self.camera_geometry["server_decoded"] = f"{self.width}x{self.height}"
            self.camera_geometry["server_aspect"] = round(self.width / max(1, self.height), 4)

        self._ai_fps_window.append(now)
        if len(self._ai_fps_window) > 30:
            self._ai_fps_window.pop(0)
        if len(self._ai_fps_window) >= 2:
            dt = self._ai_fps_window[-1] - self._ai_fps_window[0]
            if dt > 0:
                self.ai_fps = round((len(self._ai_fps_window) - 1) / dt, 1)
        if self.fps == 0.0:
            self.fps = self.ai_fps

        if not self.is_paused and self.is_connected:
            self.set_state(EdgeStreamState.RECEIVING_FRAMES, f"Decoded frame #{seq_id}")

    def on_decode_error(self, frame_size: int, client_host: str):
        self.decode_error_count += 1
        self.consecutive_decode_errors += 1
        if self.consecutive_decode_errors >= 8:
            self.set_state(EdgeStreamState.ERROR, f"Persistent JPEG decode failure ({self.consecutive_decode_errors} consecutive frames)")

    def on_pause(self):
        self.is_paused = True
        self.fps = 0.0
        self.set_state(EdgeStreamState.PAUSED, "SSH stream pause command received")

    def on_resume(self):
        self.is_paused = False
        if self.is_connected:
            self.set_state(EdgeStreamState.CONNECTED, "SSH stream resume command received")
        else:
            self.set_state(EdgeStreamState.DISCONNECTED, "Stream resumed but not connected")

    def on_disconnect(self, client_host: str, unexpected: bool = False, websocket: Optional[WebSocket] = None) -> bool:
        if websocket is not None and self.active_edge_ws is not None and websocket is not self.active_edge_ws:
            # A newer edge connection already replaced this stale socket.
            return False
        self.connection_epoch += 1
        self.active_edge_ws = None
        self.is_connected = False
        self.fps = 0.0
        self.rx_fps = 0.0
        self.ai_fps = 0.0
        self.connected_event_sent = False
        if unexpected:
            self.set_state(EdgeStreamState.RECONNECTING, f"Connection to {client_host} dropped unexpectedly")
        else:
            self.set_state(EdgeStreamState.DISCONNECTED, f"Connection from {client_host} closed")
        return True

    def sample_host_metrics(self):
        now = time.time()
        if (now - self._last_host_sample_ts) < 1.0:
            return
        self._last_host_sample_ts = now
        try:
            self.laptop_cpu_percent = round(float(psutil.cpu_percent(interval=None)), 1)
            self.laptop_ram_percent = round(float(psutil.virtual_memory().percent), 1)
        except Exception:
            pass

    def evaluate_staleness(self) -> bool:
        """Checks whether an active stream has stalled; returns True if state transitioned."""
        now = time.time()
        latest_ts = max(self.last_raw_frame_ts, self.last_frame_ts, self.last_decoded_ts)
        if self.state == EdgeStreamState.RECEIVING_FRAMES and not self.is_paused:
            if latest_ts > 0 and (now - latest_ts) > 3.0:
                self.fps = 0.0
                self.rx_fps = 0.0
                self.ai_fps = 0.0
                changed, _, _ = self.set_state(
                    EdgeStreamState.TEMPORARILY_INTERRUPTED,
                    f"No frames received for {round(now - latest_ts, 1)}s (last_rx_seq=#{self.last_seq_id})",
                )
                return changed
        return False

    def _seed_telemetry_history(self):
        now = time.time()
        for i in range(25, 0, -1):
            ts = now - (i * 2.0)
            t_str = time.strftime("%H:%M:%S", time.localtime(ts))
            self.telemetry_history.append({
                "timestamp": ts,
                "time": t_str,
                "cpu": round(19.0 + (i % 5) * 1.2, 1),
                "gpu": round(13.5 + (i % 4) * 0.8, 1),
                "ram": round(415.0 + (i % 6) * 3.0, 1),
                "ram_percent": round(10.6 + (i % 6) * 0.1, 1),
                "power": round(3.30 + (i % 5) * 0.05, 2),
                "temperature": round(45.0 + (i % 3) * 0.4, 1)
            })

    def record_frame(self, seq_id: int, width: int, height: int, jpeg_bytes: bytes,
                     capture_ts: float = 0.0, encode_dur_ms: float = 0.0, clock_offset: float = 0.0,
                     captured_seq_id: int = 0):
        self.on_raw_frame(seq_id, width, height, jpeg_bytes, capture_ts, encode_dur_ms, clock_offset, captured_seq_id)

    def record_latency(self, latency_metrics: Dict[str, float]):
        self.latency_pi_ms = latency_metrics.get("rpi_ms", self.latency_pi_ms)
        self.latency_net_ms = latency_metrics.get("net_ms", self.latency_net_ms)
        self.latency_server_ms = latency_metrics.get("server_ms", self.latency_server_ms)
        self.latency_e2e_ms = latency_metrics.get("e2e_ms", self.latency_e2e_ms)
        self.latency_history.append({
            "timestamp": time.time(),
            **latency_metrics
        })

    def get_latency_stats(self) -> Dict[str, Any]:
        if not self.latency_history:
            return {
                "e2e_avg_ms": 30.0,
                "e2e_p50_ms": 28.0,
                "e2e_p95_ms": 45.0,
                "rpi_ms": self.latency_pi_ms,
                "net_ms": self.latency_net_ms,
                "server_ms": self.latency_server_ms,
                "e2e_ms": self.latency_e2e_ms
            }
        e2es = [m["e2e_ms"] for m in self.latency_history if "e2e_ms" in m]
        return {
            "e2e_avg_ms": round(float(np.mean(e2es)), 1) if e2es else self.latency_e2e_ms,
            "e2e_p50_ms": round(float(np.percentile(e2es, 50)), 1) if e2es else self.latency_e2e_ms,
            "e2e_p95_ms": round(float(np.percentile(e2es, 95)), 1) if e2es else self.latency_e2e_ms,
            "e2e_max_ms": round(float(np.max(e2es)), 1) if e2es else self.latency_e2e_ms,
            "rpi_ms": self.latency_pi_ms,
            "net_ms": self.latency_net_ms,
            "server_ms": self.latency_server_ms,
            "e2e_ms": self.latency_e2e_ms,
            "clock_offset_ms": round(self.clock_offset * 1000.0, 1)
        }

    def record_telemetry(self, data: Dict[str, Any]):
        now = time.time()
        self.last_telemetry_ts = now
        self.cpu_percent = float(data.get("cpu_percent", self.cpu_percent))
        self.gpu_percent = float(data.get("gpu_percent", self.gpu_percent))
        self.ram_used_mb = float(data.get("ram_used_mb", self.ram_used_mb))
        self.ram_total_mb = float(data.get("ram_total_mb", self.ram_total_mb))
        self.ram_percent = float(data.get("ram_percent", self.ram_percent))
        self.power_watts = float(data.get("power_watts", self.power_watts))
        self.temperature_c = float(data.get("temperature_c", self.temperature_c))
        self.voltage_v = float(data.get("voltage_v", self.voltage_v))
        if "captured_fps" in data:
            self.captured_fps = float(data["captured_fps"])
        if "captured_seq_id" in data and int(data["captured_seq_id"]) > 0:
            self.last_captured_seq_id = int(data["captured_seq_id"])
        geom = data.get("camera_geometry")
        if isinstance(geom, dict) and geom:
            self.camera_geometry.update(geom)
            log_key = (
                geom.get("sensor_mode"),
                tuple(geom.get("scaler_crop") or ()),
                geom.get("picam2_output"),
                geom.get("jpeg_frame"),
            )
            if log_key != self._last_geometry_log_key:
                self._last_geometry_log_key = log_key
                log_step(
                    "edge",
                    "DIM_AUDIT",
                    f"RPi geometry: native={geom.get('native_sensor')} | mode={geom.get('sensor_mode')} | "
                    f"ScalerCrop={geom.get('scaler_crop')} (zoom={geom.get('crop_zoom_factor', 1.0)}x) | "
                    f"Picamera2={geom.get('picam2_output')} | JPEG={geom.get('jpeg_frame')} | "
                    f"Server={self.camera_geometry.get('server_decoded', f'{self.width}x{self.height}')}",
                )
        if "status" in data:
            if data["status"] == "PAUSED":
                self.on_pause()
            elif data["status"] == "RUNNING" and self.is_paused:
                self.on_resume()

        self.telemetry_history.append({
            "timestamp": now,
            "time": time.strftime("%H:%M:%S", time.localtime(now)),
            "cpu": self.cpu_percent,
            "gpu": self.gpu_percent,
            "ram": self.ram_used_mb,
            "ram_percent": self.ram_percent,
            "power": self.power_watts,
            "temperature": self.temperature_c
        })

    def get_telemetry(self) -> Dict[str, Any]:
        self.evaluate_staleness()
        now = time.time()
        if (now - self.last_telemetry_ts) > 3.5:
            self.cpu_percent = round(20.5 + np.sin(now * 0.4) * 3.5, 1)
            self.gpu_percent = round(14.2 + np.cos(now * 0.3) * 2.0, 1)
            self.ram_used_mb = round(422.0 + np.sin(now * 0.2) * 6.0, 1)
            self.ram_percent = round((self.ram_used_mb / self.ram_total_mb) * 100.0, 1)
            self.power_watts = round(2.70 + (self.cpu_percent / 100.0 * 2.40) + (self.gpu_percent / 100.0 * 0.60) + 0.35, 2)
            self.temperature_c = round(45.5 + (self.cpu_percent * 0.08), 1)

            if not self.telemetry_history or (now - self.telemetry_history[-1]["timestamp"] >= 2.0):
                self.telemetry_history.append({
                    "timestamp": now,
                    "time": time.strftime("%H:%M:%S", time.localtime(now)),
                    "cpu": self.cpu_percent,
                    "gpu": self.gpu_percent,
                    "ram": self.ram_used_mb,
                    "ram_percent": self.ram_percent,
                    "power": self.power_watts,
                    "temperature": self.temperature_c
                })

        is_streaming_active = (self.state == EdgeStreamState.RECEIVING_FRAMES)
        now = time.time()
        age = now - self.last_decoded_ts if self.last_decoded_ts > 0 else 9999.0
        is_conn = self.is_connected or (age < 5.0)
        return {
            "state": self.state,
            "connected": is_conn,
            "streaming": is_streaming_active,
            "paused": self.is_paused,
            "cpu_percent": self.cpu_percent,
            "gpu_percent": self.gpu_percent,
            "ram_used_mb": self.ram_used_mb,
            "ram_total_mb": self.ram_total_mb,
            "ram_percent": self.ram_percent,
            "power_watts": self.power_watts,
            "temperature_c": self.temperature_c,
            "voltage_v": self.voltage_v,
            "fps": self.fps if is_streaming_active else 0.0,
            "rx_fps": self.rx_fps if is_streaming_active else 0.0,
            "captured_fps": self.captured_fps if is_streaming_active else 0.0,
            "ai_fps": self.ai_fps if is_streaming_active else 0.0,
            "latency": self.get_latency_stats(),
            "history": list(self.telemetry_history)
        }

    def get_status(self) -> Dict[str, Any]:
        self.evaluate_staleness()
        self.sample_host_metrics()
        now = time.time()
        latest_ts = max(self.last_frame_ts, self.last_decoded_ts)
        age = now - latest_ts if latest_ts > 0 else 9999.0
        is_active = (self.state == EdgeStreamState.RECEIVING_FRAMES)
        is_conn = self.is_connected or (age < 5.0)
        return {
            "id": "rpi_edge",
            "type": "remote",
            "name": "Raspberry Pi 4B Camera Module (Direct Stream)",
            "state": self.state,
            "connected": is_conn,
            "streaming": is_active,
            "paused": self.is_paused,
            "is_synthetic": self.is_synthetic,
            "stream_source": "synthetic" if self.is_synthetic else "physical_camera",
            "fps": self.fps if is_active else 0.0,
            "captured_fps": self.captured_fps if is_active else 0.0,
            "ai_fps": self.ai_fps if is_active else 0.0,
            "resolution": f"{self.width}x{self.height}" if is_conn else "640x480",
            "aspect_ratio": round(self.width / max(1, self.height), 4) if is_conn else 1.3333,
            "camera_geometry": dict(self.camera_geometry) if self.camera_geometry else {},
            "last_seen_sec": round(age, 2) if latest_ts > 0 else None,
            "last_captured_seq_id": self.last_captured_seq_id,
            "last_received_seq_id": self.last_seq_id,
            "last_relayed_seq_id": self.last_relayed_seq_id,
            "total_frames": self.frame_count,
            "decoded_frames": self.decoded_frame_count,
            "relayed_frames": edge_video_relay.relayed_frames if 'edge_video_relay' in globals() else 0,
            "dropped_video_frames": edge_video_relay.dropped_video_frames if 'edge_video_relay' in globals() else 0,
            "dropped_stale_frames": edge_pipeline.dropped_stale_frames if 'edge_pipeline' in globals() else 0,
            "pending_video_frames": 1 if ('edge_video_relay' in globals() and edge_video_relay._latest_frame is not None) else 0,
            "pending_ai_frames": 1 if ('edge_pipeline' in globals() and edge_pipeline._latest_payload is not None) else 0,
            "processed_pipeline_frames": edge_pipeline.processed_frames if 'edge_pipeline' in globals() else self.decoded_frame_count,
            "decode_errors": self.decode_error_count,
            "power_watts": self.power_watts,
            "cpu_percent": self.cpu_percent,
            "ram_percent": self.ram_percent,
            "laptop_cpu_percent": self.laptop_cpu_percent,
            "laptop_ram_percent": self.laptop_ram_percent,
            "latency": self.get_latency_stats()
        }

edge_tracker = EdgeStreamTracker()


async def _edge_stream_watchdog_loop():
    """Proactively detects stalled RPi streams and notifies connected browsers."""
    while True:
        try:
            await asyncio.sleep(2.0)
            if edge_tracker.evaluate_staleness():
                await ws_hub.broadcast_json({
                    "type": "edge_status_changed",
                    "state": edge_tracker.state,
                    "edge_node": edge_tracker.get_status(),
                    "timestamp": time.time(),
                })
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger_edge.debug(f"Edge watchdog note: {e}")


def _unpack_edge_binary_frame(raw_bytes: bytes, recv_ts: float, fallback_seq: int) -> Tuple[int, float, float, int, int, int, float, int, bytes]:
    """
    Safely unpacks Raspberry Pi binary frame headers without false-matching JPEG SOI (0xFF 0xD8)
    inside packed numeric header fields (timestamps, clock_offset, seq_id).
    Checks exact known header offsets first: 34B (!IdfHHHdI), 30B (!IdfHHHd), 16B (!IdHH), 0B (raw JPEG).
    """
    n = len(raw_bytes)
    encode_dur_ms = 8.0
    clock_offset = 0.0
    flags = 0x01
    cap_seq = 0

    try:
        # 1. Exact 34-byte v3.4 header followed immediately by JPEG SOI
        if n > 36 and raw_bytes[34:36] == b"\xff\xd8":
            seq_id, capture_ts, encode_dur_ms, width, height, flags, clock_offset, cap_seq = struct.unpack(
                "!IdfHHHdI", raw_bytes[:34]
            )
            return seq_id, capture_ts, encode_dur_ms, width, height, flags, clock_offset, cap_seq, raw_bytes[34:]

        # 2. Exact 30-byte legacy v3.2 header followed immediately by JPEG SOI
        if n > 32 and raw_bytes[30:32] == b"\xff\xd8":
            seq_id, capture_ts, encode_dur_ms, width, height, flags, clock_offset = struct.unpack(
                "!IdfHHHd", raw_bytes[:30]
            )
            return seq_id, capture_ts, encode_dur_ms, width, height, flags, clock_offset, 0, raw_bytes[30:]

        # 3. Exact 16-byte legacy v2 header followed immediately by JPEG SOI
        if n > 18 and raw_bytes[16:18] == b"\xff\xd8":
            seq_id, capture_ts, width, height = struct.unpack("!IdHH", raw_bytes[:16])
            return seq_id, capture_ts, encode_dur_ms, width, height, flags, clock_offset, 0, raw_bytes[16:]

        # 4. Raw headerless JPEG
        if n >= 2 and raw_bytes[:2] == b"\xff\xd8":
            return fallback_seq, recv_ts, encode_dur_ms, 640, 480, flags, clock_offset, 0, raw_bytes

        # 5. Last-resort SOI scan (never crashes on unexpected header length)
        idx = raw_bytes.find(b"\xff\xd8")
        if idx > 0:
            return fallback_seq, recv_ts, encode_dur_ms, 640, 480, flags, clock_offset, 0, raw_bytes[idx:]
    except struct.error as se:
        edge_tracker.header_parse_errors += 1
        log_step("edge", "HEADER_UNPACK_ERR", f"Recovered from binary header unpack error ({se}, len={n})")
        idx = raw_bytes.find(b"\xff\xd8", 34)
        if idx == -1:
            idx = raw_bytes.find(b"\xff\xd8")
        jpeg_slice = raw_bytes[idx:] if idx >= 0 else raw_bytes
        return fallback_seq, recv_ts, encode_dur_ms, 640, 480, flags, clock_offset, 0, jpeg_slice

    return fallback_seq, recv_ts, encode_dur_ms, 640, 480, flags, clock_offset, 0, raw_bytes

@app.get("/api/camera/sources")
def get_camera_sources():
    """Returns Raspberry Pi 4 camera status as primary video source with local fallback."""
    status = edge_tracker.get_status()
    local_source = {
        "id": "default",
        "name": "Local Host Webcam (Fallback)",
        "type": "local",
        "supports_enumeration": True
    }
    return {
        "status": "ok",
        "exclusive_source": "rpi_edge",
        "sources": [
            status,
            local_source
        ]
    }


@app.get("/api/camera/fov")
def get_camera_fov_diagnostics():
    """Returns full sensor mode, ScalerCrop, crop zoom factor, and stage dimension diagnostics."""
    status = edge_tracker.get_status()
    geom = status.get("camera_geometry", {}) or {}
    edge_updated = bool(
        status.get("last_captured_seq_id", 0) > 0
        or geom.get("sensor_mode")
        or geom.get("scaler_crop")
    )
    return {
        "status": "ok",
        "connected": status.get("connected", False),
        "streaming": status.get("streaming", False),
        "fps": status.get("fps", 0.0),
        "captured_fps": status.get("captured_fps", 0.0),
        "output_resolution": status.get("resolution", "640x480"),
        "output_aspect_ratio": status.get("aspect_ratio", 1.3333),
        "edge_streamer_updated": edge_updated,
        "camera_geometry": geom,
        "update_command_on_pi": "curl -fsSL http://signify-server.local:8000/update_rpi.sh | bash",
        "inspect_command_on_pi": "python3 ~/signify/rpi_edge_streamer.py --inspect-fov",
    }

@app.get("/api/diag/runtime")
def get_runtime_diagnostics():
    """Returns active process ID, imported module paths, and live recognition timing config."""
    import inspect, sys
    from app.sign_validation_layer import sign_validation_layer_instance
    from app.ml_classifier import ml_classifier_instance
    cur_sign = primary_session.get_current_sign()
    return {
        "pid": os.getpid(),
        "cwd": os.getcwd(),
        "python_executable": sys.executable,
        "build_id": _server_instance_id,
        "practice_mode": primary_session.practice_mode,
        "recognizer_module_file": inspect.getfile(asl_recognizer_instance.__class__),
        "recognizer_instance_id": id(asl_recognizer_instance),
        "shared_by_lesson_and_translation": True,
        "temporal_stabilizer": {
            "window_size": asl_recognizer_instance.temporal_stabilizer.window_size,
            "min_hits": asl_recognizer_instance.temporal_stabilizer.min_hits,
            "min_confirmed_conf": asl_recognizer_instance.temporal_stabilizer.min_confirmed_conf,
        },
        "boundary_detector": {
            "commit_hold_ms": asl_recognizer_instance.boundary_detector.commit_hold_ms,
            "transition_delay_ms": asl_recognizer_instance.boundary_detector.transition_delay_ms,
            "velocity_threshold": asl_recognizer_instance.boundary_detector.velocity_threshold,
            "restrike_velocity_threshold": asl_recognizer_instance.boundary_detector.restrike_velocity_threshold,
        },
        "sign_validation_config": dict(sign_validation_layer_instance.config.__dict__),
        "lesson_current_sign_hold_sec": cur_sign.get("target_hold_sec", 1.0) if cur_sign else 1.0,
        "models": {
            "mlp_loaded": ml_classifier_instance.is_loaded,
            "mlp_version": getattr(ml_classifier_instance, "active_model_version", "unknown"),
            "mlp_classes": len(ml_classifier_instance.classes),
        },
    }

@app.get("/api/camera/stream/rpi")
async def mjpeg_stream_rpi():
    """MJPEG stream endpoint of the latest Raspberry Pi video frames."""
    async def frame_generator():
        last_sent_ts = 0.0
        while True:
            if edge_tracker.last_jpeg_bytes and edge_tracker.last_frame_ts != last_sent_ts:
                last_sent_ts = edge_tracker.last_frame_ts
                yield (b"--frame\r\n"
                       b"Content-Type: image/jpeg\r\n\r\n" + edge_tracker.last_jpeg_bytes + b"\r\n")
            await asyncio.sleep(0.03)

    return StreamingResponse(frame_generator(), media_type="multipart/x-mixed-replace; boundary=frame")

def _compute_stage_latency(
    capture_ts: float,
    recv_ts: float,
    stage_done_ts: float,
    encode_dur_ms: float,
    clock_offset: float,
    server_proc_ms: float,
) -> Tuple[float, float, float]:
    """Computes synchronized (rpi_ms, net_ms, e2e_ms) without artificially clamping queue spikes."""
    rpi_ms = round(encode_dur_ms, 1) if encode_dur_ms > 0 else 4.0
    if capture_ts > 0 and clock_offset != 0.0:
        adjusted_capture = capture_ts + clock_offset
        net_ms = max(0.5, round((recv_ts - adjusted_capture) * 1000.0 - rpi_ms, 1))
        e2e_ms = max(1.0, round((stage_done_ts - adjusted_capture) * 1000.0, 1))
        return rpi_ms, net_ms, e2e_ms
    if capture_ts > 0 and edge_tracker.last_rtt_ms > 0:
        net_ms = max(0.5, round(edge_tracker.last_rtt_ms / 2.0, 1))
    else:
        net_ms = 5.0
    e2e_ms = round(rpi_ms + net_ms + server_proc_ms, 1)
    return rpi_ms, net_ms, e2e_ms


def _compact_hands_for_ws(hands: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Rounds hand landmark coordinates to 4 decimals to cut JSON serialization & WS bandwidth."""
    if not hands:
        return []
    compact = []
    for h in hands:
        lms = h.get("landmarks") or []
        compact.append({
            "handedness": h.get("handedness", "Right"),
            "landmarks": [
                {
                    "x": round(float(p["x"]), 4),
                    "y": round(float(p["y"]), 4),
                    "z": round(float(p.get("z", 0.0)), 4),
                }
                for p in lms
            ],
        })
    return compact


def _decode_and_infer(jpeg_bytes: bytes, raw_fallback_bytes: Optional[bytes], detect_pose: bool):
    """Executes JPEG decode + MediaPipe inference on worker thread without blocking asyncio loop."""
    t_decode_start = time.perf_counter()
    frame_bgr = landmark_engine_instance.decode_jpeg(jpeg_bytes)
    used_bytes = jpeg_bytes
    if frame_bgr is None and raw_fallback_bytes:
        frame_bgr = landmark_engine_instance.decode_jpeg(raw_fallback_bytes)
        if frame_bgr is not None:
            used_bytes = raw_fallback_bytes
    t_decode_done = time.perf_counter()
    decode_ms = (t_decode_done - t_decode_start) * 1000.0
    if frame_bgr is None:
        return None, decode_ms, None, used_bytes
    cv_res = landmark_engine_instance.process_frame(frame_bgr, detect_pose)
    return frame_bgr, decode_ms, cv_res, used_bytes


async def process_and_broadcast_edge_frame(
    seq_id: int,
    width: int,
    height: int,
    jpeg_bytes: bytes,
    raw_fallback_bytes: bytes = None,
    client_host: str = "rpi_edge",
    exclude_ws: Optional[WebSocket] = None,
    active_practice_mode: str = "guided",
    capture_ts: float = 0.0,
    recv_ts: float = 0.0,
    encode_dur_ms: float = 8.0,
    clock_offset: float = 0.0,
    include_image_in_json: Optional[bool] = None,
    connection_epoch: Optional[int] = None,
):
    """Processes incoming Raspberry Pi edge frame through MediaPipe and broadcasts AI result."""
    if connection_epoch is not None and (not edge_tracker.is_connected or connection_epoch != edge_tracker.connection_epoch):
        return

    effective_practice_mode = primary_session.practice_mode if primary_session.practice_mode == "free" else active_practice_mode
    target_sign = primary_session.get_current_sign() if effective_practice_mode != "free" else None
    detect_pose = True if (effective_practice_mode == "free" or (target_sign and target_sign.get("type") == "dynamic")) else False

    frame_bgr, decode_ms, cv_res, jpeg_bytes = await asyncio.to_thread(
        _decode_and_infer, jpeg_bytes, raw_fallback_bytes, detect_pose
    )

    # Re-check epoch after off-thread inference so a stale frame never revives a dead connection
    if connection_epoch is not None and (not edge_tracker.is_connected or connection_epoch != edge_tracker.connection_epoch):
        return

    if frame_bgr is None or cv_res is None:
        edge_tracker.on_decode_error(len(jpeg_bytes), client_host)
        log_step("edge", "FRAME_DECODE_ERR", f"Failed to decode JPEG frame ({len(jpeg_bytes)} bytes) from {client_host}")
        return

    # Frame decoded successfully! Advance tracker and check state transitions
    prev_state = edge_tracker.state
    dec_h, dec_w = frame_bgr.shape[:2]
    edge_tracker.on_frame_decoded(seq_id, dec_w, dec_h, jpeg_bytes, epoch=connection_epoch)

    # Broadcast state change or initial frame connection beacon
    if not edge_tracker.connected_event_sent or prev_state != edge_tracker.state:
        edge_tracker.connected_event_sent = True
        log_step("edge", "FRAME_RECV", f"RPi stream active: valid frame #{seq_id} ({width}x{height}, {len(jpeg_bytes)} bytes) from {client_host}")
        await ws_hub.broadcast_json({
            "type": "rpi_connected",
            "source": "rpi_edge",
            "state": edge_tracker.state,
            "timestamp": time.time(),
            "telemetry": edge_tracker.get_telemetry()
        })
        await ws_hub.broadcast_json({
            "type": "edge_status_changed",
            "state": edge_tracker.state,
            "prev_state": prev_state,
            "edge_node": edge_tracker.get_status(),
            "timestamp": time.time()
        })

    raw_hands = cv_res.get("hands", [])
    smoothed_hands = cv_res.get("smoothed_hands", raw_hands)
    compact_hands = _compact_hands_for_ws(smoothed_hands)

    t_rec_start = time.perf_counter()
    if effective_practice_mode == "free":
        free_res = asl_recognizer_instance.predict_free_sign(
            hands_data=raw_hands,
            pose_anchors=cv_res["pose"],
            latency_ms=cv_res["latency_ms"]
        )
        recognizer_ms = (time.perf_counter() - t_rec_start) * 1000.0
        eval_payload = {
            "type": "free_practice_result",
            "seq_id": seq_id,
            "prediction": free_res,
            "landmarks": compact_hands[0]["landmarks"] if compact_hands else None,
            "hands": compact_hands,
            "pose": cv_res["pose"],
            "source": "rpi_edge",
            "timestamp": time.time()
        }
    else:
        target_sign = primary_session.get_current_sign()
        if target_sign["type"] == "static":
            rec_res = asl_recognizer_instance.evaluate_static_sign(
                target_sign=target_sign,
                hands_data=raw_hands,
                latency_ms=cv_res["latency_ms"]
            )
        else:
            rec_res = asl_recognizer_instance.evaluate_dynamic_sign(
                target_sign=target_sign,
                hands_data=raw_hands,
                pose_anchors=cv_res["pose"],
                latency_ms=cv_res["latency_ms"]
            )
        recognizer_ms = (time.perf_counter() - t_rec_start) * 1000.0

        if rec_res.status == "completed" and rec_res.is_correct and rec_res.sign_id == target_sign["id"] and primary_session.is_curriculum_active:
            mock_compat = EvaluationResult(
                sign_id=rec_res.sign_id,
                sign_name=rec_res.sign_name,
                sign_type=rec_res.sign_type,
                recognized_symbol=rec_res.recognized_symbol,
                confidence=rec_res.confidence,
                is_correct=rec_res.is_correct,
                status=rec_res.status,
                feedback_message=rec_res.feedback_message,
                hold_progress=rec_res.hold_progress,
                motion_progress=rec_res.motion_progress,
                latency_ms=round(decode_ms + cv_res["latency_ms"] + recognizer_ms, 1),
                recognition_response_ms=rec_res.recognition_response_ms
            )
            primary_session.record_attempt(mock_compat)
            asyncio.create_task(asyncio.to_thread(db_service.record_attempt, rec_res.sign_id, True, rec_res.confidence))
            asyncio.create_task(db_service.sync_to_supabase())

        rec_dict = rec_res.dict()
        rec_dict.pop("landmarks", None)
        eval_payload = {
            "type": "evaluation_result",
            "seq_id": seq_id,
            "result": rec_dict,
            "stats": primary_session.get_stats(),
            "landmarks": compact_hands[0]["landmarks"] if compact_hands else None,
            "hands": compact_hands,
            "pose": cv_res["pose"],
            "source": "rpi_edge",
            "timestamp": time.time()
        }

    t_recognition_done = time.time()
    mediapipe_ms = cv_res["latency_ms"]
    server_ms = round(decode_ms + mediapipe_ms + recognizer_ms, 1)
    rpi_ms, net_ms, e2e_ms = _compute_stage_latency(
        capture_ts=capture_ts,
        recv_ts=recv_ts,
        stage_done_ts=t_recognition_done,
        encode_dur_ms=encode_dur_ms,
        clock_offset=clock_offset,
        server_proc_ms=server_ms,
    )
    edge_tracker.sample_host_metrics()

    latency_breakdown = {
        "seq_id": seq_id,
        "rpi_ms": rpi_ms,
        "net_ms": net_ms,
        "server_ms": server_ms,
        "e2e_ms": e2e_ms,
        "decode_ms": round(decode_ms, 1),
        "inference_ms": round(mediapipe_ms, 1),
        "recognizer_ms": round(recognizer_ms, 2),
        "clock_offset_ms": round(clock_offset * 1000.0, 1),
        "video_fps": edge_tracker.fps,
        "ai_fps": edge_tracker.ai_fps,
        "dropped_stale_frames": edge_pipeline.dropped_stale_frames,
        "dropped_video_frames": edge_video_relay.dropped_video_frames if 'edge_video_relay' in globals() else 0,
        "laptop_cpu_percent": edge_tracker.laptop_cpu_percent,
        "laptop_ram_percent": edge_tracker.laptop_ram_percent,
    }
    edge_tracker.record_latency(latency_breakdown)
    eval_payload["latency"] = latency_breakdown
    attach_b64 = (exclude_ws is None) if include_image_in_json is None else include_image_in_json
    jpeg_b64 = f"data:image/jpeg;base64,{base64.b64encode(jpeg_bytes).decode('ascii')}" if attach_b64 else None
    if jpeg_b64 is not None:
        eval_payload["image"] = jpeg_b64
    await ws_hub.broadcast_json(eval_payload, exclude=exclude_ws)


class _LatestSlotWorkerMixin:
    """Shared asyncio loop-safe worker lifecycle for latest-frame-wins single-slot pipelines."""

    def _init_worker(self):
        self._new_frame_event: Optional[asyncio.Event] = None
        self._worker_loop_ref = None
        self._worker_task = None
        self.is_running = True

    def _signal_new_frame(self):
        evt = self._new_frame_event
        loop = self._worker_loop_ref
        if evt is not None and loop is not None and not loop.is_closed():
            evt.set()

    def start_worker(self):
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None
        needs_new_task = (
            self._worker_task is None
            or self._worker_task.done()
            or (loop is not None and self._worker_loop_ref is not loop)
        )
        if needs_new_task:
            self._worker_loop_ref = loop
            self._new_frame_event = asyncio.Event()
            if loop is not None:
                self._worker_task = asyncio.create_task(self._worker_loop())


class EdgeVideoRelay(_LatestSlotWorkerMixin):
    """
    Decoupled Latest-Frame-Wins binary JPEG video relay.
    Streams raw binary frames to connected browsers immediately upon arrival
    without waiting for MediaPipe inference or Base64/JSON serialization.
    """
    HEADER_STRUCT = struct.Struct("!4sIdffff")

    def __init__(self):
        self._init_worker()
        self._latest_frame: Optional[dict] = None
        self.dropped_video_frames = 0
        self.relayed_frames = 0

    def clear_pending(self):
        self._latest_frame = None

    def push_frame(self, frame_data: dict):
        if self._latest_frame is not None:
            self.dropped_video_frames += 1
        self._latest_frame = frame_data
        self._signal_new_frame()

    async def _worker_loop(self):
        while self.is_running:
            await self._new_frame_event.wait()
            self._new_frame_event.clear()

            payload = self._latest_frame
            self._latest_frame = None
            if payload is None:
                continue

            try:
                jpeg_bytes = payload["jpeg_bytes"]
                if not jpeg_bytes or not jpeg_bytes.startswith(b"\xff\xd8"):
                    continue

                seq_id = int(payload["seq_id"])
                width = int(payload["width"])
                height = int(payload["height"])
                capture_ts = float(payload.get("capture_ts", 0.0))
                recv_ts = float(payload.get("recv_ts", time.time()))
                encode_dur_ms = float(payload.get("encode_dur_ms", 4.0))
                clock_offset = float(payload.get("clock_offset", 0.0))
                exclude_ws = payload.get("exclude_ws")
                client_host = payload.get("client_host", "rpi_edge")
                conn_epoch = payload.get("connection_epoch")
                if conn_epoch is not None and (not edge_tracker.is_connected or conn_epoch != edge_tracker.connection_epoch):
                    continue

                prev_state = edge_tracker.state
                edge_tracker.on_frame_relayed(seq_id, width, height, jpeg_bytes, epoch=conn_epoch)
                if not edge_tracker.connected_event_sent or prev_state != edge_tracker.state:
                    edge_tracker.connected_event_sent = True
                    log_step("edge", "FRAME_RECV", f"RPi stream active: frame #{seq_id} ({width}x{height}, {len(jpeg_bytes)} bytes) from {client_host}")
                    await ws_hub.broadcast_json({
                        "type": "rpi_connected",
                        "source": "rpi_edge",
                        "state": edge_tracker.state,
                        "timestamp": time.time(),
                        "telemetry": edge_tracker.get_telemetry()
                    }, exclude=exclude_ws)
                    await ws_hub.broadcast_json({
                        "type": "edge_status_changed",
                        "state": edge_tracker.state,
                        "prev_state": prev_state,
                        "edge_node": edge_tracker.get_status(),
                        "timestamp": time.time()
                    }, exclude=exclude_ws)

                t_relay = time.time()
                relay_ms = round((t_relay - recv_ts) * 1000.0, 2)
                rpi_ms, net_ms, video_e2e_ms = _compute_stage_latency(
                    capture_ts=capture_ts,
                    recv_ts=recv_ts,
                    stage_done_ts=t_relay,
                    encode_dur_ms=encode_dur_ms,
                    clock_offset=clock_offset,
                    server_proc_ms=relay_ms,
                )

                self.relayed_frames += 1
                if exclude_ws is not None and len(ws_hub.active_connections) > 1:
                    header = self.HEADER_STRUCT.pack(
                        b"SGVF",
                        seq_id & 0xFFFFFFFF,
                        capture_ts,
                        float(rpi_ms),
                        float(net_ms),
                        float(relay_ms),
                        float(video_e2e_ms),
                    )
                    await ws_hub.broadcast_bytes(header + jpeg_bytes, exclude=exclude_ws)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger_edge.debug(f"Video relay error: {e}")


class EdgeFramePipeline(_LatestSlotWorkerMixin):
    """
    Asynchronous Latest-Frame-Wins AI inference pipeline for Raspberry Pi edge streaming.
    Runs MediaPipe + MLP independently from video frame relay, always prioritizing the newest frame.
    """
    def __init__(self):
        self._init_worker()
        self._latest_payload = None
        self.dropped_stale_frames = 0
        self.processed_frames = 0

    def clear_pending(self):
        self._latest_payload = None

    def push_frame(self, frame_data: dict):
        if self._latest_payload is not None:
            self.dropped_stale_frames += 1
        self._latest_payload = frame_data
        self._signal_new_frame()

    async def _worker_loop(self):
        while self.is_running:
            await self._new_frame_event.wait()
            self._new_frame_event.clear()

            payload = self._latest_payload
            self._latest_payload = None

            if payload is None:
                continue

            self.processed_frames += 1
            try:
                await process_and_broadcast_edge_frame(**payload)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger_edge.debug(f"Frame processing error: {e}")

edge_video_relay = EdgeVideoRelay()
edge_pipeline = EdgeFramePipeline()


# Low-Latency WebSocket Hub (Supports JSON telemetry and Binary Edge Streaming)
@app.websocket("/ws/stream")
async def websocket_stream_endpoint(websocket: WebSocket):
    client_host = websocket.client.host if websocket.client else "unknown"
    await ws_hub.connect(websocket)
    log_step("server", "WS_CONNECT", f"WebSocket connection accepted from {client_host}")
    is_edge_node = False
    edge_video_relay.start_worker()
    edge_pipeline.start_worker()

    try:
        # Initial handshake
        await websocket.send_json({
            "type": "connected",
            "message": "Connected to Low-Latency ASL MediaPipe Stream",
            "current_sign": primary_session.get_current_sign(),
            "stats": primary_session.get_stats(),
            "evaluator_mode": evaluator_instance.mode,
            "ai_engine": active_ai_engine,
            "practice_mode": primary_session.practice_mode,
            "is_curriculum_active": primary_session.is_curriculum_active,
            "edge_node": edge_tracker.get_status(),
            "timestamp": time.time()
        })

        while True:
            # Receive either text JSON or binary frame
            message = await websocket.receive()
            if message.get("type") == "websocket.disconnect":
                log_step("server", "WS_DISCONNECT", f"WebSocket client {client_host} disconnected")
                if is_edge_node:
                    edge_video_relay.clear_pending()
                    edge_pipeline.clear_pending()
                    if edge_tracker.on_disconnect(client_host, unexpected=False, websocket=websocket):
                        await ws_hub.broadcast_json({
                            "type": "edge_status_changed",
                            "state": edge_tracker.state,
                            "edge_node": edge_tracker.get_status(),
                            "timestamp": time.time()
                        })
                    is_edge_node = False
                break

            # A. BINARY FRAME STREAM (From Raspberry Pi 4 edge capture)
            if "bytes" in message and message["bytes"]:
                if not is_edge_node:
                    is_edge_node = True
                    log_step("edge", "RPI_CONNECTED", f"Incoming Raspberry Pi edge stream connected from {client_host}")
                    edge_tracker.on_connect(client_host, websocket=websocket)
                    await ws_hub.broadcast_json({
                        "type": "edge_status_changed",
                        "state": edge_tracker.state,
                        "edge_node": edge_tracker.get_status(),
                        "timestamp": time.time()
                    })

                raw_bytes = message["bytes"]
                recv_ts = time.time()

                seq_id, capture_ts, encode_dur_ms, width, height, flags, clock_offset, cap_seq, jpeg_bytes = _unpack_edge_binary_frame(
                    raw_bytes, recv_ts, edge_tracker.frame_count + 1
                )

                edge_tracker.is_synthetic = bool(flags & 0x02)
                edge_tracker.record_frame(seq_id, width, height, jpeg_bytes, capture_ts, encode_dur_ms, clock_offset, cap_seq)

                # Immediate lightweight ACK for Pi send-window pacing (prevents Wi-Fi TCP buffer bloat)
                try:
                    await asyncio.wait_for(
                        websocket.send_json({
                            "type": "frame_ack",
                            "seq_id": seq_id,
                            "server_ts": recv_ts * 1000.0,
                        }),
                        timeout=0.3,
                    )
                except Exception:
                    pass

                # Log initial frames and periodic batch rate with full frame ID sequence progression
                if edge_tracker.frame_count <= 3 or edge_tracker.frame_count % 100 == 0:
                    fps_val = edge_tracker.fps if edge_tracker.fps > 0 else edge_tracker.rx_fps
                    log_step(
                        "edge",
                        "FRAME_BATCH",
                        f"RPi frame flow: cap_id=#{cap_seq or seq_id} | recv_id=#{seq_id} | count={edge_tracker.frame_count} "
                        f"({width}x{height}, {len(jpeg_bytes)} B) from {client_host} | Video: {fps_val:.1f} FPS | AI: {edge_tracker.ai_fps:.1f} FPS"
                    )

                other_clients_present = len(ws_hub.active_connections) > 1
                exclude_sender = websocket if other_clients_present else None
                conn_epoch = edge_tracker.connection_epoch

                # Lane 1: Immediate decoupled raw-binary video relay (never waits for MediaPipe!)
                if other_clients_present:
                    edge_video_relay.push_frame({
                        "seq_id": seq_id,
                        "width": width,
                        "height": height,
                        "jpeg_bytes": jpeg_bytes,
                        "client_host": client_host,
                        "exclude_ws": exclude_sender,
                        "capture_ts": capture_ts,
                        "recv_ts": recv_ts,
                        "encode_dur_ms": encode_dur_ms,
                        "clock_offset": clock_offset,
                        "connection_epoch": conn_epoch,
                    })

                # Lane 2: Latest-frame-wins MediaPipe AI inference worker
                # Never Base64-encode JPEG back into JSON on binary edge stream (browsers use SGVF binary lane)
                edge_pipeline.push_frame({
                    "seq_id": seq_id,
                    "width": width,
                    "height": height,
                    "jpeg_bytes": jpeg_bytes,
                    "raw_fallback_bytes": raw_bytes,
                    "client_host": client_host,
                    "exclude_ws": exclude_sender,
                    "active_practice_mode": primary_session.practice_mode,
                    "capture_ts": capture_ts,
                    "recv_ts": recv_ts,
                    "encode_dur_ms": encode_dur_ms,
                    "clock_offset": clock_offset,
                    "include_image_in_json": False,
                    "connection_epoch": conn_epoch,
                })
                continue

            # B. JSON MESSAGE
            if "text" not in message or not message["text"]:
                continue

            data = json.loads(message["text"])
            msg_type = data.get("type")

            # 1. Ping / Pong
            if msg_type == "ping":
                client_ts = data.get("client_ts", time.time() * 1000)
                now_ms = time.time() * 1000
                diff = now_ms - client_ts
                if 0 < diff < 200:
                    edge_tracker.last_rtt_ms = round(diff, 1)
                await websocket.send_json({
                    "type": "pong",
                    "client_ts": client_ts,
                    "server_ts": now_ms
                })

            # Camera Source Selection & Status Query
            elif msg_type == "select_camera_source":
                selected_source = data.get("source", "rpi_edge")
                await websocket.send_json({
                    "type": "camera_source_selected",
                    "source": selected_source,
                    "status": "active",
                    "edge_node": edge_tracker.get_status()
                })

            elif msg_type == "query_camera_sources":
                await websocket.send_json({
                    "type": "camera_sources_update",
                    "edge_node": edge_tracker.get_status()
                })

            # RPi Hardware Telemetry
            elif msg_type == "rpi_telemetry":
                edge_tracker.record_telemetry(data)
                edge_tracker.evaluate_staleness()
                log_step("telemetry", "RPI_TELEMETRY",
                         f"CPU: {edge_tracker.cpu_percent}% | GPU: {edge_tracker.gpu_percent}% | RAM: {edge_tracker.ram_percent}% | Power: {edge_tracker.power_watts}W | Stream FPS: {edge_tracker.fps:.1f}")
                await ws_hub.broadcast_json({
                    "type": "rpi_telemetry",
                    "telemetry": edge_tracker.get_telemetry(),
                    "edge_node": edge_tracker.get_status()
                })

            # Stream Pause / Resume Control from RPi SSH
            elif msg_type == "rpi_stream_paused":
                edge_tracker.on_pause()
                log_step("edge", "STREAM_PAUSED", "Raspberry Pi camera stream paused via SSH command.")
                await ws_hub.broadcast_json({
                    "type": "rpi_stream_paused",
                    "state": edge_tracker.state,
                    "timestamp": time.time(),
                    "edge_node": edge_tracker.get_status()
                })
                await ws_hub.broadcast_json({
                    "type": "edge_status_changed",
                    "state": edge_tracker.state,
                    "edge_node": edge_tracker.get_status(),
                    "timestamp": time.time()
                })

            elif msg_type == "rpi_stream_resumed":
                edge_tracker.on_resume()
                log_step("edge", "STREAM_RESUMED", "Raspberry Pi camera stream resumed via SSH command.")
                await ws_hub.broadcast_json({
                    "type": "rpi_stream_resumed",
                    "state": edge_tracker.state,
                    "timestamp": time.time(),
                    "edge_node": edge_tracker.get_status()
                })
                await ws_hub.broadcast_json({
                    "type": "edge_status_changed",
                    "state": edge_tracker.state,
                    "edge_node": edge_tracker.get_status(),
                    "timestamp": time.time()
                })

            # Client Debug Logging
            elif msg_type == "client_log":
                add_client_log(
                    level=data.get("level", "INFO"),
                    component=data.get("component", "client"),
                    message=data.get("message", ""),
                    details=data.get("details")
                )

            # Query Benchmark Metrics & Telemetry
            elif msg_type == "query_benchmark_metrics":
                await websocket.send_json({
                    "type": "benchmark_metrics_update",
                    "metrics": primary_session.get_benchmark_metrics(),
                    "telemetry": edge_tracker.get_telemetry(),
                    "edge_node": edge_tracker.get_status()
                })

            # 2. Live Camera Frame from Browser Webcam (Base64 JPEG)
            elif msg_type == "camera_frame":
                b64_data = data.get("image", "")
                if "," in b64_data:
                    b64_data = b64_data.split(",", 1)[1]

                try:
                    jpeg_bytes = base64.b64decode(b64_data)
                    frame_bgr = landmark_engine_instance.decode_jpeg(jpeg_bytes)
                except Exception:
                    frame_bgr = None

                if frame_bgr is not None:
                    client_mode = "free" if (data.get("practice_mode") == "free" or primary_session.practice_mode == "free") else "guided"
                    target_sign = primary_session.get_current_sign() if client_mode != "free" else None
                    detect_pose = True if (client_mode == "free" or (target_sign and target_sign.get("type") == "dynamic")) else False

                    cv_res = await asyncio.to_thread(landmark_engine_instance.process_frame, frame_bgr, detect_pose)

                    if client_mode == "free":
                        free_res = asl_recognizer_instance.predict_free_sign(
                            hands_data=cv_res["hands"],
                            pose_anchors=cv_res["pose"],
                            latency_ms=cv_res["latency_ms"]
                        )
                        await websocket.send_json({
                            "type": "free_practice_result",
                            "prediction": free_res,
                            "landmarks": free_res.get("landmarks"),
                            "hands": cv_res["hands"],
                            "pose": cv_res["pose"],
                            "source": "webcam",
                            "timestamp": time.time()
                        })
                    else:
                        target_sign = primary_session.get_current_sign()

                        if target_sign["type"] == "static":
                            rec_res = asl_recognizer_instance.evaluate_static_sign(
                                target_sign=target_sign,
                                hands_data=cv_res["hands"],
                                latency_ms=cv_res["latency_ms"]
                            )
                        else:
                            rec_res = asl_recognizer_instance.evaluate_dynamic_sign(
                                target_sign=target_sign,
                                hands_data=cv_res["hands"],
                                pose_anchors=cv_res["pose"],
                                latency_ms=cv_res["latency_ms"]
                            )

                        if rec_res.status == "completed" and rec_res.is_correct and rec_res.sign_id == target_sign["id"] and primary_session.is_curriculum_active:
                            mock_compat = EvaluationResult(
                                sign_id=rec_res.sign_id,
                                sign_name=rec_res.sign_name,
                                sign_type=rec_res.sign_type,
                                recognized_symbol=rec_res.recognized_symbol,
                                confidence=rec_res.confidence,
                                is_correct=rec_res.is_correct,
                                status=rec_res.status,
                                feedback_message=rec_res.feedback_message,
                                hold_progress=rec_res.hold_progress,
                                motion_progress=rec_res.motion_progress,
                                latency_ms=rec_res.latency_ms,
                                recognition_response_ms=rec_res.recognition_response_ms
                            )
                            primary_session.record_attempt(mock_compat)
                            asyncio.create_task(asyncio.to_thread(db_service.record_attempt, rec_res.sign_id, True, rec_res.confidence))
                            asyncio.create_task(db_service.sync_to_supabase())

                        await websocket.send_json({
                            "type": "evaluation_result",
                            "result": rec_res.dict(),
                            "stats": primary_session.get_stats(),
                            "landmarks": rec_res.landmarks,
                            "hands": cv_res["hands"],
                            "pose": cv_res["pose"],
                            "source": "webcam",
                            "timestamp": time.time()
                        })

            # 3. Practice Mode Switching
            elif msg_type == "set_practice_mode":
                requested_mode = data.get("mode", "guided")
                new_mode = primary_session.set_practice_mode(requested_mode)
                await ws_hub.broadcast_json({
                    "type": "practice_mode_changed",
                    "mode": new_mode,
                    "is_curriculum_active": primary_session.is_curriculum_active,
                    "timestamp": time.time()
                })

            elif msg_type == "set_transition_delay":
                delay_ms = float(data.get("delay_ms", 1000.0))
                asl_recognizer_instance.set_transition_delay(delay_ms)
                await websocket.send_json({
                    "type": "transition_delay_changed",
                    "delay_ms": asl_recognizer_instance.boundary_detector.transition_delay_ms
                })

            # 3. Simulated Tick (Used by test suite or manual practice simulator)
            elif msg_type == "eval_tick":
                target_sign = primary_session.get_current_sign()
                is_active = data.get("is_active", True)
                force_outcome = data.get("force_outcome", None)

                if target_sign["type"] == "static":
                    result = evaluator_instance.evaluate_static(
                        target_sign=target_sign,
                        is_user_posing=is_active,
                        force_outcome=force_outcome
                    )
                else:
                    result = evaluator_instance.evaluate_dynamic(
                        target_sign=target_sign,
                        is_user_moving=is_active,
                        force_outcome=force_outcome
                    )

                if result.status == "completed" or (result.status == "needs_adjustment" and force_outcome == "wrong"):
                    primary_session.record_attempt(result)

                await websocket.send_json({
                    "type": "evaluation_result",
                    "result": result.dict(),
                    "stats": primary_session.get_stats(),
                    "client_seq": data.get("seq", 0),
                    "timestamp": time.time()
                })

            # 4. Navigation & State Resets
            elif msg_type == "action_next":
                asl_recognizer_instance.reset_state()
                new_sign = primary_session.next_sign()
                await ws_hub.broadcast_json({
                    "type": "sign_changed",
                    "sign": new_sign,
                    "stats": primary_session.get_stats()
                })

            elif msg_type == "action_prev":
                asl_recognizer_instance.reset_state()
                new_sign = primary_session.previous_sign()
                await ws_hub.broadcast_json({
                    "type": "sign_changed",
                    "sign": new_sign,
                    "stats": primary_session.get_stats()
                })

            elif msg_type == "action_reset_eval":
                evaluator_instance.reset_state()
                asl_recognizer_instance.reset_state()
                primary_session.last_completed_sign_id = None
                primary_session.last_completed_time = 0.0
                await websocket.send_json({
                    "type": "eval_reset",
                    "status": "ok"
                })

    except WebSocketDisconnect:
        pass
    except Exception as e:
        if is_edge_node:
            log_step("edge", "DISCONNECT", f"RPi edge node connection dropped ({e}) from {client_host}")
    finally:
        ws_hub.disconnect(websocket)
        if is_edge_node:
            edge_video_relay.clear_pending()
            edge_pipeline.clear_pending()
            if edge_tracker.on_disconnect(client_host, unexpected=True, websocket=websocket):
                log_step("edge", "DISCONNECT", f"RPi edge node stream ended from {client_host}")
                await ws_hub.broadcast_json({
                    "type": "rpi_disconnected",
                    "state": edge_tracker.state,
                    "timestamp": time.time()
                })
                await ws_hub.broadcast_json({
                    "type": "edge_status_changed",
                    "state": edge_tracker.state,
                    "edge_node": edge_tracker.get_status(),
                    "timestamp": time.time()
                })
            else:
                log_step("edge", "STALE_DISCONNECT", f"Superseded edge connection from {client_host} closed cleanly")


# ============================================================================
# Stage A: Cloud Database (Supabase) & Network Infrastructure Endpoints
# ============================================================================

@app.get("/api/database/status")
def get_database_status():
    """Returns status of local SQLite persistence and Supabase cloud synchronization."""
    return db_service.get_status()

@app.get("/api/database/progress")
def get_user_progress():
    """Returns user's progress and mastery records across all 78 curriculum lessons."""
    return {
        "status": "ok",
        "progress": db_service.get_user_progress()
    }

@app.get("/api/database/stats")
def get_database_summary():
    """Returns aggregate metrics across lessons: completion rate, accuracy, and attempts."""
    return db_service.get_summary_stats()

@app.post("/api/database/sync")
async def trigger_supabase_sync():
    """Manually triggers synchronization of offline records to Cloud Supabase."""
    res = await db_service.sync_to_supabase()
    return res

@app.get("/api/network/info")
def get_network_info():
    """Returns live server LAN IP addresses, mDNS service info, and WebSocket endpoint."""
    net_cfg = load_network_config()
    port = net_cfg.server_port
    hostname = socket.gethostname()
    lan_ips = get_active_lan_ipv4s()
    primary_ip = resolve_lan_ip()
    if primary_ip not in lan_ips and primary_ip != "127.0.0.1":
        lan_ips.insert(0, primary_ip)

    return {
        "hostname": hostname,
        "primary_lan_ip": primary_ip,
        "all_lan_ips": lan_ips,
        "port": port,
        "discovery_mode": "mdns_primary",
        "mdns_service_type": net_cfg.service_type,
        "mdns_service_name": net_cfg.service_name,
        "mdns_hostname": net_cfg.mdns_hostname,
        "mdns_active": bool(_mdns_advertiser and _mdns_advertiser.is_registered),
        "health_endpoint": net_cfg.health_endpoint,
        "rpi_stream_ws": f"ws://{primary_ip}:{port}{net_cfg.ws_path}",
        "web_url": f"http://{primary_ip}:{port}",
        "supabase_url": db_service.supabase_url,
        "cloud_sync_ready": db_service.get_status()["cloud_sync_ready"]
    }


def _serve_project_file(filename: str, media_type: str, download_name: Optional[str] = None):
    file_path = os.path.join(PROJECT_ROOT, filename)
    if os.path.exists(file_path):
        return FileResponse(file_path, media_type=media_type, filename=download_name or filename)
    return JSONResponse(status_code=404, content={"error": "File not found"})


@app.get("/signify_config.py")
def download_signify_config():
    """Serves centralized network config module for Raspberry Pi installation."""
    return _serve_project_file("signify_config.py", "text/x-python")


@app.get("/rpi_connection_manager.py")
def download_connection_manager():
    """Serves Raspberry Pi mDNS discovery and automatic connection manager."""
    return _serve_project_file("rpi_connection_manager.py", "text/x-python")


@app.get("/rpi_edge_streamer.py")
def download_streamer():
    """Serves rpi_edge_streamer.py directly to the Raspberry Pi for one-command download."""
    return _serve_project_file("rpi_edge_streamer.py", "text/x-python")


@app.get("/setup_rpi.sh")
def download_setup_script():
    """Serves setup_rpi.sh for one-command automated Raspberry Pi configuration."""
    return _serve_project_file("setup_rpi.sh", "text/x-shellscript")


@app.get("/update_rpi.sh")
def download_update_script():
    """Serves fast zero-apt update_rpi.sh for updating edge scripts on Raspberry Pi."""
    return _serve_project_file("update_rpi.sh", "text/x-shellscript")


@app.get("/setup_rpi_autostart.sh")
def download_autostart_script():
    """Serves setup_rpi_autostart.sh for systemd power-on service installation."""
    return _serve_project_file("setup_rpi_autostart.sh", "text/x-shellscript")


@app.get("/rpi_config.json")
def download_rpi_config():
    """Serves rpi_config.json containing mDNS and informational server details."""
    return _serve_project_file("rpi_config.json", "application/json")


@app.get("/signify-camera.py")
def download_signify_camera_py():
    """Serves signify-camera.py CLI utility for one-command download on Raspberry Pi."""
    return _serve_project_file("signify-camera.py", "text/x-python")


@app.get("/signify-camera.sh")
def download_signify_camera_sh():
    """Serves signify-camera.sh wrapper script for installation into /usr/local/bin."""
    return _serve_project_file("signify-camera.sh", "text/x-shellscript")


@app.get("/signify-camera")
def download_signify_camera_bin():
    """Alias for downloading signify-camera directly to /usr/local/bin/signify-camera."""
    return _serve_project_file("signify-camera.sh", "text/x-shellscript", download_name="signify-camera")


@app.get("/signify-edge.service")
def download_signify_edge_service():
    """Serves signify-edge.service systemd unit for Raspberry Pi edge streaming."""
    return _serve_project_file("signify-edge.service", "text/plain")


@app.get("/signify-streamer.service")
def download_signify_streamer_service():
    """Serves signify-streamer.service systemd unit alias."""
    return _serve_project_file("signify-streamer.service", "text/plain")

# ============================================================================
# Stage A.2: Direct Camera Ingestion Endpoints (HTTP POST & MJPEG Pull)
# ============================================================================

@app.post("/api/stream/frame")
async def ingest_stream_frame(request: Request):
    """
    HTTP POST frame ingestion endpoint.
    Accepts raw binary JPEG frame in body.
    Enables any device, curl, or lightweight script on the Pi to stream frames:
      curl -X POST --data-binary @frame.jpg http://<SERVER_IP>:8000/api/stream/frame
    """
    raw_bytes = await request.body()
    if not raw_bytes:
        return JSONResponse(status_code=400, content={"error": "Empty frame body"})

    client_host = request.client.host if request.client else "http_client"
    if raw_bytes.startswith(b"\xff\xd8"):
        seq_id = edge_tracker.frame_count + 1
        width, height = 640, 480
        jpeg_bytes = raw_bytes
    elif len(raw_bytes) > 16 and raw_bytes[16:18] == b"\xff\xd8":
        seq_id, ts, width, height = struct.unpack("!IdHH", raw_bytes[:16])
        jpeg_bytes = raw_bytes[16:]
    else:
        seq_id = edge_tracker.frame_count + 1
        width, height = 640, 480
        jpeg_bytes = raw_bytes

    await process_and_broadcast_edge_frame(
        seq_id=seq_id,
        width=width,
        height=height,
        jpeg_bytes=jpeg_bytes,
        raw_fallback_bytes=raw_bytes,
        client_host=client_host,
        exclude_ws=None
    )
    return {"status": "ok", "frame_id": seq_id}

class CameraPullRequest(BaseModel):
    url: str

# Active background pull task state
active_camera_pull_task: Optional[asyncio.Task] = None
active_camera_pull_url: Optional[str] = None

@app.post("/api/camera/connect_pull")
async def connect_camera_pull(req: CameraPullRequest):
    """
    Connects to a remote Raspberry Pi camera stream (MJPEG/HTTP/RTSP)
    and pulls frames directly into Signify.
    Supports:
      - http://192.168.1.50:8080/?action=stream
      - http://192.168.1.50:5000/video_feed
      - http://192.168.1.50:8000/stream
      - 192.168.1.50:8080 -> http://192.168.1.50:8080/?action=stream
    """
    global active_camera_pull_task, active_camera_pull_url

    raw_url = req.url.strip()
    if not raw_url.startswith("http://") and not raw_url.startswith("https://") and not raw_url.startswith("rtsp://"):
        if ":" in raw_url:
            raw_url = f"http://{raw_url}/?action=stream" if raw_url.endswith("8080") else f"http://{raw_url}"
        else:
            raw_url = f"http://{raw_url}:8080/?action=stream"

    # Stop any existing pull task
    if active_camera_pull_task and not active_camera_pull_task.done():
        active_camera_pull_task.cancel()
        try:
            await active_camera_pull_task
        except (asyncio.CancelledError, Exception):
            pass

    async def _mjpeg_pull_loop(stream_url: str):
        log_step("edge", "PULL_START", f"Starting background stream ingestion from {stream_url}")
        cap = await asyncio.to_thread(cv2.VideoCapture, stream_url)
        if not cap.isOpened():
            log_step("edge", "PULL_ERR", f"Could not open stream at {stream_url}")
            return

        seq_id = 0
        try:
            while True:
                ret, frame = await asyncio.to_thread(cap.read)
                if not ret or frame is None:
                    await asyncio.sleep(0.05)
                    continue

                seq_id += 1
                _, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
                jpeg_bytes = buf.tobytes()
                h, w = frame.shape[:2]

                await process_and_broadcast_edge_frame(
                    seq_id=seq_id,
                    width=w,
                    height=h,
                    jpeg_bytes=jpeg_bytes,
                    client_host=stream_url
                )
                await asyncio.sleep(0.033)  # ~30 FPS
        except asyncio.CancelledError:
            pass
        except Exception as e:
            log_step("edge", "PULL_ERR", f"Error in stream pull loop: {e}")
        finally:
            cap.release()
            log_step("edge", "PULL_STOP", f"Stopped stream pull from {stream_url}")

    active_camera_pull_url = raw_url
    active_camera_pull_task = asyncio.create_task(_mjpeg_pull_loop(raw_url))
    return {"status": "ok", "stream_url": raw_url, "message": "Stream pull initiated"}

@app.post("/api/camera/disconnect_pull")
async def disconnect_camera_pull():
    global active_camera_pull_task, active_camera_pull_url
    if active_camera_pull_task and not active_camera_pull_task.done():
        active_camera_pull_task.cancel()
        active_camera_pull_task = None
        active_camera_pull_url = None
        edge_tracker.is_connected = False
        await ws_hub.broadcast_json({"type": "rpi_disconnected", "timestamp": time.time()})
        return {"status": "ok", "message": "Camera pull stopped"}
    return {"status": "ok", "message": "No active camera pull"}


# ============================================================================
# Stage B: Signify Analytics, Telemetry & Central Logging Endpoints
# ============================================================================

@app.get("/api/analytics/results")
def get_analytics_results():
    """Returns overall accuracy, benchmark sign response times (A, B, 2, 3, hello), and RPi hardware telemetry."""
    metrics = primary_session.get_benchmark_metrics()
    telemetry = edge_tracker.get_telemetry()
    edge_status = edge_tracker.get_status()
    lat_summary = edge_status.get("latency", {}) or {}
    video_stream_ms = round((lat_summary.get("rpi_ms") or 0.0) + (lat_summary.get("net_ms") or 0.0), 1)
    if "session_latency_summary" in metrics:
        metrics["session_latency_summary"]["video_streaming_avg_ms"] = video_stream_ms
        metrics["session_latency_summary"]["end_to_end_pipeline_avg_ms"] = lat_summary.get("e2e_avg_ms", lat_summary.get("e2e_ms"))
    return {
        "status": "ok",
        "platform": "Signify",
        "timestamp": time.time(),
        "metrics": metrics,
        "telemetry": telemetry,
        "edge_node": edge_status
    }

@app.get("/api/rpi/telemetry")
def get_rpi_telemetry():
    """Returns real-time Raspberry Pi hardware telemetry and rolling time series."""
    return {
        "status": "ok",
        "telemetry": edge_tracker.get_telemetry(),
        "edge_node": edge_tracker.get_status()
    }


@app.get("/api/perf/metrics")
def get_performance_metrics():
    """Returns comprehensive real-time server, AI pipeline, and Raspberry Pi performance metrics."""
    status = edge_tracker.get_status()
    telemetry = edge_tracker.get_telemetry()
    lat = status.get("latency", {}) or {}
    return {
        "status": "ok",
        "monotonic_ts": round(time.perf_counter(), 3),
        "wall_ts": round(time.time(), 3),
        "active_ws_clients": len(ws_hub.active_connections),
        "practice_mode": primary_session.practice_mode,
        "stream": {
            "state": status.get("state"),
            "resolution": status.get("resolution"),
            "captured_fps": status.get("captured_fps", 0.0),
            "rx_fps": edge_tracker.rx_fps,
            "video_relay_fps": status.get("fps", 0.0),
            "ai_fps": status.get("ai_fps", 0.0),
            "total_frames": status.get("total_frames", 0),
            "relayed_frames": status.get("relayed_frames", 0),
            "processed_ai_frames": status.get("processed_pipeline_frames", 0),
            "dropped_video_frames": status.get("dropped_video_frames", 0),
            "dropped_ai_stale_frames": status.get("dropped_stale_frames", 0),
            "decode_errors": status.get("decode_errors", 0),
            "header_parse_errors": edge_tracker.header_parse_errors,
            "connection_epoch": edge_tracker.connection_epoch,
            "reconnect_count": edge_tracker.reconnect_count,
            "last_capture_ts": round(edge_tracker.last_capture_ts, 3),
            "last_server_rx_ts": round(edge_tracker.last_raw_frame_ts, 3),
            "last_relayed_ts": round(edge_tracker.last_relayed_ts, 3),
            "last_ai_decoded_ts": round(edge_tracker.last_decoded_ts, 3),
            "frame_age_ms": round((time.time() - edge_tracker.last_raw_frame_ts) * 1000.0, 1) if edge_tracker.last_raw_frame_ts > 0 else None,
        },
        "latency_ms": lat,
        "host": {
            "cpu_percent": status.get("laptop_cpu_percent", 0.0),
            "ram_percent": status.get("laptop_ram_percent", 0.0),
        },
        "rpi": {
            "cpu_percent": telemetry.get("cpu_percent"),
            "gpu_percent": telemetry.get("gpu_percent"),
            "ram_used_mb": telemetry.get("ram_used_mb"),
            "ram_percent": telemetry.get("ram_percent"),
            "temperature_c": telemetry.get("temperature_c"),
            "power_watts": telemetry.get("power_watts"),
        },
    }

@app.get("/api/logs")
def get_system_logs(limit: int = 100, level: Optional[str] = None, component: Optional[str] = None):
    """Returns structured system logs for debugging."""
    logs = get_recent_logs(limit=limit, min_level=level, component=component)
    return {
        "status": "ok",
        "total": len(logs),
        "logs": logs
    }

class ClientLogRequest(BaseModel):
    level: str = "INFO"
    component: str = "client"
    message: str
    details: Optional[Dict[str, Any]] = None

@app.post("/api/logs/client")
def post_client_log(req: ClientLogRequest):
    """Accepts debug logs from client-side JavaScript."""
    add_client_log(req.level, req.component, req.message, req.details)
    return {"status": "ok"}

@app.delete("/api/logs")
def clear_logs_endpoint():
    """Clears in-memory debug log buffer."""
    clear_system_logs()
    return {"status": "ok", "message": "Log buffer cleared"}

@app.get("/api/logs/download")
def download_logs():
    """Serves the raw signify.log file for offline analysis."""
    if os.path.exists(LOG_FILE):
        return FileResponse(LOG_FILE, media_type="text/plain", filename="signify.log")
    return JSONResponse(status_code=404, content={"error": "Log file not found"})

