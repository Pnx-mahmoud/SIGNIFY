"""
Comprehensive Verification Suite for Camera Selection and Source Switching.
Validates:
1. REST API /api/camera/sources enumeration & edge node tracking.
2. WebSocket handshake and source selection messaging (select_camera_source, query_camera_sources).
3. Local webcam frame ingestion and evaluation response (source='webcam').
4. Raspberry Pi binary frame ingestion with 16-byte header, source='rpi_edge', and Base64 image payload.
5. Dynamic switching between camera sources without pipeline stalls.
6. Latency budget benchmarking for both video sources.
"""

import time
import struct
import base64
import numpy as np
import cv2
from fastapi.testclient import TestClient
from app.main import app, edge_tracker

client = TestClient(app)

def test_camera_sources_rest_api():
    print("\n[Test 1/6] Verifying REST API /api/camera/sources...")
    resp = client.get("/api/camera/sources")
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
    data = resp.json()
    assert data["status"] == "ok"
    assert "sources" in data
    sources = data["sources"]
    
    # Verify local source exists
    local_source = next((s for s in sources if s["id"] == "default"), None)
    assert local_source is not None, "Default local camera source not found"
    assert local_source["type"] == "local"
    assert local_source["supports_enumeration"] is True

    # Verify RPi edge source exists
    edge_source = next((s for s in sources if s["id"] == "rpi_edge"), None)
    assert edge_source is not None, "Raspberry Pi edge camera source not found"
    assert edge_source["type"] == "remote"
    assert "connected" in edge_source
    print("  [PASS] /api/camera/sources returned valid local and edge camera descriptors.")


def test_websocket_source_selection_protocol():
    print("\n[Test 2/6] Verifying WebSocket Camera Source Messaging...")
    with client.websocket_connect("/ws/stream") as ws:
        init_msg = ws.receive_json()
        assert init_msg["type"] == "connected"

        # 1. Query camera sources
        ws.send_json({"type": "query_camera_sources"})
        query_resp = ws.receive_json()
        assert query_resp["type"] == "camera_sources_update"
        assert "edge_node" in query_resp
        assert query_resp["edge_node"]["id"] == "rpi_edge"

        # 2. Select local webcam
        ws.send_json({"type": "select_camera_source", "source": "webcam"})
        select_resp = ws.receive_json()
        assert select_resp["type"] == "camera_source_selected"
        assert select_resp["source"] == "webcam"
        assert select_resp["status"] == "active"

        # 3. Select Raspberry Pi 4 edge camera
        ws.send_json({"type": "select_camera_source", "source": "rpi_edge"})
        select_resp2 = ws.receive_json()
        assert select_resp2["type"] == "camera_source_selected"
        assert select_resp2["source"] == "rpi_edge"
        assert select_resp2["status"] == "active"
        print("  [PASS] WebSocket camera query & selection handshake verified.")


def test_local_webcam_frame_pipeline():
    print("\n[Test 3/6] Verifying Local Webcam Ingestion & Recognition Pipeline...")
    # Generate test image
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.circle(frame, (320, 240), 90, (220, 220, 220), -1)
    _, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 65])
    b64_img = "data:image/jpeg;base64," + base64.b64encode(buf).decode("ascii")

    with client.websocket_connect("/ws/stream") as ws:
        ws.receive_json() # connected

        t0 = time.perf_counter()
        ws.send_json({
            "type": "camera_frame",
            "image": b64_img,
            "practice_mode": "guided",
            "timestamp": time.time()
        })

        eval_resp = ws.receive_json()
        elapsed_ms = (time.perf_counter() - t0) * 1000

        assert eval_resp["type"] == "evaluation_result"
        assert eval_resp["source"] == "webcam"
        assert "landmarks" in eval_resp
        assert "hands" in eval_resp
        assert "result" in eval_resp
        print(f"  [PASS] Webcam frame processed successfully: source='webcam', latency={elapsed_ms:.1f}ms")


def test_rpi_edge_binary_frame_with_image_relay():
    print("\n[Test 4/6] Verifying RPi 4 Binary Stream & Video Image Payload...")
    # Create test frame
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.rectangle(frame, (200, 150), (440, 350), (180, 180, 180), -1)
    _, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
    jpeg_bytes = buf.tobytes()

    seq_id = 7001
    ts = time.time()
    header = struct.pack("!IdHH", seq_id, ts, 640, 480)
    binary_payload = header + jpeg_bytes

    with client.websocket_connect("/ws/stream") as ws:
        ws.receive_json() # connected

        t0 = time.perf_counter()
        ws.send_bytes(binary_payload)
        while True:
            eval_resp = ws.receive_json()
            if eval_resp.get("type") in ("evaluation_result", "free_practice_result"):
                break
        elapsed_ms = (time.perf_counter() - t0) * 1000

        assert eval_resp["type"] == "evaluation_result"
        assert eval_resp["source"] == "rpi_edge"
        assert "image" in eval_resp, "Critical: RPi frame must include Base64 'image' for frontend video rendering"
        assert eval_resp["image"].startswith("data:image/jpeg;base64,")
        assert len(eval_resp["image"]) > 100
        assert "landmarks" in eval_resp
        assert "result" in eval_resp
        print(f"  [PASS] RPi binary frame processed: source='rpi_edge', image attached, latency={elapsed_ms:.1f}ms")


def test_edge_tracker_dynamic_state():
    print("\n[Test 5/6] Verifying Edge Tracker Dynamic State & Heartbeat...")
    status = edge_tracker.get_status()
    assert status["id"] == "rpi_edge"
    assert status["connected"] is True, "Expected RPi edge to be connected after sending frame"
    assert status["total_frames"] > 0
    assert status["resolution"] == "640x480"

    # Verify /api/camera/sources now reports edge as connected
    resp = client.get("/api/camera/sources")
    data = resp.json()
    edge_src = next((s for s in data["sources"] if s["id"] == "rpi_edge"), None)
    assert edge_src["connected"] is True
    print(f"  [PASS] Edge tracker accurately reflects live stream: connected={edge_src['connected']}, frames={edge_src['total_frames']}")


def test_camera_switching_and_latency_budget():
    print("\n[Test 6/6] Benchmarking Source Switching & Latency Performance...")
    # Setup frames
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    _, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 65])
    jpeg_bytes = buf.tobytes()
    b64_img = "data:image/jpeg;base64," + base64.b64encode(jpeg_bytes).decode("ascii")

    rpi_payload = struct.pack("!IdHH", 8001, time.time(), 640, 480) + jpeg_bytes

    webcam_latencies = []
    rpi_latencies = []

    with client.websocket_connect("/ws/stream") as ws:
        ws.receive_json()

        # Warm-up frames
        ws.send_json({"type": "camera_frame", "image": b64_img, "practice_mode": "guided", "timestamp": time.time()})
        ws.receive_json()
        ws.send_bytes(rpi_payload)
        while True:
            warmup_resp = ws.receive_json()
            if warmup_resp.get("type") in ("evaluation_result", "free_practice_result"):
                break

        # Alternate between webcam and RPi 10 times to test rapid switching
        for i in range(10):
            # 1. Switch to webcam and send frame
            ws.send_json({"type": "select_camera_source", "source": "webcam"})
            ws.receive_json() # ack

            t0 = time.perf_counter()
            ws.send_json({"type": "camera_frame", "image": b64_img, "practice_mode": "guided", "timestamp": time.time()})
            resp1 = ws.receive_json()
            webcam_latencies.append((time.perf_counter() - t0) * 1000)
            assert resp1["source"] == "webcam"

            # 2. Switch to RPi and send binary frame
            ws.send_json({"type": "select_camera_source", "source": "rpi_edge"})
            ws.receive_json() # ack

            t1 = time.perf_counter()
            ws.send_bytes(rpi_payload)
            while True:
                resp2 = ws.receive_json()
                if resp2.get("type") in ("evaluation_result", "free_practice_result"):
                    break
            rpi_latencies.append((time.perf_counter() - t1) * 1000)
            assert resp2["source"] == "rpi_edge"
            assert "image" in resp2

    avg_webcam = float(np.mean(webcam_latencies))
    avg_rpi = float(np.mean(rpi_latencies))
    print(f"  [PASS] Rapid Camera Switching verified (10 bidirectional transitions).")
    print(f"         Avg Webcam Round-Trip: {avg_webcam:.1f}ms")
    print(f"         Avg RPi 4 Round-Trip:  {avg_rpi:.1f}ms")
    assert avg_webcam < 100.0, f"Webcam latency {avg_webcam}ms exceeds budget"
    assert avg_rpi < 100.0, f"RPi latency {avg_rpi}ms exceeds budget"


if __name__ == "__main__":
    print("=" * 70)
    print("  Smart ASL Platform - Camera Selection & Switching Test Suite")
    print("=" * 70)
    test_camera_sources_rest_api()
    test_websocket_source_selection_protocol()
    test_local_webcam_frame_pipeline()
    test_rpi_edge_binary_frame_with_image_relay()
    test_edge_tracker_dynamic_state()
    test_camera_switching_and_latency_budget()
    print("\n" + "=" * 70)
    print("  ALL 6 CAMERA SELECTION & SWITCHING TESTS PASSED (100%)!")
    print("=" * 70)
