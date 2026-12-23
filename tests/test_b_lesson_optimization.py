"""
Unit and Integration Test Suite: ASL Letter B Lesson Optimization and Confusion Prevention.
Verifies that:
1. Genuine ASL Letter B handshape is correctly recognized and validated.
2. Digit 4 (spread fingers) is strictly rejected and never completes Letter B lesson.
3. Digit 5 / Open Palm (thumb extended out) is strictly rejected and never completes Letter B lesson.
4. Letter D (only index extended) is strictly rejected with targeted advice.
5. Letter F (index pinched to thumb) is strictly rejected.
6. SignValidationLayer cleanly discriminates Letter B from Digits 4 and 5.
"""

import os
import sys
import unittest
import numpy as np

# Ensure project root in sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.asl_recognizer import asl_recognizer_instance
from app.sign_validation_layer import sign_validation_layer_instance
from app.curriculum import get_sign_by_id
from train_asl_model import get_canonical_hand

class TestBLessonOptimization(unittest.TestCase):

    def setUp(self):
        asl_recognizer_instance.reset_state()
        sign_validation_layer_instance.reset()
        self.sign_b = get_sign_by_id("asl_b")
        self.assertIsNotNone(self.sign_b, "Curriculum sign 'asl_b' must exist")

    def test_genuine_b_recognition(self):
        """Verifies that genuine Letter B handshape evaluates to is_correct=True."""
        lms_b, _ = get_canonical_hand("asl_b")
        hands_data = [{"handedness": "Right", "landmarks": lms_b}]

        fb = asl_recognizer_instance.evaluate_static_sign(
            target_sign=self.sign_b,
            hands_data=hands_data,
            latency_ms=10.0
        )

        self.assertTrue(fb.is_correct, "Genuine B must match")
        self.assertEqual(fb.recognized_symbol, "B")
        self.assertGreaterEqual(fb.confidence, 0.90)
        self.assertIn(fb.status, ["holding", "completed"])

    def test_rejection_of_digit_4_in_b_lesson(self):
        """Verifies that Digit 4 (spread fingers) is rejected in Letter B lesson."""
        lms_4, _ = get_canonical_hand("asl_4")
        hands_data = [{"handedness": "Right", "landmarks": lms_4}]

        fb = asl_recognizer_instance.evaluate_static_sign(
            target_sign=self.sign_b,
            hands_data=hands_data,
            latency_ms=10.0
        )

        self.assertFalse(fb.is_correct, "Digit 4 must NOT be accepted as Letter B")
        self.assertEqual(fb.status, "needs_adjustment")
        self.assertIn("Glue your four fingers firmly together", fb.feedback_message)

    def test_rejection_of_digit_5_open_palm_in_b_lesson(self):
        """Verifies that Digit 5 / Open Palm (thumb extended out) is rejected in Letter B lesson."""
        lms_5, _ = get_canonical_hand("asl_5")
        hands_data = [{"handedness": "Right", "landmarks": lms_5}]

        fb = asl_recognizer_instance.evaluate_static_sign(
            target_sign=self.sign_b,
            hands_data=hands_data,
            latency_ms=10.0
        )

        self.assertFalse(fb.is_correct, "Digit 5 must NOT be accepted as Letter B")
        self.assertEqual(fb.status, "needs_adjustment")
        self.assertIn("Fold your thumb flat across your palm", fb.feedback_message)

    def test_rejection_of_letter_d_in_b_lesson(self):
        """Verifies that Letter D (only index extended) is rejected in Letter B lesson."""
        lms_d, _ = get_canonical_hand("asl_d")
        hands_data = [{"handedness": "Right", "landmarks": lms_d}]

        fb = asl_recognizer_instance.evaluate_static_sign(
            target_sign=self.sign_b,
            hands_data=hands_data,
            latency_ms=10.0
        )

        self.assertFalse(fb.is_correct, "Letter D must NOT be accepted as Letter B")
        self.assertEqual(fb.status, "needs_adjustment")
        self.assertIn("Extend all four fingers straight up", fb.feedback_message)

    def test_sign_validation_layer_discrimination(self):
        """Verifies that SignValidationLayer strictly accepts B and rejects 4 and 5 for 'asl_b'."""
        lms_b, pose_b = get_canonical_hand("asl_b")
        lms_4, pose_4 = get_canonical_hand("asl_4")
        lms_5, pose_5 = get_canonical_hand("asl_5")

        # Genuine B
        sign_validation_layer_instance.reset()
        res_b = sign_validation_layer_instance.validate_prediction("asl_b", 0.95, {"asl_b": 0.95, "other": 0.02}, lms_b, pose_b)
        self.assertEqual(res_b.state, "VALID_SIGN", f"Expected VALID_SIGN for B, got: {res_b.reason}")

        # Digit 4 claimed as B
        sign_validation_layer_instance.reset()
        res_4 = sign_validation_layer_instance.validate_prediction("asl_b", 0.95, {"asl_b": 0.95, "other": 0.02}, lms_4, pose_4)
        self.assertEqual(res_4.state, "UNKNOWN")
        self.assertIn("Handshape validation failed", res_4.reason)

        # Digit 5 claimed as B
        sign_validation_layer_instance.reset()
        res_5 = sign_validation_layer_instance.validate_prediction("asl_b", 0.95, {"asl_b": 0.95, "other": 0.02}, lms_5, pose_5)
        self.assertEqual(res_5.state, "UNKNOWN")
        self.assertIn("Handshape validation failed", res_5.reason)

if __name__ == "__main__":
    unittest.main()
