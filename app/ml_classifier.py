"""
Machine Learning Landmark Feature Extractor & Classifier for ASL.
Supports Dual-Model Architecture:
- Primary Production: Scratch-Trained Model v2 (106-dim invariant features, trained on real human dataset from scratch)
- Preserved Fallback: Original Pretrained Model v1 (106-dim baseline features)
"""

import os
import json
import numpy as np
from typing import Dict, Any, List, Optional, Tuple

FEATURE_DIM_V1 = 106
FEATURE_DIM_V2 = 106
FEATURE_DIM = 106

def _compute_angle_cos(p_a: np.ndarray, p_b: np.ndarray, p_c: np.ndarray) -> float:
    """Computes cosine of angle formed by triplet (p_a, p_b, p_c) at vertex p_b."""
    v1 = p_a - p_b
    v2 = p_c - p_b
    norm1 = np.linalg.norm(v1)
    norm2 = np.linalg.norm(v2)
    if norm1 < 1e-6 or norm2 < 1e-6:
        return 1.0
    cos_val = np.dot(v1, v2) / (norm1 * norm2)
    return float(np.clip(cos_val, -1.0, 1.0))

class LandmarkFeatureExtractor:
    """
    Normalizes 3D hand landmarks and body anchors to be invariant to:
    - Distance from camera (scale invariance)
    - Position in frame (translation invariance)
    - 3D hand size and user anatomical differences
    While preserving:
    - Finger curvature, spread, relative joint angles
    - Inter-fingertip proximity (crucial for pinched/touching signs like F, 6, 7, 8, 9, O)
    - Palm facing direction in 3D
    - Body-relative spatial position (e.g. at temple for 'Hello' vs chin for 'Thank You')
    """

    @staticmethod
    def extract_features(
        landmarks: List[Dict[str, float]],
        pose: Optional[Dict[str, Any]] = None,
        version: int = 1
    ) -> np.ndarray:
        """
        Extracts a comprehensive normalized 106-dimensional feature vector.
        """
        if not landmarks or len(landmarks) < 21:
            return np.zeros(FEATURE_DIM, dtype=np.float32)

        # 1. Convert to numpy array (21, 3)
        coords = np.array([[lm.get("x", 0.0), lm.get("y", 0.0), lm.get("z", 0.0)] for lm in landmarks], dtype=np.float32)

        # 2. Translation Invariance: Center wrist (index 0) at (0, 0, 0)
        wrist = coords[0].copy()
        coords_centered = coords - wrist

        # 3. Scale Invariance: Normalize by hand size (wrist to middle MCP index 9 distance)
        hand_scale = float(np.linalg.norm(coords_centered[9]))
        if hand_scale < 1e-4:
            hand_scale = 1.0
        coords_normalized = coords_centered / hand_scale

        # Feature block 1: 63 normalized coordinates
        coords_flat = coords_normalized.flatten()

        # Feature block 2: 14 3D Joint Flexion Angles
        angle_triplets = [
            (1, 2, 3), (2, 3, 4),
            (0, 5, 6), (5, 6, 7), (6, 7, 8),
            (0, 9, 10), (9, 10, 11), (10, 11, 12),
            (0, 13, 14), (13, 14, 15), (14, 15, 16),
            (0, 17, 18), (17, 18, 19), (18, 19, 20)
        ]
        joint_angles = np.array([
            _compute_angle_cos(coords_normalized[a], coords_normalized[b], coords_normalized[c])
            for a, b, c in angle_triplets
        ], dtype=np.float32)

        # Feature block 3: 10 Pairwise Fingertip Distances (normalized by palm scale)
        tip_pairs = [
            (4, 8), (4, 12), (4, 16), (4, 20),
            (8, 12), (8, 16), (8, 20),
            (12, 16), (12, 20),
            (16, 20)
        ]
        tip_distances = np.array([
            float(np.linalg.norm(coords_normalized[i] - coords_normalized[j]))
            for i, j in tip_pairs
        ], dtype=np.float32)

        # Feature block 4: 10 Fingertip-to-Wrist and Fingertip-to-MCP Distances
        tips = [4, 8, 12, 16, 20]
        mcps = [2, 5, 9, 13, 17]
        tip_to_wrist = [float(np.linalg.norm(coords_normalized[t])) for t in tips]
        tip_to_mcp = [float(np.linalg.norm(coords_normalized[t] - coords_normalized[m])) for t, m in zip(tips, mcps)]
        tip_palm_dists = np.array(tip_to_wrist + tip_to_mcp, dtype=np.float32)

        # Feature block 5: 3D Palm Normal Vector (facing orientation)
        v_index = coords_normalized[5]
        v_pinky = coords_normalized[17]
        palm_norm = np.cross(v_index, v_pinky)
        palm_norm_len = float(np.linalg.norm(palm_norm))
        if palm_norm_len > 1e-5:
            palm_normal = (palm_norm / palm_norm_len).astype(np.float32)
        else:
            palm_normal = np.array([0.0, 0.0, 1.0], dtype=np.float32)

        # Feature block 6: Spatial Body-Relative Anchors (6 features)
        spatial_features = np.zeros(6, dtype=np.float32)
        if pose:
            nose = pose.get("nose")
            l_sh = pose.get("left_shoulder")
            r_sh = pose.get("right_shoulder")

            if l_sh and r_sh:
                sh_dx = r_sh.get("x", 0) - l_sh.get("x", 0)
                sh_dy = r_sh.get("y", 0) - l_sh.get("y", 0)
                torso_scale = float(np.sqrt(sh_dx**2 + sh_dy**2))
                if torso_scale < 1e-3:
                    torso_scale = 1.0
            else:
                torso_scale = 1.0

            if nose:
                spatial_features[0] = (wrist[0] - nose.get("x", 0)) / torso_scale
                spatial_features[1] = (wrist[1] - nose.get("y", 0)) / torso_scale

            if l_sh:
                spatial_features[2] = (wrist[0] - l_sh.get("x", 0)) / torso_scale
                spatial_features[3] = (wrist[1] - l_sh.get("y", 0)) / torso_scale

            if r_sh:
                spatial_features[4] = (wrist[0] - r_sh.get("x", 0)) / torso_scale
                spatial_features[5] = (wrist[1] - r_sh.get("y", 0)) / torso_scale

        features = np.concatenate([
            coords_flat,       # 63
            joint_angles,      # 14
            tip_distances,     # 10
            tip_palm_dists,    # 10
            palm_normal,       # 3
            spatial_features   # 6
        ])
        return features.astype(np.float32)


class ASLMLClassifier:
    """
    High-performance Machine Learning classifier for ASL signs.
    Supports dynamic switching between Scratch-Trained Model v2 and Preserved Backup v1.
    """

    def __init__(self, model_path: Optional[str] = None):
        self.model = None
        self.classes: List[str] = []
        self.is_loaded: bool = False
        self.metadata: Dict[str, Any] = {}
        self.active_version: str = "v2_scratch"
        self.expected_dim: int = FEATURE_DIM

        models_dir = os.path.join(os.path.dirname(__file__), "models")
        self.v3_improved_path = os.path.join(models_dir, "asl_classifier_improved_v3.joblib")
        self.v2_scratch_path = os.path.join(models_dir, "asl_classifier_scratch_v2.joblib")
        self.v1_backup_path = os.path.join(models_dir, "backup_original_v1", "asl_classifier.joblib")
        self.legacy_default_path = os.path.join(models_dir, "asl_classifier.joblib")

        target_path = model_path
        if not target_path:
            if os.path.exists(self.v3_improved_path):
                target_path = self.v3_improved_path
                self.active_version = "v3_improved"
            elif os.path.exists(self.v2_scratch_path):
                target_path = self.v2_scratch_path
                self.active_version = "v2_scratch"
            elif os.path.exists(self.v1_backup_path):
                target_path = self.v1_backup_path
                self.active_version = "v1_backup"
            else:
                target_path = self.legacy_default_path
                self.active_version = "v1_backup"

        if os.path.exists(target_path):
            self.load(target_path)

    def load(self, model_path: str):
        try:
            import joblib
            data = joblib.load(model_path)
            if isinstance(data, dict):
                self.model = data.get("model")
                self.classes = data.get("classes", [])
                self.metadata = data.get("metadata", {})
            else:
                self.model = data
            self.is_loaded = True

            if hasattr(self.model, "n_features_in_"):
                self.expected_dim = int(self.model.n_features_in_)
            else:
                self.expected_dim = self.metadata.get("feature_dim", FEATURE_DIM)

            print(f"[ASLMLClassifier] Successfully loaded ML model ({self.active_version}) from {model_path} with {len(self.classes)} classes (dim={self.expected_dim}).")
        except Exception as e:
            print(f"[ASLMLClassifier] Warning: Could not load ML model: {e}")
            self.is_loaded = False

    def set_active_model(self, version: str) -> bool:
        """
        Safely toggles between 'v3_improved', 'v2_scratch', and 'v1_backup'.
        """
        if version in ("v3", "v3_improved", "improved"):
            target_path = self.v3_improved_path
            ver_name = "v3_improved"
        elif version in ("v2", "v2_scratch", "scratch"):
            target_path = self.v2_scratch_path
            ver_name = "v2_scratch"
        elif version in ("v1", "v1_backup", "backup", "original"):
            target_path = self.v1_backup_path if os.path.exists(self.v1_backup_path) else self.legacy_default_path
            ver_name = "v1_backup"
        else:
            return False

        if not os.path.exists(target_path):
            print(f"[ASLMLClassifier] Error: Target model file not found at {target_path}")
            return False

        self.active_version = ver_name
        self.load(target_path)
        return self.is_loaded

    def get_active_model_info(self) -> Dict[str, Any]:
        return {
            "active_version": self.active_version,
            "is_loaded": self.is_loaded,
            "classes_count": len(self.classes),
            "expected_dim": self.expected_dim,
            "metadata": self.metadata,
            "has_improved_v3": os.path.exists(self.v3_improved_path),
            "has_scratch_v2": os.path.exists(self.v2_scratch_path),
            "has_backup_v1": os.path.exists(self.v1_backup_path) or os.path.exists(self.legacy_default_path)
        }

    def predict(self, features: np.ndarray) -> Tuple[Optional[str], float, Dict[str, float]]:
        """
        Runs model inference with automatic feature dimension adaptation.
        """
        if not self.is_loaded or self.model is None:
            return None, 0.0, {}

        try:
            feat_len = len(features)
            if feat_len > self.expected_dim:
                adapted_features = features[:self.expected_dim]
            elif feat_len < self.expected_dim:
                padding = np.zeros(self.expected_dim - feat_len, dtype=np.float32)
                adapted_features = np.concatenate([features, padding])
            else:
                adapted_features = features

            X = adapted_features.reshape(1, -1)
            probs = self.model.predict_proba(X)[0]
            top_idx = int(np.argmax(probs))
            predicted_class = self.classes[top_idx]
            confidence = float(probs[top_idx])
            
            prob_dict = {self.classes[i]: float(probs[i]) for i in range(len(self.classes))}
            return predicted_class, confidence, prob_dict
        except Exception as e:
            return None, 0.0, {}

# Global singleton
ml_classifier_instance = ASLMLClassifier()
