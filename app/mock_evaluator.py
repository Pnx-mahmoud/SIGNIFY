"""
Dual-Mode Mock Evaluator for ASL Learning Platform.
Simulates real-time AI inference for both Static signs and Dynamic sequences.
Follows the exact same interface that the Phase 4 Vision Transformer will implement.
"""

import time
import random
from typing import Dict, Any, List, Optional
from pydantic import BaseModel

class EvaluationResult(BaseModel):
    sign_id: str
    sign_name: str
    sign_type: str  # 'static' or 'dynamic'
    recognized_symbol: str
    confidence: float
    is_correct: bool
    status: str      # 'holding', 'matched', 'needs_adjustment', 'motion_in_progress', 'completed'
    feedback_message: str
    hold_progress: float = 0.0      # 0.0 to 1.0 (for static signs)
    motion_progress: float = 0.0    # 0.0 to 1.0 (for dynamic signs)
    latency_ms: float = 12.0        # AI processing latency (ms)
    recognition_response_ms: Optional[float] = None  # User-perceived recognition response time (ms)

class MockEvaluator:
    def __init__(self, mode: str = "AUTO_PROGRESS"):
        """
        mode:
          - 'AUTO_PROGRESS': Natural learning simulation with realistic progression
          - 'PERFECT': Always succeeds rapidly
          - 'CHALLENGING': Frequently highlights hand orientation tips
        """
        self.mode = mode
        self.active_hold_start: Optional[float] = None
        self.active_hold_sign: Optional[str] = None
        self.active_motion_start: Optional[float] = None
        self.active_motion_sign: Optional[str] = None

    def set_mode(self, new_mode: str):
        self.mode = new_mode

    def evaluate_static(
        self,
        target_sign: Dict[str, Any],
        is_user_posing: bool = True,
        force_outcome: Optional[str] = None
    ) -> EvaluationResult:
        """
        Evaluates a static sign hold (e.g. Letters A-Z, Digits 0-9).
        Requires maintaining the pose for target_hold_sec (default 1.0s).
        """
        t0 = time.time()
        sign_id = target_sign["id"]
        sign_name = target_sign["name"]
        target_hold = target_sign.get("target_hold_sec", 1.0)

        # Force outcome override for dev testing
        if force_outcome == "wrong":
            return EvaluationResult(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="static",
                recognized_symbol="?",
                confidence=0.42,
                is_correct=False,
                status="needs_adjustment",
                feedback_message=f"Check finger position: {target_sign.get('common_errors', 'Adjust handshape')}",
                hold_progress=0.0,
                latency_ms=round((time.time() - t0) * 1000 + random.uniform(8, 15), 1)
            )

        if not is_user_posing:
            self.active_hold_start = None
            self.active_hold_sign = None
            return EvaluationResult(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="static",
                recognized_symbol="None",
                confidence=0.0,
                is_correct=False,
                status="waiting_for_pose",
                feedback_message="Position your hand within camera frame.",
                hold_progress=0.0,
                latency_ms=round((time.time() - t0) * 1000 + 4, 1)
            )

        now = time.time()
        if self.active_hold_sign != sign_id or self.active_hold_start is None:
            self.active_hold_start = now
            self.active_hold_sign = sign_id

        elapsed = now - self.active_hold_start
        progress = min(1.0, elapsed / target_hold)
        confidence = random.uniform(0.91, 0.98) if self.mode != "CHALLENGING" else random.uniform(0.82, 0.92)

        if progress >= 1.0:
            # Completed hold! Reset so it fires once per hold
            self.active_hold_start = None
            self.active_hold_sign = None
            return EvaluationResult(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="static",
                recognized_symbol=target_sign["symbol"],
                confidence=round(confidence, 3),
                is_correct=True,
                status="completed",
                feedback_message=f"Excellent! Perfect hold for '{target_sign['symbol']}'!",
                hold_progress=1.0,
                latency_ms=round(random.uniform(9, 16), 1)
            )
        else:
            return EvaluationResult(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="static",
                recognized_symbol=target_sign["symbol"],
                confidence=round(confidence, 3),
                is_correct=True,
                status="holding",
                feedback_message=f"Hold steady... {int(progress * 100)}%",
                hold_progress=round(progress, 2),
                latency_ms=round(random.uniform(8, 14), 1)
            )

    def evaluate_dynamic(
        self,
        target_sign: Dict[str, Any],
        is_user_moving: bool = True,
        force_outcome: Optional[str] = None
    ) -> EvaluationResult:
        """
        Evaluates a dynamic gesture sequence (e.g. Hello, Thank You, Please).
        Requires tracking trajectory across target_window_sec (e.g. 1.8s).
        """
        t0 = time.time()
        sign_id = target_sign["id"]
        sign_name = target_sign["name"]
        target_window = target_sign.get("target_window_sec", 1.8)

        if force_outcome == "wrong":
            return EvaluationResult(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="dynamic",
                recognized_symbol="Incomplete Gesture",
                confidence=0.48,
                is_correct=False,
                status="needs_adjustment",
                feedback_message=f"Trajectory incomplete. Tip: {target_sign.get('movement', 'Follow the path')}",
                motion_progress=0.0,
                latency_ms=round((time.time() - t0) * 1000 + 12, 1)
            )

        if not is_user_moving:
            self.active_motion_start = None
            self.active_motion_sign = None
            return EvaluationResult(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="dynamic",
                recognized_symbol="Idle",
                confidence=0.0,
                is_correct=False,
                status="waiting_for_motion",
                feedback_message=f"Perform the movement: {target_sign.get('movement')}",
                motion_progress=0.0,
                latency_ms=round(random.uniform(5, 10), 1)
            )

        now = time.time()
        if self.active_motion_sign != sign_id or self.active_motion_start is None:
            self.active_motion_start = now
            self.active_motion_sign = sign_id

        elapsed = now - self.active_motion_start
        progress = min(1.0, elapsed / target_window)
        confidence = random.uniform(0.92, 0.99)

        if progress >= 1.0:
            self.active_motion_start = None
            self.active_motion_sign = None
            return EvaluationResult(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="dynamic",
                recognized_symbol=target_sign["symbol"],
                confidence=round(confidence, 3),
                is_correct=True,
                status="completed",
                feedback_message=f"Outstanding trajectory! Recognized '{target_sign['name']}'!",
                motion_progress=1.0,
                latency_ms=round(random.uniform(10, 18), 1)
            )
        else:
            return EvaluationResult(
                sign_id=sign_id,
                sign_name=sign_name,
                sign_type="dynamic",
                recognized_symbol=target_sign["symbol"],
                confidence=round(confidence, 3),
                is_correct=True,
                status="motion_in_progress",
                feedback_message=f"Tracking gesture trajectory... {int(progress * 100)}%",
                motion_progress=round(progress, 2),
                latency_ms=round(random.uniform(8, 15), 1)
            )

    def reset_state(self):
        self.active_hold_start = None
        self.active_hold_sign = None
        self.active_motion_start = None
        self.active_motion_sign = None

# Global instance
evaluator_instance = MockEvaluator()
