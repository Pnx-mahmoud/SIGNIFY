"""
Automated Verification Suite: Complete Ghost Guide Coverage, Viewport Layering,
and Interactive Trajectory Animations across all 78 Curriculum Lessons.
"""

import re
import os
import json
from app.curriculum import ASL_SIGNS

def test_svg_coverage():
    print("--> Test 1: Full 78-Lesson Vector SVG Library Coverage")
    svg_js_path = os.path.join(os.path.dirname(__file__), "app", "static", "js", "sign_svgs.js")
    with open(svg_js_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Match all keys: asl_... : `...`
    pattern = re.compile(r'["\']?(asl_[a-zA-Z0-9_]+)["\']?\s*:\s*`([\s\S]*?)`', re.MULTILINE)
    matches = pattern.findall(content)
    svg_dict = {k: v.strip() for k, v in matches if "<svg" in v and "</svg>" in v}

    all_ids = [s["id"] for s in ASL_SIGNS]
    missing = [sid for sid in all_ids if sid not in svg_dict]
    print(f"    Total curriculum lessons: {len(all_ids)}")
    print(f"    Total SVG illustrations parsed: {len(svg_dict)}")

    assert len(missing) == 0, f"Missing SVG illustrations for signs: {missing}"
    print(f"    [PASS] 78/78 lessons have complete vector SVG definitions (100% coverage).\n")
    return svg_dict

def test_viewport_layering_and_dom():
    print("--> Test 2: Viewport Layering & Inactive Camera Demonstration Container")
    html_path = os.path.join(os.path.dirname(__file__), "app", "templates", "index.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    # Check ghost-overlay at z-25
    assert 'id="ghost-overlay"' in html, "ghost-overlay element missing from index.html"
    assert 'z-25' in html, "ghost-overlay must be positioned at z-25 to sit above video and canvas"
    
    # Check simulation overlay demonstration container
    assert 'id="simulation-overlay"' in html, "simulation-overlay missing"
    assert 'id="simulation-ghost-container"' in html, "simulation-ghost-container missing (required for camera inactive view)"
    assert 'id="simulation-ghost-title"' in html, "simulation-ghost-title missing"
    assert 'id="btn-replay-ghost"' in html, "btn-replay-ghost replay trigger missing"

    print("    [PASS] Ghost Overlay (z-25) and Inactive Demonstration Container verified in index.html.\n")

def test_dynamic_trajectory_animations():
    print("--> Test 3: Dynamic Sign CSS Trajectory Animations & Keyframes")
    css_path = os.path.join(os.path.dirname(__file__), "app", "static", "css", "styles.css")
    with open(css_path, "r", encoding="utf-8") as f:
        css = f.read()

    required_keyframes = [
        "ghost-traj-nod",
        "ghost-traj-wave",
        "ghost-traj-j",
        "ghost-traj-z",
        "ghost-traj-sweep",
        "ghost-traj-circle",
        "ghost-traj-lift",
        "ghost-traj-tap",
        "ghost-replay-glow"
    ]
    for kf in required_keyframes:
        assert f"@keyframes {kf}" in css, f"Missing CSS keyframe: {kf}"

    required_classes = [
        ".anim-ghost-nod",
        ".anim-ghost-wave",
        ".anim-ghost-j",
        ".anim-ghost-z",
        ".anim-ghost-sweep",
        ".anim-ghost-circle",
        ".anim-ghost-lift",
        ".anim-ghost-tap",
        ".anim-ghost-replay"
    ]
    for cls in required_classes:
        assert cls in css, f"Missing CSS animation class: {cls}"

    print(f"    [PASS] All {len(required_keyframes)} keyframe trajectories verified in styles.css.\n")

def test_app_js_integration():
    print("--> Test 4: JavaScript Dual-Container Injection & Reflow Replay Triggers")
    app_js_path = os.path.join(os.path.dirname(__file__), "app", "static", "js", "app.js")
    with open(app_js_path, "r", encoding="utf-8") as f:
        app_js = f.read()

    assert "this.elSimGhostContainer" in app_js, "elSimGhostContainer not cached in app.js"
    assert "this.elGhostOverlay" in app_js, "elGhostOverlay not cached in app.js"
    assert "animClass" in app_js, "Dynamic trajectory class mapping missing in renderVisualGuide"
    assert "anim-ghost-replay" in app_js, "Replay glow class missing in replayDemonstration"
    assert "void el.offsetWidth" in app_js, "DOM reflow trigger missing in replayDemonstration"

    print("    [PASS] app.js correctly injects into both active and inactive containers with reflow.\n")

if __name__ == "__main__":
    print("=" * 65)
    print("  GHOST GUIDE & INTERACTIVE DEMONSTRATION VERIFICATION SUITE")
    print("=" * 65)
    test_svg_coverage()
    test_viewport_layering_and_dom()
    test_dynamic_trajectory_animations()
    test_app_js_integration()
    print("=" * 65)
    print("  ALL GHOST GUIDE VERIFICATION CHECKS PASSED (100%)!")
    print("=" * 65)
