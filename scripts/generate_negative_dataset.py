"""
Negative Example Dataset Generator for Signify ASL Recognition (Stage 5).
Generates realistic, biomechanically grounded negative samples across 4 key categories:
1. Natural Hand Movements (ordinary conversational gestures, pointing, casual waving)
2. Incomplete Signs (partial fist, drooping fingers, ambiguous pinches)
3. Inter-Sign Transitions (interpolated trajectories between distinct canonical signs)
4. Idle Positions (relaxed hand on table, hand resting on chin/face, arm hanging)

Reuses LandmarkFeatureExtractor from app.ml_classifier to guarantee 100%
feature compatibility with the 106-dimensional MLP input space.
"""

import os
import sys
import time
import math
import numpy as np
from typing import Dict, List, Tuple, Any

# Ensure project root is in path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.ml_classifier import LandmarkFeatureExtractor, FEATURE_DIM
from train_asl_model import get_canonical_hand, MODEL_CLASSES
from scripts.train_asl_scratch_v2 import apply_3d_transform

OUTPUT_PATH = "data/negative_landmarks.npz"

def _make_hand_dict(coords: np.ndarray) -> List[Dict[str, float]]:
    return [{"x": float(p[0]), "y": float(p[1]), "z": float(p[2])} for p in coords]

def generate_idle_positions(count: int = 400) -> List[np.ndarray]:
    """Generates idle and resting hand landmark configurations."""
    samples = []
    
    # Base 1: Relaxed hand on desk / lap (semi-curled fingers, planar tilt)
    base_relaxed = np.array([
        [0.50, 0.75, 0.00],  # 0 wrist
        [0.47, 0.72, 0.01],  # 1 thumb cmc
        [0.45, 0.69, 0.02],  # 2 thumb mcp
        [0.44, 0.67, 0.03],  # 3 thumb ip
        [0.43, 0.66, 0.04],  # 4 thumb tip
        [0.48, 0.66, 0.00],  # 5 index mcp
        [0.48, 0.62, 0.02],  # 6 index pip
        [0.48, 0.59, 0.04],  # 7 index dip
        [0.49, 0.58, 0.06],  # 8 index tip
        [0.50, 0.65, -0.01], # 9 middle mcp
        [0.50, 0.61, 0.01],  # 10 middle pip
        [0.50, 0.58, 0.03],  # 11 middle dip
        [0.51, 0.57, 0.05],  # 12 middle tip
        [0.52, 0.66, -0.01], # 13 ring mcp
        [0.52, 0.62, 0.01],  # 14 ring pip
        [0.53, 0.59, 0.03],  # 15 ring dip
        [0.53, 0.58, 0.05],  # 16 ring tip
        [0.54, 0.67, -0.01], # 17 pinky mcp
        [0.55, 0.64, 0.01],  # 18 pinky pip
        [0.55, 0.62, 0.02],  # 19 pinky dip
        [0.56, 0.61, 0.04]   # 20 pinky tip
    ], dtype=np.float32)

    # Base 2: Loose hanging hand (gravity pulls wrist down, fingers dangling loosely)
    base_hanging = base_relaxed.copy()
    base_hanging[:, 1] += 0.15
    base_hanging[5:, 1] += 0.05

    # Base 3: Chin / jaw support rest (wrist near bottom, fingers curved near face)
    base_chin_rest = base_relaxed.copy()
    base_chin_rest[:, 1] -= 0.35
    base_chin_rest[4, 1] -= 0.05

    bases = [base_relaxed, base_hanging, base_chin_rest]

    for _ in range(count):
        base = bases[np.random.randint(len(bases))]
        lms_dict = _make_hand_dict(base)
        aug = apply_3d_transform(
            lms_dict,
            angle_yaw=np.random.uniform(-0.35, 0.35),
            angle_pitch=np.random.uniform(-0.30, 0.30),
            angle_roll=np.random.uniform(-0.35, 0.35),
            scale=np.random.uniform(0.85, 1.15),
            trans_x=np.random.uniform(-0.08, 0.08),
            trans_y=np.random.uniform(-0.08, 0.08),
            noise_std=np.random.uniform(0.005, 0.012)
        )
        feat = LandmarkFeatureExtractor.extract_features(aug)
        samples.append(feat)

    return samples

def generate_natural_movements(count: int = 400) -> List[np.ndarray]:
    """Generates casual gestures: pointing at screen, casual wave, cup holding."""
    samples = []

    # Pointing forward gesture (index extended, thumb out, others loosely half-curled)
    base_point = np.array([
        [0.50, 0.70, 0.00],
        [0.47, 0.66, 0.02], [0.44, 0.63, 0.03], [0.42, 0.61, 0.04], [0.40, 0.60, 0.05],
        [0.48, 0.62, 0.01], [0.47, 0.52, -0.05], [0.46, 0.44, -0.10], [0.45, 0.36, -0.15], # Index reaching deep into z
        [0.51, 0.63, 0.00], [0.52, 0.66, 0.02], [0.52, 0.69, 0.03], [0.52, 0.71, 0.04],
        [0.53, 0.64, -0.01], [0.54, 0.67, 0.01], [0.54, 0.70, 0.02], [0.54, 0.72, 0.03],
        [0.55, 0.65, -0.01], [0.56, 0.68, 0.01], [0.56, 0.70, 0.02], [0.56, 0.72, 0.03]
    ], dtype=np.float32)

    # Cup / bottle holding cylinder grip
    base_grip = np.array([
        [0.50, 0.70, 0.00],
        [0.44, 0.67, 0.02], [0.40, 0.63, 0.04], [0.38, 0.58, 0.05], [0.37, 0.54, 0.05],
        [0.47, 0.61, 0.00], [0.46, 0.56, 0.03], [0.47, 0.52, 0.05], [0.49, 0.50, 0.06],
        [0.50, 0.61, 0.00], [0.50, 0.55, 0.03], [0.51, 0.51, 0.05], [0.53, 0.49, 0.06],
        [0.53, 0.62, 0.00], [0.54, 0.57, 0.03], [0.55, 0.53, 0.05], [0.56, 0.51, 0.06],
        [0.56, 0.64, 0.00], [0.57, 0.60, 0.02], [0.58, 0.56, 0.04], [0.59, 0.54, 0.05]
    ], dtype=np.float32)

    bases = [base_point, base_grip]

    for _ in range(count):
        base = bases[np.random.randint(len(bases))]
        lms_dict = _make_hand_dict(base)
        aug = apply_3d_transform(
            lms_dict,
            angle_yaw=np.random.uniform(-0.25, 0.25),
            angle_pitch=np.random.uniform(-0.25, 0.25),
            angle_roll=np.random.uniform(-0.25, 0.25),
            scale=np.random.uniform(0.88, 1.12),
            noise_std=np.random.uniform(0.004, 0.010)
        )
        feat = LandmarkFeatureExtractor.extract_features(aug)
        samples.append(feat)

    return samples

def generate_incomplete_signs(count: int = 500) -> List[np.ndarray]:
    """Generates half-formed or degraded sign configurations (e.g. drooping fingers, unformed fist)."""
    samples = []
    sample_sign_ids = ["asl_a", "asl_b", "asl_c", "asl_l", "asl_y", "asl_5", "asl_1", "asl_w"]

    for _ in range(count):
        sign_id = sample_sign_ids[np.random.randint(len(sample_sign_ids))]
        can_lms, _ = get_canonical_hand(sign_id)
        coords = np.array([[lm["x"], lm["y"], lm.get("z", 0.0)] for lm in can_lms], dtype=np.float32)

        # Deform the sign: randomly pull fingertips 30-60% toward the palm center or droop them
        palm_center = coords[9].copy()
        for tip in [4, 8, 12, 16, 20]:
            if np.random.rand() > 0.3:
                # Interpolate tip towards palm center or randomly droop down
                droop = np.array([np.random.uniform(-0.04, 0.04), np.random.uniform(0.06, 0.12), 0.0], dtype=np.float32)
                coords[tip] = coords[tip] * 0.5 + palm_center * 0.5 + droop

        lms_dict = _make_hand_dict(coords)
        aug = apply_3d_transform(
            lms_dict,
            angle_yaw=np.random.uniform(-0.20, 0.20),
            angle_pitch=np.random.uniform(-0.20, 0.20),
            angle_roll=np.random.uniform(-0.20, 0.20),
            scale=np.random.uniform(0.90, 1.10),
            noise_std=np.random.uniform(0.006, 0.012)
        )
        feat = LandmarkFeatureExtractor.extract_features(aug)
        samples.append(feat)

    return samples

def generate_inter_sign_transitions(count: int = 600) -> List[np.ndarray]:
    """
    Generates transitional frames by linearly interpolating between two distinct signs.
    Samples intermediate ratios (alpha between 0.25 and 0.75) where hand is in transit.
    """
    samples = []
    sign_pool = list(MODEL_CLASSES)

    for _ in range(count):
        # Pick two distinct signs
        s1, s2 = np.random.choice(sign_pool, size=2, replace=False)
        lms1, p1 = get_canonical_hand(s1)
        lms2, p2 = get_canonical_hand(s2)

        c1 = np.array([[lm["x"], lm["y"], lm.get("z", 0.0)] for lm in lms1], dtype=np.float32)
        c2 = np.array([[lm["x"], lm["y"], lm.get("z", 0.0)] for lm in lms2], dtype=np.float32)

        # Intermediate interpolation parameter (strictly in transit, 0.25 to 0.75)
        alpha = np.random.uniform(0.25, 0.75)
        c_trans = (1.0 - alpha) * c1 + alpha * c2

        # Add natural transitional turbulence
        noise = np.random.normal(0, 0.012, c_trans.shape).astype(np.float32)
        c_trans += noise

        lms_dict = _make_hand_dict(c_trans)
        aug = apply_3d_transform(
            lms_dict,
            angle_yaw=np.random.uniform(-0.20, 0.20),
            angle_pitch=np.random.uniform(-0.20, 0.20),
            angle_roll=np.random.uniform(-0.20, 0.20),
            scale=np.random.uniform(0.90, 1.10),
            noise_std=0.005
        )

        # Interpolate pose anchors if available
        aug_pose = None
        if p1 and p2:
            aug_pose = {}
            for k in p1:
                if k in p2 and isinstance(p1[k], dict) and "x" in p1[k]:
                    aug_pose[k] = {
                        "x": (1.0 - alpha) * p1[k]["x"] + alpha * p2[k]["x"],
                        "y": (1.0 - alpha) * p1[k]["y"] + alpha * p2[k]["y"],
                        "z": (1.0 - alpha) * p1[k].get("z", 0.0) + alpha * p2[k].get("z", 0.0)
                    }

        feat = LandmarkFeatureExtractor.extract_features(aug, pose=aug_pose)
        samples.append(feat)

    return samples

def main():
    print("Generating comprehensive Negative Dataset (NO_SIGN handling - Stage 5)...")
    t0 = time.time()

    idle = generate_idle_positions(count=450)
    natural = generate_natural_movements(count=450)
    incomplete = generate_incomplete_signs(count=500)
    transitions = generate_inter_sign_transitions(count=600)

    all_negatives = idle + natural + incomplete + transitions
    X_neg = np.array(all_negatives, dtype=np.float32)
    y_neg = np.array(["no_sign"] * len(all_negatives))

    print(f"Generated {len(all_negatives)} negative samples:")
    print(f"  - Idle & Resting positions: {len(idle)}")
    print(f"  - Natural movements & pointing: {len(natural)}")
    print(f"  - Incomplete & deformed signs: {len(incomplete)}")
    print(f"  - Inter-sign transitions: {len(transitions)}")
    print(f"Feature matrix shape: {X_neg.shape}")

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    np.savez_compressed(
        OUTPUT_PATH,
        features=X_neg,
        labels=y_neg,
        subcategories=np.array(
            ["idle"] * len(idle) +
            ["natural"] * len(natural) +
            ["incomplete"] * len(incomplete) +
            ["transition"] * len(transitions)
        )
    )

    elapsed = time.time() - t0
    print(f"Successfully saved negative dataset to {OUTPUT_PATH} in {elapsed:.2f}s!")

if __name__ == "__main__":
    main()
