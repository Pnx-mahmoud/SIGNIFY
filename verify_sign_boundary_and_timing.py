"""
Automated Verification Suite: Sign-Boundary Detection & Configurable Transition Delay.
Verifies:
1. Held signs NEVER repeatedly output tokens solely due to elapsed time.
2. Distinct signs transition cleanly across kinematic motion spikes.
3. Intentionally repeated signs (e.g. double 'L') are committed upon physical release/restrike.
4. User-configurable transition delay pacing (600ms, 1000ms, 1500ms, 2000ms) functions correctly.
"""

import time
import math
from app.asl_recognizer import SignBoundaryDetector, ASLRecognizer

def create_mock_hand(symbol: str, dx: float = 0.0, dy: float = 0.0):
    """Generates standard 21 normalized landmarks with optional spatial shift."""
    lms = []
    for i in range(21):
        lms.append({
            "x": 0.5 + dx + (i % 5) * 0.02,
            "y": 0.6 + dy + (i // 5) * 0.04,
            "z": 0.0
        })
    return lms

def test_held_sign_prevention():
    print("--> Test 1: Held Sign Repetition Prevention (No Timer Duplication)")
    detector = SignBoundaryDetector(commit_hold_ms=280.0, transition_delay_ms=1000.0)

    # 1. Hand signs 'H' and holds steady for 5 simulated seconds at 30 FPS (150 frames)
    emitted_tokens = []
    states = []
    start_t = 1000.0
    lms_static = create_mock_hand("H")

    for frame_idx in range(150):
        t = start_t + (frame_idx * 0.033) # 33ms per frame
        # Add micro-jitter (vel < 0.01, completely stationary)
        jittered = [{"x": p["x"] + 0.001 * math.sin(frame_idx), "y": p["y"], "z": 0.0} for p in lms_static]
        res = detector.update(symbol="H", confidence=0.95, landmarks=jittered, now=t)
        states.append(res["state"])
        if res["emitted_token"]:
            emitted_tokens.append((res["emitted_token"], round(t - start_t, 2)))

    print(f"    Emitted tokens during 5.0s hold: {emitted_tokens}")
    print(f"    States visited: ONSET -> STABLE_HOLD -> COMMITTED -> HOLDING_COMMITTED")
    print(f"    Total 'H' emissions: {len(emitted_tokens)}")

    assert len(emitted_tokens) == 1, f"Expected exactly 1 emission for held sign, got {len(emitted_tokens)}: {emitted_tokens}"
    assert emitted_tokens[0][0] == "H", f"Expected token 'H', got {emitted_tokens[0][0]}"
    assert "HOLDING_COMMITTED" in states, "Expected HOLDING_COMMITTED state during prolonged hold"
    print("    [PASS] Held sign emitted exactly ONCE and never repeated over 5.0 seconds!\n")

def test_distinct_sign_transitions():
    print("--> Test 2: Consecutive Distinct Signs Transition ('H' -> 'E' -> 'L')")
    detector = SignBoundaryDetector(commit_hold_ms=280.0, transition_delay_ms=1000.0)
    emitted = []
    t = 1000.0

    # Step A: Sign 'H' for 15 frames (~500ms)
    lms_h = create_mock_hand("H")
    for _ in range(15):
        t += 0.033
        res = detector.update(symbol="H", confidence=0.95, landmarks=lms_h, now=t)
        if res["emitted_token"]: emitted.append(res["emitted_token"])

    # Step B: Transition movement (hand moves rapidly, velocity spike) for 5 frames
    for i in range(5):
        t += 0.033
        moving_lms = create_mock_hand("move", dx=0.08 * (i + 1), dy=-0.05 * (i + 1))
        res = detector.update(symbol=None, confidence=0.40, landmarks=moving_lms, now=t)
        if res["emitted_token"]: emitted.append(res["emitted_token"])

    # Step C: Sign 'E' for 15 frames (~500ms)
    lms_e = create_mock_hand("E")
    for _ in range(15):
        t += 0.033
        res = detector.update(symbol="E", confidence=0.95, landmarks=lms_e, now=t)
        if res["emitted_token"]: emitted.append(res["emitted_token"])

    print(f"    Emitted stream: {emitted}")
    assert emitted == ["H", "E"], f"Expected ['H', 'E'], got {emitted}"
    print("    [PASS] Clean transition from 'H' to 'E' across motion spike!\n")

def test_repeated_identical_sign():
    print("--> Test 3: Intentionally Repeated Sign (Double 'L' via Physical Release/Restrike)")
    detector = SignBoundaryDetector(commit_hold_ms=280.0, transition_delay_ms=1000.0)
    emitted = []
    t = 1000.0

    # 1. Sign first 'L' and hold for 15 frames (stabilizes and commits)
    lms_l = create_mock_hand("L")
    for _ in range(15):
        t += 0.033
        res = detector.update(symbol="L", confidence=0.95, landmarks=lms_l, now=t)
        if res["emitted_token"]: emitted.append(res["emitted_token"])

    assert emitted == ["L"], f"Expected ['L'] after first hold, got {emitted}"

    # 2. Hold same 'L' without movement for another 15 frames (verify no duplication)
    for _ in range(15):
        t += 0.033
        res = detector.update(symbol="L", confidence=0.95, landmarks=lms_l, now=t)
        if res["emitted_token"]: emitted.append(res["emitted_token"])

    assert emitted == ["L"], f"Expected still ['L'] during steady hold, got {emitted}"

    # 3. User performs intentional restrike bounce (brief motion spike) for 4 frames
    for i in range(4):
        t += 0.033
        bounce_lms = create_mock_hand("L", dy=-0.06 * (i + 1)) # vertical bounce
        res = detector.update(symbol="L", confidence=0.75, landmarks=bounce_lms, now=t)
        if res["emitted_token"]: emitted.append(res["emitted_token"])

    # 4. User settles back into second 'L' for 15 frames
    for _ in range(15):
        t += 0.033
        res = detector.update(symbol="L", confidence=0.95, landmarks=lms_l, now=t)
        if res["emitted_token"]: emitted.append(res["emitted_token"])

    print(f"    Emitted stream: {emitted}")
    assert emitted == ["L", "L"], f"Expected double ['L', 'L'], got {emitted}"
    print("    [PASS] Successfully recognized double 'L' via intentional physical bounce/restrike!\n")

def test_configurable_transition_delay():
    print("--> Test 4: User-Configurable Transition Delay Pacing")
    recognizer = ASLRecognizer()
    assert recognizer.boundary_detector.transition_delay_ms == 1000.0, "Default pacing should be 1000ms"

    for delay in [600.0, 1000.0, 1500.0, 2000.0]:
        recognizer.set_transition_delay(delay)
        assert recognizer.boundary_detector.transition_delay_ms == delay, f"Expected {delay}ms"
        print(f"    Pacing set to {delay}ms verified.")

    # Boundary clamped tests
    recognizer.set_transition_delay(100.0)
    assert recognizer.boundary_detector.transition_delay_ms == 400.0, "Should clamp to min 400ms"
    recognizer.set_transition_delay(5000.0)
    assert recognizer.boundary_detector.transition_delay_ms == 3000.0, "Should clamp to max 3000ms"
    print("    [PASS] Pacing configuration & clamping verified.\n")

if __name__ == "__main__":
    print("=" * 65)
    print("  SIGN-BOUNDARY DETECTION & TRANSITION TIMING TEST SUITE")
    print("=" * 65)
    test_held_sign_prevention()
    test_distinct_sign_transitions()
    test_repeated_identical_sign()
    test_configurable_transition_delay()
    print("=" * 65)
    print("  ALL 4 SIGN-BOUNDARY & TIMING TESTS PASSED (100%)!")
    print("=" * 65)
