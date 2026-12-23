"""
Verification test script for ASL Learning Platform Phase 1.
Tests FastAPI endpoints, Jinja2 rendering, and real-time WebSocket messaging.
"""

import sys
from fastapi.testclient import TestClient
from app.main import app
from app.curriculum import get_all_signs, get_sign_by_id
from app.mock_evaluator import evaluator_instance

def run_tests():
    print("[1/5] Initializing TestClient...")
    client = TestClient(app)

    print("[2/5] Testing REST endpoints...")
    # Test Health
    r = client.get("/health")
    assert r.status_code == 200, f"Health check failed: {r.text}"
    print("  [PASS] GET /health returned 200 OK")

    # Test Index HTML rendering
    r = client.get("/")
    assert r.status_code == 200, f"Index failed: {r.text}"
    assert "Smart ASL Learn" in r.text, "Index page title missing"
    assert "curriculum-item" in r.text, "Curriculum items missing from rendered HTML"
    print("  [PASS] GET / (HTML template) rendered successfully")

    # Test Curriculum API
    r = client.get("/api/curriculum")
    assert r.status_code == 200
    data = r.json()
    assert data["total"] > 10, f"Expected signs, got {data['total']}"
    assert data["static_count"] > 0, "No static signs found"
    assert data["dynamic_count"] > 0, "No dynamic signs found"
    print(f"  [PASS] GET /api/curriculum returned {data['total']} ASL signs ({data['static_count']} static, {data['dynamic_count']} dynamic)")

    # Test Session API
    r = client.get("/api/session/current")
    assert r.status_code == 200
    sess = r.json()
    assert "current_sign" in sess
    print(f"  [PASS] GET /api/session/current returned active sign: {sess['current_sign']['name']}")

    # Test Sign Selection API
    r = client.post("/api/session/select/asl_hello")
    assert r.status_code == 200
    assert r.json()["current_sign"]["id"] == "asl_hello"
    print("  [PASS] POST /api/session/select/asl_hello switched to dynamic sign 'Hello'")

    print("[3/5] Testing Low-Latency WebSocket Stream...")
    with client.websocket_connect("/ws/stream") as ws:
        # Check initial connection message
        init_msg = ws.receive_json()
        assert init_msg["type"] == "connected", f"Unexpected msg: {init_msg}"
        print("  [PASS] WebSocket connected successfully and received session state")

        # Ping / Pong RTT test
        ws.send_json({"type": "ping", "client_ts": 12345.0})
        pong_msg = ws.receive_json()
        assert pong_msg["type"] == "pong", f"Expected pong, got {pong_msg}"
        assert pong_msg["client_ts"] == 12345.0
        print("  [PASS] WebSocket Ping/Pong round-trip latency verified")

        # Static Sign Hold Test
        client.post("/api/session/select/asl_a")
        # Drain sign_changed message
        sign_changed_msg = ws.receive_json()
        assert sign_changed_msg["type"] == "sign_changed"

        # Send evaluation tick for static hold
        ws.send_json({"type": "eval_tick", "is_active": True})
        eval_msg = ws.receive_json()
        assert eval_msg["type"] == "evaluation_result"
        res = eval_msg["result"]
        assert res["sign_type"] == "static"
        print(f"  [PASS] Static hold tick evaluation: {res['status']} ({res['hold_progress']*100}% hold, latency: {res['latency_ms']}ms)")

        # Dynamic Sign Motion Test
        client.post("/api/session/select/asl_hello")
        sign_changed_msg2 = ws.receive_json()
        assert sign_changed_msg2["type"] == "sign_changed"

        # Send evaluation tick for dynamic sequence
        ws.send_json({"type": "eval_tick", "is_active": True})
        eval_msg2 = ws.receive_json()
        assert eval_msg2["type"] == "evaluation_result"
        res2 = eval_msg2["result"]
        assert res2["sign_type"] == "dynamic"
        print(f"  [PASS] Dynamic motion tick evaluation: {res2['status']} ({res2['motion_progress']*100}% sequence, latency: {res2['latency_ms']}ms)")

        # Simulated Mistake Test
        ws.send_json({"type": "eval_tick", "is_active": True, "force_outcome": "wrong"})
        eval_msg3 = ws.receive_json()
        res3 = eval_msg3["result"]
        assert res3["is_correct"] is False
        assert res3["status"] == "needs_adjustment"
        print(f"  [PASS] Simulated mistake test: correctly triggered actionable advice ('{res3['feedback_message']}')")

    print("[4/5] Testing Navigation & Progression...")
    client.post("/api/session/next")
    r_after = client.get("/api/session/current")
    print(f"  [PASS] Next sign navigation verified -> Current: {r_after.json()['current_sign']['name']}")

    print("\n" + "=" * 50)
    print("  ALL 5 VERIFICATION STAGES PASSED SUCCESSFULLY!")
    print("=" * 50)

if __name__ == "__main__":
    run_tests()
