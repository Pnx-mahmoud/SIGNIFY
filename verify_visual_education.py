"""
Verification Script for ASL Visual Education System.
Validates:
1. Curriculum visual_guide data completeness (all 20 signs).
2. Client-side SVG illustrations in sign_svgs.js for every sign.
3. HTML template rendering of Visual Guide Studio panel and Ghost Overlay.
"""

import os
import re
import json
from fastapi.testclient import TestClient
from app.main import app
from app.curriculum import ASL_SIGNS

def test_curriculum_visual_guides():
    print("[1/3] Validating Curriculum Visual Guide data...")
    assert len(ASL_SIGNS) >= 26, f"Expected at least 26 signs, got {len(ASL_SIGNS)}"
    for sign in ASL_SIGNS:
        assert "visual_guide" in sign, f"Sign {sign['id']} missing visual_guide"
        vg = sign["visual_guide"]
        assert "handshape_name" in vg and len(vg["handshape_name"]) > 0, f"Missing handshape_name for {sign['id']}"
        assert "checklist" in vg and len(vg["checklist"]) >= 2, f"Checklist too short for {sign['id']}"
        assert "steps" in vg and len(vg["steps"]) >= 2, f"Steps too short for {sign['id']}"
        assert "dont_confuse_with" in vg and len(vg["dont_confuse_with"]) > 0, f"Missing dont_confuse_with for {sign['id']}"
        for item in vg["checklist"]:
            assert "label" in item and "detail" in item and "type" in item
    print(f"  [PASS] All {len(ASL_SIGNS)} signs contain rich visual guide instructions and checklists.")

def test_sign_svgs_assets():
    print("[2/3] Validating Vector SVG illustrations in sign_svgs.js...")
    svg_path = os.path.join("app", "static", "js", "sign_svgs.js")
    assert os.path.exists(svg_path), "sign_svgs.js does not exist"
    content = open(svg_path, "r", encoding="utf-8").read()
    
    for sign in ASL_SIGNS:
        sign_id = sign["id"]
        pattern = rf'"{sign_id}"\s*:\s*`([^`]+)`'
        match = re.search(pattern, content)
        assert match is not None, f"SVG markup missing for {sign_id} in sign_svgs.js"
        svg_code = match.group(1).strip()
        assert "<svg" in svg_code and "</svg>" in svg_code, f"Invalid SVG for {sign_id}"
    print(f"  [PASS] All {len(ASL_SIGNS)} signs have verified valid SVG vector illustrations.")

def test_html_and_client_integration():
    print("[3/3] Validating HTML Studio layout & Client integration...")
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    html = response.text
    
    # Check elements exist in HTML
    required_ids = [
        "visual-guide-svg-container",
        "visual-handshape-name",
        "visual-checklist",
        "visual-steps",
        "visual-dont-confuse",
        "ghost-overlay",
        "btn-toggle-ghost"
    ]
    for el_id in required_ids:
        assert f'id="{el_id}"' in html, f"Missing element id={el_id} in index.html"
    
    # Check scripts loaded
    assert 'sign_svgs.js' in html
    assert 'app.js' in html
    assert 'window.INITIAL_SIGN' in html
    
    # Check initial sign JSON is valid
    match = re.search(r'window\.INITIAL_SIGN\s*=\s*(\{.*?\});', html, re.DOTALL)
    assert match is not None, "window.INITIAL_SIGN not found in index.html"
    parsed_initial = json.loads(match.group(1))
    assert parsed_initial["id"] == "asl_a"
    assert "visual_guide" in parsed_initial
    
    print("  [PASS] Visual Guide studio layout, ghost overlay, and initial state verified.")

if __name__ == "__main__":
    print("============================================================")
    print("  Verifying ASL Visual Educational Guide & Ghost Matching   ")
    print("============================================================")
    test_curriculum_visual_guides()
    test_sign_svgs_assets()
    test_html_and_client_integration()
    print("============================================================")
    print("  ALL VISUAL EDUCATION TESTS PASSED 100%!                   ")
    print("============================================================")
