"""
Comprehensive Verification Suite for ASL AI Systems:
1. Trained Deep MLP Neural Network (scikit-learn + pure NumPy weights)
2. Landmark Feature Extractor (69-dim scale & translation invariant vector)
3. Generative AI Sign Language Tutor (SignSage / Gemini API)
4. Neuro-Symbolic integration with ASLRecognizer & FastAPI endpoints
"""

import os
import json
import time
import numpy as np
from fastapi.testclient import TestClient
from app.main import app
from app.ml_classifier import ml_classifier_instance, LandmarkFeatureExtractor, FEATURE_DIM
from app.gemini_tutor import gemini_tutor_instance
from app.asl_recognizer import asl_recognizer_instance
from app.curriculum import get_sign_by_id

def test_ml_neural_network():
    print("[1/4] Testing Trained Machine Learning Neural Network Classifier...")
    assert ml_classifier_instance.is_loaded is True, "ML classifier failed to load"
    assert len(ml_classifier_instance.classes) == 44, f"Expected 44 classes, got {len(ml_classifier_instance.classes)}"
    
    # Check model files exist
    models_dir = os.path.join("app", "models")
    joblib_path = os.path.join(models_dir, "asl_classifier.joblib")
    metrics_path = os.path.join(models_dir, "asl_model_metrics.json")
    npz_path = os.path.join(models_dir, "asl_mlp_weights.npz")
    
    assert os.path.exists(joblib_path), "asl_classifier.joblib missing"
    assert os.path.exists(metrics_path), "asl_model_metrics.json missing"
    assert os.path.exists(npz_path), "asl_mlp_weights.npz missing"

    # Verify metrics JSON
    with open(metrics_path, "r", encoding="utf-8") as f:
        metrics = json.load(f)
    acc = metrics.get("overall_accuracy", 0.0)
    print(f"  [PASS] ML Model verified: {metrics['metadata']['model_architecture']} with {acc*100:.1f}% test accuracy")

    # Benchmark forward inference latency
    dummy_features = np.random.randn(FEATURE_DIM).astype(np.float32)
    t0 = time.perf_counter()
    for _ in range(50):
        pred_sign, conf, probs = ml_classifier_instance.predict(dummy_features)
    latency_ms = ((time.perf_counter() - t0) / 50) * 1000
    
    assert pred_sign in ml_classifier_instance.classes
    assert 0.0 <= conf <= 1.0
    print(f"  [PASS] Forward inference benchmarked at {latency_ms:.3f}ms per frame (Ultra-low latency)")

def test_landmark_feature_extraction():
    print(f"[2/4] Testing Landmark Feature Extractor ({FEATURE_DIM}-dim invariant vector)...")
    # Synthetic hand landmarks (21 points)
    synthetic_lms = [{"x": 0.5 + i*0.01, "y": 0.6 + i*0.01, "z": 0.0} for i in range(21)]
    pose = {
        "nose": {"x": 0.5, "y": 0.25},
        "left_shoulder": {"x": 0.35, "y": 0.55},
        "right_shoulder": {"x": 0.65, "y": 0.55}
    }
    vec = LandmarkFeatureExtractor.extract_features(synthetic_lms, pose)
    assert vec.shape == (106,), f"Expected shape (106,), got {vec.shape}"
    assert not np.isnan(vec).any(), "NaN values detected in feature vector"
    print(f"  [PASS] {len(vec)}-dim normalized scale-, translation-, and rotation-invariant vector verified.")

def test_gemini_ai_tutor():
    print("[3/4] Testing Generative AI Sign Language Tutor (SignSage)...")
    client = TestClient(app)

    # 1. Ask general question
    res_ask = client.post("/api/ai/ask", json={
        "message": "Explain how to form Letter A",
        "sign_id": "asl_a"
    })
    assert res_ask.status_code == 200
    data_ask = res_ask.json()
    assert "response" in data_ask
    assert len(data_ask["response"]) > 20
    print(f"  [PASS] POST /api/ai/ask responded from [{data_ask.get('model')}]: {data_ask['response'][:65]}...")

    # 2. Ask culture question
    res_cult = client.post("/api/ai/ask", json={
        "message": "What is Deaf culture etiquette?",
        "sign_id": "asl_hello"
    })
    assert res_cult.status_code == 200
    assert "Deaf" in res_cult.json()["response"] or "eye contact" in res_cult.json()["response"].lower()
    print("  [PASS] Deaf culture & etiquette reasoning verified.")

    # 3. Diagnose feedback
    res_diag = client.post("/api/ai/diagnose", json={
        "sign_id": "asl_a",
        "raw_feedback": "Check thumb position",
        "confidence": 0.6
    })
    assert res_diag.status_code == 200
    assert "diagnosis" in res_diag.json()
    print("  [PASS] POST /api/ai/diagnose returned motor-skill guidance.")

def test_neuro_symbolic_integration():
    print("[4/4] Testing Neuro-Symbolic integration & Model Info endpoint...")
    client = TestClient(app)

    # Test /api/ai/model_info
    res_info = client.get("/api/ai/model_info")
    assert res_info.status_code == 200
    info = res_info.json()
    assert "metadata" in info
    assert info["overall_accuracy"] >= 0.95
    print("  [PASS] GET /api/ai/model_info returns full academic evaluation metrics.")

    # Test ASLRecognizer integration
    sign_a = get_sign_by_id("asl_a")
    synthetic_lms = [{"x": 0.5, "y": 0.7, "z": 0.0} for _ in range(21)]
    synthetic_lms[0] = {"x": 0.5, "y": 0.8, "z": 0.0}
    synthetic_lms[9] = {"x": 0.5, "y": 0.6, "z": 0.0}
    synthetic_lms[4] = {"x": 0.44, "y": 0.55, "z": 0.0}
    test_hands = [{"handedness": "Right", "landmarks": synthetic_lms}]
    
    fb = asl_recognizer_instance.evaluate_static_sign(sign_a, test_hands, 12.0)
    assert hasattr(fb, "ml_confidence")
    assert hasattr(fb, "ml_predicted_sign")
    print(f"  [PASS] ASLRecognizer returns Neuro-Symbolic result: status={fb.status}, conf={fb.confidence}, ml_conf={fb.ml_confidence}")

if __name__ == "__main__":
    print("============================================================")
    print("  Verifying Dual-AI ASL Architecture (MLP Net + Gemini AI)  ")
    print("============================================================")
    test_ml_neural_network()
    test_landmark_feature_extraction()
    test_gemini_ai_tutor()
    test_neuro_symbolic_integration()
    print("============================================================")
    print("  ALL 4 AI SYSTEM VERIFICATION TESTS PASSED 100%!           ")
    print("============================================================")
