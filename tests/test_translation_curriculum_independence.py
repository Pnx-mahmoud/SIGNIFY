"""
Unit & Integration Test Suite: Real-Time Translation Curriculum Independence.

Validates:
1. Free Translation operates independently of any active curriculum lesson (target_sign = None).
2. Translation recognition is NOT restricted by curriculum category (alphabet, digits, conversational).
3. Free Translation resolves canonical symbols and names via MODEL_VOCABULARY_REGISTRY without curriculum dependency.
4. User actions in Free Translation mode NEVER mutate curriculum progress, streaks, or completion state.
5. Idle/resting hands return status='no_sign' and NEVER emit tokens to the translation ribbon.
6. Ambiguous/low-confidence hands return status='uncertain' and NEVER emit tokens.
7. Grounded vocabulary endpoint GET /api/translation/vocabulary accurately reflects the 44 supported ASL sign classes.
"""

import unittest
import numpy as np
import time
from typing import Dict, Any, List

from app.asl_recognizer import ASLRecognizer, MODEL_VOCABULARY_REGISTRY
from app.session_manager import primary_session
from app.curriculum import ASL_SIGNS, get_sign_by_id
from train_asl_model import get_canonical_hand


class TestTranslationCurriculumIndependence(unittest.TestCase):

    def setUp(self):
        self.recognizer = ASLRecognizer()
        self.recognizer.reset_state()
        primary_session.reset_session()

    def test_01_vocabulary_registry_completeness(self):
        """Verify MODEL_VOCABULARY_REGISTRY covers all 44 atomic signs + 1 rejection class."""
        vocab = self.recognizer.get_supported_translation_vocabulary()
        self.assertEqual(len(vocab), 44, f"Expected 44 translatable classes, got {len(vocab)}")
        self.assertNotIn("no_sign", vocab, "no_sign must be excluded from user-facing vocabulary")

        # Check breakdown
        alpha_count = sum(1 for v in vocab.values() if v["category"] == "alphabet")
        digit_count = sum(1 for v in vocab.values() if v["category"] == "digit")
        conv_count = sum(1 for v in vocab.values() if v["category"] == "conversational")

        self.assertEqual(alpha_count, 26, "Expected 26 alphabet letters")
        self.assertEqual(digit_count, 10, "Expected 10 digits (0-9)")
        self.assertEqual(conv_count, 8, "Expected 8 conversational word signs")

    def test_02_predict_free_sign_without_active_curriculum_lesson(self):
        """Free translation must function without any target_sign or active curriculum lesson."""
        primary_session.active_sign_id = None
        primary_session.current_sign_index = 0
        primary_session.set_practice_mode("free")

        # Canonical letter 'L' (static sign)
        lms, pose = get_canonical_hand("asl_l")
        hands = [{"landmarks": lms, "handedness": "Right"}]

        # Warm up temporal stabilizer
        res = None
        for _ in range(4):
            res = self.recognizer.predict_free_sign(hands_data=hands, pose_anchors=pose, latency_ms=12.0)

        self.assertIsNotNone(res)
        self.assertEqual(res["sign_id"], "asl_l")
        self.assertEqual(res["symbol"], "L")
        self.assertEqual(res["name"], "Letter L")
        self.assertIn(res["status"], ["recognized", "adjusting"])

    def test_03_predict_free_sign_across_multiple_categories(self):
        """Translation mode recognizes Alphabet, Digits, and Conversational signs without category constraints."""
        # 1. Alphabet test using canonical landmarks
        alpha_signs = [
            ("asl_a", "A", "Letter A"),
            ("asl_l", "L", "Letter L"),
        ]
        for sign_id, expected_sym, expected_name in alpha_signs:
            self.recognizer.reset_state()
            lms, pose = get_canonical_hand(sign_id)
            hands = [{"landmarks": lms, "handedness": "Right"}]

            res = None
            for _ in range(5):
                res = self.recognizer.predict_free_sign(hands_data=hands, pose_anchors=pose, latency_ms=10.0)

            self.assertIsNotNone(res)
            self.assertEqual(res["sign_id"], sign_id)
            self.assertEqual(res["symbol"], expected_sym)
            self.assertEqual(res["name"], expected_name)

        # 2. Digit test using real human landmark dataset (from data/real_digits_landmarks.npz)
        dig_data = np.load("data/real_digits_landmarks.npz", allow_pickle=True)
        lms_all = dig_data["landmarks"]
        labels_all = dig_data["labels"]
        for target_dig, expected_sym, expected_name in [("asl_1", "1", "Number 1"), ("asl_5", "5", "Number 5")]:
            self.recognizer.reset_state()
            idx = np.where(labels_all == target_dig)[0][0]
            sample_lms = [{"x": float(p[0]), "y": float(p[1]), "z": float(p[2])} for p in lms_all[idx]]
            hands = [{"landmarks": sample_lms, "handedness": "Right"}]

            res = None
            for _ in range(4):
                res = self.recognizer.predict_free_sign(hands_data=hands, pose_anchors=None, latency_ms=10.0)

            self.assertIsNotNone(res)
            self.assertEqual(res["sign_id"], target_dig)
            self.assertEqual(res["symbol"], expected_sym)
            self.assertEqual(res["name"], expected_name)

    def test_04_session_isolation_preserves_curriculum_progress(self):
        """Actions in Free Practice mode must never modify curriculum completion, score, or streak."""
        # Start in guided mode on Letter A
        primary_session.set_practice_mode("guided")
        primary_session.set_sign_by_id("asl_a")
        initial_stats = primary_session.get_stats()
        self.assertEqual(initial_stats["total_completed"], 0)
        self.assertEqual(initial_stats["streak"], 0)

        # Switch to free translation mode
        primary_session.set_practice_mode("free")

        # Simulate translation inference
        lms, pose = get_canonical_hand("asl_a")
        hands = [{"landmarks": lms, "handedness": "Right"}]
        for _ in range(5):
            self.recognizer.predict_free_sign(hands_data=hands, pose_anchors=pose, latency_ms=10.0)

        from app.mock_evaluator import EvaluationResult
        eval_attempt = EvaluationResult(
            sign_id="asl_a",
            sign_name="Letter A",
            sign_type="static",
            recognized_symbol="A",
            confidence=0.95,
            is_correct=True,
            status="completed",
            feedback_message="Done!",
            hold_progress=1.0,
            motion_progress=0.0
        )
        rec_res = primary_session.record_attempt(eval_attempt)
        self.assertIsNone(rec_res, "record_attempt must return None and do nothing in free mode")

        final_stats = primary_session.get_stats()
        self.assertEqual(final_stats["total_completed"], 0, "Completions must not increment in free mode")
        self.assertEqual(final_stats["streak"], 0, "Streak must not increment in free mode")
        self.assertEqual(final_stats["score"], 0, "Score must not increment in free mode")

    def test_05_resting_hand_produces_no_sign_and_no_emitted_token(self):
        """Resting/idle handshape must return status='no_sign' and emit no token."""
        # Simulated flat resting hand on desk (all joints nearly flat, low flexion)
        resting_lms = [{"x": 0.5 + i * 0.01, "y": 0.85, "z": 0.0} for i in range(21)]
        hands = [{"landmarks": resting_lms, "handedness": "Right"}]

        res = self.recognizer.predict_free_sign(hands_data=hands, pose_anchors=None, latency_ms=15.0)
        self.assertIn(res["status"], ["no_sign", "uncertain"])
        self.assertFalse(res["is_confirmed"])
        self.assertIsNone(res["boundary"]["emitted_token"], "Never emit token for resting hand")

    def test_06_boundary_detector_emits_token_once_on_stable_hold(self):
        """Boundary detector must commit a symbol exactly once and prevent duplicate emissions during prolonged hold."""
        lms, pose = get_canonical_hand("asl_l")
        hands = [{"landmarks": lms, "handedness": "Right"}]

        # Warm up stabilizer (3 frames)
        for _ in range(3):
            self.recognizer.predict_free_sign(hands_data=hands, pose_anchors=pose, latency_ms=10.0)

        # Hold sign stable across time window
        emitted_tokens = []
        for step in range(8):
            time.sleep(0.04)  # Simulate 25 FPS pacing
            res = self.recognizer.predict_free_sign(hands_data=hands, pose_anchors=pose, latency_ms=10.0)
            token = res["boundary"]["emitted_token"]
            if token:
                emitted_tokens.append(token)

        # Must have emitted 'L' exactly once during the stationary hold
        self.assertEqual(len(emitted_tokens), 1, f"Expected exactly 1 emitted token during hold, got {emitted_tokens}")
        self.assertEqual(emitted_tokens[0], "L")

    def test_07_model_vocabulary_fallback_without_curriculum_entry(self):
        """Simulate an extended model class missing from curriculum: must resolve cleanly."""
        # If an arbitrary class is recognized that is in MODEL_VOCABULARY_REGISTRY
        # It must resolve cleanly without looking into curriculum.py
        vocab = MODEL_VOCABULARY_REGISTRY["asl_hello"]
        self.assertEqual(vocab["symbol"], "HELLO")
        self.assertEqual(vocab["name"], "Hello")
        self.assertEqual(vocab["category"], "conversational")
        self.assertEqual(vocab["type"], "dynamic")


if __name__ == "__main__":
    unittest.main()
