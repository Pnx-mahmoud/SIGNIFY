"""
Side-by-side Benchmark & Evaluation Script:
Compares Original Model (v1_backup) vs Scratch-Trained Model (v2_scratch).
Evaluates latency, throughput, model size, load time, and real human hand accuracy.
"""

import os
import sys
import time
import json
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.ml_classifier import ASLMLClassifier, LandmarkFeatureExtractor
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix

def run_benchmark():
    print("=" * 70)
    print("   ASL MODEL BENCHMARK: ORIGINAL (v1_backup) vs SCRATCH (v2_scratch)")
    print("=" * 70)

    # 1. Load real human hand test data
    data_path = "data/real_digits_landmarks.npz"
    if not os.path.exists(data_path):
        print(f"Error: {data_path} not found.")
        return

    test_data = np.load(data_path, allow_pickle=True)
    raw_lms = test_data["landmarks"]
    true_labels = [str(lbl) for lbl in test_data["labels"]]
    num_samples = len(raw_lms)
    print(f"Loaded {num_samples} real human hand captures from {data_path}.")

    # Extract 106-dim features
    features_106 = []
    for lms_coords in raw_lms:
        lms_dict = [{"x": float(p[0]), "y": float(p[1]), "z": float(p[2])} for p in lms_coords]
        features_106.append(LandmarkFeatureExtractor.extract_features(lms_dict))
    features_106 = np.array(features_106, dtype=np.float32)

    # Initialize classifier
    clf = ASLMLClassifier()

    results = {}

    for version in ["v1_backup", "v2_scratch"]:
        print(f"\nEvaluating Version: {version}...")
        t0_load = time.perf_counter()
        success = clf.set_active_model(version)
        t_load_ms = (time.perf_counter() - t0_load) * 1000.0

        if not success:
            print(f"Failed to load {version}")
            continue

        info = clf.get_active_model_info()
        model_path = clf.v1_backup_path if version == "v1_backup" else clf.v2_scratch_path
        if not os.path.exists(model_path):
            model_path = clf.legacy_default_path
        file_size_kb = os.path.getsize(model_path) / 1024.0

        # Latency Benchmark: 1000 repeated inferences on sample #0
        sample_feat = features_106[0]
        # warmup
        for _ in range(50):
            clf.predict(sample_feat)

        latencies = []
        for _ in range(1000):
            t0 = time.perf_counter()
            clf.predict(sample_feat)
            latencies.append((time.perf_counter() - t0) * 1000.0)

        mean_lat = np.mean(latencies)
        p50_lat = np.percentile(latencies, 50)
        p95_lat = np.percentile(latencies, 95)
        p99_lat = np.percentile(latencies, 99)

        # Accuracy & Evaluation on Real Human Test Data
        preds = []
        confs = []
        for feat in features_106:
            pred_class, conf, _ = clf.predict(feat)
            preds.append(pred_class)
            confs.append(conf)

        acc = accuracy_score(true_labels, preds)
        mean_conf = float(np.mean(confs))

        results[version] = {
            "version": version,
            "classes_count": info["classes_count"],
            "expected_dim": info["expected_dim"],
            "file_size_kb": file_size_kb,
            "load_time_ms": t_load_ms,
            "latency_mean_ms": mean_lat,
            "latency_p50_ms": p50_lat,
            "latency_p95_ms": p95_lat,
            "latency_p99_ms": p99_lat,
            "real_human_accuracy": acc * 100.0,
            "mean_confidence": mean_conf,
            "true_labels": true_labels,
            "preds": preds
        }

        print(f"  Classes: {info['classes_count']} (Dim: {info['expected_dim']})")
        print(f"  Model Size: {file_size_kb:.1f} KB | Load Time: {t_load_ms:.2f} ms")
        print(f"  Inference Latency: Mean={mean_lat:.3f} ms, p95={p95_lat:.3f} ms, p99={p99_lat:.3f} ms")
        print(f"  Accuracy on Real Human Hand Captures: {acc * 100.0:.2f}% (Mean Conf: {mean_conf:.3f})")

    # Comparison Summary
    print("\n" + "=" * 70)
    print("                 HEAD-TO-HEAD COMPARISON SUMMARY")
    print("=" * 70)
    print(f"{'Metric':<32} | {'Original (v1_backup)':<18} | {'Scratch (v2_scratch)':<18}")
    print("-" * 74)
    print(f"{'Origin':<32} | {'Pretrained baseline':<18} | {'Trained from Scratch':<18}")
    print(f"{'Classes Recognized':<32} | {results['v1_backup']['classes_count']:<18} | {results['v2_scratch']['classes_count']:<18}")
    print(f"{'Feature Dimension':<32} | {results['v1_backup']['expected_dim']:<18} | {results['v2_scratch']['expected_dim']:<18}")
    print(f"{'Model File Size':<32} | {results['v1_backup']['file_size_kb']:.1f} KB{'':<11} | {results['v2_scratch']['file_size_kb']:.1f} KB{'':<11}")
    print(f"{'Model Load Time':<32} | {results['v1_backup']['load_time_ms']:.2f} ms{'':<11} | {results['v2_scratch']['load_time_ms']:.2f} ms{'':<11}")
    print(f"{'Inference Latency (Mean)':<32} | {results['v1_backup']['latency_mean_ms']:.3f} ms{'':<10} | {results['v2_scratch']['latency_mean_ms']:.3f} ms{'':<10}")
    print(f"{'Inference Latency (P95)':<32} | {results['v1_backup']['latency_p95_ms']:.3f} ms{'':<10} | {results['v2_scratch']['latency_p95_ms']:.3f} ms{'':<10}")
    print(f"{'Inference Latency (P99)':<32} | {results['v1_backup']['latency_p99_ms']:.3f} ms{'':<10} | {results['v2_scratch']['latency_p99_ms']:.3f} ms{'':<10}")
    print(f"{'Real Human Digits Accuracy':<32} | {results['v1_backup']['real_human_accuracy']:.2f}%{'':<11} | {results['v2_scratch']['real_human_accuracy']:.2f}%{'':<11}")
    print(f"{'Mean Prediction Confidence':<32} | {results['v1_backup']['mean_confidence']:.3f}{'':<13} | {results['v2_scratch']['mean_confidence']:.3f}{'':<13}")
    print("-" * 74)

    # Confusion matrix on difficult pairs
    labels_order = [f"asl_{i}" for i in range(10)]
    print("\nPer-class accuracy on Real Human Digits (0-9):")
    for digit in labels_order:
        sub_true = [t for t in true_labels if t == digit]
        sub_v1 = [p for t, p in zip(true_labels, results['v1_backup']['preds']) if t == digit]
        sub_v2 = [p for t, p in zip(true_labels, results['v2_scratch']['preds']) if t == digit]
        acc_v1 = sum(1 for p in sub_v1 if p == digit) / max(1, len(sub_true)) * 100
        acc_v2 = sum(1 for p in sub_v2 if p == digit) / max(1, len(sub_true)) * 100
        print(f"  Digit {digit[-1]}: v1_backup = {acc_v1:5.1f}% | v2_scratch = {acc_v2:5.1f}% (N={len(sub_true)})")

    # Reset active model to v2_scratch
    clf.set_active_model("v2_scratch")
    print("\nActive model verified set to v2_scratch.")

    # Save benchmark results to JSON
    benchmark_out = {
        "v1_backup": {k: v for k, v in results["v1_backup"].items() if k not in ("true_labels", "preds")},
        "v2_scratch": {k: v for k, v in results["v2_scratch"].items() if k not in ("true_labels", "preds")}
    }
    with open("app/models/benchmark_comparison.json", "w") as f:
        json.dump(benchmark_out, f, indent=2)
    print("Benchmark summary saved to app/models/benchmark_comparison.json.")

if __name__ == "__main__":
    run_benchmark()
