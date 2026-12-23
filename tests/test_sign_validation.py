"""
Comprehensive Unit and Integration Test Suite for Signify SignValidationLayer (Stage 9).
Uses Python's standard unittest framework.
"""

import os
import sys
import math
import unittest
import numpy as np

# Ensure project root in sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.sign_validation_layer import SignValidationLayer, SignValidationConfig, ValidationResult
from app.ml_classifier import LandmarkFeatureExtractor
from train_asl_model import get_canonical_hand
from scripts.train_improved_mlp import get_dynamic_phases

class TestSignValidationLayer(unittest.TestCase):

    def setUp(self):
        self.validator = SignValidationLayer(config=SignValidationConfig(
            min_confidence=0.65,
            min_margin=0.15,
            min_temporal_frames_static=2,
            min_temporal_frames_dynamic=3
        ))

    def test_missing_or_invalid_landmarks(self):
        """Verifies that empty, None, or <21 landmarks return UNKNOWN cleanly."""
        res1 = self.validator.validate_prediction("asl_a", 0.95, {"asl_a": 0.95}, None)
        self.assertEqual(res1.state, "UNKNOWN")
        self.assertIsNone(res1.sign_id)
        self.assertIn("No hand detected", res1.reason)

        res2 = self.validator.validate_prediction("asl_b", 0.95, {"asl_b": 0.95}, [{"x": 0.5, "y": 0.5}] * 10)
        self.assertEqual(res2.state, "UNKNOWN")
        self.assertIn("incomplete landmarks", res2.reason)

    def test_no_sign_class_rejection(self):
        """Verifies that predicted class 'no_sign' triggers immediate NO_SIGN rejection."""
        lms, _ = get_canonical_hand("asl_a")
        res = self.validator.validate_prediction("no_sign", 0.92, {"no_sign": 0.92, "asl_a": 0.05}, lms)
        self.assertEqual(res.state, "NO_SIGN")
        self.assertEqual(res.sign_id, "no_sign")
        self.assertIn("non-sign posture", res.reason)

    def test_low_confidence_rejection(self):
        """Verifies that predictions with confidence below threshold are marked UNKNOWN."""
        lms, _ = get_canonical_hand("asl_a")
        res = self.validator.validate_prediction("asl_a", 0.55, {"asl_a": 0.55, "asl_s": 0.40}, lms)
        self.assertEqual(res.state, "UNKNOWN")
        self.assertIn("below threshold", res.reason)

    def test_ambiguous_prediction_margin_rejection(self):
        """Verifies that predictions with narrow margin between top-2 classes are marked UNKNOWN."""
        lms, _ = get_canonical_hand("asl_a")
        # Confidence is high (0.80), but second candidate is 0.72 (margin = 0.08 < 0.15)
        res = self.validator.validate_prediction("asl_a", 0.80, {"asl_a": 0.80, "asl_s": 0.72}, lms)
        self.assertEqual(res.state, "UNKNOWN")
        self.assertIn("Ambiguous prediction", res.reason)

    def test_anatomical_hand_configuration_check(self):
        """Verifies that physically incompatible handshapes are rejected."""
        # Feed an open palm (asl_5) but predict a closed fist (asl_a)
        open_lms, _ = get_canonical_hand("asl_5")
        res = self.validator.validate_prediction("asl_a", 0.95, {"asl_a": 0.95, "asl_5": 0.02}, open_lms)
        self.assertEqual(res.state, "UNKNOWN")
        self.assertIn("Handshape validation failed", res.reason)

    def test_correct_static_sign_validation(self):
        """Verifies that valid static signs (e.g. A, B, 1, 5, L) validate to VALID_SIGN."""
        for sign_id in ["asl_a", "asl_b", "asl_1", "asl_5", "asl_l"]:
            self.validator.reset()
            lms, pose = get_canonical_hand(sign_id)
            # High confidence, high margin
            res = self.validator.validate_prediction(sign_id, 0.95, {sign_id: 0.95, "other": 0.02}, lms, pose=pose)
            self.assertEqual(res.state, "VALID_SIGN", f"Failed for {sign_id}: {res.reason}")
            self.assertEqual(res.sign_id, sign_id)

    def test_dynamic_sign_requires_movement(self):
        """Verifies that stationary hands claiming a dynamic sign are held in PENDING until motion occurs."""
        self.validator.reset()
        phases = get_dynamic_phases("asl_hello")
        stationary_lms, pose = phases[0]

        res = self.validator.validate_prediction("asl_hello", 0.95, {"asl_hello": 0.95, "other": 0.02}, stationary_lms, pose=pose)
        self.assertEqual(res.state, "PENDING")
        self.assertTrue("insufficient frames" in res.reason or "requires movement" in res.reason)

    def test_dynamic_sign_movement_trajectory_success(self):
        """Verifies that genuine dynamic movement trajectory validates to VALID_SIGN."""
        self.validator.reset()
        phases = get_dynamic_phases("asl_hello")
        c_start = np.array([[lm['x'], lm['y'], lm.get('z',0.0)] for lm in phases[0][0]], dtype=np.float32)
        c_end = np.array([[lm['x'], lm['y'], lm.get('z',0.0)] for lm in phases[-1][0]], dtype=np.float32)
        pose = phases[0][1]

        confirmed = False
        for step in range(6):
            alpha = step / 5.0
            c_interp = (1.0 - alpha) * c_start + alpha * c_end
            lms = [{'x': float(p[0]), 'y': float(p[1]), 'z': float(p[2])} for p in c_interp]
            res = self.validator.validate_prediction("asl_hello", 0.95, {"asl_hello": 0.95, "other": 0.02}, lms, pose=pose)
            if res.state == "VALID_SIGN":
                confirmed = True
                break
        self.assertTrue(confirmed, "Dynamic Hello trajectory failed to confirm")

    def test_intentional_repeated_letters_boundary_detector(self):
        """Verifies that repeated letters (e.g. 'LL') work via restrike and do not chat while held stationary."""
        from app.asl_recognizer import SignBoundaryDetector
        detector = SignBoundaryDetector(commit_hold_ms=200.0, velocity_threshold=0.20)
        lms, _ = get_canonical_hand("asl_l")

        # Frame 1: Hold starts
        r1 = detector.update(symbol="L", confidence=0.95, landmarks=lms, now=1.00)
        self.assertEqual(r1["state"], "ONSET")
        self.assertIsNone(r1["emitted_token"])

        # Frame 2: Hold reaches 250ms -> Commits token exactly ONCE
        r2 = detector.update(symbol="L", confidence=0.95, landmarks=lms, now=1.25)
        self.assertEqual(r2["state"], "COMMITTED")
        self.assertEqual(r2["emitted_token"], "L")

        # Frame 3: Continued holding without moving -> Locks into HOLDING_COMMITTED without repeating
        r3 = detector.update(symbol="L", confidence=0.95, landmarks=lms, now=1.50)
        self.assertEqual(r3["state"], "HOLDING_COMMITTED")
        self.assertIsNone(r3["emitted_token"])

        # Frame 4: Intentional release (hand moves/lifts)
        moved_lms = [{"x": p["x"] + 0.15, "y": p["y"] + 0.15, "z": p.get("z",0.0)} for p in lms]
        r4 = detector.update(symbol="L", confidence=0.95, landmarks=moved_lms, now=1.70)
        self.assertEqual(r4["state"], "RELEASE")

        # Frame 5: Restrike L and hold -> Commits SECOND 'L' token
        r5 = detector.update(symbol="L", confidence=0.95, landmarks=moved_lms, now=2.10)
        r6 = detector.update(symbol="L", confidence=0.95, landmarks=moved_lms, now=2.35)
        self.assertEqual(r6["state"], "COMMITTED")
        self.assertEqual(r6["emitted_token"], "L")

if __name__ == "__main__":
    unittest.main()
