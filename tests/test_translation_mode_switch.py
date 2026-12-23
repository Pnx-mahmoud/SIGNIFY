"""
Unit and Integration Test Suite: Real-Time Translation Mode Switching.
Validates 10 critical scenarios:
1. Initialize in Guided mode with target sign 'A'.
2. Verify guided mode evaluation and session recording.
3. Switch mode to 'free' via REST endpoint /api/session/mode.
4. Verify session properties: practice_mode == 'free', is_curriculum_active == False.
5. Verify recognition pipeline state reset on mode switch.
6. Verify edge and webcam frame processing routes strictly to predict_free_sign in free mode.
7. Verify that performing signs in free mode never updates curriculum streak, score, or completions.
8. Verify WebSocket 'set_practice_mode' broadcast and synchronization.
9. Switch mode back to 'guided' and verify curriculum reactivation and state reset.
10. Verify seamless resumption of curriculum evaluation.
"""

import os
import sys
import unittest
import base64
import cv2
import numpy as np
from starlette.testclient import TestClient

# Ensure project root in sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.main import app
from app.session_manager import primary_session
from app.asl_recognizer import asl_recognizer_instance
from app.mock_evaluator import EvaluationResult
from train_asl_model import get_canonical_hand

class TestTranslationModeSwitch(unittest.TestCase):

    def setUp(self):
        primary_session.reset_session()
        primary_session.set_sign_by_id("asl_a")
        primary_session.set_practice_mode("guided")
        asl_recognizer_instance.reset_state()
        self.client = TestClient(app)

    def tearDown(self):
        primary_session.set_practice_mode("guided")
        asl_recognizer_instance.reset_state()

    def test_01_initial_guided_mode_state(self):
        """Scenario 1: Initial state is guided mode with active curriculum lesson."""
        self.assertEqual(primary_session.practice_mode, "guided")
        self.assertTrue(primary_session.is_curriculum_active)
        curr_sign = primary_session.get_current_sign()
        self.assertEqual(curr_sign["id"], "asl_a")

    def test_02_guided_attempt_recording(self):
        """Scenario 2: In guided mode, valid completion increments score and streak."""
        initial_score = primary_session.score
        initial_streak = primary_session.streak

        res = EvaluationResult(
            sign_id="asl_a",
            sign_name="Letter A",
            sign_type="static",
            recognized_symbol="A",
            confidence=0.95,
            is_correct=True,
            status="completed",
            feedback_message="Perfect hold!",
            hold_progress=1.0,
            motion_progress=0.0
        )
        primary_session.record_attempt(res)

        self.assertEqual(primary_session.score, initial_score + 100)
        self.assertEqual(primary_session.streak, initial_streak + 1)
        self.assertIn("asl_a", primary_session.completed_signs)

    def test_03_rest_mode_switch_to_free(self):
        """Scenario 3: Switching to free mode via REST /api/session/mode."""
        resp = self.client.post("/api/session/mode", json={"mode": "free"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["mode"], "free")
        self.assertFalse(data["is_curriculum_active"])

        # Verify session reflects state
        self.assertEqual(primary_session.practice_mode, "free")
        self.assertFalse(primary_session.is_curriculum_active)

    def test_04_session_mode_get_endpoint(self):
        """Scenario 4: GET /api/session/mode accurately reflects active mode."""
        primary_session.set_practice_mode("free")
        resp = self.client.get("/api/session/mode")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["mode"], "free")
        self.assertFalse(data["is_curriculum_active"])

    def test_05_recognizer_state_reset_on_mode_change(self):
        """Scenario 5: Switching modes cleans recognizer hold states and buffers."""
        asl_recognizer_instance.active_hold_sign = "asl_a"
        asl_recognizer_instance.active_hold_start = 12345.0

        primary_session.set_practice_mode("free")
        self.assertIsNone(asl_recognizer_instance.active_hold_sign)
        self.assertIsNone(asl_recognizer_instance.active_hold_start)

    def test_06_record_attempt_rejected_in_free_mode(self):
        """Scenario 6 & 7: record_attempt must strictly reject all completions in free mode."""
        primary_session.set_practice_mode("free")
        initial_score = primary_session.score
        initial_streak = primary_session.streak
        initial_completed = len(primary_session.completed_signs)

        # Attempt to record matching sign 'A' completion while in free mode
        res = EvaluationResult(
            sign_id="asl_a",
            sign_name="Letter A",
            sign_type="static",
            recognized_symbol="A",
            confidence=0.98,
            is_correct=True,
            status="completed",
            feedback_message="Completed!",
            hold_progress=1.0,
            motion_progress=0.0
        )
        primary_session.record_attempt(res)

        # Score, streak, and completions must NOT change!
        self.assertEqual(primary_session.score, initial_score)
        self.assertEqual(primary_session.streak, initial_streak)
        self.assertEqual(len(primary_session.completed_signs), initial_completed)

    def test_07_websocket_set_practice_mode(self):
        """Scenario 8: WebSocket receives 'set_practice_mode' and broadcasts mode change."""
        with self.client.websocket_connect("/ws/stream") as ws:
            # Drain initial connected message
            init_msg = ws.receive_json()
            self.assertEqual(init_msg["type"], "connected")

            # Send mode change to free
            ws.send_json({"type": "set_practice_mode", "mode": "free"})
            resp = ws.receive_json()
            self.assertEqual(resp["type"], "practice_mode_changed")
            self.assertEqual(resp["mode"], "free")
            self.assertFalse(resp["is_curriculum_active"])
            self.assertEqual(primary_session.practice_mode, "free")

    def test_08_free_mode_camera_frame_processing(self):
        """Scenario 6: Camera frame sent in free mode yields free_practice_result, NEVER evaluation_result."""
        primary_session.set_practice_mode("free")

        # Create dummy JPEG image
        dummy_img = np.zeros((240, 320, 3), dtype=np.uint8)
        _, buf = cv2.imencode(".jpg", dummy_img)
        b64_img = f"data:image/jpeg;base64,{base64.b64encode(buf.tobytes()).decode('ascii')}"

        with self.client.websocket_connect("/ws/stream") as ws:
            # Drain handshake
            _ = ws.receive_json()

            ws.send_json({
                "type": "camera_frame",
                "image": b64_img,
                "practice_mode": "free"
            })
            resp = ws.receive_json()

            # Must strictly be free_practice_result
            self.assertEqual(resp["type"], "free_practice_result")
            self.assertIn("prediction", resp)

    def test_09_switch_back_to_guided_mode(self):
        """Scenario 9: Switching back to guided mode restores curriculum."""
        primary_session.set_practice_mode("free")
        self.assertFalse(primary_session.is_curriculum_active)

        resp = self.client.post("/api/session/mode", json={"mode": "guided"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(primary_session.practice_mode, "guided")
        self.assertTrue(primary_session.is_curriculum_active)

    def test_10_resumed_guided_evaluation(self):
        """Scenario 10: Resumed guided mode evaluates against curriculum target."""
        primary_session.set_practice_mode("guided")
        primary_session.set_sign_by_id("asl_a")

        dummy_img = np.zeros((240, 320, 3), dtype=np.uint8)
        _, buf = cv2.imencode(".jpg", dummy_img)
        b64_img = f"data:image/jpeg;base64,{base64.b64encode(buf.tobytes()).decode('ascii')}"

        with self.client.websocket_connect("/ws/stream") as ws:
            _ = ws.receive_json()

            ws.send_json({
                "type": "camera_frame",
                "image": b64_img,
                "practice_mode": "guided"
            })
            resp = ws.receive_json()

            # In guided mode without hand, it returns evaluation_result with waiting_for_hand
            self.assertEqual(resp["type"], "evaluation_result")
            self.assertEqual(resp["result"]["sign_id"], "asl_a")

if __name__ == "__main__":
    unittest.main()
