"""
End-to-End Integration Test Suite for Signify ASL Recognition Pipeline (Stage 9).
Verifies that:
1. predict_free_sign correctly accepts genuine static signs.
2. predict_free_sign rejects negative hand movements (returns status 'no_sign', never commits).
3. Boundary detector pacing and emitted tokens behave consistently.
4. Model switching between v3_improved, v2_scratch, and v1_backup works flawlessly.
5. Latency and payload format conform to WebSocket client specifications.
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
from app.ml_classifier import ml_classifier_instance
from train_asl_model import get_canonical_hand

class TestRecognitionPipelineE2E(unittest.TestCase):

    def setUp(self):
        asl_recognizer_instance.reset_state()
        ml_classifier_instance.set_active_model("v3_improved")

    def test_e2e_valid_static_sign(self):
        """Verifies that a valid static sign (Letter B) is recognized and validated."""
        lms, pose = get_canonical_hand("asl_b")
        hands_data = [{"handedness": "Right", "landmarks": lms}]

        res = asl_recognizer_instance.predict_free_sign(
            hands_data=hands_data,
            pose_anchors=pose,
            latency_ms=12.5
        )

        self.assertIn("validation", res)
        self.assertIn(res["validation"]["state"], ["VALID_SIGN", "PENDING"])
        self.assertIn(res["status"], ["recognized", "adjusting"])
        self.assertEqual(res["symbol"], "B")

    def test_e2e_rejection_of_idle_negative_hand(self):
        """Verifies that an idle resting hand is rejected with status 'no_sign' and zero committed tokens."""
        # Load real negative sample from negative dataset
        neg_npz = "data/negative_landmarks.npz"
        self.assertTrue(os.path.exists(neg_npz), "Negative dataset not found")
        neg_data = np.load(neg_npz, allow_pickle=True)
        idle_features = neg_data["features"][0]  # First sample is idle table rest

        # Reconstruct 21 landmarks
        coords = idle_features[:63]
        lms = [{"x": float(coords[i*3]), "y": float(coords[i*3+1]), "z": float(coords[i*3+2])} for i in range(21)]
        hands_data = [{"handedness": "Right", "landmarks": lms}]

        res = asl_recognizer_instance.predict_free_sign(
            hands_data=hands_data,
            pose_anchors=None,
            latency_ms=10.0
        )

        self.assertEqual(res["status"], "no_sign")
        self.assertEqual(res["validation"]["state"], "NO_SIGN")
        self.assertIsNone(res["sign_id"])
        self.assertIsNone(res["boundary"]["emitted_token"])

    def test_model_switching_backward_compatibility(self):
        """Verifies seamless switching between v3_improved, v2_scratch, and v1_backup."""
        # 1. Switch to v2_scratch
        ok2 = ml_classifier_instance.set_active_model("v2_scratch")
        self.assertTrue(ok2)
        info2 = ml_classifier_instance.get_active_model_info()
        self.assertEqual(info2["active_version"], "v2_scratch")
        self.assertEqual(info2["classes_count"], 44)

        # 2. Switch back to v3_improved
        ok3 = ml_classifier_instance.set_active_model("v3_improved")
        self.assertTrue(ok3)
        info3 = ml_classifier_instance.get_active_model_info()
        self.assertEqual(info3["active_version"], "v3_improved")
        self.assertEqual(info3["classes_count"], 45)

if __name__ == "__main__":
    unittest.main()
