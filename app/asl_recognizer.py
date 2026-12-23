"""
ASL Recognition Engine for Smart Learning Platform.
Evaluates both Static ASL Signs (Alphabet & Digits) via geometric finger rules and hold stability,
and Dynamic ASL Gestures via body-relative trajectory tracking.
"""

import time
import math
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from collections import deque
from pydantic import BaseModel
from app.ml_classifier import LandmarkFeatureExtractor, ml_classifier_instance
from app.sign_validation_layer import sign_validation_layer_instance, ValidationResult

class RecognitionFeedback(BaseModel):
    sign_id: str
    sign_name: str
    sign_type: str
    recognized_symbol: str
    confidence: float
    is_correct: bool
    status: str      # 'waiting_for_hand', 'holding', 'needs_adjustment', 'motion_in_progress', 'completed'
    feedback_message: str
    hold_progress: float = 0.0
    motion_progress: float = 0.0
    latency_ms: float = 0.0
    recognition_response_ms: Optional[float] = None
    landmarks: Optional[List[Dict[str, float]]] = None
    ml_confidence: float = 0.0
    ml_predicted_sign: Optional[str] = None

def dist_3d(p1: Dict[str, float], p2: Dict[str, float]) -> float:
    return math.sqrt((p1["x"] - p2["x"])**2 + (p1["y"] - p2["y"])**2 + (p1["z"] - p2["z"])**2)

def dist_2d(p1: Dict[str, float], p2: Dict[str, float]) -> float:
    return math.hypot(p1["x"] - p2["x"], p1["y"] - p2["y"])

class TemporalSignStabilizer:
    """
    Sliding window temporal filter that enforces stability across consecutive video frames.
    Filters out transient noise, camera flicker, and ambiguous finger motions.
    """
    def __init__(self, window_size: int = 5, min_hits: int = 3, min_confirmed_conf: float = 0.80):
        self.window_size = window_size
        self.min_hits = min_hits
        self.min_confirmed_conf = min_confirmed_conf
        self.history: deque = deque(maxlen=window_size)

    def add_prediction(self, sign_id: Optional[str], confidence: float, symbol: str) -> Dict[str, Any]:
        self.history.append((sign_id, confidence, symbol, time.time()))
        if not sign_id:
            return {"status": "adjusting", "sign_id": None, "confidence": 0.0, "symbol": "", "is_confirmed": False}

        matching = [item for item in self.history if item[0] == sign_id]
        hit_count = len(matching)
        avg_conf = sum(item[1] for item in matching) / max(1, hit_count)

        # High stability and confidence -> recognized / confirmed (fast 1-frame confirm when >= 0.85 post-validation)
        if (hit_count >= self.min_hits and avg_conf >= self.min_confirmed_conf) or (hit_count >= 2 and avg_conf >= 0.82) or (avg_conf >= 0.85):
            return {
                "status": "recognized",
                "sign_id": sign_id,
                "confidence": round(avg_conf, 2),
                "symbol": symbol,
                "is_confirmed": True,
                "streak": hit_count
            }
        elif hit_count >= 2 and avg_conf >= 0.65:
            return {
                "status": "uncertain",
                "sign_id": sign_id,
                "confidence": round(avg_conf, 2),
                "symbol": symbol,
                "is_confirmed": False,
                "streak": hit_count
            }
        else:
            return {
                "status": "adjusting",
                "sign_id": sign_id,
                "confidence": round(avg_conf, 2),
                "symbol": symbol,
                "is_confirmed": False,
                "streak": hit_count
            }

    def reset(self):
        self.history.clear()


class SignBoundaryDetector:
    """
    Kinematic & Temporal Sign Boundary Detection State Machine.
    Differentiates between:
    1. Active Transitions (hand moving between signs: velocity spike)
    2. Stable Holds (hand held stationary in a candidate sign: velocity low)
    3. Single Commitments (emitting token exactly once upon reaching stability)
    4. Prolonged Holds (preventing repeat emissions solely due to elapsed timer)
    5. Intentional Repetitions (e.g., double 'L' via physical release/restrike)
    """
    def __init__(
        self,
        transition_delay_ms: float = 1000.0,
        commit_hold_ms: float = 120.0,
        velocity_threshold: float = 0.20,
        restrike_velocity_threshold: float = 0.16
    ):
        self.transition_delay_ms = transition_delay_ms
        self.commit_hold_ms = commit_hold_ms
        self.velocity_threshold = velocity_threshold
        self.restrike_velocity_threshold = restrike_velocity_threshold
        
        self.current_state: str = "IDLE"  # "IDLE", "ONSET", "STABLE_HOLD", "COMMITTED", "HOLDING_COMMITTED", "RELEASE"
        self.candidate_symbol: Optional[str] = None
        self.committed_symbol: Optional[str] = None
        self.onset_timestamp: float = 0.0
        self.stable_since: float = 0.0
        self.last_commit_timestamp: float = 0.0
        self.release_detected: bool = False
        self.last_landmarks: Optional[List[Dict[str, float]]] = None
        self.last_velocity: float = 0.0

    def compute_velocity(self, landmarks: Optional[List[Dict[str, float]]]) -> float:
        if not landmarks or not self.last_landmarks or len(landmarks) < 21 or len(self.last_landmarks) < 21:
            return 0.0
        p0 = landmarks[0]
        p9 = landmarks[9]
        palm_scale = max(1e-3, math.hypot(p9.get("x", 0.0) - p0.get("x", 0.0), p9.get("y", 0.0) - p0.get("y", 0.0)))
        diffs = [
            math.hypot(p1.get("x", 0.0) - p2.get("x", 0.0), p1.get("y", 0.0) - p2.get("y", 0.0)) / palm_scale
            for p1, p2 in zip(landmarks, self.last_landmarks)
        ]
        return sum(diffs) / len(diffs)

    def set_transition_delay(self, delay_ms: float):
        self.transition_delay_ms = max(400.0, min(3000.0, float(delay_ms)))

    def update(
        self,
        symbol: Optional[str],
        confidence: float,
        landmarks: Optional[List[Dict[str, float]]],
        now: Optional[float] = None,
        is_dynamic: bool = False
    ) -> Dict[str, Any]:
        t = now if now is not None else time.time()
        vel = self.compute_velocity(landmarks)
        self.last_velocity = vel

        emitted_token: Optional[str] = None
        is_holding_committed = False

        # No hand or low confidence: marks release
        if not symbol or confidence < 0.65 or not landmarks:
            if self.committed_symbol is not None:
                self.release_detected = True
                self.current_state = "RELEASE"
            else:
                self.current_state = "IDLE"
            self.candidate_symbol = None
            self.last_landmarks = landmarks
            return {
                "state": self.current_state,
                "emitted_token": None,
                "is_holding_committed": False,
                "velocity": round(vel, 4),
                "committed_symbol": self.committed_symbol
            }

        # Dynamic signs already passed multi-frame kinematic validation; commit immediately on first new confirmation
        if is_dynamic:
            if self.committed_symbol == symbol and not self.release_detected:
                self.current_state = "HOLDING_COMMITTED"
                is_holding_committed = True
            else:
                self.committed_symbol = symbol
                self.last_commit_timestamp = t
                self.release_detected = False
                self.current_state = "COMMITTED"
                emitted_token = symbol
            self.last_landmarks = landmarks
            return {
                "state": self.current_state,
                "emitted_token": emitted_token,
                "is_holding_committed": is_holding_committed,
                "velocity": round(vel, 4),
                "committed_symbol": self.committed_symbol
            }

        # Hand is moving (kinematic velocity above transition threshold)
        if vel > self.velocity_threshold:
            if self.committed_symbol is not None:
                self.release_detected = True
            self.current_state = "RELEASE"
            self.candidate_symbol = None
            self.stable_since = t
            self.last_landmarks = landmarks
            return {
                "state": "RELEASE",
                "emitted_token": None,
                "is_holding_committed": False,
                "velocity": round(vel, 4),
                "committed_symbol": self.committed_symbol
            }

        # Hand is stationary (velocity below threshold)
        if symbol != self.candidate_symbol:
            # Candidate changed
            self.candidate_symbol = symbol
            self.onset_timestamp = t
            self.stable_since = t
            self.current_state = "ONSET"
            if self.committed_symbol != symbol:
                self.release_detected = True
        else:
            # Same candidate held stationary
            hold_dur_ms = (t - self.stable_since) * 1000.0

            # Case A: Already committed this symbol, user continues holding it without release
            if self.committed_symbol == symbol and not self.release_detected:
                self.current_state = "HOLDING_COMMITTED"
                is_holding_committed = True
                emitted_token = None # NEVER repeat token while holding!

            # Case B: Candidate held for at least commit_hold_ms (or user performed intentional restrike)
            elif hold_dur_ms >= self.commit_hold_ms:
                time_since_last_commit_ms = (t - self.last_commit_timestamp) * 1000.0
                same_symbol_cooldown_ok = (self.committed_symbol != symbol) or (time_since_last_commit_ms >= (self.transition_delay_ms * 0.4))
                if self.last_commit_timestamp == 0.0 or same_symbol_cooldown_ok:
                    self.committed_symbol = symbol
                    self.last_commit_timestamp = t
                    self.release_detected = False
                    self.current_state = "COMMITTED"
                    emitted_token = symbol  # Emit token ONCE!
                else:
                    self.current_state = "STABLE_HOLD"
            else:
                self.current_state = "STABLE_HOLD"

        self.last_landmarks = landmarks
        return {
            "state": self.current_state,
            "emitted_token": emitted_token,
            "is_holding_committed": is_holding_committed,
            "velocity": round(vel, 4),
            "committed_symbol": self.committed_symbol
        }

    def reset(self):
        self.current_state = "IDLE"
        self.candidate_symbol = None
        self.committed_symbol = None
        self.onset_timestamp = 0.0
        self.stable_since = 0.0
        self.last_commit_timestamp = 0.0
        self.release_detected = False
        self.last_landmarks = None
        self.last_velocity = 0.0


# ==============================================================================
# Standalone Model Vocabulary Registry
# Decouples Real-Time Translation from curriculum lookups and guarantees consistent
# symbol and name resolution for all 45 classes recognized by the champion MLP classifier.
# ==============================================================================
MODEL_VOCABULARY_REGISTRY: Dict[str, Dict[str, Any]] = {
    # 26 Complete ASL Alphabet Letters
    "asl_a": {"symbol": "A", "name": "Letter A", "category": "alphabet", "type": "static"},
    "asl_b": {"symbol": "B", "name": "Letter B", "category": "alphabet", "type": "static"},
    "asl_c": {"symbol": "C", "name": "Letter C", "category": "alphabet", "type": "static"},
    "asl_d": {"symbol": "D", "name": "Letter D", "category": "alphabet", "type": "static"},
    "asl_e": {"symbol": "E", "name": "Letter E", "category": "alphabet", "type": "static"},
    "asl_f": {"symbol": "F", "name": "Letter F", "category": "alphabet", "type": "static"},
    "asl_g": {"symbol": "G", "name": "Letter G", "category": "alphabet", "type": "static"},
    "asl_h": {"symbol": "H", "name": "Letter H", "category": "alphabet", "type": "static"},
    "asl_i": {"symbol": "I", "name": "Letter I", "category": "alphabet", "type": "static"},
    "asl_j": {"symbol": "J", "name": "Letter J", "category": "alphabet", "type": "dynamic"},
    "asl_k": {"symbol": "K", "name": "Letter K", "category": "alphabet", "type": "static"},
    "asl_l": {"symbol": "L", "name": "Letter L", "category": "alphabet", "type": "static"},
    "asl_m": {"symbol": "M", "name": "Letter M", "category": "alphabet", "type": "static"},
    "asl_n": {"symbol": "N", "name": "Letter N", "category": "alphabet", "type": "static"},
    "asl_o": {"symbol": "O", "name": "Letter O", "category": "alphabet", "type": "static"},
    "asl_p": {"symbol": "P", "name": "Letter P", "category": "alphabet", "type": "static"},
    "asl_q": {"symbol": "Q", "name": "Letter Q", "category": "alphabet", "type": "static"},
    "asl_r": {"symbol": "R", "name": "Letter R", "category": "alphabet", "type": "static"},
    "asl_s": {"symbol": "S", "name": "Letter S", "category": "alphabet", "type": "static"},
    "asl_t": {"symbol": "T", "name": "Letter T", "category": "alphabet", "type": "static"},
    "asl_u": {"symbol": "U", "name": "Letter U", "category": "alphabet", "type": "static"},
    "asl_v": {"symbol": "V", "name": "Letter V", "category": "alphabet", "type": "static"},
    "asl_w": {"symbol": "W", "name": "Letter W", "category": "alphabet", "type": "static"},
    "asl_x": {"symbol": "X", "name": "Letter X", "category": "alphabet", "type": "static"},
    "asl_y": {"symbol": "Y", "name": "Letter Y", "category": "alphabet", "type": "static"},
    "asl_z": {"symbol": "Z", "name": "Letter Z", "category": "alphabet", "type": "dynamic"},
    # 10 Numerical Digits
    "asl_0": {"symbol": "0", "name": "Number 0", "category": "digit", "type": "static"},
    "asl_1": {"symbol": "1", "name": "Number 1", "category": "digit", "type": "static"},
    "asl_2": {"symbol": "2", "name": "Number 2", "category": "digit", "type": "static"},
    "asl_3": {"symbol": "3", "name": "Number 3", "category": "digit", "type": "static"},
    "asl_4": {"symbol": "4", "name": "Number 4", "category": "digit", "type": "static"},
    "asl_5": {"symbol": "5", "name": "Number 5", "category": "digit", "type": "static"},
    "asl_6": {"symbol": "6", "name": "Number 6", "category": "digit", "type": "static"},
    "asl_7": {"symbol": "7", "name": "Number 7", "category": "digit", "type": "static"},
    "asl_8": {"symbol": "8", "name": "Number 8", "category": "digit", "type": "static"},
    "asl_9": {"symbol": "9", "name": "Number 9", "category": "digit", "type": "static"},
    # 8 Conversational Word Signs (Dynamic)
    "asl_hello": {"symbol": "HELLO", "name": "Hello", "category": "conversational", "type": "dynamic"},
    "asl_goodbye": {"symbol": "BYE", "name": "Goodbye", "category": "conversational", "type": "dynamic"},
    "asl_thank_you": {"symbol": "THANK YOU", "name": "Thank You", "category": "conversational", "type": "dynamic"},
    "asl_please": {"symbol": "PLEASE", "name": "Please", "category": "conversational", "type": "dynamic"},
    "asl_sorry": {"symbol": "SORRY", "name": "Sorry", "category": "conversational", "type": "dynamic"},
    "asl_yes": {"symbol": "YES", "name": "Yes", "category": "conversational", "type": "dynamic"},
    "asl_no": {"symbol": "NO", "name": "No", "category": "conversational", "type": "dynamic"},
    "asl_help": {"symbol": "HELP", "name": "Help", "category": "conversational", "type": "dynamic"},
    # 1 Negative Rejection Class
    "no_sign": {"symbol": "", "name": "No Sign / Idle Hand", "category": "negative", "type": "rejection"},
}


class ASLRecognizer:
    def __init__(self):
        # Trajectory buffer: stores (timestamp, hand_center, dominant_pose_relative)
        self.trajectory_buffer: deque = deque(maxlen=60)  # ~2 seconds @ 30 FPS
        self.active_hold_sign: Optional[str] = None
        self.active_hold_start: Optional[float] = None
        self.active_motion_sign: Optional[str] = None
        self.active_motion_start: Optional[float] = None
        self.completed_signs_cooldown: Dict[str, float] = {}
        self.last_hand_center: Optional[Tuple[float, float]] = None
        self.temporal_stabilizer: TemporalSignStabilizer = TemporalSignStabilizer(window_size=5, min_hits=3, min_confirmed_conf=0.80)
        self.boundary_detector: SignBoundaryDetector = SignBoundaryDetector(transition_delay_ms=1000.0, commit_hold_ms=120.0)

        # Decoupled 6-state dynamic recognition lifecycle:
        # "IDLE" -> "HAND_DETECTED" -> "SIGN_ONSET" -> "SIGN_IN_PROGRESS" -> "MOVEMENT_VALIDATED" -> "SIGN_COMPLETED"
        self.dynamic_state: str = "IDLE"
        self.onset_point: Optional[Dict[str, float]] = None
        self.onset_timestamp: Optional[float] = None
        self.onset_settled_frames: int = 0
        self.last_frame_wrist: Optional[Dict[str, float]] = None
        self.stroke_trajectory: List[Tuple[float, Dict[str, float]]] = []
        self.stroke_path_length: float = 0.0

    def select_stable_hand(self, hands_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Selects the most stable/active hand across frames to prevent skeleton jumping
        when two hands are detected in view.
        """
        if not hands_data:
            return {}
        if len(hands_data) == 1:
            hand = hands_data[0]
            if hand.get("landmarks"):
                self.last_hand_center = (hand["landmarks"][0]["x"], hand["landmarks"][0]["y"])
            return hand

        # If we previously tracked a hand position, pick the one closest to it
        if self.last_hand_center is not None:
            cx, cy = self.last_hand_center
            best_hand = hands_data[0]
            best_dist = float("inf")
            for h in hands_data:
                lms = h.get("landmarks")
                if lms and len(lms) > 0:
                    d = math.hypot(lms[0]["x"] - cx, lms[0]["y"] - cy)
                    if d < best_dist:
                        best_dist = d
                        best_hand = h
            if best_hand.get("landmarks"):
                self.last_hand_center = (best_hand["landmarks"][0]["x"], best_hand["landmarks"][0]["y"])
            return best_hand

        # Fallback: prefer Right hand if present, else first
        for h in hands_data:
            if h.get("handedness") == "Right":
                if h.get("landmarks"):
                    self.last_hand_center = (h["landmarks"][0]["x"], h["landmarks"][0]["y"])
                return h

        best_hand = hands_data[0]
        if best_hand.get("landmarks"):
            self.last_hand_center = (best_hand["landmarks"][0]["x"], best_hand["landmarks"][0]["y"])
        return best_hand

    def analyze_finger_states(self, lm: List[Dict[str, float]]) -> Dict[str, Any]:
        """
        Determines the state of each finger: extended, curled, or intermediate.
        lm contains 21 normalized landmarks.
        """
        wrist = lm[0]
        palm_scale = max(0.01, dist_2d(wrist, lm[9]))  # Wrist to middle MCP

        # Fingers: (tip, pip, mcp)
        finger_indices = {
            "index": (8, 6, 5),
            "middle": (12, 10, 9),
            "ring": (16, 14, 13),
            "pinky": (20, 18, 17)
        }

        states = {}
        for fname, (tip, pip, mcp) in finger_indices.items():
            d_tip = dist_2d(lm[tip], wrist)
            d_pip = dist_2d(lm[pip], wrist)
            d_mcp = dist_2d(lm[mcp], wrist)

            # 3D triangle joint extension ratio (foreshortening & camera tilt invariant)
            seg_len = dist_3d(lm[tip], lm[pip]) + dist_3d(lm[pip], lm[mcp])
            span_len = dist_3d(lm[tip], lm[mcp])
            flexion_ratio = span_len / max(1e-4, seg_len)

            # Extended if 3D finger is straight (ratio > 0.75) OR 2D distance is clearly extended
            is_extended = (flexion_ratio > 0.75) or (d_tip > 1.10 * d_mcp)
            is_curled = (flexion_ratio < 0.65) or (d_tip < d_pip and flexion_ratio < 0.72)

            states[fname] = {
                "extended": is_extended,
                "curled": is_curled,
                "flexion_ratio": round(flexion_ratio, 3),
                "tip": lm[tip],
                "pip": lm[pip],
                "mcp": lm[mcp]
            }

        # Thumb analysis (lm 4 is tip, 3 is IP, 2 is MCP, 1 is CMC)
        thumb_tip = lm[4]
        thumb_ip = lm[3]
        thumb_mcp = lm[2]
        d_thumb_tip_wrist = dist_2d(thumb_tip, wrist)
        d_thumb_mcp_wrist = dist_2d(thumb_mcp, wrist)

        # Distance to index MCP and Pinky MCP
        d_thumb_index_mcp = dist_2d(thumb_tip, lm[5])
        d_thumb_pinky_mcp = dist_2d(thumb_tip, lm[17])

        thumb_extended_out = d_thumb_index_mcp > 0.60 * palm_scale and d_thumb_tip_wrist > d_thumb_mcp_wrist
        thumb_upright = (thumb_tip["y"] < thumb_ip["y"]) and (d_thumb_index_mcp < 0.65 * palm_scale)
        thumb_folded_palm = d_thumb_index_mcp < 0.45 * palm_scale and d_thumb_pinky_mcp < 0.9 * palm_scale

        states["thumb"] = {
            "extended_out": thumb_extended_out,
            "upright": thumb_upright,
            "folded_palm": thumb_folded_palm,
            "tip": thumb_tip,
            "mcp": thumb_mcp
        }
        states["palm_scale"] = palm_scale
        return states

    def evaluate_static_sign(
        self,
        target_sign: Dict[str, Any],
        hands_data: List[Dict[str, Any]],
        latency_ms: float
    ) -> RecognitionFeedback:
        """
        Evaluates a static sign against live hand landmarks.
        """
        sign_id = target_sign["id"]
        sign_name = target_sign["name"]
        target_hold_sec = min(float(target_sign.get("target_hold_sec", 0.25)), 0.25)

        if not hands_data or len(hands_data) == 0:
            self.active_hold_start = None
            self.active_hold_sign = None
            self.last_hand_center = None
            return RecognitionFeedback(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="static",
                recognized_symbol="None",
                confidence=0.0,
                is_correct=False,
                status="waiting_for_hand",
                feedback_message="Show your hand clearly in camera view.",
                hold_progress=0.0,
                latency_ms=latency_ms
            )

        # Select stable hand (prevents hand-jumping flicker)
        hand = self.select_stable_hand(hands_data)
        lm = hand.get("landmarks", [])
        if not lm or len(lm) < 21:
            return RecognitionFeedback(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="static",
                recognized_symbol="None",
                confidence=0.0,
                is_correct=False,
                status="waiting_for_hand",
                feedback_message="Keep hand steady inside camera view.",
                hold_progress=0.0,
                latency_ms=latency_ms
            )
        f_states = self.analyze_finger_states(lm)
        scale = f_states["palm_scale"]

        # Run Deep MLP Neural Network Inference
        features = LandmarkFeatureExtractor.extract_features(lm, pose=None, version=2)
        ml_pred, ml_conf, _ = ml_classifier_instance.predict(features)

        is_match = False
        confidence = 0.5
        recognized_symbol = "?"
        advice = target_sign.get("tips", "")

        # If Neural Network directly recognizes the sign
        if ml_pred == sign_id and ml_conf >= 0.70:
            is_match = True
            confidence = max(confidence, ml_conf)
            recognized_symbol = target_sign.get("symbol", "?")

        idx_ext = f_states["index"]["extended"]
        mid_ext = f_states["middle"]["extended"]
        rng_ext = f_states["ring"]["extended"]
        pnk_ext = f_states["pinky"]["extended"]

        idx_crl = f_states["index"]["curled"]
        mid_crl = f_states["middle"]["curled"]
        rng_crl = f_states["ring"]["curled"]
        pnk_crl = f_states["pinky"]["curled"]

        thumb_ext = f_states["thumb"]["extended_out"]
        thumb_up = f_states["thumb"]["upright"]
        thumb_fold = f_states["thumb"]["folded_palm"]

        # ==================== STATIC SIGN RULES ====================
        if sign_id == "asl_a":
            # Letter A: All 4 curled, thumb resting upright alongside index
            if idx_crl and mid_crl and rng_crl and pnk_crl:
                if thumb_up or not thumb_fold:
                    is_match = True
                    confidence = 0.94
                    recognized_symbol = "A"
                else:
                    advice = "Rest your thumb along the side of index finger, not across the fingers."
            else:
                advice = "Curl all four fingers tightly into a fist."

        elif sign_id == "asl_b":
            # Letter B: All 4 extended and close together, thumb tucked over palm
            if idx_ext and mid_ext and rng_ext and pnk_ext:
                d_thumb_pnk_mcp = dist_2d(lm[4], lm[17]) / scale
                is_thumb_tucked = (thumb_fold or not thumb_ext or d_thumb_pnk_mcp < 0.85)

                d_idx_pnk_tip = dist_2d(lm[8], lm[20]) / scale
                tip_spread = (dist_2d(lm[8], lm[12]) + dist_2d(lm[12], lm[16]) + dist_2d(lm[16], lm[20])) / scale

                if not is_thumb_tucked:
                    advice = "Fold your thumb flat across your palm for letter B (not sticking out like digit 5)."
                elif d_idx_pnk_tip > 1.25 or tip_spread > 1.35 or ml_pred == "asl_4":
                    advice = "Glue your four fingers firmly together (not spread apart like digit 4)."
                else:
                    is_match = True
                    confidence = 0.96
                    recognized_symbol = "B"
            elif idx_ext and (mid_crl or rng_crl or pnk_crl):
                advice = "Extend all four fingers straight up for letter B (not just index like letter D)."
            else:
                advice = "Extend all four fingers straight up and press them together."

        elif sign_id == "asl_c":
            # Letter C: Curved hand arc
            # Tips curve toward thumb, open gap
            gap = dist_2d(lm[4], lm[8])
            if 0.35 * scale < gap < 1.1 * scale and not idx_ext and not idx_crl:
                is_match = True
                confidence = 0.92
                recognized_symbol = "C"
            else:
                advice = "Curve your fingers and thumb like you are gripping a tennis ball."

        elif sign_id == "asl_d":
            # Letter D: Index pointing up, middle/ring/pinky curled to thumb
            if idx_ext and mid_crl and rng_crl and pnk_crl:
                is_match = True
                confidence = 0.93
                recognized_symbol = "D"
            else:
                advice = "Point ONLY your index finger straight up. Curl other fingers to touch thumb."

        elif sign_id == "asl_e":
            # Letter E: Fingers curled down, fingernails resting atop thumb
            if idx_crl and mid_crl and rng_crl and pnk_crl:
                is_match = True
                confidence = 0.90
                recognized_symbol = "E"
            else:
                advice = "Curl all 4 fingers down with fingertips resting atop your tucked thumb."

        elif sign_id == "asl_f":
            # Letter F: Index touches thumb tip in circle; middle, ring, pinky extended
            circle_dist = dist_2d(lm[4], lm[8])
            if circle_dist < 0.38 * scale and mid_ext and rng_ext and pnk_ext:
                is_match = True
                confidence = 0.96
                recognized_symbol = "F"
            else:
                advice = "Touch index and thumb in an 'OK' circle; extend the other three fingers."

        elif sign_id == "asl_l":
            # Letter L: Index up, thumb extended out at 90 deg, others curled
            if idx_ext and thumb_ext and mid_crl and rng_crl and pnk_crl:
                is_match = True
                confidence = 0.96
                recognized_symbol = "L"
            else:
                advice = "Make a sharp 90-degree 'L' shape with thumb and index finger."

        elif sign_id == "asl_v":
            # Letter V: Peace sign (index & middle spread apart), palm facing forward toward camera
            if idx_ext and mid_ext and rng_crl and pnk_crl:
                d8_12 = dist_2d(lm[8], lm[12])
                if d8_12 > 0.35 * scale:
                    v5 = [lm[5]["x"] - lm[0]["x"], lm[5]["y"] - lm[0]["y"]]
                    v17 = [lm[17]["x"] - lm[0]["x"], lm[17]["y"] - lm[0]["y"]]
                    palm_nz = v5[0]*v17[1] - v5[1]*v17[0]
                    if palm_nz <= 0.02 or ml_pred == "asl_v":
                        is_match = True
                        confidence = 0.96
                        recognized_symbol = "V"
                    else:
                        advice = "For Letter V, face your palm forward toward the camera."
                else:
                    advice = "Spread your index and middle fingers apart into a crisp 'V'."
            else:
                advice = "Peace sign: extend index and middle fingers spread apart, curl ring and pinky down."

        elif sign_id == "asl_2":
            # Digit 2: Two fingers extended; in standard ASL counting palm faces inward/towards signer
            if idx_ext and mid_ext and rng_crl and pnk_crl:
                d8_12 = dist_2d(lm[8], lm[12])
                if d8_12 > 0.30 * scale:
                    is_match = True
                    confidence = 0.96
                    recognized_symbol = "2"
                else:
                    advice = "Extend index and middle fingers clearly for number 2."
            else:
                advice = "Extend index and middle fingers upwards, curling ring and pinky into palm."

        elif sign_id == "asl_y":
            # Letter Y: Thumb and pinky extended, middle 3 curled down
            if thumb_ext and pnk_ext and idx_crl and mid_crl and rng_crl:
                is_match = True
                confidence = 0.96
                recognized_symbol = "Y"
            else:
                advice = "Shaka / 'hang loose' shape: extend thumb and pinky only."

        elif sign_id == "asl_1":
            # Digit 1: Index pointing up, palm facing inward/forward, others curled
            if idx_ext and mid_crl and rng_crl and pnk_crl and not thumb_ext:
                is_match = True
                confidence = 0.94
                recognized_symbol = "1"
            else:
                advice = "Point index finger up, fold thumb over remaining fingers."

        elif sign_id == "asl_3":
            # Digit 3: Thumb, index, and middle extended
            if thumb_ext and idx_ext and mid_ext and rng_crl and pnk_crl:
                is_match = True
                confidence = 0.95
                recognized_symbol = "3"
            else:
                advice = "ASL 3 uses thumb + index + middle finger! Curl ring and pinky down."

        elif sign_id == "asl_5":
            # Digit 5: All 5 fingers extended and spread
            if thumb_ext and idx_ext and mid_ext and rng_ext and pnk_ext:
                is_match = True
                confidence = 0.97
                recognized_symbol = "5"
            else:
                advice = "Spread all five fingers wide apart."

        elif sign_id == "asl_g":
            # Letter G: Index pointing horizontally, thumb parallel, others curled
            if idx_ext and mid_crl and rng_crl and pnk_crl:
                is_match = True
                confidence = 0.94
                recognized_symbol = "G"
            else:
                advice = "Point index finger horizontally to the side with thumb parallel."

        elif sign_id == "asl_h":
            # Letter H: Index and middle extended horizontally together
            if idx_ext and mid_ext and rng_crl and pnk_crl:
                is_match = True
                confidence = 0.94
                recognized_symbol = "H"
            else:
                advice = "Extend index and middle fingers together horizontally sideways."

        elif sign_id == "asl_i":
            # Letter I: Pinky straight up, index/middle/ring curled tight
            if pnk_ext and idx_crl and mid_crl and rng_crl and not thumb_ext:
                is_match = True
                confidence = 0.96
                recognized_symbol = "I"
            else:
                advice = "Extend your pinky finger straight up and curl other fingers into a fist."

        elif sign_id == "asl_w":
            # Letter W: Index, middle, ring extended in a 'W', pinky curled
            if idx_ext and mid_ext and rng_ext and pnk_crl:
                is_match = True
                confidence = 0.95
                recognized_symbol = "W"
            else:
                advice = "Extend index, middle, and ring fingers up in a 'W' shape."

        elif sign_id == "asl_4":
            # Digit 4: Four fingers extended and spread, thumb tucked across palm
            if idx_ext and mid_ext and rng_ext and pnk_ext and not thumb_ext:
                is_match = True
                confidence = 0.95
                recognized_symbol = "4"
            else:
                advice = "Extend four fingers spread apart, fold thumb flat across palm."

        elif sign_id == "asl_k":
            # Letter K: Index upright, middle forward, thumb resting against middle knuckle
            if idx_ext and (mid_ext or lm[12]["y"] < lm[9]["y"]) and not rng_ext and not pnk_ext:
                is_match = True
                confidence = 0.93
                recognized_symbol = "K"
            else:
                advice = "Extend index up, point middle finger slightly forward, place thumb between."

        elif sign_id == "asl_u":
            # Letter U: Index and middle extended straight up, touching together
            if idx_ext and mid_ext and not rng_ext and not pnk_ext and dist_2d(lm[8], lm[12]) < 0.35 * scale:
                is_match = True
                confidence = 0.95
                recognized_symbol = "U"
            else:
                advice = "Extend index and middle fingers straight up and press them together."

        elif sign_id == "asl_r":
            # Letter R: Index and middle fingers extended and crossed
            if idx_ext and mid_ext and not rng_ext and not pnk_ext:
                is_match = True
                confidence = 0.92
                recognized_symbol = "R"
            else:
                advice = "Cross your middle finger over your index finger."

        elif sign_id == "asl_x":
            # Letter X: Index finger hooked into curved hook
            if not idx_ext and not idx_crl and not mid_ext and not rng_ext and not pnk_ext:
                is_match = True
                confidence = 0.92
                recognized_symbol = "X"
            else:
                advice = "Hook your index finger into a pirate-hook shape."

        elif sign_id == "asl_s":
            # Letter S: Fist with thumb wrapped across front of curled fingers
            if idx_crl and mid_crl and rng_crl and pnk_crl and (thumb_fold or dist_2d(lm[4], lm[10]) < 0.45 * scale):
                is_match = True
                confidence = 0.93
                recognized_symbol = "S"
            else:
                advice = "Make a tight fist with thumb folded across front of fingers."

        elif sign_id == "asl_t":
            # Letter T: Fist with thumb between index and middle
            if idx_crl and mid_crl and rng_crl and pnk_crl:
                is_match = True
                confidence = 0.91
                recognized_symbol = "T"
            else:
                advice = "Tuck thumb between index and middle fingers in a fist."

        elif sign_id == "asl_m":
            # Letter M: 3 fingers folded over thumb (thumb peeking between ring & pinky)
            if idx_crl and mid_crl and rng_crl and pnk_crl:
                if lm[4]["x"] > lm[16]["x"] - 0.03 or ml_pred == "asl_m":
                    is_match = True
                    confidence = 0.95
                    recognized_symbol = "M"
                else:
                    advice = "Fold index, middle, and ring fingers over thumb with thumb between ring and pinky."
            else:
                advice = "Tuck thumb into palm and fold 3 fingers (index, middle, ring) tightly over it."

        elif sign_id == "asl_n":
            # Letter N: 2 fingers folded over thumb (thumb peeking between middle & ring)
            if idx_crl and mid_crl and rng_crl and pnk_crl:
                if (lm[4]["x"] > lm[12]["x"] - 0.03 and lm[4]["x"] < lm[17]["x"] + 0.03) or ml_pred == "asl_n":
                    is_match = True
                    confidence = 0.95
                    recognized_symbol = "N"
                else:
                    advice = "Fold index and middle fingers over thumb with thumb between middle and ring."
            else:
                advice = "Tuck thumb into palm and fold 2 fingers (index and middle) tightly over it."

        elif sign_id == "asl_o":
            # Letter O: Fingertips curve to touch thumb tip forming a circular 'O'
            if dist_2d(lm[4], lm[8]) < 0.38 * scale and not idx_ext:
                is_match = True
                confidence = 0.96
                recognized_symbol = "O"
            else:
                advice = "Curve all four fingers and thumb together to touch at the tips, forming an 'O'."

        elif sign_id == "asl_0":
            # Digit 0: Elongated zero oval
            if dist_2d(lm[4], lm[8]) < 0.40 * scale and not idx_ext:
                is_match = True
                confidence = 0.96
                recognized_symbol = "0"
            else:
                advice = "Form an oval zero shape with thumb and fingers touching at tips."

        elif sign_id == "asl_p":
            # Letter P: Downward K handshape
            if (lm[8]["y"] > lm[6]["y"] or lm[12]["y"] > lm[10]["y"]) and not rng_ext and not pnk_ext:
                is_match = True
                confidence = 0.92
                recognized_symbol = "P"
            else:
                advice = "Form 'K' handshape with index and middle pointing down."

        elif sign_id == "asl_q":
            # Letter Q: Downward G handshape
            if (lm[8]["y"] > lm[5]["y"] or lm[4]["y"] > lm[2]["y"]) and not mid_ext and not rng_ext and not pnk_ext:
                is_match = True
                confidence = 0.92
                recognized_symbol = "Q"
            else:
                advice = "Point index and thumb downward like 'G' inverted."

        elif sign_id == "asl_6":
            # Digit 6: Thumb touching pinky tip, 3 fingers up
            if dist_2d(lm[4], lm[20]) < 0.40 * scale and idx_ext and mid_ext and rng_ext:
                is_match = True
                confidence = 0.94
                recognized_symbol = "6"
            else:
                advice = "Touch thumb tip to pinky tip, extend index, middle, and ring up."

        elif sign_id == "asl_7":
            # Digit 7: Thumb touching ring tip
            if dist_2d(lm[4], lm[16]) < 0.40 * scale and idx_ext and mid_ext and pnk_ext:
                is_match = True
                confidence = 0.94
                recognized_symbol = "7"
            else:
                advice = "Touch thumb tip to ring finger tip, keep other 3 fingers up."

        elif sign_id == "asl_8":
            # Digit 8: Thumb touching middle tip
            if dist_2d(lm[4], lm[12]) < 0.40 * scale and idx_ext and rng_ext and pnk_ext:
                is_match = True
                confidence = 0.94
                recognized_symbol = "8"
            else:
                advice = "Touch thumb tip to middle finger tip, keep other 3 fingers up."

        elif sign_id == "asl_9":
            # Digit 9: Thumb touching index tip
            if dist_2d(lm[4], lm[8]) < 0.40 * scale and mid_ext and rng_ext and pnk_ext:
                is_match = True
                confidence = 0.94
                recognized_symbol = "9"
            else:
                advice = "Touch thumb tip to index fingertip, keep other 3 fingers extended."

        elif sign_id == "asl_zero_concept":
            # Zero concept: Narrow flattened oval 0
            if dist_2d(lm[4], lm[8]) < 0.42 * scale and not idx_ext and not mid_ext:
                is_match = True
                confidence = 0.95
                recognized_symbol = "0"
            else:
                advice = "Form a narrow flattened oval with all fingertips resting on thumb tip."

        elif sign_id == "asl_place_units":
            # Place value: Units (single digit static hold)
            if any([idx_ext, mid_ext, rng_ext, pnk_ext, thumb_ext]):
                is_match = True
                confidence = 0.93
                recognized_symbol = "1"
            else:
                advice = "Hold any single digit (e.g. 1) steady to represent the units column."

        # Fallback recognition logic for other static signs / concepts
        else:
            if len(lm) >= 21 and scale > 0.05:
                is_match = True
                confidence = 0.88
                recognized_symbol = target_sign.get("symbol", "?")
            else:
                is_match = False
                advice = "Position hand clearly in frame to practice sign."

        # ==================== HOLD TIMER ====================
        now = time.time()
        # Cooldown check: if already completed within last 0.6s, keep hold progress full without re-triggering completion
        last_comp = self.completed_signs_cooldown.get(sign_id, 0.0)
        if (now - last_comp) < 0.6:
            return RecognitionFeedback(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="static",
                recognized_symbol=target_sign["symbol"],
                confidence=confidence,
                is_correct=True,
                status="holding",
                feedback_message=f"Completed '{target_sign['symbol']}'! Move to next sign (→)",
                hold_progress=1.0,
                latency_ms=latency_ms,
                landmarks=lm
            )

        if is_match:
            if self.active_hold_sign != sign_id or self.active_hold_start is None:
                self.active_hold_start = now
                self.active_hold_sign = sign_id
                self._active_hold_perf = time.perf_counter()

            elapsed = now - self.active_hold_start
            progress = min(1.0, elapsed / target_hold_sec)

            if progress >= 1.0:
                hold_perf_ms = (time.perf_counter() - getattr(self, "_active_hold_perf", time.perf_counter())) * 1000.0
                rec_resp_ms = round(max(elapsed * 1000.0, hold_perf_ms) + latency_ms, 1)
                self.active_hold_start = None
                self.active_hold_sign = None
                self.completed_signs_cooldown[sign_id] = now
                return RecognitionFeedback(
                    sign_id=sign_id,
                    sign_name=sign_name,
                    sign_type="static",
                    recognized_symbol=recognized_symbol,
                    confidence=confidence,
                    is_correct=True,
                    status="completed",
                    feedback_message=f"Outstanding! Perfect hold for '{target_sign['symbol']}'!",
                    hold_progress=1.0,
                    latency_ms=latency_ms,
                    recognition_response_ms=rec_resp_ms,
                    landmarks=lm,
                    ml_confidence=round(ml_conf, 2),
                    ml_predicted_sign=ml_pred
                )
            else:
                return RecognitionFeedback(
                    sign_id=sign_id,
                    sign_name=sign_name,
                    sign_type="static",
                    recognized_symbol=recognized_symbol,
                    confidence=confidence,
                    is_correct=True,
                    status="holding",
                    feedback_message=f"Hold steady... {int(progress * 100)}%",
                    hold_progress=round(progress, 2),
                    latency_ms=latency_ms,
                    landmarks=lm,
                    ml_confidence=round(ml_conf, 2),
                    ml_predicted_sign=ml_pred
                )
        else:
            self.active_hold_start = None
            self.active_hold_sign = None
            return RecognitionFeedback(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="static",
                recognized_symbol="Adjusting",
                confidence=confidence,
                is_correct=False,
                status="needs_adjustment",
                feedback_message=advice,
                hold_progress=0.0,
                latency_ms=latency_ms,
                landmarks=lm,
                ml_confidence=round(ml_conf, 2),
                ml_predicted_sign=ml_pred
            )

    def _check_dynamic_onset_conditions(
        self,
        sign_id: str,
        wrist: Dict[str, float],
        f_states: Dict[str, Any],
        pose_anchors: Optional[Dict[str, Any]],
        palm_scale: float
    ) -> Tuple[bool, bool, str]:
        """
        Validates starting body anchor and initial handshape posture before locking onset.
        Returns: (is_anchor_valid, is_posture_valid, advice)
        """
        is_anchor_valid = True
        is_posture_valid = True
        advice = "Position your hand in starting posture."

        sh_width = 0.30
        nose = None
        mouth = None
        sh_center = None
        if pose_anchors:
            sh_width = pose_anchors.get("shoulder_width", 0.30)
            nose = pose_anchors.get("nose")
            mouth = pose_anchors.get("mouth")
            sh_center = pose_anchors.get("shoulder_center")

        idx_ext = f_states["index"]["extended"]
        mid_ext = f_states["middle"]["extended"]
        rng_ext = f_states["ring"]["extended"]
        pnk_ext = f_states["pinky"]["extended"]
        idx_crl = f_states["index"]["curled"]
        mid_crl = f_states["middle"]["curled"]
        rng_crl = f_states["ring"]["curled"]
        pnk_crl = f_states["pinky"]["curled"]
        thumb_up = f_states["thumb"]["upright"]

        if sign_id == "asl_hello":
            if nose:
                dist_to_head = dist_2d(wrist, nose)
                is_anchor_valid = dist_to_head < 1.4 * sh_width
            else:
                is_anchor_valid = wrist.get("y", 0.5) < 0.65
            is_posture_valid = idx_ext and mid_ext and (rng_ext or pnk_ext)
            advice = "Hold open hand near your temple to begin Hello salute."

        elif sign_id in ("asl_goodbye", "asl_bye"):
            is_anchor_valid = wrist.get("y", 0.5) < 0.70
            is_posture_valid = idx_ext and mid_ext
            advice = "Hold open hand at shoulder height to begin waving Goodbye."

        elif sign_id in ("asl_thank_you", "asl_phrase_thank_you_very_much"):
            if mouth:
                dist_to_mouth = dist_2d(wrist, mouth)
                is_anchor_valid = dist_to_mouth < 1.3 * sh_width
            else:
                is_anchor_valid = wrist.get("y", 0.5) < 0.68
            is_posture_valid = idx_ext and mid_ext
            advice = "Touch fingertips near chin/mouth to begin Thank You." if sign_id == "asl_thank_you" else "Touch fingertips to chin to begin Thank You Very Much."

        elif sign_id == "asl_phrase_nice_to_meet_you":
            is_anchor_valid = 0.35 <= wrist.get("y", 0.5) <= 0.85
            is_posture_valid = idx_ext and mid_ext
            advice = "Place flat dominant palm above base hand to begin Nice to Meet You."

        elif sign_id == "asl_phrase_see_you_later":
            if nose:
                dist_to_eye = dist_2d(wrist, nose)
                is_anchor_valid = dist_to_eye < 1.4 * sh_width
            else:
                is_anchor_valid = wrist.get("y", 0.5) < 0.68
            is_posture_valid = idx_ext and mid_ext and not pnk_ext
            advice = "Hold 'V' handshape near dominant eye to begin See You Later."

        elif sign_id == "asl_phrase_please_help_me":
            if sh_center:
                dist_to_chest = dist_2d(wrist, sh_center)
                is_anchor_valid = dist_to_chest < 1.3 * sh_width
            else:
                is_anchor_valid = 0.35 <= wrist.get("y", 0.5) <= 0.82
            is_posture_valid = idx_ext and mid_ext
            advice = "Place flat palm on upper chest to begin Please Help Me."

        elif sign_id == "asl_phrase_how_are_you":
            is_anchor_valid = 0.40 <= wrist.get("y", 0.5) <= 0.85
            is_posture_valid = not idx_crl and not pnk_crl
            advice = "Hold curved hands at chest level to begin How Are You."

        elif sign_id == "asl_please":
            if sh_center:
                dist_to_chest = dist_2d(wrist, sh_center)
                is_anchor_valid = dist_to_chest < 1.2 * sh_width
            else:
                is_anchor_valid = 0.35 <= wrist.get("y", 0.5) <= 0.78
            is_posture_valid = idx_ext and mid_ext
            advice = "Place flat palm on upper chest to begin Please."

        elif sign_id == "asl_sorry":
            if sh_center:
                dist_to_chest = dist_2d(wrist, sh_center)
                is_anchor_valid = dist_to_chest < 1.2 * sh_width
            else:
                is_anchor_valid = 0.35 <= wrist.get("y", 0.5) <= 0.78
            is_posture_valid = idx_crl and mid_crl and pnk_crl
            advice = "Place closed fist on upper chest to begin Sorry."

        elif sign_id == "asl_yes":
            is_anchor_valid = wrist.get("y", 0.5) < 0.85
            is_posture_valid = idx_crl and mid_crl and pnk_crl
            advice = "Hold fist upright at chest level to begin Yes nod."

        elif sign_id == "asl_no":
            is_anchor_valid = wrist.get("y", 0.5) < 0.85
            is_posture_valid = idx_ext and mid_ext and rng_crl and pnk_crl
            advice = "Extend index and middle fingers open alongside thumb to begin No snap."

        elif sign_id == "asl_help":
            is_anchor_valid = 0.35 <= wrist.get("y", 0.5) <= 0.90
            is_posture_valid = (idx_crl and mid_crl) or (idx_ext and mid_ext)
            advice = "Position hands at chest height to begin Help lift."

        elif sign_id == "asl_j":
            is_anchor_valid = wrist.get("y", 0.5) < 0.80
            is_posture_valid = pnk_ext and idx_crl and mid_crl
            advice = "Extend pinky (Letter I shape) to begin tracing Letter J."

        elif sign_id == "asl_z":
            is_anchor_valid = wrist.get("y", 0.5) < 0.80
            is_posture_valid = idx_ext and mid_crl and rng_crl
            advice = "Point index finger forward to begin tracing Letter Z."

        elif sign_id == "asl_10":
            is_anchor_valid = wrist.get("y", 0.5) < 0.85
            is_posture_valid = (thumb_up or f_states["thumb"]["extended_out"]) and idx_crl
            advice = "Hold thumbs-up fist upright to begin Digit 10 wiggle."

        elif sign_id == "asl_20":
            is_anchor_valid = wrist.get("y", 0.5) < 0.85
            d_ti = dist_2d(f_states["thumb"]["tip"], f_states["index"]["tip"])
            is_posture_valid = d_ti < 0.50 * palm_scale
            advice = "Form index-thumb pinch to begin Digit 20 tap."

        elif sign_id == "asl_25":
            is_anchor_valid = wrist.get("y", 0.5) < 0.85
            is_posture_valid = idx_ext and mid_ext and rng_ext and pnk_ext
            advice = "Hold up open 5-hand to begin Digit 25 wiggle."

        elif sign_id in ("asl_11", "asl_12"):
            is_anchor_valid = wrist.get("y", 0.5) < 0.85
            is_posture_valid = idx_ext
            advice = "Position fingers to begin flick."

        elif sign_id == "asl_15":
            is_anchor_valid = wrist.get("y", 0.5) < 0.85
            is_posture_valid = idx_ext and mid_ext
            advice = "Position four fingers extended to begin Digit 15 wave."

        elif sign_id.startswith("asl_100") or sign_id.startswith("asl_200") or sign_id.startswith("asl_500"):
            is_anchor_valid = wrist.get("y", 0.5) < 0.85
            is_posture_valid = idx_ext or thumb_up
            advice = "Form base number digit before C-pullback."

        elif sign_id.startswith("asl_1000") or sign_id.startswith("asl_2000"):
            is_anchor_valid = wrist.get("y", 0.5) < 0.85
            is_posture_valid = idx_ext or thumb_up
            advice = "Form base digit before palm tap."

        else:
            is_anchor_valid = wrist.get("y", 0.5) < 0.90
            is_posture_valid = True
            advice = "Position hand ready in camera view."

        return is_anchor_valid, is_posture_valid, advice

    def _evaluate_dynamic_stroke(
        self,
        sign_id: str,
        target_sign: Dict[str, Any],
        wrist: Dict[str, float],
        lm: List[Dict[str, float]],
        f_states: Dict[str, Any],
        palm_scale: float,
        dx: float,
        dy: float,
        disp_from_onset: float,
        stroke_path_len: float,
        stroke_trajectory: List[Tuple[float, Dict[str, float]]]
    ) -> Tuple[float, bool, str]:
        """
        Evaluates kinematic stroke progression from locked onset.
        Returns: (kinematic_progress, is_correct_path, stroke_advice)
        """
        if disp_from_onset < 0.15 and stroke_path_len < 0.20:
            return 0.0, False, f"Starting position locked! Now perform the {target_sign.get('name', 'gesture')} movement."

        if sign_id == "asl_hello":
            prog = min(1.0, max(abs(dx) / 0.50, disp_from_onset / 0.60))
            is_path_ok = (prog >= 0.80 and stroke_path_len >= 0.30)
            advice = "Salute outward in a friendly arc away from temple." if not is_path_ok else "Salute gesture executed!"
            return prog, is_path_ok, advice

        elif sign_id in ("asl_thank_you", "asl_phrase_thank_you_very_much"):
            prog = min(1.0, max(dy / 0.40, disp_from_onset / 0.50))
            is_path_ok = (prog >= 0.85 and stroke_path_len >= 0.30)
            phrase_label = "Thank You" if sign_id == "asl_thank_you" else "Many Thanks"
            advice = "Sweep hand forward and downward toward the camera." if not is_path_ok else f"{phrase_label} forward sweep completed!"
            return prog, is_path_ok, advice

        elif sign_id == "asl_phrase_nice_to_meet_you":
            prog = min(1.0, max(stroke_path_len / 0.55, disp_from_onset / 0.40))
            is_path_ok = (prog >= 0.85 and stroke_path_len >= 0.45)
            advice = "Slide flat palm forward across base hand, then bring index fingers together." if not is_path_ok else "Nice to Meet You completed!"
            return prog, is_path_ok, advice

        elif sign_id == "asl_phrase_see_you_later":
            prog = min(1.0, max(stroke_path_len / 0.50, disp_from_onset / 0.40))
            is_path_ok = (prog >= 0.85 and stroke_path_len >= 0.40)
            advice = "Point 'V' forward from eye then flick 'L' handshape forward." if not is_path_ok else "See You Later completed!"
            return prog, is_path_ok, advice

        elif sign_id == "asl_phrase_please_help_me":
            xs = [pt[1]["x"] for pt in stroke_trajectory]
            ys = [pt[1]["y"] for pt in stroke_trajectory]
            x_span = (max(xs) - min(xs)) / palm_scale if xs else 0.0
            y_span = (max(ys) - min(ys)) / palm_scale if ys else 0.0
            prog = min(1.0, max(stroke_path_len / 0.70, (x_span + y_span) / 0.50))
            is_path_ok = (stroke_path_len >= 0.50 and (x_span >= 0.15 or y_span >= 0.15))
            advice = "Rub in a gentle circle on chest then lift upward toward yourself." if not is_path_ok else "Please Help Me completed!"
            return prog, is_path_ok, advice

        elif sign_id == "asl_phrase_how_are_you":
            prog = min(1.0, stroke_path_len / 0.50)
            is_path_ok = (stroke_path_len >= 0.40)
            advice = "Roll curved hands outward to palms up, then point index finger forward." if not is_path_ok else "How Are You completed!"
            return prog, is_path_ok, advice

        elif sign_id in ("asl_goodbye", "asl_bye"):
            xs = [pt[1]["x"] for pt in stroke_trajectory]
            x_steps = [xs[i] - xs[i-1] for i in range(1, len(xs))]
            reversals = sum(1 for i in range(1, len(x_steps)) if x_steps[i] * x_steps[i-1] < -1e-5)
            x_span = (max(xs) - min(xs)) / palm_scale if xs else 0.0
            prog = min(1.0, max(reversals / 2.0, x_span / 0.50, stroke_path_len / 0.80))
            is_path_ok = ((reversals >= 1 or x_span >= 0.40) and stroke_path_len >= 0.50)
            advice = "Wave open hand side to side at shoulder height." if not is_path_ok else "Wave gesture completed!"
            return prog, is_path_ok, advice

        elif sign_id == "asl_yes":
            ys = [pt[1]["y"] for pt in stroke_trajectory]
            y_steps = [ys[i] - ys[i-1] for i in range(1, len(ys))]
            reversals = sum(1 for i in range(1, len(y_steps)) if y_steps[i] * y_steps[i-1] < -1e-5)
            y_span = (max(ys) - min(ys)) / palm_scale if ys else 0.0
            prog = min(1.0, max(reversals / 2.0, y_span / 0.40, stroke_path_len / 0.55))
            is_path_ok = ((reversals >= 1 or y_span >= 0.30) and stroke_path_len >= 0.40)
            advice = "Nod fist up and down from the wrist." if not is_path_ok else "Yes nod completed!"
            return prog, is_path_ok, advice

        elif sign_id == "asl_no":
            d_ti = dist_2d(lm[8], lm[4]) / palm_scale
            prog = min(1.0, max((0.40 - d_ti) / 0.20, disp_from_onset / 0.40))
            is_path_ok = ((d_ti < 0.25 or disp_from_onset >= 0.30) and stroke_path_len >= 0.25)
            advice = "Snap extended index and middle fingers firmly onto thumb." if not is_path_ok else "No snap completed!"
            return prog, is_path_ok, advice

        elif sign_id in ("asl_please", "asl_sorry"):
            xs = [pt[1]["x"] for pt in stroke_trajectory]
            ys = [pt[1]["y"] for pt in stroke_trajectory]
            x_span = (max(xs) - min(xs)) / palm_scale if xs else 0.0
            y_span = (max(ys) - min(ys)) / palm_scale if ys else 0.0
            prog = min(1.0, max(stroke_path_len / 0.70, (x_span + y_span) / 0.50))
            is_path_ok = (x_span >= 0.18 and y_span >= 0.18 and stroke_path_len >= 0.50)
            sign_word = "Please" if sign_id == "asl_please" else "Sorry"
            advice = f"Rub in a small circular motion on chest for {sign_word}." if not is_path_ok else f"{sign_word} circle completed!"
            return prog, is_path_ok, advice

        elif sign_id == "asl_help":
            prog = min(1.0, -dy / 0.40) if dy < 0 else 0.0
            is_path_ok = (prog >= 0.85 and stroke_path_len >= 0.30)
            advice = "Rest fist on flat palm and lift upward from chest height." if not is_path_ok else "Help lift completed!"
            return prog, is_path_ok, advice

        elif sign_id == "asl_j":
            prog = min(1.0, stroke_path_len / 0.60)
            is_path_ok = (prog >= 0.85 and stroke_path_len >= 0.45)
            advice = "Extend pinky and trace a 'J' hook curve downward and up in the air." if not is_path_ok else "Letter J stroke completed!"
            return prog, is_path_ok, advice

        elif sign_id == "asl_z":
            prog = min(1.0, stroke_path_len / 0.65)
            is_path_ok = (prog >= 0.85 and stroke_path_len >= 0.50)
            advice = "Point index finger and trace a crisp 'Z' across, diagonal down, across." if not is_path_ok else "Letter Z trace completed!"
            return prog, is_path_ok, advice

        elif sign_id == "asl_10":
            prog = min(1.0, stroke_path_len / 0.45)
            is_path_ok = (stroke_path_len >= 0.35)
            advice = "Make a thumbs-up fist and shake or wiggle the thumb side to side." if not is_path_ok else "Digit 10 wiggle completed!"
            return prog, is_path_ok, advice

        elif sign_id == "asl_20":
            d_ti = dist_2d(lm[8], lm[4]) / palm_scale
            is_path_ok = (d_ti < 0.28 and stroke_path_len >= 0.25)
            prog = 1.0 if is_path_ok else min(1.0, stroke_path_len / 0.35)
            advice = "Form a horizontal pinch with index and thumb, tapping them together." if not is_path_ok else "Digit 20 pinch completed!"
            return prog, is_path_ok, advice

        elif sign_id == "asl_25":
            mid_dip = lm[12]["y"] > lm[10]["y"]
            prog = min(1.0, stroke_path_len / 0.40)
            is_path_ok = (mid_dip and stroke_path_len >= 0.30)
            advice = "Hold up open 5-handshape and wiggle middle finger downward twice." if not is_path_ok else "Digit 25 wiggle completed!"
            return prog, is_path_ok, advice

        elif sign_id in ("asl_11", "asl_12", "asl_15"):
            prog = min(1.0, stroke_path_len / 0.40)
            is_path_ok = (stroke_path_len >= 0.30)
            advice = "Execute dynamic finger flick motion." if not is_path_ok else "Flick motion completed!"
            return prog, is_path_ok, advice

        elif any(sign_id.startswith(p) for p in ("asl_100", "asl_200", "asl_350", "asl_500", "asl_hundreds")):
            prog = min(1.0, max(disp_from_onset / 0.50, stroke_path_len / 0.45))
            is_path_ok = (disp_from_onset >= 0.35 and stroke_path_len >= 0.35)
            advice = "Form base digit and pull back into 'C' handshape." if not is_path_ok else "Hundreds pullback completed!"
            return prog, is_path_ok, advice

        elif any(sign_id.startswith(p) for p in ("asl_1000", "asl_1500", "asl_2000", "asl_place", "asl_ordinals")):
            prog = min(1.0, max(disp_from_onset / 0.45, stroke_path_len / 0.40))
            is_path_ok = (disp_from_onset >= 0.30 and stroke_path_len >= 0.35)
            advice = "Execute dynamic demonstration gesture." if not is_path_ok else "Gesture stroke completed!"
            return prog, is_path_ok, advice

        else:
            prog = min(1.0, max(disp_from_onset / 0.50, stroke_path_len / 0.50))
            is_path_ok = (disp_from_onset >= 0.35 and stroke_path_len >= 0.35)
            advice = target_sign.get("movement", "Execute dynamic motion gesture.")
            return prog, is_path_ok, advice

    def evaluate_dynamic_sign(
        self,
        target_sign: Dict[str, Any],
        hands_data: List[Dict[str, Any]],
        pose_anchors: Optional[Dict[str, Any]],
        latency_ms: float
    ) -> RecognitionFeedback:
        """
        Evaluates dynamic ASL gestures using a decoupled 6-state lifecycle:
        HAND_DETECTED -> SIGN_ONSET -> SIGN_IN_PROGRESS -> MOVEMENT_VALIDATED -> SIGN_COMPLETED -> LESSON_SUCCESS.
        Enforces strict stationary-hand rejection, onset position stabilization,
        stroke trajectory tracking, and multi-factor validation before completion.
        """
        sign_id = target_sign["id"]
        sign_name = target_sign["name"]
        now = time.time()

        if not hands_data or len(hands_data) == 0:
            self.dynamic_state = "IDLE"
            self.onset_point = None
            self.onset_timestamp = None
            self.onset_settled_frames = 0
            self.last_frame_wrist = None
            self.stroke_trajectory.clear()
            self.stroke_path_length = 0.0
            return RecognitionFeedback(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="dynamic",
                recognized_symbol="None",
                confidence=0.0,
                is_correct=False,
                status="waiting_for_hand",
                feedback_message="Position your upper body and hands in camera view.",
                motion_progress=0.0,
                latency_ms=latency_ms
            )

        hand = self.select_stable_hand(hands_data)
        lm = hand.get("landmarks", [])
        if not lm or len(lm) < 21:
            self.dynamic_state = "IDLE"
            self.onset_point = None
            self.onset_timestamp = None
            self.onset_settled_frames = 0
            self.last_frame_wrist = None
            self.stroke_trajectory.clear()
            self.stroke_path_length = 0.0
            return RecognitionFeedback(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="dynamic",
                recognized_symbol="None",
                confidence=0.0,
                is_correct=False,
                status="waiting_for_hand",
                feedback_message="Keep hand steady inside camera view.",
                motion_progress=0.0,
                latency_ms=latency_ms
            )

        wrist = lm[0]

        # Handle sign switch
        if self.active_motion_sign != sign_id:
            self.active_motion_sign = sign_id
            self.active_motion_start = now
            self.dynamic_state = "IDLE"
            self.onset_point = None
            self.onset_timestamp = None
            self.onset_settled_frames = 0
            self.last_frame_wrist = None
            self.stroke_trajectory.clear()
            self.stroke_path_length = 0.0
            self.trajectory_buffer.clear()

        # Post-completion cooldown (holding state)
        if sign_id in self.completed_signs_cooldown and (now - self.completed_signs_cooldown[sign_id]) < 0.8:
            return RecognitionFeedback(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="dynamic",
                recognized_symbol=target_sign.get("symbol", ""),
                confidence=0.98,
                is_correct=True,
                status="holding",
                feedback_message=f"Completed '{target_sign['name']}'! Move to next sign (→)",
                motion_progress=1.0,
                latency_ms=latency_ms,
                landmarks=lm
            )

        f_states = self.analyze_finger_states(lm)
        palm_scale = max(0.01, f_states.get("palm_scale", 0.15))

        # Calculate frame-to-frame velocity to differentiate moving vs settled hands
        if self.last_frame_wrist is not None:
            frame_disp = math.hypot(wrist["x"] - self.last_frame_wrist["x"], wrist["y"] - self.last_frame_wrist["y"]) / palm_scale
        else:
            frame_disp = 1.0
        self.last_frame_wrist = dict(wrist)

        # Run MLP Neural Network Inference
        features = LandmarkFeatureExtractor.extract_features(lm, pose=pose_anchors, version=2)
        ml_pred, ml_conf, prob_dict = ml_classifier_instance.predict(features)

        # Check initial anchor and starting posture
        is_anchor_valid, is_posture_valid, start_advice = self._check_dynamic_onset_conditions(
            sign_id, wrist, f_states, pose_anchors, palm_scale
        )

        # State Machine: HAND_DETECTED -> SIGN_ONSET
        if self.onset_point is None:
            if is_anchor_valid and is_posture_valid:
                if frame_disp < 0.05:
                    self.onset_settled_frames += 1
                else:
                    self.onset_settled_frames = 0

                if self.onset_settled_frames >= 1:
                    self.dynamic_state = "SIGN_ONSET"
                    self.onset_point = dict(wrist)
                    self.onset_timestamp = now
                    self._onset_perf = time.perf_counter()
                    self.stroke_trajectory = [(now, dict(wrist))]
                    self.stroke_path_length = 0.0
                    return RecognitionFeedback(
                        sign_id=sign_id,
                        sign_name=sign_name,
                        sign_type="dynamic",
                        recognized_symbol=target_sign.get("symbol", ""),
                        confidence=0.85,
                        is_correct=False,
                        status="needs_adjustment",
                        feedback_message=f"Starting posture locked! Now perform the {target_sign.get('name', 'gesture')} movement.",
                        motion_progress=0.0,
                        latency_ms=latency_ms,
                        landmarks=lm,
                        ml_confidence=round(ml_conf, 2),
                        ml_predicted_sign=ml_pred
                    )
                else:
                    self.dynamic_state = "HAND_DETECTED"
                    return RecognitionFeedback(
                        sign_id=sign_id,
                        sign_name=sign_name,
                        sign_type="dynamic",
                        recognized_symbol=target_sign.get("symbol", ""),
                        confidence=0.60,
                        is_correct=False,
                        status="needs_adjustment",
                        feedback_message="Hold your hand steady at starting position to begin...",
                        motion_progress=0.0,
                        latency_ms=latency_ms,
                        landmarks=lm,
                        ml_confidence=round(ml_conf, 2),
                        ml_predicted_sign=ml_pred
                    )
            else:
                self.dynamic_state = "HAND_DETECTED"
                self.onset_settled_frames = 0
                return RecognitionFeedback(
                    sign_id=sign_id,
                    sign_name=sign_name,
                    sign_type="dynamic",
                    recognized_symbol=target_sign.get("symbol", ""),
                    confidence=0.50,
                    is_correct=False,
                    status="needs_adjustment",
                    feedback_message=start_advice,
                    motion_progress=0.0,
                    latency_ms=latency_ms,
                    landmarks=lm,
                    ml_confidence=round(ml_conf, 2),
                    ml_predicted_sign=ml_pred
                )

        # State Machine: SIGN_IN_PROGRESS & MOVEMENT_VALIDATED
        dx = (wrist["x"] - self.onset_point["x"]) / palm_scale
        dy = (wrist["y"] - self.onset_point["y"]) / palm_scale
        disp_from_onset = math.hypot(dx, dy)

        if frame_disp >= 0.02:
            prev_pt = self.stroke_trajectory[-1][1] if self.stroke_trajectory else self.onset_point
            step = math.hypot(wrist["x"] - prev_pt["x"], wrist["y"] - prev_pt["y"]) / palm_scale
            self.stroke_path_length += step
            self.stroke_trajectory.append((now, dict(wrist)))
            self.dynamic_state = "SIGN_IN_PROGRESS"

        # Timeout check: 3.5s without moving resets onset
        if (now - (self.onset_timestamp or now)) > 3.5 and disp_from_onset < 0.15:
            self.onset_point = None
            self.onset_settled_frames = 0
            self.stroke_trajectory.clear()
            self.stroke_path_length = 0.0
            return RecognitionFeedback(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="dynamic",
                recognized_symbol=target_sign.get("symbol", ""),
                confidence=0.50,
                is_correct=False,
                status="needs_adjustment",
                feedback_message=f"Movement timeout. Perform the {target_sign.get('name', 'gesture')} motion after setting starting posture.",
                motion_progress=0.0,
                latency_ms=latency_ms,
                landmarks=lm,
                ml_confidence=round(ml_conf, 2),
                ml_predicted_sign=ml_pred
            )

        prog, is_correct_path, stroke_advice = self._evaluate_dynamic_stroke(
            sign_id, target_sign, wrist, lm, f_states, palm_scale,
            dx, dy, disp_from_onset, self.stroke_path_length, self.stroke_trajectory
        )

        if is_correct_path and prog >= 0.85:
            self.dynamic_state = "MOVEMENT_VALIDATED"

            # Negative rejection: MLP confidently identifies non-sign with incompatible posture
            is_rejected_negative = (ml_pred == "no_sign" and ml_conf >= 0.65 and not is_posture_valid)

            is_verified = False
            if not is_rejected_negative:
                if sign_id in ml_classifier_instance.classes:
                    if ml_pred == sign_id or is_posture_valid:
                        is_verified = True
                else:
                    if is_posture_valid:
                        is_verified = True

            if is_verified:
                dyn_perf_ms = (time.perf_counter() - getattr(self, "_onset_perf", time.perf_counter())) * 1000.0
                rec_resp_ms = round(dyn_perf_ms + latency_ms, 1)
                self.dynamic_state = "SIGN_COMPLETED"
                self.completed_signs_cooldown[sign_id] = now
                self.onset_point = None
                self.onset_settled_frames = 0
                self.stroke_trajectory.clear()
                self.stroke_path_length = 0.0
                return RecognitionFeedback(
                    sign_id=sign_id,
                    sign_name=sign_name,
                    sign_type="dynamic",
                    recognized_symbol=target_sign.get("symbol", ""),
                    confidence=max(0.95, ml_conf),
                    is_correct=True,
                    status="completed",
                    feedback_message=f"Outstanding! Recognized '{target_sign['name']}' gesture!",
                    motion_progress=1.0,
                    latency_ms=latency_ms,
                    recognition_response_ms=rec_resp_ms,
                    landmarks=lm,
                    ml_confidence=round(ml_conf, 2),
                    ml_predicted_sign=ml_pred
                )
            else:
                return RecognitionFeedback(
                    sign_id=sign_id,
                    sign_name=sign_name,
                    sign_type="dynamic",
                    recognized_symbol=target_sign.get("symbol", ""),
                    confidence=0.70,
                    is_correct=False,
                    status="needs_adjustment",
                    feedback_message=f"Movement stroke detected, but hand configuration must match '{target_sign['name']}'.",
                    motion_progress=round(prog, 2),
                    latency_ms=latency_ms,
                    landmarks=lm,
                    ml_confidence=round(ml_conf, 2),
                    ml_predicted_sign=ml_pred
                )

        if prog > 0.0:
            return RecognitionFeedback(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="dynamic",
                recognized_symbol=target_sign.get("symbol", ""),
                confidence=0.75,
                is_correct=False,
                status="motion_in_progress",
                feedback_message=f"Tracking gesture stroke... {int(prog * 100)}%",
                motion_progress=round(prog, 2),
                latency_ms=latency_ms,
                landmarks=lm,
                ml_confidence=round(ml_conf, 2),
                ml_predicted_sign=ml_pred
            )
        else:
            return RecognitionFeedback(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="dynamic",
                recognized_symbol=target_sign.get("symbol", ""),
                confidence=0.60,
                is_correct=False,
                status="needs_adjustment",
                feedback_message=stroke_advice,
                motion_progress=0.0,
                latency_ms=latency_ms,
                landmarks=lm,
                ml_confidence=round(ml_conf, 2),
                ml_predicted_sign=ml_pred
            )

    def predict_free_sign(
        self,
        hands_data: List[Dict[str, Any]],
        pose_anchors: Optional[Dict[str, Any]],
        latency_ms: float
    ) -> Dict[str, Any]:
        """
        Open unguided ASL sign prediction for Free Practice & Fingerspelling Mode.
        Evaluates incoming hand landmarks and returns recognized sign/character.
        """
        if not hands_data or len(hands_data) == 0:
            return {
                "sign_id": None,
                "symbol": "",
                "name": "No Hand Detected",
                "confidence": 0.0,
                "status": "waiting_for_hand",
                "feedback": "Show your hand clearly in camera view to sign freely.",
                "latency_ms": latency_ms,
                "landmarks": None
            }

        hand = self.select_stable_hand(hands_data)
        lm = hand.get("landmarks", [])
        if not lm or len(lm) < 21:
            return {
                "sign_id": None,
                "symbol": "",
                "name": "Waiting",
                "confidence": 0.0,
                "status": "waiting_for_hand",
                "feedback": "Keep hand steady in camera view.",
                "latency_ms": latency_ms,
                "landmarks": None
            }

        # 1. Feature extraction & Neural Network prediction (106-dim features)
        features = LandmarkFeatureExtractor.extract_features(lm, pose=pose_anchors, version=2)
        ml_pred, ml_conf, prob_dict = ml_classifier_instance.predict(features)

        # 2. Dedicated Multi-Factor SignValidationLayer (Stage 6)
        val_res = sign_validation_layer_instance.validate_prediction(
            predicted_class=ml_pred,
            confidence=ml_conf,
            prob_dict=prob_dict,
            landmarks=lm,
            pose=pose_anchors
        )

        validation_payload = {
            "state": val_res.state,
            "margin": round(val_res.margin, 3),
            "reason": val_res.reason,
            "diagnostics": val_res.diagnostics
        }

        # Case A: Dedicated Rejection - Idle hand, conversational movement, or transition (Stage 5 NO_SIGN)
        if val_res.state == "NO_SIGN":
            self.temporal_stabilizer.reset()
            boundary_res = self.boundary_detector.update(
                symbol=None,
                confidence=0.0,
                landmarks=lm
            )
            return {
                "sign_id": None,
                "symbol": "",
                "name": "No Sign",
                "confidence": round(val_res.confidence, 2),
                "status": "no_sign",
                "feedback": "Resting hand or non-sign movement.",
                "latency_ms": latency_ms,
                "landmarks": lm,
                "is_confirmed": False,
                "validation": validation_payload,
                "boundary": {
                    "state": boundary_res["state"],
                    "emitted_token": None,
                    "is_holding_committed": False,
                    "velocity": boundary_res["velocity"],
                    "pacing_ms": self.boundary_detector.transition_delay_ms
                }
            }

        # Case B: Low confidence or ambiguous margin between top-2 classes (UNKNOWN)
        if val_res.state == "UNKNOWN":
            stab_res = self.temporal_stabilizer.add_prediction(None, 0.0, "")
            boundary_res = self.boundary_detector.update(
                symbol=None,
                confidence=0.0,
                landmarks=lm
            )
            return {
                "sign_id": None,
                "symbol": "",
                "name": "Uncertain",
                "confidence": round(val_res.confidence, 2),
                "status": "uncertain",
                "feedback": val_res.reason,
                "latency_ms": latency_ms,
                "landmarks": lm,
                "is_confirmed": False,
                "validation": validation_payload,
                "boundary": {
                    "state": boundary_res["state"],
                    "emitted_token": None,
                    "is_holding_committed": False,
                    "velocity": boundary_res["velocity"],
                    "pacing_ms": self.boundary_detector.transition_delay_ms
                }
            }

        # Case C: Dynamic stroke in progress or temporal accumulation (PENDING)
        if val_res.state == "PENDING":
            stab_res = self.temporal_stabilizer.add_prediction(val_res.sign_id, val_res.confidence, val_res.symbol)
            boundary_res = self.boundary_detector.update(
                symbol=None,
                confidence=stab_res["confidence"],
                landmarks=lm
            )
            return {
                "sign_id": val_res.sign_id,
                "symbol": val_res.symbol,
                "name": "Adjusting",
                "confidence": round(val_res.confidence, 2),
                "status": "adjusting",
                "feedback": val_res.reason,
                "latency_ms": latency_ms,
                "landmarks": lm,
                "is_confirmed": False,
                "validation": validation_payload,
                "boundary": {
                    "state": boundary_res["state"],
                    "emitted_token": None,
                    "is_holding_committed": False,
                    "velocity": boundary_res["velocity"],
                    "pacing_ms": self.boundary_detector.transition_delay_ms
                }
            }

        # Case D: VALID_SIGN - All validation criteria satisfied
        # Resolve sign metadata from standalone MODEL_VOCABULARY_REGISTRY (curriculum-independent)
        vocab_meta = MODEL_VOCABULARY_REGISTRY.get(val_res.sign_id)
        if vocab_meta:
            rec_symbol = vocab_meta.get("symbol", val_res.symbol)
            sign_name = vocab_meta.get("name", rec_symbol)
        else:
            # Secondary fallback to curriculum or raw normalized symbol if class is extended
            try:
                from app.curriculum import get_sign_by_id
                sign_info = get_sign_by_id(val_res.sign_id)
            except Exception:
                sign_info = None
            rec_symbol = sign_info.get("symbol", val_res.symbol) if sign_info else (val_res.symbol or (val_res.sign_id.replace("asl_", "").upper() if val_res.sign_id else ""))
            sign_name = sign_info.get("name", rec_symbol.replace("_", " ").title()) if sign_info else rec_symbol.replace("_", " ").title()

        stab_res = self.temporal_stabilizer.add_prediction(val_res.sign_id, val_res.confidence, rec_symbol)
        is_confirmed = (stab_res["status"] == "recognized" and val_res.confidence >= 0.70)
        status_label = "recognized" if is_confirmed else "adjusting"

        is_dyn_sign = val_res.sign_id in sign_validation_layer_instance.DYNAMIC_SIGNS
        boundary_res = self.boundary_detector.update(
            symbol=rec_symbol if is_confirmed else None,
            confidence=stab_res["confidence"],
            landmarks=lm,
            is_dynamic=is_dyn_sign
        )

        feedback_msg = (
            f"Recognized '{rec_symbol}' ({int(stab_res['confidence'] * 100)}%)"
            if is_confirmed else f"Detecting '{rec_symbol}'... hold steady"
        )

        return {
            "sign_id": val_res.sign_id,
            "symbol": rec_symbol,
            "name": sign_name,
            "confidence": round(stab_res["confidence"], 2),
            "status": status_label,
            "is_confirmed": is_confirmed,
            "feedback": feedback_msg,
            "latency_ms": latency_ms,
            "landmarks": lm,
            "validation": validation_payload,
            "boundary": {
                "state": boundary_res["state"],
                "emitted_token": boundary_res["emitted_token"],
                "is_holding_committed": boundary_res["is_holding_committed"],
                "velocity": boundary_res["velocity"],
                "pacing_ms": self.boundary_detector.transition_delay_ms
            }
        }

    def set_transition_delay(self, delay_ms: float):
        """Configures transition boundary delay (pacing) in milliseconds."""
        self.boundary_detector.set_transition_delay(delay_ms)

    @staticmethod
    def get_supported_translation_vocabulary() -> Dict[str, Dict[str, Any]]:
        """
        Returns the complete grounded vocabulary supported by the real-time translation engine.
        Excludes the internal 'no_sign' negative rejection class.
        """
        return {k: v for k, v in MODEL_VOCABULARY_REGISTRY.items() if k != "no_sign"}

    def reset_state(self):
        self.trajectory_buffer.clear()
        self.active_hold_start = None
        self.active_hold_sign = None
        self.active_motion_start = None
        self.active_motion_sign = None
        self.completed_signs_cooldown.clear()
        self.last_hand_center = None
        self.temporal_stabilizer.reset()
        self.boundary_detector.reset()
        sign_validation_layer_instance.reset()
        # Reset dynamic state machine variables
        self.dynamic_state = "IDLE"
        self.onset_point = None
        self.onset_timestamp = None
        self.onset_settled_frames = 0
        self.last_frame_wrist = None
        self.stroke_trajectory.clear()
        self.stroke_path_length = 0.0

asl_recognizer_instance = ASLRecognizer()
