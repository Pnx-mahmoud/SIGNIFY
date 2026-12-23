"""
Signify Dedicated SignValidationLayer (Stage 6).
Evaluates whether an MLP prediction represents a sufficiently valid sign
before allowing it to proceed toward temporal stabilization and text commitment.

States:
- VALID_SIGN: Sufficient multi-factor evidence exists to accept the prediction.
- NO_SIGN: The movement or posture represents an idle hand, transition, or non-sign gesture.
- UNKNOWN: Insufficient evidence, low confidence, or ambiguous prediction margin.
- PENDING: Dynamic movement stroke or temporal streak in progress; awaiting completion evidence.
"""

import time
import math
import numpy as np
from collections import deque
from typing import Dict, List, Tuple, Any, Optional
from pydantic import BaseModel

class ValidationResult(BaseModel):
    state: str  # "VALID_SIGN", "NO_SIGN", "UNKNOWN", "PENDING"
    sign_id: Optional[str] = None
    symbol: str = ""
    confidence: float = 0.0
    margin: float = 0.0
    reason: str = ""
    diagnostics: Dict[str, Any] = {}

class SignValidationConfig:
    """Configurable thresholds for sign validation."""
    def __init__(
        self,
        min_confidence: float = 0.65,
        min_margin: float = 0.15,
        min_temporal_frames_static: int = 2,
        min_temporal_frames_dynamic: int = 3,
        static_motion_ceiling: float = 0.12,  # Max allowed normalized velocity for static signs
        dynamic_motion_floor: float = 0.03,   # Min required normalized velocity for dynamic signs
        history_window_size: int = 15
    ):
        self.min_confidence = min_confidence
        self.min_margin = min_margin
        self.min_temporal_frames_static = min_temporal_frames_static
        self.min_temporal_frames_dynamic = min_temporal_frames_dynamic
        self.static_motion_ceiling = static_motion_ceiling
        self.dynamic_motion_floor = dynamic_motion_floor
        self.history_window_size = history_window_size

class SignValidationLayer:
    """
    Dedicated Multi-Factor Validation Component.
    Validates MLP predictions against biomechanical hand configuration,
    confidence margin, temporal stability, and dynamic kinematics.
    """

    DYNAMIC_SIGNS = {
        "asl_j", "asl_z", "asl_hello", "asl_goodbye",
        "asl_thank_you", "asl_please", "asl_sorry",
        "asl_yes", "asl_no", "asl_help"
    }

    def __init__(self, config: Optional[SignValidationConfig] = None):
        self.config = config or SignValidationConfig()
        self.prediction_history: deque = deque(maxlen=self.config.history_window_size)
        self.trajectory_history: deque = deque(maxlen=self.config.history_window_size)
        self.last_committed_sign: Optional[str] = None
        self.last_committed_time: float = 0.0

    def reset(self):
        """Resets temporal tracking buffers."""
        self.prediction_history.clear()
        self.trajectory_history.clear()

    @staticmethod
    def _dist3(a: Dict[str, float], b: Dict[str, float]) -> float:
        return math.sqrt(
            (a.get("x", 0.0) - b.get("x", 0.0))**2 +
            (a.get("y", 0.0) - b.get("y", 0.0))**2 +
            (a.get("z", 0.0) - b.get("z", 0.0))**2
        )

    @staticmethod
    def _compute_palm_scale(landmarks: List[Dict[str, float]]) -> float:
        if not landmarks or len(landmarks) < 21:
            return 1.0
        p0 = landmarks[0]
        p9 = landmarks[9]
        dx = p9.get("x", 0.0) - p0.get("x", 0.0)
        dy = p9.get("y", 0.0) - p0.get("y", 0.0)
        scale = math.hypot(dx, dy)
        return max(1e-3, scale)

    @staticmethod
    def _extract_finger_extension(landmarks: List[Dict[str, float]], palm_scale: float) -> Dict[str, bool]:
        """
        Determines whether each finger is extended using 3D span-to-segment flexion ratios,
        which are invariant to camera tilt, wrist translation, and hand orientation.
        """
        if not landmarks or len(landmarks) < 21:
            return {"thumb": False, "index": False, "middle": False, "ring": False, "pinky": False}

        def dist3(a: Dict[str, float], b: Dict[str, float]) -> float:
            return math.sqrt(
                (a.get("x", 0.0) - b.get("x", 0.0))**2 +
                (a.get("y", 0.0) - b.get("y", 0.0))**2 +
                (a.get("z", 0.0) - b.get("z", 0.0))**2
            )

        finger_indices = {
            "index": (8, 6, 5),
            "middle": (12, 10, 9),
            "ring": (16, 14, 13),
            "pinky": (20, 18, 17)
        }

        ext = {}
        for fname, (tip_i, pip_i, mcp_i) in finger_indices.items():
            seg = dist3(landmarks[tip_i], landmarks[pip_i]) + dist3(landmarks[pip_i], landmarks[mcp_i])
            span = dist3(landmarks[tip_i], landmarks[mcp_i])
            ratio = span / max(1e-4, seg)
            ext[fname] = bool(ratio > 0.75)

        # Thumb extension: tip-to-index-mcp separation relative to palm scale
        d_thumb_idx_mcp = dist3(landmarks[4], landmarks[5])
        ext["thumb"] = bool(d_thumb_idx_mcp > 0.55 * palm_scale)

        return ext

    def _validate_hand_configuration(
        self,
        sign_id: str,
        landmarks: List[Dict[str, float]],
        palm_scale: float
    ) -> Tuple[bool, str]:
        """
        Validates anatomical plausibility of the handshape for the predicted sign.
        Returns (is_valid, failure_reason).
        """
        if not landmarks or len(landmarks) < 21:
            return False, "Insufficient landmarks"

        ext = self._extract_finger_extension(landmarks, palm_scale)

        # 1. Closed fist signs (A, S, T, E, M, N)
        if sign_id in ("asl_a", "asl_s", "asl_t", "asl_e", "asl_m", "asl_n"):
            if ext["index"] or ext["middle"] or ext["ring"] or ext["pinky"]:
                return False, f"Hand configuration invalid: Fingers extended for closed fist sign '{sign_id}'"
            return True, "Valid fist configuration"

        # 2. Single upright finger (1, D)
        if sign_id in ("asl_1", "asl_d"):
            if not ext["index"]:
                return False, f"Index finger must be extended for sign '{sign_id}'"
            if ext["middle"] or ext["ring"] or ext["pinky"]:
                return False, f"Non-index fingers must be curled for sign '{sign_id}'"
            return True, "Valid single-finger extension"

        # 3. Two upright fingers (2, V, U, R, K)
        if sign_id in ("asl_2", "asl_v", "asl_u", "asl_r", "asl_k"):
            if not ext["index"] or not ext["middle"]:
                return False, f"Index and Middle fingers must be extended for sign '{sign_id}'"
            if ext["ring"] or ext["pinky"]:
                return False, f"Ring and Pinky fingers must be curled for sign '{sign_id}'"
            return True, "Valid two-finger extension"

        # 4. Three fingers (3, W)
        if sign_id == "asl_3":
            if not (ext["thumb"] and ext["index"] and ext["middle"]):
                return False, "Thumb, Index, and Middle must be extended for ASL digit 3"
            return True, "Valid 3 configuration"
        if sign_id == "asl_w":
            if not (ext["index"] and ext["middle"] and ext["ring"]):
                return False, "Index, Middle, and Ring must be extended for letter W"
            return True, "Valid W configuration"

        # 5. Letter B (All 4 fingers extended upright together, thumb tucked across palm)
        if sign_id == "asl_b":
            if not (ext["index"] and ext["middle"] and ext["ring"] and ext["pinky"]):
                return False, "All 4 fingers must be extended upright for letter B"
            d_thumb_pnk = self._dist3(landmarks[4], landmarks[17]) / palm_scale
            if d_thumb_pnk > 1.10:
                return False, "Thumb must be folded across palm for letter B, not sticking out"
            d_idx_pnk = self._dist3(landmarks[8], landmarks[20]) / palm_scale
            if d_idx_pnk > 1.30:
                return False, "Fingers must be held firmly together for letter B (not spread apart like 4)"
            return True, "Valid B configuration"

        # 5b. Digit 4 (Four fingers extended upright and spread apart, thumb tucked)
        if sign_id == "asl_4":
            if not (ext["index"] and ext["middle"] and ext["ring"] and ext["pinky"]):
                return False, "All 4 fingers must be extended for digit 4"
            d_idx_pnk = self._dist3(landmarks[8], landmarks[20]) / palm_scale
            if d_idx_pnk < 1.00:
                return False, "Fingers must be spread apart for digit 4"
            return True, "Valid 4 configuration"

        # 6. Five fingers / Open palm (5, Hello, Goodbye)
        if sign_id in ("asl_5", "asl_hello", "asl_goodbye"):
            if not (ext["index"] and ext["middle"] and ext["ring"] and ext["pinky"]):
                return False, f"Open palm required for sign '{sign_id}'"
            return True, "Valid open palm configuration"

        # 7. Pinky extended (I, J, Y)
        if sign_id in ("asl_i", "asl_j"):
            if not ext["pinky"]:
                return False, f"Pinky must be extended for sign '{sign_id}'"
            if ext["index"] or ext["middle"] or ext["ring"]:
                return False, f"Index, Middle, Ring must be curled for sign '{sign_id}'"
            return True, "Valid pinky sign"
        if sign_id == "asl_y":
            if not (ext["thumb"] and ext["pinky"]):
                return False, "Thumb and Pinky must be extended for letter Y"
            return True, "Valid Y configuration"

        # 8. L sign
        if sign_id == "asl_l":
            if not (ext["thumb"] and ext["index"]):
                return False, "Thumb and Index must form L shape for letter L"
            if ext["middle"] or ext["ring"] or ext["pinky"]:
                return False, "Middle, Ring, Pinky must be curled for letter L"
            return True, "Valid L configuration"

        # 9. Pinch / Touch digits (6, 7, 8, 9, F, O)
        if sign_id in ("asl_6", "asl_7", "asl_8", "asl_9", "asl_f", "asl_o"):
            # Check proximity of thumb tip (4) to finger tips
            t_tip = landmarks[4]
            d_i = math.hypot(t_tip.get("x", 0.0) - landmarks[8].get("x", 0.0), t_tip.get("y", 0.0) - landmarks[8].get("y", 0.0))
            d_m = math.hypot(t_tip.get("x", 0.0) - landmarks[12].get("x", 0.0), t_tip.get("y", 0.0) - landmarks[12].get("y", 0.0))
            d_r = math.hypot(t_tip.get("x", 0.0) - landmarks[16].get("x", 0.0), t_tip.get("y", 0.0) - landmarks[16].get("y", 0.0))
            d_p = math.hypot(t_tip.get("x", 0.0) - landmarks[20].get("x", 0.0), t_tip.get("y", 0.0) - landmarks[20].get("y", 0.0))

            if sign_id in ("asl_9", "asl_f", "asl_o") and d_i > 0.50 * palm_scale:
                return False, "Thumb and Index tips must be pinched for 9/F/O"
            if sign_id == "asl_8" and d_m > 0.50 * palm_scale:
                return False, "Thumb and Middle tips must touch for digit 8"
            if sign_id == "asl_7" and d_r > 0.50 * palm_scale:
                return False, "Thumb and Ring tips must touch for digit 7"
            if sign_id == "asl_6" and d_p > 0.50 * palm_scale:
                return False, "Thumb and Pinky tips must touch for digit 6"
            return True, "Valid pinch configuration"

        # Default fallback for signs without dedicated anatomical constraint
        return True, "Default anatomical clearance"

    def _validate_dynamic_movement(
        self,
        sign_id: str,
        landmarks: List[Dict[str, float]],
        palm_scale: float
    ) -> Tuple[bool, str]:
        """
        Validates kinematic movement pattern for dynamic signs.
        Checks recent trajectory history for characteristic displacements.
        """
        if len(self.trajectory_history) < 2:
            return False, "Awaiting trajectory progression (insufficient frames)"

        recent_coords = [h["landmarks"] for h in self.trajectory_history]
        wrist_pts = [lms[0] for lms in recent_coords]

        # Calculate total trajectory displacement
        net_dx = (wrist_pts[-1].get("x", 0.0) - wrist_pts[0].get("x", 0.0)) / palm_scale
        net_dy = (wrist_pts[-1].get("y", 0.0) - wrist_pts[0].get("y", 0.0)) / palm_scale

        # Calculate cumulative path length across active moving joints (max displacement across all 21 joints)
        path_len = 0.0
        for i in range(1, len(recent_coords)):
            cur_lms = recent_coords[i]
            prev_lms = recent_coords[i-1]
            max_joint_disp = max(
                math.hypot(p1.get("x", 0.0) - p2.get("x", 0.0), p1.get("y", 0.0) - p2.get("y", 0.0))
                for p1, p2 in zip(cur_lms, prev_lms)
            ) / palm_scale
            path_len += max_joint_disp

        if path_len < self.config.dynamic_motion_floor:
            return False, f"Hand is stationary; dynamic sign '{sign_id}' requires movement"

        # Specific trajectory validations
        if sign_id == "asl_hello":
            if abs(net_dx) < 0.06 and path_len < 0.12:
                return False, "Hello requires outward salute trajectory"
            return True, "Valid Hello salute trajectory"

        if sign_id == "asl_goodbye":
            dx_steps = [wrist_pts[i].get("x", 0.0) - wrist_pts[i-1].get("x", 0.0) for i in range(1, len(wrist_pts))]
            reversals = sum(1 for i in range(1, len(dx_steps)) if dx_steps[i] * dx_steps[i-1] < 0)
            if reversals < 1 and path_len < 0.15:
                return False, "Goodbye requires waving motion"
            return True, "Valid wave trajectory"

        if sign_id == "asl_thank_you":
            if abs(net_dx) < 0.04 and net_dy < 0.04 and path_len < 0.12:
                return False, "Thank You requires outward/downward movement from chin"
            return True, "Valid Thank You trajectory"

        if sign_id == "asl_j":
            pinky_pts = [lms[20] for lms in recent_coords]
            p_dy = (pinky_pts[-1].get("y", 0.0) - pinky_pts[0].get("y", 0.0)) / palm_scale
            if abs(p_dy) < 0.04 and path_len < 0.10:
                return False, "J requires downward curved scoop motion"
            return True, "Valid J trajectory"

        if sign_id == "asl_z":
            if path_len < 0.12:
                return False, "Z requires zig-zag index trace"
            return True, "Valid Z trajectory"

        return True, "Generic dynamic motion detected"

    def validate_prediction(
        self,
        predicted_class: Optional[str],
        confidence: float,
        prob_dict: Dict[str, float],
        landmarks: Optional[List[Dict[str, float]]],
        pose: Optional[Dict[str, Any]] = None,
        now: Optional[float] = None
    ) -> ValidationResult:
        """
        Main validation entrypoint. Evaluates the MLP prediction against:
        1. NO_SIGN class check
        2. Prediction confidence floor
        3. Top-2 class probability margin
        4. Hand configuration validity
        5. Static vs Dynamic motion validity
        6. Temporal streak consistency
        """
        t = now if now is not None else time.time()

        # Handle missing hand landmarks
        if not landmarks or len(landmarks) < 21:
            self.reset()
            return ValidationResult(
                state="UNKNOWN",
                sign_id=None,
                symbol="",
                confidence=0.0,
                margin=0.0,
                reason="No hand detected or incomplete landmarks",
                diagnostics={"has_hand": False}
            )

        palm_scale = self._compute_palm_scale(landmarks)

        # Update trajectory history
        self.trajectory_history.append({
            "timestamp": t,
            "landmarks": landmarks,
            "palm_scale": palm_scale
        })

        # Calculate prediction margin (top1 - top2)
        if prob_dict and len(prob_dict) >= 2:
            sorted_probs = sorted(prob_dict.values(), reverse=True)
            margin = float(sorted_probs[0] - sorted_probs[1])
            sorted_classes = sorted(prob_dict.items(), key=lambda x: x[1], reverse=True)
            top_candidates = [(k, round(v, 3)) for k, v in sorted_classes[:3]]
        else:
            margin = confidence
            top_candidates = [(predicted_class, round(confidence, 3))] if predicted_class else []

        diagnostics = {
            "predicted_class": predicted_class,
            "raw_confidence": round(confidence, 3),
            "margin": round(margin, 3),
            "top_candidates": top_candidates,
            "palm_scale": round(palm_scale, 4)
        }

        # 1. Dedicated NO_SIGN class rejection
        if predicted_class == "no_sign":
            self.prediction_history.append((predicted_class, confidence, t))
            return ValidationResult(
                state="NO_SIGN",
                sign_id="no_sign",
                symbol="",
                confidence=confidence,
                margin=margin,
                reason="MLP recognized natural non-sign posture, transition, or resting hand",
                diagnostics=diagnostics
            )

        if not predicted_class:
            return ValidationResult(
                state="UNKNOWN",
                sign_id=None,
                symbol="",
                confidence=0.0,
                margin=0.0,
                reason="No candidate class predicted",
                diagnostics=diagnostics
            )

        symbol = predicted_class.replace("asl_", "").upper()

        # 2. Prediction Confidence Threshold
        if confidence < self.config.min_confidence:
            return ValidationResult(
                state="UNKNOWN",
                sign_id=predicted_class,
                symbol=symbol,
                confidence=confidence,
                margin=margin,
                reason=f"Prediction confidence {confidence:.2f} is below threshold {self.config.min_confidence:.2f}",
                diagnostics=diagnostics
            )

        # 3. Prediction Margin Threshold (reject ambiguous confusable pairs)
        if margin < self.config.min_margin:
            return ValidationResult(
                state="UNKNOWN",
                sign_id=predicted_class,
                symbol=symbol,
                confidence=confidence,
                margin=margin,
                reason=f"Ambiguous prediction: margin {margin:.2f} between top candidates is below {self.config.min_margin:.2f}",
                diagnostics=diagnostics
            )

        # 4. Biomechanical Hand Configuration Check
        config_ok, config_reason = self._validate_hand_configuration(predicted_class, landmarks, palm_scale)
        if not config_ok:
            return ValidationResult(
                state="UNKNOWN",
                sign_id=predicted_class,
                symbol=symbol,
                confidence=confidence,
                margin=margin,
                reason=f"Handshape validation failed: {config_reason}",
                diagnostics=diagnostics
            )

        is_dynamic = predicted_class in self.DYNAMIC_SIGNS

        # 5. Dynamic vs Static Kinematic Validation
        if is_dynamic:
            dyn_ok, dyn_reason = self._validate_dynamic_movement(predicted_class, landmarks, palm_scale)
            if not dyn_ok:
                return ValidationResult(
                    state="PENDING",
                    sign_id=predicted_class,
                    symbol=symbol,
                    confidence=confidence,
                    margin=margin,
                    reason=dyn_reason,
                    diagnostics=diagnostics
                )

        # 6. Temporal Consistency
        self.prediction_history.append((predicted_class, confidence, t))
        recent_matches = [p for p in self.prediction_history if p[0] == predicted_class]
        
        # Calibrated temporal threshold: high-confidence, high-margin static predictions validate immediately,
        # while borderline or dynamic predictions require multi-frame accumulation
        if not is_dynamic and confidence >= 0.80 and margin >= 0.20:
            min_frames = 1
        elif is_dynamic:
            min_frames = self.config.min_temporal_frames_dynamic
        else:
            min_frames = self.config.min_temporal_frames_static

        if len(recent_matches) < min_frames:
            return ValidationResult(
                state="PENDING",
                sign_id=predicted_class,
                symbol=symbol,
                confidence=confidence,
                margin=margin,
                reason=f"Accumulating temporal evidence ({len(recent_matches)}/{min_frames} frames)",
                diagnostics=diagnostics
            )

        # All criteria satisfied -> VALID_SIGN
        return ValidationResult(
            state="VALID_SIGN",
            sign_id=predicted_class,
            symbol=symbol,
            confidence=confidence,
            margin=margin,
            reason="All validation criteria satisfied (confidence, margin, anatomy, kinematics, stability)",
            diagnostics=diagnostics
        )

# Global singleton instance
sign_validation_layer_instance = SignValidationLayer()
