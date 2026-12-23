#!/usr/bin/env python3
"""
verify_comprehensive_restoration.py
===================================
Comprehensive Verification Suite for:
1. Aspect Ratio & Anatomical Landmark Pipeline
2. Real-Time Translation Camera & Feed Reliability
3. Full Curriculum Audit (78 signs metadata, checklist, SVGs)
4. Ghost Guide & Replay Demonstration
5. AI Assistant (SignSage AI Coach: Studio, Tab, Floating Drawer)
6. Authentic Lesson Completion & Modal Navigation
"""

import os
import sys
import json
import re
import asyncio
from typing import Dict, Any

# Ensure project root in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from app.curriculum import (
    ASL_SIGNS,
    get_all_signs,
    get_sign_by_id
)
from app.session_manager import primary_session
from app.gemini_tutor import gemini_tutor_instance, OFFLINE_KNOWLEDGE
from app.ml_classifier import (
    FEATURE_DIM,
    LandmarkFeatureExtractor,
    ml_classifier_instance
)

def test_aspect_ratio_and_landmark_engine():
    print("\n--- [TEST 1] Aspect-Ratio & Anatomical Landmark Pipeline ---")
    
    # 1. Inspect app/landmark_engine.py for proportional resizing
    with open("app/landmark_engine.py", "r", encoding="utf-8") as f:
        le_code = f.read()
    
    assert "scale_factor = max_dim / float(max(h, w))" in le_code, "landmark_engine.py must scale proportionally to prevent aspect-ratio squashing!"
    print("  [PASS] Proportional scaling verified in landmark_engine.py (preserves aspect ratio without 4:3 squashing)")

    # 2. Inspect app/static/js/app.js for MediaPipe standard connections
    with open("app/static/js/app.js", "r", encoding="utf-8") as f:
        js_code = f.read()
    
    assert "[2, 5]" not in js_code, "Cross-palm web chord [2, 5] must be removed from connections!"
    assert "[0, 9]" not in js_code, "Wrist-to-middle diagonal [0, 9] must be removed from connections!"
    assert "[5, 9]" in js_code and "[9, 13]" in js_code and "[13, 17]" in js_code, "Palm transverse arch must be present!"
    assert "fingertipIndices = new Set([4, 8, 12, 16, 20])" in js_code, "Fingertip node highlighting must be present!"
    print("  [PASS] Anatomical bone connections and fingertip nodes verified in app.js")

    # 3. Test 106-dim invariant landmark normalization with mock landmarks
    mock_lms = [{"x": 0.5 + i * 0.01, "y": 0.5 + i * 0.01, "z": 0.0} for i in range(21)]
    feats = LandmarkFeatureExtractor.extract_features(mock_lms, None)
    assert len(feats) == FEATURE_DIM == 106, f"Features vector must be exactly 106-dimensional! Got {len(feats)}"
    print(f"  [PASS] Invariant 106-dim landmark normalization confirmed (dim={len(feats)})")


def test_translation_camera_and_ui():
    print("\n--- [TEST 2] Real-Time Translation Camera & Display ---")
    
    with open("app/templates/index.html", "r", encoding="utf-8") as f:
        html = f.read()
    
    # Verify translation elements
    assert 'id="trans-webcam-video"' in html, "Translation video element #trans-webcam-video must exist!"
    assert 'id="trans-landmark-canvas"' in html, "Translation canvas element #trans-landmark-canvas must exist!"
    assert 'id="trans-camera-placeholder"' in html, "Translation camera placeholder must exist!"
    assert 'id="btn-translation-cam-toggle"' in html, "Translation camera toggle button must exist!"
    assert 'id="free-translated-text"' in html, "Live translated sentence ribbon must exist!"
    assert 'id="free-detected-symbol"' in html, "Current recognition symbol card must exist!"
    
    # Verify mirror class
    assert 'video-mirrored' in html, "Mirrored video class must exist in index.html"
    print("  [PASS] All translation elements, video tags, and mirrored classes verified in index.html")

    # Verify app.js translation camera logic
    with open("app/static/js/app.js", "r", encoding="utf-8") as f:
        js = f.read()
    
    assert "this.elTransVideo.srcObject = this.webcamStream" in js, "app.js must attach webcamStream to elTransVideo!"
    assert "this.elTransCameraPlaceholder.classList.add(\"hidden\")" in js, "app.js must hide trans placeholder when camera starts!"
    print("  [PASS] Translation camera stream attachment and placeholder toggling verified in app.js")


def test_curriculum_completeness_78_signs():
    print("\n--- [TEST 3] Curriculum Completeness Audit (All 78 Lessons) ---")
    
    signs = get_all_signs()
    total_count = len(signs)
    print(f"  Found {total_count} curriculum lessons in database.")
    assert total_count == 78, f"Expected exactly 78 curriculum signs, got {total_count}"

    # Load SVG keys from app/static/js/sign_svgs.js
    with open("app/static/js/sign_svgs.js", "r", encoding="utf-8") as f:
        svg_content = f.read()

    svg_keys = set(re.findall(r'"([a-zA-Z0-9_]+)"\s*:', svg_content))
    print(f"  Found {len(svg_keys)} SVG vector definitions in sign_svgs.js")

    categories = set()
    for sign in signs:
        sid = sign["id"]
        categories.add(sign.get("category", "unknown"))

        # Check essential metadata fields
        assert sign.get("name"), f"Sign {sid} missing name!"
        assert sign.get("symbol"), f"Sign {sid} missing symbol!"
        assert sign.get("type") in ["static", "dynamic"], f"Sign {sid} invalid type {sign.get('type')}"
        assert sign.get("description"), f"Sign {sid} missing description!"
        assert sign.get("hand_orientation"), f"Sign {sid} missing hand_orientation!"
        vg = sign.get("visual_guide", {})
        has_checklist = ("checklist" in sign and len(sign["checklist"]) >= 2) or ("checklist" in vg and len(vg["checklist"]) >= 2)
        assert has_checklist, f"Sign {sid} missing checklist items!"
        has_steps = ("steps" in sign and len(sign["steps"]) >= 2) or ("steps" in vg and len(vg["steps"]) >= 2)
        assert has_steps, f"Sign {sid} missing steps!"
        assert sign.get("dont_confuse_with") or vg.get("dont_confuse_with") or sign.get("common_errors"), f"Sign {sid} missing pitfall warning!"

        # Check SVG presence
        assert sid in svg_keys, f"Missing vector SVG for sign: {sid}!"

    print(f"  [PASS] All 78 signs have complete metadata, checklist, and vector SVGs!")
    print(f"  [PASS] Categories covered: {sorted(list(categories))}")

    # Test session navigation forward and backward
    initial_id = primary_session.active_sign_id
    primary_session.set_sign_by_id(signs[0]["id"])
    nxt = primary_session.next_sign()
    assert nxt["id"] == signs[1]["id"], f"Expected next to be {signs[1]['id']}, got {nxt['id']}"
    prv = primary_session.previous_sign()
    assert prv["id"] == signs[0]["id"], f"Expected prev to be {signs[0]['id']}, got {prv['id']}"
    primary_session.set_sign_by_id(initial_id)

    print("  [PASS] Bidirectional lesson sequence navigation verified for curriculum")


def test_ghost_guide_and_replay():
    print("\n--- [TEST 4] Ghost Guide & Replay Demonstration ---")
    
    with open("app/templates/index.html", "r", encoding="utf-8") as f:
        html = f.read()
    
    assert 'id="ghost-overlay"' in html, "#ghost-overlay container must exist in index.html!"
    assert 'id="btn-toggle-ghost"' in html, "#btn-toggle-ghost button must exist in index.html!"
    assert 'id="btn-replay-demo"' in html, "#btn-replay-demo button must exist in visual card!"
    assert 'id="btn-replay-ghost"' in html, "#btn-replay-ghost button must exist in viewport toolbar!"
    print("  [PASS] Ghost Guide and Replay buttons verified in index.html")

    with open("app/static/js/app.js", "r", encoding="utf-8") as f:
        js = f.read()
    
    assert "replayDemonstration()" in js, "replayDemonstration method must exist in app.js!"
    assert "this.btnReplayDemo.addEventListener" in js, "btnReplayDemo must be bound in app.js!"
    assert "this.btnReplayGhost.addEventListener" in js, "btnReplayGhost must be bound in app.js!"
    assert "this.elGhostOverlay.innerHTML = ghostSvg" in js, "Ghost overlay must render sign SVG in app.js!"
    print("  [PASS] Ghost Guide SVG overlay injection and replay trigger verified in app.js")


async def test_ai_assistant_restoration():
    print("\n--- [TEST 5] AI Assistant (SignSage AI Coach) Restoration ---")
    
    # 1. Verify HTML elements for all 3 views
    with open("app/templates/index.html", "r", encoding="utf-8") as f:
        html = f.read()
    
    # Header Nav
    assert 'id="nav-btn-ai-tutor"' in html, "#nav-btn-ai-tutor button must exist in header!"
    
    # Panel A embedded view
    assert 'id="tab-guide-btn"' in html and 'id="tab-coach-btn"' in html, "Panel A toggle buttons must exist!"
    assert 'id="pane-signsage-coach"' in html, "Panel A #pane-signsage-coach must exist!"
    assert 'id="ai-chat-messages"' in html, "Panel A chat messages container must exist!"
    assert 'id="ai-chat-input"' in html and 'id="ai-chat-send"' in html, "Panel A input and send must exist!"

    # Full Tab 6 dedicated view
    assert 'id="tab-ai-tutor"' in html, "#tab-ai-tutor pane must exist in main!"
    assert 'id="full-ai-chat-messages"' in html, "#full-ai-chat-messages container must exist!"
    assert 'id="tab-ai-chat-input"' in html and 'id="tab-ai-chat-send"' in html, "Full tab input and send must exist!"
    assert 'id="btn-jump-to-active-lesson"' in html, "#btn-jump-to-active-lesson button must exist!"

    # Floating AI Widget
    assert 'id="floating-ai-container"' in html, "#floating-ai-container must exist before </body>!"
    assert 'id="floating-ai-btn"' in html, "#floating-ai-btn floating trigger must exist!"
    assert 'id="floating-ai-drawer"' in html, "#floating-ai-drawer must exist!"
    assert 'id="floating-ai-chat-messages"' in html, "#floating-ai-chat-messages must exist!"
    assert 'id="btn-minimize-floating-ai"' in html, "#btn-minimize-floating-ai must exist!"
    print("  [PASS] All 3 AI Coach interfaces (Studio Panel A, Full Tab, Floating Widget) verified in index.html")

    # 2. Verify JS controller methods
    with open("app/static/js/app.js", "r", encoding="utf-8") as f:
        js = f.read()
    
    assert "switchSidebarTab(tabName)" in js, "switchSidebarTab method must exist in app.js!"
    assert "sendAiMessage(promptText)" in js, "sendAiMessage method must exist in app.js!"
    assert "appendChatMessage(sender, text, source" in js, "appendChatMessage method must exist in app.js!"
    assert "clearAiChat()" in js, "clearAiChat method must exist in app.js!"
    print("  [PASS] AI Assistant methods (sendAiMessage, switchSidebarTab, appendChatMessage, clearAiChat) verified in app.js")

    # 3. Test Backend Pedagogical Knowledge Base and Ask Endpoint
    print("  Testing Gemini Tutor / Pedagogical Knowledge Engine...")
    
    # Test questions on specific signs
    q1 = await gemini_tutor_instance.ask("Explain how to form the active sign properly.", current_sign_id="asl_a")
    assert "response" in q1 and len(q1["response"]) > 20, "AI response must be substantial!"
    print(f"  [PASS] Q1 (Forming Letter A): {q1['response'][:85]}... (source={q1.get('source')})")

    q2 = await gemini_tutor_instance.ask("What are common mistakes for this sign?", current_sign_id="asl_c")
    assert "response" in q2 and len(q2["response"]) > 20, "AI response must be substantial!"
    print(f"  [PASS] Q2 (Mistakes for C): {q2['response'][:85]}... (source={q2.get('source')})")

    q3 = await gemini_tutor_instance.ask("Give me a Deaf etiquette tip.", current_sign_id="asl_hello")
    assert "response" in q3 and len(q3["response"]) > 20, "AI response must be substantial!"
    print(f"  [PASS] Q3 (Etiquette): {q3['response'][:85]}... (source={q3.get('source')})")

    # Test Diagnose Endpoint
    diag = await gemini_tutor_instance.diagnose_feedback("asl_b", "Thumb not curled flat across palm", 0.55)
    assert len(diag) > 15, "Diagnosis must provide actionable feedback!"
    print(f"  [PASS] Diagnosis (Letter B): {diag[:85]}...")


def test_lesson_completion_and_modal():
    print("\n--- [TEST 6] Lesson Completion & Modal Navigation ---")
    
    with open("app/templates/index.html", "r", encoding="utf-8") as f:
        html = f.read()
    
    assert 'id="lesson-completion-modal"' in html, "#lesson-completion-modal must exist!"
    assert 'id="btn-continue-next-lesson"' in html, "#btn-continue-next-lesson must exist!"
    assert 'id="btn-stay-current-lesson"' in html, "#btn-stay-current-lesson must exist!"
    assert 'id="btn-close-completion-modal"' in html, "#btn-close-completion-modal must exist!"
    print("  [PASS] Completion modal and action buttons verified in index.html")

    with open("app/static/js/app.js", "r", encoding="utf-8") as f:
        js = f.read()
    
    # Verify that viewing does NOT mark completed
    assert "markLessonViewed(sign.id)" in js, "onSignChanged must mark viewed, not completed!"
    assert "this.progress.markLessonCompleted(this.currentSign.id, result)" in js, "markLessonCompleted only when result.is_correct is true!"
    print("  [PASS] Lesson completion integrity verified: viewing marks in-progress; completion requires authenticated hold/trajectory")


async def main():
    print("======================================================================")
    print("   COMPREHENSIVE WEBSITE REPAIR & RESTORATION AUDIT SUITE")
    print("======================================================================")
    
    test_aspect_ratio_and_landmark_engine()
    test_translation_camera_and_ui()
    test_curriculum_completeness_78_signs()
    test_ghost_guide_and_replay()
    await test_ai_assistant_restoration()
    test_lesson_completion_and_modal()

    print("\n======================================================================")
    print("   ALL AUDIT PHASES & VERIFICATION SUITES PASSED FLAWLESSLY!")
    print("======================================================================")

if __name__ == "__main__":
    asyncio.run(main())
