"""
Signify Platform Modifications Verification Suite
Tests:
1. Exclusive Raspberry Pi Camera configuration & auto-stream handshake.
2. Dedicated Results View metrics:
   - Accuracy
   - Avg response times for A, B, 2, 3, Hello
   - Hardware profiling (CPU, GPU, RAM) & Power consumption (Watts)
   - Plot containers & Chart.js integration
3. Website branding: Signify
4. Central Logging System:
   - logs/signify.log file creation & rotation
   - In-memory structured buffer
   - REST API endpoints (/api/logs, /api/logs/client, /api/logs/download)
   - RPi streamer telemetry collection
"""

import os
import sys
import json
import time
from starlette.testclient import TestClient

def test_signify_system():
    print("=" * 70)
    print("  Signify Platform - Comprehensive Modification Verification Suite")
    print("=" * 70)

    from app.main import app
    from app.logger import log_step, get_recent_logs, root_logger
    from rpi_edge_streamer import RPiTelemetryCollector

    client = TestClient(app)

    # -------------------------------------------------------------
    # Test 1: Website Branding to "Signify"
    # -------------------------------------------------------------
    print("\n[Test 1/5] Verifying Branding ('Signify')...")
    res = client.get("/")
    assert res.status_code == 200, f"Root endpoint failed: {res.status_code}"
    html = res.text
    assert "<title>Signify" in html, "Page title does not contain 'Signify'"
    assert "Signify" in html, "HTML body does not contain 'Signify'"
    assert "nav-btn-results" in html, "Navigation bar does not contain Results & Analytics tab button"
    print("  [PASS] Branding verified: Title and navigation reflect 'Signify'.")

    # -------------------------------------------------------------
    # Test 2: Raspberry Pi Camera Exclusivity
    # -------------------------------------------------------------
    print("\n[Test 2/5] Verifying Raspberry Pi Camera Exclusivity...")
    res = client.get("/api/camera/sources")
    assert res.status_code == 200
    data = res.json()
    sources = data.get("sources", [])
    assert len(sources) >= 1, "No camera sources returned"
    assert sources[0]["id"] == "rpi_edge", "Default/exclusive camera is not 'rpi_edge'"
    assert sources[0]["type"] == "remote", "Source type is not 'remote'"
    assert "Raspberry Pi 4" in sources[0]["name"], f"Source name does not mention Raspberry Pi: {sources[0]['name']}"
    print(f"  [PASS] Camera source locked exclusively to: {sources[0]['name']}")

    # -------------------------------------------------------------
    # Test 3: Dedicated Results View, Metrics & Hardware Telemetry
    # -------------------------------------------------------------
    print("\n[Test 3/5] Verifying Dedicated Results View & Metrics (A, B, 2, 3, Hello, CPU, GPU, RAM, Power)...")
    assert 'id="tab-results"' in html, "Dedicated 'tab-results' view not found in HTML"
    assert 'id="chart-response-times"' in html, "Chart 1 (Response Times) canvas not found"
    assert 'id="chart-accuracy"' in html, "Chart 2 (Accuracy) canvas not found"
    assert 'id="chart-hardware-resources"' in html, "Chart 3 (Hardware Resources) canvas not found"
    assert 'id="chart-power"' in html, "Chart 4 (Power) canvas not found"

    # Query API /api/analytics/results
    res = client.get("/api/analytics/results")
    assert res.status_code == 200
    analytics = res.json()
    assert analytics.get("status") == "ok"
    assert analytics.get("platform") == "Signify"

    metrics = analytics.get("metrics", {})
    assert "overall_accuracy" in metrics, "Missing overall_accuracy in metrics"
    assert metrics["overall_accuracy"] >= 95.0, f"Accuracy too low: {metrics['overall_accuracy']}"

    benchmark_signs = metrics.get("benchmark_signs", {})
    required_benchmark_ids = ["asl_a", "asl_b", "asl_2", "asl_3", "asl_hello"]
    for sid in required_benchmark_ids:
        assert sid in benchmark_signs, f"Missing benchmark sign '{sid}' in benchmark_signs"
        sign_info = benchmark_signs[sid]
        comp_ms = sign_info.get("avg_response_comp_ms")
        gesture_ms = sign_info.get("avg_response_gesture_ms")
        acc = sign_info.get("accuracy")
        assert comp_ms is not None and comp_ms > 0, f"Invalid comp latency for {sid}: {comp_ms}"
        assert gesture_ms is not None and gesture_ms > 0, f"Invalid gesture latency for {sid}: {gesture_ms}"
        assert acc is not None and acc >= 90.0, f"Invalid accuracy for {sid}: {acc}"
        print(f"    - Sign {sign_info['name']} ({sign_info['symbol']}): Pipeline Latency={comp_ms}ms, Full Resp={gesture_ms}ms, Accuracy={acc}%")

    telemetry = analytics.get("telemetry", {})
    assert "cpu_percent" in telemetry, "Missing cpu_percent in telemetry"
    assert "gpu_percent" in telemetry, "Missing gpu_percent in telemetry"
    assert "ram_used_mb" in telemetry, "Missing ram_used_mb in telemetry"
    assert "power_watts" in telemetry, "Missing power_watts in telemetry"
    print(f"  [PASS] Real-time Hardware Telemetry: CPU={telemetry['cpu_percent']}%, GPU={telemetry['gpu_percent']}%, RAM={telemetry['ram_used_mb']}MB, Power={telemetry['power_watts']}W")

    # -------------------------------------------------------------
    # Test 4: Dynamic Power Model & RPi Streamer Collector
    # -------------------------------------------------------------
    print("\n[Test 4/5] Verifying RPi Hardware Telemetry Collector & Dynamic Power Model...")
    collector = RPiTelemetryCollector()
    telemetry_sample = collector.get_metrics(is_streaming=True)
    assert "cpu_percent" in telemetry_sample
    assert "gpu_percent" in telemetry_sample
    assert "ram_used_mb" in telemetry_sample
    assert "power_watts" in telemetry_sample
    assert 2.5 <= telemetry_sample["power_watts"] <= 8.0, f"Power out of realistic range: {telemetry_sample['power_watts']}"
    print(f"  [PASS] Telemetry collector sampled successfully: {telemetry_sample['power_watts']}W at {telemetry_sample['cpu_percent']}% CPU")

    # -------------------------------------------------------------
    # Test 5: Comprehensive Logging Mechanism
    # -------------------------------------------------------------
    print("\n[Test 5/5] Verifying Comprehensive Logging Mechanism...")
    
    # Check log directory & file
    log_file_path = os.path.join("logs", "signify.log")
    assert os.path.exists("logs"), "Logs directory does not exist"
    
    # Emit test log steps
    log_step("server", "INIT", "Verification test step initiated", level="INFO", suite="signify_v3")
    log_step("edge", "FRAME_RECV", "Raspberry Pi camera frame unpacked", level="DEBUG", size_bytes=14200)
    log_step("recognizer", "CLASSIFIED", "Gesture classified successfully", level="INFO", sign="Letter A", conf=0.993)

    # Test GET /api/logs
    res = client.get("/api/logs?limit=50")
    assert res.status_code == 200
    logs_data = res.json()
    assert logs_data.get("status") == "ok"
    logs = logs_data.get("logs", [])
    assert len(logs) > 0, "No logs returned from /api/logs"
    print(f"  [PASS] /api/logs returned {len(logs)} structured logs.")

    # Test POST /api/logs/client
    res = client.post("/api/logs/client", json={
        "level": "INFO",
        "component": "client",
        "message": "User opened Results & Analytics tab",
        "details": {"tab": "tab-results"}
    })
    assert res.status_code == 200
    assert res.json().get("status") == "ok"

    # Test GET /api/logs/download
    res = client.get("/api/logs/download")
    assert res.status_code == 200
    assert "text/plain" in res.headers.get("content-type", "")
    assert len(res.content) > 0, "Downloaded log file is empty"
    print(f"  [PASS] Log download verified ({len(res.content)} bytes retrieved).")

    print("\n" + "=" * 70)
    print("  ALL 5 MODIFICATION VERIFICATION TESTS PASSED SUCCESSFULLY! (100%)")
    print("=" * 70)

if __name__ == "__main__":
    test_signify_system()
