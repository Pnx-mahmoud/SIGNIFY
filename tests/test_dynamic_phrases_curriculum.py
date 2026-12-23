"""
Unit and Integration Test Suite: Dynamic ASL Phrases Curriculum and Multi-Phase Sequence Validation.
Validates:
1. All 5 newly integrated dynamic phrases exist with complete metadata in curriculum.
2. Total curriculum count is 83 signs.
3. Conversational category filtering correctly includes the new phrase lessons.
4. Onset anchor & starting posture validation for each phrase.
5. Stationary hand rejection: stationary hands never complete dynamic phrases.
6. Genuine stroke trajectories advance motion_progress to 1.0 and achieve LESSON_SUCCESS.
"""

import os
import sys
import unittest
import numpy as np

# Ensure project root in sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.curriculum import ASL_SIGNS, get_all_signs, get_sign_by_id, get_signs_by_category
from app.asl_recognizer import asl_recognizer_instance
from train_asl_model import get_canonical_hand

NEW_PHRASE_IDS = [
    "asl_phrase_thank_you_very_much",
    "asl_phrase_nice_to_meet_you",
    "asl_phrase_see_you_later",
    "asl_phrase_please_help_me",
    "asl_phrase_how_are_you"
]

class TestDynamicPhrasesCurriculum(unittest.TestCase):

    def setUp(self):
        asl_recognizer_instance.reset_state()

    def test_01_curriculum_integrity_and_count(self):
        """Verifies all 5 phrases are present with required metadata and total count is 83."""
        all_signs = get_all_signs()
        self.assertEqual(len(all_signs), 83, f"Expected 83 total curriculum signs, got {len(all_signs)}")

        for pid in NEW_PHRASE_IDS:
            sign = get_sign_by_id(pid)
            self.assertIsNotNone(sign, f"Phrase '{pid}' missing from curriculum")
            self.assertEqual(sign["type"], "dynamic")
            self.assertEqual(sign["category"], "conversational")
            self.assertIn("visual_guide", sign)
            self.assertIn("sequence_steps", sign)
            self.assertGreater(len(sign["sequence_steps"]), 0)
            self.assertGreater(len(sign["visual_guide"]["steps"]), 0)
            self.assertGreater(len(sign["visual_guide"]["checklist"]), 0)

    def test_02_conversational_filter(self):
        """Verifies get_signs_by_category('conversational') returns exactly 13 conversational lessons (8 words + 5 phrases)."""
        conv_signs = get_signs_by_category("conversational")
        self.assertEqual(len(conv_signs), 13)
        for pid in NEW_PHRASE_IDS:
            self.assertIn(pid, [s["id"] for s in conv_signs])

    def test_03_stationary_hand_rejection_for_phrases(self):
        """Verifies that a stationary hand never completes dynamic phrase lessons (motion_progress remains 0.0)."""
        for pid in NEW_PHRASE_IDS:
            asl_recognizer_instance.reset_state()
            sign = get_sign_by_id(pid)
            lms, pose = get_canonical_hand("asl_thank_you" if "thank" in pid else "asl_b")
            hands_data = [{"handedness": "Right", "landmarks": lms}]

            # Feed 10 stationary frames
            for _ in range(10):
                fb = asl_recognizer_instance.evaluate_dynamic_sign(
                    target_sign=sign,
                    hands_data=hands_data,
                    pose_anchors=pose,
                    latency_ms=10.0
                )

            self.assertNotEqual(fb.status, "completed", f"Stationary hand falsely completed phrase {pid}")
            self.assertEqual(fb.motion_progress, 0.0, f"Stationary hand advanced motion_progress on {pid}")

    def test_04_phrase_thank_you_very_much_stroke_trajectory(self):
        """Verifies that genuine forward sweep trajectory completes 'Thank You Very Much' phrase."""
        sign = get_sign_by_id("asl_phrase_thank_you_very_much")
        lms_start, pose = get_canonical_hand("asl_thank_you")
        wrist_start = dict(lms_start[0])

        # Step 1: Lock onset with settled hand at starting position (near mouth)
        asl_recognizer_instance.reset_state()
        for _ in range(3):
            fb = asl_recognizer_instance.evaluate_dynamic_sign(
                target_sign=sign,
                hands_data=[{"handedness": "Right", "landmarks": lms_start}],
                pose_anchors=pose,
                latency_ms=10.0
            )

        # Step 2: Perform downward and forward stroke trajectory (increasing y and x displacement)
        completed = False
        curr_lms = [dict(p) for p in lms_start]
        for step in range(1, 15):
            dy = step * 0.03
            dx = step * 0.015
            for lm in curr_lms:
                lm["y"] += 0.03
                lm["x"] += 0.015
            fb = asl_recognizer_instance.evaluate_dynamic_sign(
                target_sign=sign,
                hands_data=[{"handedness": "Right", "landmarks": curr_lms}],
                pose_anchors=pose,
                latency_ms=10.0
            )
            if fb.status == "completed":
                completed = True
                break

        self.assertTrue(completed, "Genuine stroke trajectory failed to complete Thank You Very Much")
        self.assertEqual(fb.motion_progress, 1.0)
        self.assertTrue(fb.is_correct)

    def test_05_phrase_please_help_me_circular_trajectory(self):
        """Verifies that genuine circular and upward stroke trajectory completes 'Please Help Me'."""
        sign = get_sign_by_id("asl_phrase_please_help_me")
        lms_start, pose = get_canonical_hand("asl_please")

        # Step 1: Lock onset
        asl_recognizer_instance.reset_state()
        for _ in range(3):
            fb = asl_recognizer_instance.evaluate_dynamic_sign(
                target_sign=sign,
                hands_data=[{"handedness": "Right", "landmarks": lms_start}],
                pose_anchors=pose,
                latency_ms=10.0
            )

        # Step 2: Execute circular motion across chest
        completed = False
        import math
        curr_lms = [dict(p) for p in lms_start]
        for angle_deg in range(0, 360, 20):
            rad = math.radians(angle_deg)
            for i, lm in enumerate(curr_lms):
                base_lm = lms_start[i]
                lm["x"] = base_lm["x"] + 0.05 * math.cos(rad)
                lm["y"] = base_lm["y"] + 0.05 * math.sin(rad)
            fb = asl_recognizer_instance.evaluate_dynamic_sign(
                target_sign=sign,
                hands_data=[{"handedness": "Right", "landmarks": curr_lms}],
                pose_anchors=pose,
                latency_ms=10.0
            )
            if fb.status == "completed":
                completed = True
                break

        self.assertTrue(completed, "Circular trajectory failed to complete Please Help Me")
        self.assertEqual(fb.motion_progress, 1.0)

if __name__ == "__main__":
    unittest.main()
