"""
Comprehensive Verification Suite for Phase 1 & Phase 2 Improvements:
1. Camera & Simulation Workflow Safety
2. Accurate Lesson Completion, Validation & Progress Persistence
3. AI Recognition Reliability & Temporal Stabilization
4. Website Redesign & Multi-Tab Structure
"""

import time
from fastapi.testclient import TestClient

from app.main import app
from app.curriculum import ASL_SIGNS, get_sign_by_id
from app.session_manager import primary_session
from app.asl_recognizer import asl_recognizer_instance, TemporalSignStabilizer
from app.mock_evaluator import EvaluationResult

def run_phase1_phase2_tests():
    print("=" * 72)
    print("  Smart ASL Platform - Phase 1 & Phase 2 System Verification Suite")
    print("=" * 72)

    client = TestClient(app)

    # -------------------------------------------------------------
    # 1. Lesson Validation & State Separation
    # -------------------------------------------------------------
    print("\n[1/4] Testing Lesson State Separation (Not Started, In Progress, Completed)...")
    
    # Reset progress to clean state
    res_reset = client.post("/api/session/progress/reset")
    assert res_reset.status_code == 200
    reset_data = res_reset.json()
    assert reset_data["stats"]["unique_completed_count"] == 0, "Initial completion count must be 0"

    # Selecting or viewing a sign must NEVER mark it as completed
    res_sel = client.post("/api/session/select/asl_b")
    assert res_sel.status_code == 200
    stats_after_select = client.get("/api/session/progress").json()["stats"]
    assert "asl_b" not in stats_after_select["completed_sign_ids"], "Viewing sign must NOT mark it completed"
    assert "asl_b" in stats_after_select["in_progress_sign_ids"], "Viewing sign must mark it as in_progress"
    assert stats_after_select["unique_completed_count"] == 0, "Completed count must remain 0"
    print("  [PASS] Sign selection correctly marks 'in_progress' and NOT 'completed'")

    # Valid completion criteria test
    valid_result = EvaluationResult(
        sign_id="asl_b",
        sign_name="Letter B",
        sign_type="static",
        recognized_symbol="B",
        confidence=0.96,
        is_correct=True,
        status="completed",
        feedback_message="Perfect hold!",
        hold_progress=1.0,
        latency_ms=12.0
    )
    primary_session.record_attempt(valid_result)
    stats_after_done = client.get("/api/session/progress").json()["stats"]
    assert "asl_b" in stats_after_done["completed_sign_ids"], "Valid completion must record sign as completed"
    assert "asl_b" not in stats_after_done["in_progress_sign_ids"], "Completed sign must be removed from in_progress"
    assert stats_after_done["unique_completed_count"] == 1
    assert stats_after_done["course_completed"] is False, "Course must NOT be marked complete until all 26 signs are done"
    print("  [PASS] Valid completion criteria correctly transitions sign to 'completed'")

    # Progress sync test
    res_sync = client.post("/api/session/progress/sync", json={
        "completed_ids": ["asl_a", "asl_b", "asl_c"],
        "in_progress_ids": ["asl_d"],
        "viewed_ids": ["asl_a", "asl_b", "asl_c", "asl_d"]
    })
    assert res_sync.status_code == 200
    sync_stats = res_sync.json()["stats"]
    assert sync_stats["unique_completed_count"] == 3
    assert "asl_d" in sync_stats["in_progress_sign_ids"]
    assert sync_stats["course_completed"] is False
    print("  [PASS] Persistent client-server progress sync verified")

    # -------------------------------------------------------------
    # 2. Camera Workflow & Stream Safety
    # -------------------------------------------------------------
    print("\n[2/4] Testing Camera Workflow & Stream Safety...")
    # WebSocket handshake returns active state without running automatic completion
    with client.websocket_connect("/ws/stream") as ws:
        init_data = ws.receive_json()
        assert init_data["type"] == "connected"
        assert "current_sign" in init_data

        # Frame stream without hand returns 'waiting_for_hand'
        import cv2, numpy as np, base64
        blank_frame = np.zeros((240, 320, 3), dtype=np.uint8)
        _, buf = cv2.imencode(".jpg", blank_frame)
        b64_str = base64.b64encode(buf).decode("utf-8")

        ws.send_json({
            "type": "camera_frame",
            "image": f"data:image/jpeg;base64,{b64_str}",
            "practice_mode": "guided"
        })
        resp = ws.receive_json()
        assert resp["type"] == "evaluation_result"
        assert resp["result"]["status"] == "waiting_for_hand"
        assert resp["result"]["hold_progress"] == 0.0
    print("  [PASS] Camera frame stream correctly requires valid hand input before initiating progress")

    # -------------------------------------------------------------
    # 3. AI Model & Temporal Stabilization
    # -------------------------------------------------------------
    print("\n[3/4] Testing AI Recognition Reliability & Temporal Stabilizer...")
    stabilizer = TemporalSignStabilizer(window_size=5, min_hits=3, min_confirmed_conf=0.80)
    
    # 1 single noisy low-confidence frame must NOT confirm
    out1 = stabilizer.add_prediction("asl_a", 0.68, "A")
    assert out1["is_confirmed"] is False
    assert out1["status"] in ("uncertain", "adjusting")
    print(f"  [PASS] Single noisy frame correctly rejected: status='{out1['status']}'")

    # Fluctuating alternating frames must NOT confirm
    stabilizer.add_prediction("asl_b", 0.70, "B")
    out3 = stabilizer.add_prediction("asl_c", 0.70, "C")
    assert out3["is_confirmed"] is False
    print(f"  [PASS] Fluctuating frames correctly rejected: status='{out3['status']}'")

    # Sustained consistent frames trigger confirmed state
    stabilizer.reset()
    stabilizer.add_prediction("asl_l", 0.85, "L")
    stabilizer.add_prediction("asl_l", 0.86, "L")
    out_sustained = stabilizer.add_prediction("asl_l", 0.88, "L")
    assert out_sustained["is_confirmed"] is True
    assert out_sustained["status"] == "recognized"
    print(f"  [PASS] Temporally consistent stream verified: status='{out_sustained['status']}' (streak={out_sustained['streak']})")

    # -------------------------------------------------------------
    # 4. Website Redesign & Multi-Tab Layout Verification
    # -------------------------------------------------------------
    print("\n[4/4] Validating Multi-Tab Website Layout & DOM Structure...")
    res_index = client.get("/")
    assert res_index.status_code == 200
    html = res_index.text

    # Verify all 5 navigation tabs exist
    required_tabs = [
        "tab-curriculum",
        "tab-practice",
        "tab-translation",
        "tab-about",
        "tab-contact"
    ]
    for tab_id in required_tabs:
        assert f'id="{tab_id}"' in html, f"Missing required tab: {tab_id}"
    print(f"  [PASS] All 5 primary navigation tabs verified in HTML layout: {required_tabs}")

    # Verify critical camera controls and feedback elements exist
    required_dom_elements = [
        "btn-toggle-webcam",
        "camera-viewport",
        "camera-status-pill",
        "webcam-video",
        "landmark-canvas",
        "ghost-overlay",
        "lesson-completion-modal",
        "btn-continue-next-lesson",
        "btn-stay-current-lesson",
        "free-translated-text",
        "free-token-chips",
        "course-progress-bar"
    ]
    for el_id in required_dom_elements:
        assert f'id="{el_id}"' in html, f"Missing required DOM element: {el_id}"
    print(f"  [PASS] All critical interactive controls verified: {len(required_dom_elements)} elements")

    print("\n" + "=" * 72)
    print("  ALL PHASE 1 & PHASE 2 VERIFICATION TESTS PASSED 100%!")
    print("=" * 72)

if __name__ == "__main__":
    run_phase1_phase2_tests()
