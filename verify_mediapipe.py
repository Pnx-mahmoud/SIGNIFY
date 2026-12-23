"""
Verification script for MediaPipe Landmark Recognition and ASL Recognition Engine.
Tests the LandmarkEngine, ASLRecognizer, REST endpoints, and WebSocket frame streaming.
"""

import cv2
import numpy as np
import base64
import time
from fastapi.testclient import TestClient
from app.main import app
from app.landmark_engine import landmark_engine_instance
from app.asl_recognizer import asl_recognizer_instance
from app.curriculum import get_sign_by_id

def run_mediapipe_tests():
    print("=" * 60)
    print("  Smart ASL Learn - MediaPipe Engine Verification Suite")
    print("=" * 60)

    print("[1/4] Testing LandmarkEngine initialization & frame inference...")
    # Create synthetic frame
    dummy_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    # Draw simple bright rectangle to test pipeline
    cv2.rectangle(dummy_frame, (200, 150), (440, 350), (200, 200, 200), -1)

    t0 = time.time()
    cv_res = landmark_engine_instance.process_frame(dummy_frame)
    latency = (time.time() - t0) * 1000
    assert "hands" in cv_res
    assert "pose" in cv_res
    print(f"  [PASS] LandmarkEngine processed frame in {latency:.1f}ms (Engine reported: {cv_res['latency_ms']}ms)")

    print("[2/4] Testing ASLRecognizer static & dynamic rules...")
    # Test static evaluation with empty hand (should return waiting_for_hand)
    sign_a = get_sign_by_id("asl_a")
    feedback_empty = asl_recognizer_instance.evaluate_static_sign(sign_a, [], 10.0)
    assert feedback_empty.status == "waiting_for_hand"
    print("  [PASS] Empty frame correctly triggers 'waiting_for_hand' status")

    # Test static evaluation with synthetic Letter 'A' landmarks (fist shape)
    wrist = {"x": 0.5, "y": 0.8, "z": 0.0}
    palm_mcp = {"x": 0.5, "y": 0.6, "z": 0.0}
    # Curled fingers (tips close to wrist/palm)
    synthetic_lms = [{"x": 0.5, "y": 0.7, "z": 0.0} for _ in range(21)]
    synthetic_lms[0] = wrist
    synthetic_lms[9] = palm_mcp
    # Thumb upright
    synthetic_lms[2] = {"x": 0.45, "y": 0.65, "z": 0.0}
    synthetic_lms[3] = {"x": 0.44, "y": 0.60, "z": 0.0}
    synthetic_lms[4] = {"x": 0.44, "y": 0.55, "z": 0.0}  # tip upright

    test_hands = [{"handedness": "Right", "landmarks": synthetic_lms}]
    feedback_a = asl_recognizer_instance.evaluate_static_sign(sign_a, test_hands, 12.0)
    assert feedback_a.is_correct is True
    print(f"  [PASS] Synthetic Letter A recognized with {feedback_a.confidence*100:.0f}% confidence ({feedback_a.status})")

    # Test dynamic sign evaluation
    sign_hello = get_sign_by_id("asl_hello")
    feedback_hello = asl_recognizer_instance.evaluate_dynamic_sign(sign_hello, test_hands, None, 14.0)
    assert feedback_hello.status in ("motion_in_progress", "completed")
    print(f"  [PASS] Dynamic 'Hello' trajectory tracking verified: {feedback_hello.status} ({feedback_hello.motion_progress*100}% progress)")

    print("[3/4] Testing FastAPI /health endpoint...")
    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert "MediaPipe" in data["ai_engine"]
    assert data["models_loaded"]["hand_landmarker"] is True
    print(f"  [PASS] GET /health verified active engine: {data['ai_engine']}")

    print("[4/4] Testing WebSocket live camera frame streaming (`type: camera_frame`)...")
    # Encode dummy frame to JPEG base64
    _, buf = cv2.imencode(".jpg", dummy_frame)
    b64_frame = base64.b64encode(buf).decode("utf-8")

    with client.websocket_connect("/ws/stream") as ws:
        init_msg = ws.receive_json()
        assert init_msg["type"] == "connected"

        # Send live camera frame
        ws.send_json({
            "type": "camera_frame",
            "image": f"data:image/jpeg;base64,{b64_frame}"
        })

        res_msg = ws.receive_json()
        assert res_msg["type"] == "evaluation_result"
        res = res_msg["result"]
        print(f"  [PASS] Live camera frame processed: sign='{res['sign_name']}', status='{res['status']}', latency={res['latency_ms']}ms")

    print("\n" + "=" * 60)
    print("  ALL MEDIAPIPE VERIFICATION TESTS PASSED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    run_mediapipe_tests()
