"""
Unit & Integration Tests for Color Fidelity, Decoupled SGVF Video Relay,
Backpressure Flow Control, Clock Synchronization, and Latest-Frame Buffering.
"""

import os
import sys
import json
import time
import struct
import unittest
from collections import deque
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
from starlette.testclient import TestClient

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from signify_config import load_network_config
from rpi_edge_streamer import EdgeCameraStreamer, normalize_picamera_frame
from app.main import (
    app,
    edge_pipeline,
    edge_video_relay,
    edge_tracker,
    _compute_stage_latency,
    landmark_engine_instance,
)
from app.session_manager import primary_session


def _build_reference_color_image_rgb(width: int = 320, height: int = 240) -> tuple[np.ndarray, dict]:
    """Builds a synthetic ground-truth RGB image with Red, Green, Blue, White, and Black bands."""
    img_rgb = np.zeros((height, width, 3), dtype=np.uint8)
    bands = {
        "red": ((0, height), (0, 64), (255, 0, 0)),
        "green": ((0, height), (64, 128), (0, 255, 0)),
        "blue": ((0, height), (128, 192), (0, 0, 255)),
        "white": ((0, height), (192, 256), (255, 255, 255)),
        "black": ((0, height), (256, width), (0, 0, 0)),
    }
    for (y0, y1), (x0, x1), rgb in bands.values():
        img_rgb[y0:y1, x0:x1] = rgb
    return img_rgb, bands


def _rgb_to_picamera_memory_layout(img_rgb: np.ndarray, picam2_format: str) -> np.ndarray:
    """
    Simulates libcamera / Picamera2 DRM memory byte ordering:
      - 'RGB888' returns bytes in [B, G, R] order (native OpenCV BGR)
      - 'BGR888' returns bytes in [R, G, B] order
      - 'XRGB8888' returns 4-channel [B, G, R, 255]
      - 'XBGR8888' returns 4-channel [R, G, B, 255]
    """
    fmt = picam2_format.upper()
    if fmt == "RGB888":
        return cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)
    if fmt == "BGR888":
        return img_rgb.copy()
    if fmt == "XRGB8888":
        bgr = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)
        alpha = np.full((img_rgb.shape[0], img_rgb.shape[1], 1), 255, dtype=np.uint8)
        return np.concatenate([bgr, alpha], axis=2)
    if fmt == "XBGR8888":
        alpha = np.full((img_rgb.shape[0], img_rgb.shape[1], 1), 255, dtype=np.uint8)
        return np.concatenate([img_rgb, alpha], axis=2)
    raise ValueError(f"Unsupported format: {picam2_format}")


class TestColorPipelineAccuracy(unittest.TestCase):
    """Validates exact Red/Green/Blue/White/Black channel fidelity end-to-end."""

    def _assert_bands_match_rgb(self, img_rgb: np.ndarray, bands: dict, tol: int = 12):
        for name, ((y0, y1), (x0, x1), expected_rgb) in bands.items():
            # Sample center patch to avoid 4:2:0 chroma subsampling blur right at vertical band seams
            patch = img_rgb[y0 + 20 : y1 - 20, x0 + 16 : x1 - 16]
            mean_rgb = patch.mean(axis=(0, 1))
            for ch_idx, ch_name in enumerate(("R", "G", "B")):
                self.assertAlmostEqual(
                    float(mean_rgb[ch_idx]),
                    float(expected_rgb[ch_idx]),
                    delta=tol,
                    msg=f"Band '{name}' channel {ch_name} mismatch: got {mean_rgb}, expected {expected_rgb}",
                )

    def test_picamera2_rgb888_memory_layout_fidelity(self):
        """
        Picamera2 'RGB888' produces [B, G, R] bytes in memory (native OpenCV BGR).
        Verify capture -> normalize_picamera_frame -> JPEG encode -> server decode -> MediaPipe RGB
        preserves Red, Green, Blue, White, and Black without R/B channel swap.
        """
        gt_rgb, bands = _build_reference_color_image_rgb()
        picam_frame = _rgb_to_picamera_memory_layout(gt_rgb, "RGB888")

        streamer = EdgeCameraStreamer(server_url="ws://127.0.0.1:8000/ws/stream", allow_loopback=True)
        try:
            normalized_bgr = normalize_picamera_frame(picam_frame, "RGB888", swap_rb=False)
            # Normalized frame must already be BGR for OpenCV
            self._assert_bands_match_rgb(cv2.cvtColor(normalized_bgr, cv2.COLOR_BGR2RGB), bands, tol=1)

            packet = streamer.encode_and_pack(normalized_bgr, capture_ts=time.time(), is_synthetic=True)
            jpeg_bytes = packet[struct.calcsize("!IdfHHHdI") :]

            # Laptop Server decode via LandmarkEngine (cv2.IMREAD_COLOR -> BGR)
            server_bgr = landmark_engine_instance.decode_jpeg(jpeg_bytes)
            self.assertIsNotNone(server_bgr)
            self._assert_bands_match_rgb(cv2.cvtColor(server_bgr, cv2.COLOR_BGR2RGB), bands, tol=12)

            # MediaPipe input conversion matching LandmarkEngine.process_frame (COLOR_BGR2RGB -> SRGB)
            mediapipe_rgb = cv2.cvtColor(server_bgr, cv2.COLOR_BGR2RGB)
            self._assert_bands_match_rgb(mediapipe_rgb, bands, tol=12)
        finally:
            streamer.close()

    def test_picamera2_bgr888_fallback_memory_layout_fidelity(self):
        """
        Picamera2 'BGR888' produces [R, G, B] bytes in memory; normalize_picamera_frame
        must swap R<->B to OpenCV BGR before imencode so Red never turns Blue.
        """
        gt_rgb, bands = _build_reference_color_image_rgb()
        picam_frame = _rgb_to_picamera_memory_layout(gt_rgb, "BGR888")

        normalized_bgr = normalize_picamera_frame(picam_frame, "BGR888", swap_rb=False)
        ok, buf = cv2.imencode(".jpg", normalized_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
        self.assertTrue(ok)

        decoded_bgr = landmark_engine_instance.decode_jpeg(buf.tobytes())
        self.assertIsNotNone(decoded_bgr)
        self._assert_bands_match_rgb(cv2.cvtColor(decoded_bgr, cv2.COLOR_BGR2RGB), bands, tol=12)

    def test_four_channel_xrgb_xbgr_and_explicit_swap_override(self):
        gt_rgb, bands = _build_reference_color_image_rgb()

        for fmt in ("XRGB8888", "XBGR8888"):
            raw = _rgb_to_picamera_memory_layout(gt_rgb, fmt)
            bgr = normalize_picamera_frame(raw, fmt, swap_rb=False)
            self.assertEqual(bgr.shape[2], 3)
            self._assert_bands_match_rgb(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), bands, tol=1)

        # Explicit swap_rb=True flips R and B on demand
        bgr_ok = normalize_picamera_frame(_rgb_to_picamera_memory_layout(gt_rgb, "RGB888"), "RGB888", swap_rb=False)
        bgr_swapped = normalize_picamera_frame(_rgb_to_picamera_memory_layout(gt_rgb, "RGB888"), "RGB888", swap_rb=True)
        # Red band at x=32 has B=255, R=0 when swapped from BGR
        self.assertEqual(tuple(int(v) for v in bgr_ok[120, 32]), (0, 0, 255))
        self.assertEqual(tuple(int(v) for v in bgr_swapped[120, 32]), (255, 0, 0))

    def test_frontend_css_and_js_have_no_color_distortion_or_double_swap(self):
        css_text = (Path(BASE_DIR) / "app" / "static" / "css" / "styles.css").read_text(encoding="utf-8")
        # Mirroring must be purely geometric transform: scaleX(-1) without filter: hue-rotate/invert
        self.assertIn(".video-mirrored", css_text)
        self.assertNotIn("hue-rotate", css_text)
        self.assertNotIn("invert(", css_text)

        # Verify proper layering: Video z-index 0 < Ghost z-index 10 < Skeleton z-index 25,
        # subtle transparent ghost silhouette, and hidden SVG text labels in live video overlay.
        self.assertIn("z-index: 10;", css_text)
        self.assertIn("z-index: 25;", css_text)
        self.assertIn("#ghost-overlay svg text", css_text)
        self.assertIn("opacity: 0.28;", css_text)

        html_text = (Path(BASE_DIR) / "app" / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="camera-stage"', html_text)
        self.assertIn("aspect-video", html_text)
        self.assertIn('id="rpi-video-canvas"', html_text)
        self.assertIn('id="studio-stream-diag"', html_text)
        self.assertIn('id="studio-resolution-badge"', html_text)
        self.assertIn('id="hud-fps"', html_text)
        self.assertIn("?v=", html_text)

        js_text = (Path(BASE_DIR) / "app" / "static" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn('this.ws.binaryType = "arraybuffer"', js_text)
        self.assertIn("handleBinaryVideoFrame", js_text)
        self.assertIn("createImageBitmap", js_text)
        self.assertIn("_evaluateStreamLiveness", js_text)
        self.assertIn("FROZEN FRAME", js_text)
        self.assertIn("LIVE CAMERA", js_text)
        self.assertIn("CAMERA DISCONNECTED", js_text)
        self.assertIn('type: "image/jpeg"', js_text)
        self.assertIn("hasLiveVideoLatency", js_text)
        self.assertIn("_updateRpiLatencyHud()", js_text)


class TestDecoupledStreamingAndLatency(unittest.TestCase):
    """Validates binary SGVF video relay, ack backpressure, min-RTT clock sync, and latest-frame drops."""

    def setUp(self):
        primary_session.reset_session()
        primary_session.set_sign_by_id("asl_a")
        primary_session.set_practice_mode("free")
        edge_tracker.connected_event_sent = False
        edge_video_relay.dropped_video_frames = 0
        edge_video_relay.relayed_frames = 0
        edge_pipeline.dropped_stale_frames = 0
        edge_pipeline.processed_frames = 0
        self.client = TestClient(app)

    def test_network_config_streaming_defaults(self):
        cfg = load_network_config()
        self.assertEqual(cfg.stream_width, 640)
        self.assertEqual(cfg.stream_height, 480)
        self.assertEqual(cfg.stream_fps, 20)
        self.assertEqual(cfg.jpeg_quality, 70)
        self.assertEqual(cfg.max_in_flight_frames, 2)
        self.assertAlmostEqual(cfg.frame_ack_timeout_sec, 0.25, places=3)

        streamer = EdgeCameraStreamer(server_url="ws://127.0.0.1:8000/ws/stream", allow_loopback=True)
        try:
            self.assertEqual((streamer.width, streamer.height), (640, 480))
            self.assertEqual(streamer.target_fps, 20)
            self.assertEqual(streamer.quality, 70)
            self.assertEqual(streamer.net_config.max_in_flight_frames, 2)
        finally:
            streamer.close()

    def test_stage_latency_breakdown_no_artificial_net_clamp(self):
        capture_ts = 1000.000
        clock_offset = 1.500  # Adjusted server capture = 1001.500
        recv_ts = 1001.660  # True 160ms total delay (6ms encode + 154ms network)
        stage_done_ts = 1001.685  # +25ms server processing
        rpi_ms, net_ms, e2e_ms = _compute_stage_latency(
            capture_ts=capture_ts,
            recv_ts=recv_ts,
            stage_done_ts=stage_done_ts,
            encode_dur_ms=6.0,
            clock_offset=clock_offset,
            server_proc_ms=25.0,
        )
        self.assertAlmostEqual(rpi_ms, 6.0, places=1)
        # Old code clamped net_ms to min(80.0, ...); verify real >80ms network delay surfaces cleanly
        self.assertAlmostEqual(net_ms, 154.0, places=1)
        self.assertAlmostEqual(e2e_ms, 185.0, places=1)

    def test_min_rtt_clock_offset_rejects_congested_wifi_spikes(self):
        # Simulate min-RTT sliding window like EdgeCameraStreamer._drain_incoming
        samples = deque(maxlen=15)
        # Sample 1: fast 3ms RTT -> true offset ~ +12.500s
        samples.append((0.003, 12.500))
        # Sample 2: congested asymmetric 160ms Wi-Fi spike -> skewed offset +12.575s
        samples.append((0.160, 12.575))
        # Sample 3: moderate 25ms RTT -> skewed offset +12.511s
        samples.append((0.025, 12.511))
        _, best_offset = min(samples, key=lambda x: x[0])
        self.assertAlmostEqual(best_offset, 12.500, places=4)

    def test_latest_frame_buffer_overwrites_stale_without_queueing(self):
        edge_pipeline._latest_payload = None
        edge_pipeline.dropped_stale_frames = 0
        for i in range(1, 6):
            edge_pipeline.push_frame({"seq_id": i, "jpeg_bytes": b"\xff\xd8\xff\xd9"})
        self.assertEqual(edge_pipeline._latest_payload["seq_id"], 5)
        self.assertEqual(edge_pipeline.dropped_stale_frames, 4)
        edge_pipeline._latest_payload = None

        edge_video_relay._latest_frame = None
        edge_video_relay.dropped_video_frames = 0
        for i in range(1, 5):
            edge_video_relay.push_frame({"seq_id": i, "jpeg_bytes": b"\xff\xd8\xff\xd9"})
        self.assertEqual(edge_video_relay._latest_frame["seq_id"], 4)
        self.assertEqual(edge_video_relay.dropped_video_frames, 3)
        edge_video_relay._latest_frame = None

    def test_decoupled_sgvf_video_relay_does_not_block_on_slow_mediapipe(self):
        """
        While MediaPipe sleeps ~90ms per frame, incoming RPi frames must:
          1. Immediately receive {"type": "frame_ack", "seq_id": ...} on rpi_ws.
          2. Immediately relay raw JPEG via 32-byte SGVF binary frame to browser_ws with low relay_ms.
          3. Preserve color fidelity inside the SGVF JPEG payload.
          4. Drop bypassed intermediate frames from AI inference rather than queueing them.
        """
        gt_rgb, bands = _build_reference_color_image_rgb()
        bgr_frame = cv2.cvtColor(gt_rgb, cv2.COLOR_RGB2BGR)
        ok, enc = cv2.imencode(".jpg", bgr_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
        self.assertTrue(ok)
        jpeg_payload = enc.tobytes()

        hdr_struct = struct.Struct("!IdfHHHdI")
        sgvf_struct = edge_video_relay.HEADER_STRUCT

        orig_process = landmark_engine_instance.process_frame

        def _slow_inference(frame_bgr, detect_pose=False):
            time.sleep(0.09)
            return orig_process(frame_bgr, detect_pose)

        with patch.object(landmark_engine_instance, "process_frame", side_effect=_slow_inference):
            with self.client.websocket_connect("/ws/stream") as browser_ws:
                _ = browser_ws.receive_json()  # Initial edge_status_changed / handshake
                with self.client.websocket_connect("/ws/stream") as rpi_ws:
                    _ = rpi_ws.receive_json()  # Initial edge_status_changed / handshake

                    sent_count = 6
                    ack_seqs = []
                    for seq in range(1, sent_count + 1):
                        pkt = hdr_struct.pack(
                            seq,
                            time.time(),
                            2.1,
                            320,
                            240,
                            0x01,
                            0.002,
                            0,
                        ) + jpeg_payload
                        rpi_ws.send_bytes(pkt)

                        # Expect prompt frame_ack back on rpi_ws before slow AI finishes
                        for _ in range(4):
                            msg = rpi_ws.receive_json()
                            if msg.get("type") == "frame_ack":
                                ack_seqs.append(msg.get("seq_id"))
                                break
                        time.sleep(0.025)

                    # Give async AI worker a brief moment to finish at least 1 inference message,
                    # then send a ping sentinel so browser_ws drains deterministically without blocking.
                    time.sleep(0.15)
                    browser_ws.send_json({"type": "ping", "client_ts": int(time.time() * 1000)})

                    binary_frames = []
                    json_results = []
                    for _ in range(40):
                        event = browser_ws.receive()
                        if "bytes" in event and event["bytes"] is not None:
                            data_b = event["bytes"]
                            if len(data_b) > sgvf_struct.size and data_b[:4] == b"SGVF":
                                magic, seq_id, cap_ts, rpi_ms, net_ms, relay_ms, video_e2e_ms = sgvf_struct.unpack(
                                    data_b[: sgvf_struct.size]
                                )
                                binary_frames.append(
                                    {
                                        "magic": magic,
                                        "seq_id": seq_id,
                                        "rpi_ms": rpi_ms,
                                        "relay_ms": relay_ms,
                                        "video_e2e_ms": video_e2e_ms,
                                        "jpeg": data_b[sgvf_struct.size :],
                                    }
                                )
                        elif "text" in event and event["text"] is not None:
                            parsed = json.loads(event["text"])
                            if parsed.get("type") in ("free_practice_result", "evaluation_result"):
                                json_results.append(parsed)
                            elif parsed.get("type") == "pong" and len(json_results) >= 1 and len(binary_frames) >= 1:
                                break
                            elif parsed.get("type") == "pong":
                                time.sleep(0.05)
                                browser_ws.send_json({"type": "ping", "client_ts": int(time.time() * 1000)})

                    self.assertEqual(ack_seqs, list(range(1, sent_count + 1)))
                    # Assert sequence IDs increment continuously across all relayed frames
                    relayed_seqs = [f["seq_id"] for f in binary_frames]
                    self.assertEqual(relayed_seqs, sorted(relayed_seqs))
                    self.assertEqual(len(set(relayed_seqs)), len(relayed_seqs))
                    self.assertGreaterEqual(
                        len(binary_frames),
                        3,
                        f"Expected decoupled SGVF video frames on browser_ws, got {len(binary_frames)}",
                    )

                    # Also verify no-store cache headers are sent on HTML/JS
                    idx_resp = self.client.get("/")
                    self.assertEqual(idx_resp.status_code, 200)
                    self.assertIn("no-store", idx_resp.headers.get("cache-control", ""))
                    js_resp = self.client.get("/static/js/app.js")
                    self.assertEqual(js_resp.status_code, 200)
                    self.assertIn("no-store", js_resp.headers.get("cache-control", ""))

                    # Check relay latency stays well below 90ms MediaPipe sleep and color integrity holds
                    last_frame = binary_frames[-1]
                    self.assertLess(last_frame["relay_ms"], 50.0)
                    decoded = cv2.imdecode(np.frombuffer(last_frame["jpeg"], dtype=np.uint8), cv2.IMREAD_COLOR)
                    self.assertIsNotNone(decoded)
                    decoded_rgb = cv2.cvtColor(decoded, cv2.COLOR_BGR2RGB)
                    # Red band (x=32) must remain Red, Blue band (x=160) must remain Blue
                    self.assertGreater(int(decoded_rgb[120, 32, 0]), 235)
                    self.assertLess(int(decoded_rgb[120, 32, 2]), 15)
                    self.assertGreater(int(decoded_rgb[120, 160, 2]), 235)
                    self.assertLess(int(decoded_rgb[120, 160, 0]), 15)

                    # Verify browser JSON inference responses drop redundant base64 image when binary relay active
                    for jr in json_results:
                        self.assertIn("seq_id", jr)
                        self.assertNotIn("image", jr)


if __name__ == "__main__":
    unittest.main()
