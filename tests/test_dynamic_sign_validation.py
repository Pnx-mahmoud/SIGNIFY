"""
Comprehensive Unit and Regression Test Suite for Signify Dynamic ASL State Machine (Stage 3 & 9).
Tests:
1. Stationary hand rejection: hand enters camera and holds still -> NEVER completed, motion_progress == 0.0.
2. Entry motion isolation: hand entering from outside camera does not falsely trigger onset stroke.
3. Wrong direction stroke rejection: hand moving in reverse or orthogonal direction is rejected.
4. Correct Hello salute stroke: advances progress and validates completion.
5. Correct Goodbye wave stroke: advances progress and validates completion.
6. Correct Yes nod stroke: advances progress and validates completion.
7. Correct Thank You forward sweep: advances progress and validates completion.
8. Static sign regression: Letters A, B, and Digits 1, 5 continue working perfectly.
9. SessionManager authenticated lesson completion: rejects mismatching sign_id.
10. State machine clean reset on sign switch.
"""

import os
import sys
import time
import math
import unittest
import numpy as np

# Ensure project root in sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.asl_recognizer import asl_recognizer_instance, RecognitionFeedback
from app.session_manager import LearningSession
from app.mock_evaluator import EvaluationResult
from app.ml_classifier import ml_classifier_instance
from train_asl_model import get_canonical_hand
from scripts.train_improved_mlp import get_dynamic_phases

class TestDynamicSignStateMachine(unittest.TestCase):

    def setUp(self):
        asl_recognizer_instance.reset_state()
        ml_classifier_instance.set_active_model("v3_improved")

    def test_01_stationary_hand_rejection(self):
        """Verifies that holding a stationary hand in view NEVER triggers completion."""
        asl_recognizer_instance.reset_state()
        lms, pose = get_canonical_hand("asl_hello")
        target_sign = {"id": "asl_hello", "name": "Hello", "type": "dynamic", "symbol": "Hello"}

        # Simulate 30 frames (1 second @ 30 FPS) of a stationary hand
        res = None
        for _ in range(30):
            res = asl_recognizer_instance.evaluate_dynamic_sign(
                target_sign=target_sign,
                hands_data=[{"handedness": "Right", "landmarks": lms}],
                pose_anchors=pose,
                latency_ms=10.0
            )

        self.assertIsNotNone(res)
        self.assertNotEqual(res.status, "completed", "Stationary hand was improperly marked completed!")
        self.assertFalse(res.is_correct, "Stationary hand had is_correct=True!")
        self.assertEqual(res.motion_progress, 0.0, f"Stationary hand had non-zero motion_progress: {res.motion_progress}")
        self.assertEqual(res.status, "needs_adjustment")

    def test_02_offscreen_entry_does_not_falsely_complete(self):
        """Verifies that hand entering from frame edge does not trigger completion."""
        asl_recognizer_instance.reset_state()
        base_lms, pose = get_canonical_hand("asl_hello")
        target_sign = {"id": "asl_hello", "name": "Hello", "type": "dynamic", "symbol": "Hello"}

        # Frame 1: Hand appears near bottom (y = 0.90)
        lms_entry1 = [{"x": lm["x"], "y": lm["y"] + 0.40, "z": lm.get("z", 0.0)} for lm in base_lms]
        res1 = asl_recognizer_instance.evaluate_dynamic_sign(target_sign, [{"landmarks": lms_entry1}], pose, 10.0)
        self.assertNotEqual(res1.status, "completed")

        # Frame 2: Hand moves rapidly to center (y = 0.50)
        res2 = asl_recognizer_instance.evaluate_dynamic_sign(target_sign, [{"landmarks": base_lms}], pose, 10.0)
        self.assertNotEqual(res2.status, "completed")

        # Frame 3..15: Hand stays still at center
        for _ in range(12):
            res = asl_recognizer_instance.evaluate_dynamic_sign(target_sign, [{"landmarks": base_lms}], pose, 10.0)
            self.assertNotEqual(res.status, "completed")
            self.assertFalse(res.is_correct)

    def test_03_wrong_direction_stroke_rejected(self):
        """Verifies that movement in the wrong direction (e.g. inward/down instead of outward salute) is rejected."""
        asl_recognizer_instance.reset_state()
        base_lms, pose = get_canonical_hand("asl_hello")
        target_sign = {"id": "asl_hello", "name": "Hello", "type": "dynamic", "symbol": "Hello"}

        # Settle at onset
        for _ in range(3):
            asl_recognizer_instance.evaluate_dynamic_sign(target_sign, [{"landmarks": base_lms}], pose, 10.0)

        # Move inward and down (wrong direction for Hello salute)
        res = None
        for i in range(10):
            shift_x = -0.015 * i  # moving inward to the left
            shift_y = 0.020 * i   # moving downward
            moved_lms = [{"x": lm["x"] + shift_x, "y": lm["y"] + shift_y, "z": lm.get("z", 0.0)} for lm in base_lms]
            res = asl_recognizer_instance.evaluate_dynamic_sign(target_sign, [{"landmarks": moved_lms}], pose, 10.0)

        self.assertIsNotNone(res)
        self.assertNotEqual(res.status, "completed", "Wrong direction stroke was improperly marked completed!")

    def test_04_genuine_hello_salute_success(self):
        """Verifies that a genuine Hello salute stroke completes and marks success."""
        asl_recognizer_instance.reset_state()
        base_lms, pose = get_canonical_hand("asl_hello")
        target_sign = {"id": "asl_hello", "name": "Hello", "type": "dynamic", "symbol": "Hello"}

        # Settle at onset (temple level)
        for _ in range(3):
            asl_recognizer_instance.evaluate_dynamic_sign(target_sign, [{"landmarks": base_lms}], pose, 10.0)

        # Execute salute outward stroke (dx increasing to the right)
        completed_res = None
        for i in range(1, 10):
            shift_x = 0.016 * i  # outward sweep
            moved_lms = [{"x": lm["x"] + shift_x, "y": lm["y"] - 0.005 * i, "z": lm.get("z", 0.0)} for lm in base_lms]
            res = asl_recognizer_instance.evaluate_dynamic_sign(target_sign, [{"landmarks": moved_lms}], pose, 10.0)
            if res.status == "completed":
                completed_res = res
                break

        self.assertIsNotNone(completed_res, "Genuine Hello salute failed to complete!")
        self.assertTrue(completed_res.is_correct)
        self.assertEqual(completed_res.motion_progress, 1.0)
        self.assertEqual(completed_res.status, "completed")

    def test_05_genuine_goodbye_wave_success(self):
        """Verifies that a genuine Goodbye wave oscillation completes properly."""
        asl_recognizer_instance.reset_state()
        base_lms, pose = get_canonical_hand("asl_goodbye")
        target_sign = {"id": "asl_goodbye", "name": "Goodbye", "type": "dynamic", "symbol": "Goodbye"}

        # Settle at onset
        for _ in range(3):
            asl_recognizer_instance.evaluate_dynamic_sign(target_sign, [{"landmarks": base_lms}], pose, 10.0)

        # Execute waving motion: right, then left, then right
        shifts = [0.02, 0.05, 0.08, 0.04, -0.01, -0.05, -0.08, -0.03, 0.02, 0.06, 0.09]
        completed_res = None
        for s in shifts:
            moved_lms = [{"x": lm["x"] + s, "y": lm["y"], "z": lm.get("z", 0.0)} for lm in base_lms]
            res = asl_recognizer_instance.evaluate_dynamic_sign(target_sign, [{"landmarks": moved_lms}], pose, 10.0)
            if res.status == "completed":
                completed_res = res
                break

        self.assertIsNotNone(completed_res, "Genuine Goodbye wave failed to complete!")
        self.assertTrue(completed_res.is_correct)
        self.assertEqual(completed_res.motion_progress, 1.0)

    def test_06_genuine_yes_nod_success(self):
        """Verifies that a genuine Yes fist nodding completes properly."""
        asl_recognizer_instance.reset_state()
        base_lms, pose = get_canonical_hand("asl_yes")
        target_sign = {"id": "asl_yes", "name": "Yes", "type": "dynamic", "symbol": "Yes"}

        # Settle at onset
        for _ in range(3):
            asl_recognizer_instance.evaluate_dynamic_sign(target_sign, [{"landmarks": base_lms}], pose, 10.0)

        # Execute vertical nodding: down, up, down
        shifts_y = [0.02, 0.05, 0.07, 0.03, -0.01, -0.04, 0.01, 0.05, 0.08]
        completed_res = None
        for sy in shifts_y:
            moved_lms = [{"x": lm["x"], "y": lm["y"] + sy, "z": lm.get("z", 0.0)} for lm in base_lms]
            res = asl_recognizer_instance.evaluate_dynamic_sign(target_sign, [{"landmarks": moved_lms}], pose, 10.0)
            if res.status == "completed":
                completed_res = res
                break

        self.assertIsNotNone(completed_res, "Genuine Yes nod failed to complete!")
        self.assertTrue(completed_res.is_correct)

    def test_07_genuine_thank_you_forward_sweep_success(self):
        """Verifies that a genuine Thank You forward sweep completes properly."""
        asl_recognizer_instance.reset_state()
        base_lms, pose = get_canonical_hand("asl_thank_you")
        target_sign = {"id": "asl_thank_you", "name": "Thank You", "type": "dynamic", "symbol": "Thank You"}

        # Settle at onset (mouth level)
        for _ in range(3):
            asl_recognizer_instance.evaluate_dynamic_sign(target_sign, [{"landmarks": base_lms}], pose, 10.0)

        # Forward & downward sweep
        completed_res = None
        for i in range(1, 10):
            shift_y = 0.015 * i
            moved_lms = [{"x": lm["x"] + 0.005 * i, "y": lm["y"] + shift_y, "z": lm.get("z", 0.0)} for lm in base_lms]
            res = asl_recognizer_instance.evaluate_dynamic_sign(target_sign, [{"landmarks": moved_lms}], pose, 10.0)
            if res.status == "completed":
                completed_res = res
                break

        self.assertIsNotNone(completed_res, "Genuine Thank You forward sweep failed to complete!")
        self.assertTrue(completed_res.is_correct)

    def test_08_static_sign_regression_zero_degradation(self):
        """Verifies that static signs (Letter A, B, Digit 1, 5) continue evaluating correctly."""
        asl_recognizer_instance.reset_state()
        test_signs = [
            ("asl_a", "Letter A", "static", "A"),
            ("asl_b", "Letter B", "static", "B"),
            ("asl_1", "Digit 1", "static", "1"),
            ("asl_5", "Digit 5", "static", "5")
        ]
        for sid, name, stype, sym in test_signs:
            asl_recognizer_instance.reset_state()
            lms, _ = get_canonical_hand(sid)
            target = {"id": sid, "name": name, "type": stype, "symbol": sym, "target_hold_sec": 0.2}

            # Hold for frames until completion
            has_completed = False
            for _ in range(10):
                time.sleep(0.03)
                res = asl_recognizer_instance.evaluate_static_sign(
                    target_sign=target,
                    hands_data=[{"handedness": "Right", "landmarks": lms}],
                    latency_ms=8.0
                )
                if res.status in ("completed", "holding") and res.is_correct:
                    has_completed = True
                    break

            self.assertTrue(has_completed, f"Static sign {sid} failed to complete")

    def test_09_session_manager_sign_id_authentication(self):
        """Verifies that session manager rejects completed results for mismatching sign_id."""
        session = LearningSession("test_auth_user")
        session.set_sign_by_id("asl_hello")
        self.assertEqual(session.active_sign_id, "asl_hello")

        # Fake attempt with a DIFFERENT sign_id
        mismatch_res = EvaluationResult(
            sign_id="asl_thank_you",
            sign_name="Thank You",
            sign_type="dynamic",
            recognized_symbol="Thank You",
            confidence=0.95,
            is_correct=True,
            status="completed",
            feedback_message="Completed Thank You",
            hold_progress=0.0,
            motion_progress=1.0,
            latency_ms=10.0
        )
        session.record_attempt(mismatch_res)

        self.assertNotIn("asl_hello", session.completed_signs, "Active sign was improperly marked completed from mismatching result!")
        self.assertNotIn("asl_thank_you", session.completed_signs, "Mismatching sign was improperly accepted!")

        # Correct attempt
        correct_res = EvaluationResult(
            sign_id="asl_hello",
            sign_name="Hello",
            sign_type="dynamic",
            recognized_symbol="Hello",
            confidence=0.98,
            is_correct=True,
            status="completed",
            feedback_message="Completed Hello",
            hold_progress=0.0,
            motion_progress=1.0,
            latency_ms=10.0
        )
        session.record_attempt(correct_res)
        self.assertIn("asl_hello", session.completed_signs, "Matching sign was not marked completed!")

    def test_10_clean_reset_on_sign_switch(self):
        """Verifies that switching active signs resets state machine completely."""
        asl_recognizer_instance.reset_state()
        base_lms, pose = get_canonical_hand("asl_hello")
        target_hello = {"id": "asl_hello", "name": "Hello", "type": "dynamic", "symbol": "Hello"}
        target_thank = {"id": "asl_thank_you", "name": "Thank You", "type": "dynamic", "symbol": "Thank You"}

        # Settle hello
        for _ in range(4):
            asl_recognizer_instance.evaluate_dynamic_sign(target_hello, [{"landmarks": base_lms}], pose, 10.0)

        self.assertEqual(asl_recognizer_instance.dynamic_state, "SIGN_ONSET")
        self.assertIsNotNone(asl_recognizer_instance.onset_point)

        # Switch to thank you
        asl_recognizer_instance.evaluate_dynamic_sign(target_thank, [{"landmarks": base_lms}], pose, 10.0)
        self.assertEqual(asl_recognizer_instance.dynamic_state, "HAND_DETECTED")
        self.assertIsNone(asl_recognizer_instance.onset_point)

if __name__ == "__main__":
    unittest.main()
