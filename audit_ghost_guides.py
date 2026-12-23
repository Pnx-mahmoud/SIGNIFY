import os
import sys
import re
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app.curriculum import ASL_SIGNS

def audit():
    with open("app/static/js/sign_svgs.js", "r", encoding="utf-8") as f:
        svg_code = f.read()

    curric_map = {s["id"]: s for s in ASL_SIGNS}
    svg_entries = re.findall(r'"([a-zA-Z0-9_]+)"\s*:\s*`([\s\S]*?)`', svg_code)
    svg_dict = {k: v.strip() for k, v in svg_entries}

    print(f"Total Curriculum Signs: {len(curric_map)}")
    print(f"Total Parsed SVGs: {len(svg_dict)}")

    missing = set(curric_map.keys()) - set(svg_dict.keys())
    print(f"Missing from SVGs: {missing}")

    # Inspect each sign
    working_count = 0
    issues = []
    dynamic_without_motion = []

    for sid, sign in curric_map.items():
        svg = svg_dict.get(sid, "")
        if not svg:
            issues.append(f"{sid}: Missing SVG entirely")
            continue
        
        is_dynamic = sign.get("type") == "dynamic"
        has_svg_tag = "<svg" in svg and "</svg>" in svg
        has_paths = "<path" in svg or "<rect" in svg or "<circle" in svg

        if not (has_svg_tag and has_paths):
            issues.append(f"{sid}: Malformed SVG structure")
            continue

        if is_dynamic:
            # Check for motion cues, animated paths, arrows, or keyframe triggers
            has_motion = ("motion-arrow" in svg or "animate" in svg or "class=" in svg or "stroke-dasharray" in svg or "polygon" in svg)
            if not has_motion:
                dynamic_without_motion.append(sid)

        working_count += 1

    print(f"\nAudit Summary:")
    print(f"  Valid SVG structure: {working_count}/{len(curric_map)}")
    print(f"  Issues found: {len(issues)}")
    if issues:
        for iss in issues:
            print(f"    - {iss}")
    print(f"  Dynamic signs without motion cues: {len(dynamic_without_motion)}")
    if dynamic_without_motion:
        print(f"    - {dynamic_without_motion}")

if __name__ == "__main__":
    audit()
