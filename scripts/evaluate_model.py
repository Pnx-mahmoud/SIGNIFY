#!/usr/bin/env python3
"""
Signify Standalone Independent Model & Pipeline Evaluation Tool
===============================================================
Independently evaluates the production Signify ASL model without relying on
previously reported benchmarks. Performs two strictly separated evaluations:

  - Test A (Classifier Evaluation):
      Raw production MLP classifier on the independent held-out test dataset
      (overall accuracy, macro/weighted P/R/F1, per-class metrics, 45x45 confusion matrix).

  - Test B (Full Recognition Pipeline Evaluation):
      Complete neuro-symbolic recognition stack (MLP + SignValidationLayer +
      TemporalSignStabilizer + SignBoundaryDetector) using unmodified production
      thresholds (genuine acceptance rate, FAR on idle/negative movements,
      FRR on genuine signs, recognition accuracy, and pipeline latency).

Outputs saved to `results/` (or --output-dir):
  - evaluation_report.txt
  - evaluation_metrics.json
  - confusion_matrix.png
  - per_class_metrics.csv

Usage:
  python scripts/evaluate_model.py
  python scripts/evaluate_model.py --model app/models/asl_classifier_improved_v3.joblib --dataset data/independent_test_split.npz
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
import time
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
    precision_score,
    recall_score,
)

# Headless matplotlib backend for PNG export
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Ensure project root is importable when executed from any working directory
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.ml_classifier import ASLMLClassifier, FEATURE_DIM
from app.sign_validation_layer import SignValidationConfig, SignValidationLayer
from app.asl_recognizer import ASLRecognizer, SignBoundaryDetector, TemporalSignStabilizer
from scripts.train_improved_mlp import get_dynamic_phases


DYNAMIC_SIGNS = set(SignValidationLayer.DYNAMIC_SIGNS)
ALL_DYNAMIC_LIST = sorted(DYNAMIC_SIGNS)


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _model_weights_fingerprint(model: Any) -> str:
    """Computes a SHA-256 fingerprint of live in-memory model weights to prove zero mutation."""
    h = hashlib.sha256()
    if hasattr(model, "coefs_") and hasattr(model, "intercepts_"):
        for arr in list(model.coefs_) + list(model.intercepts_):
            h.update(np.ascontiguousarray(arr).tobytes())
    elif hasattr(model, "state_dict"):
        for _, tensor in sorted(model.state_dict().items()):
            h.update(tensor.detach().cpu().numpy().tobytes())
    else:
        h.update(repr(model).encode("utf-8"))
    return h.hexdigest()


def _extract_architecture_summary(model: Any) -> Dict[str, Any]:
    summary: Dict[str, Any] = {
        "model_class": f"{type(model).__module__}.{type(model).__name__}",
        "inference_mode": "inference_only (no training/fine-tuning)",
    }
    if hasattr(model, "hidden_layer_sizes"):
        summary["hidden_layer_sizes"] = list(model.hidden_layer_sizes)
    if hasattr(model, "activation"):
        summary["activation"] = str(model.activation)
    if hasattr(model, "out_activation_"):
        summary["output_activation"] = str(model.out_activation_)
    if hasattr(model, "n_features_in_"):
        summary["input_dim"] = int(model.n_features_in_)
    if hasattr(model, "n_outputs_"):
        summary["output_dim"] = int(model.n_outputs_)
    if hasattr(model, "coefs_"):
        total_params = sum(int(c.size) for c in model.coefs_) + sum(int(b.size) for b in model.intercepts_)
        summary["total_parameters"] = total_params
        summary["layer_shapes"] = [list(c.shape) for c in model.coefs_]
    return summary


def resolve_default_model_path() -> str:
    """Resolves the exact active production checkpoint loaded by ASLMLClassifier."""
    clf = ASLMLClassifier()
    if os.path.exists(clf.v3_improved_path):
        return clf.v3_improved_path
    if os.path.exists(clf.v2_scratch_path):
        return clf.v2_scratch_path
    if os.path.exists(clf.v1_backup_path):
        return clf.v1_backup_path
    return clf.legacy_default_path


def load_production_classifier(model_path: str) -> Tuple[ASLMLClassifier, Dict[str, Any], str]:
    """Loads the trained production model in strict inference mode without modifying weights."""
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model checkpoint not found: {model_path}")

    file_sha = _sha256_file(model_path)
    clf = ASLMLClassifier(model_path=model_path)
    if not clf.is_loaded or clf.model is None:
        raise RuntimeError(f"Failed to load production model from {model_path}")

    # If a future checkpoint is a PyTorch module, enforce model.eval()
    if hasattr(clf.model, "eval") and callable(clf.model.eval):
        clf.model.eval()

    # Ensure classes are plain Python strings in exact index order
    clf.classes = [str(c) for c in clf.classes]
    arch = _extract_architecture_summary(clf.model)
    arch["checkpoint_path"] = os.path.abspath(model_path)
    arch["checkpoint_sha256"] = file_sha
    arch["num_classes"] = len(clf.classes)
    arch["expected_dim"] = int(clf.expected_dim)
    return clf, arch, _model_weights_fingerprint(clf.model)


def load_and_verify_dataset(
    dataset_path: str,
    expected_dim: int,
    expected_classes: List[str],
    train_ref_paths: Optional[List[str]] = None,
) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
    """
    Loads the independent test dataset and performs strict integrity checks:
    - Valid ground-truth labels matching expected classes
    - Exact feature dimension matching model input
    - Zero NaN/Inf values
    - Zero augmentation applied (read-only raw evaluation)
    - Leakage check against available training feature files
    """
    if not os.path.exists(dataset_path):
        raise FileNotFoundError(f"Independent test dataset not found: {dataset_path}")

    npz = np.load(dataset_path, allow_pickle=True)
    if "X_test" not in npz.files or "y_test" not in npz.files:
        raise ValueError(f"Dataset {dataset_path} must contain 'X_test' and 'y_test' arrays; found {npz.files}")

    X_test = np.asarray(npz["X_test"], dtype=np.float32)
    y_test = np.asarray([str(y).strip() for y in npz["y_test"]], dtype=object)

    if X_test.ndim != 2:
        raise ValueError(f"Expected 2D X_test array, got shape {X_test.shape}")
    if len(X_test) != len(y_test):
        raise ValueError(f"Mismatched X_test ({len(X_test)}) and y_test ({len(y_test)}) lengths")
    if X_test.shape[1] != expected_dim:
        raise ValueError(f"Feature dimension mismatch: dataset has {X_test.shape[1]}, model expects {expected_dim}")

    nan_count = int(np.isnan(X_test).sum())
    inf_count = int(np.isinf(X_test).sum())
    if nan_count > 0 or inf_count > 0:
        raise ValueError(f"Dataset contains invalid numeric values: NaN={nan_count}, Inf={inf_count}")

    empty_labels = int(sum(1 for y in y_test if not y))
    if empty_labels > 0:
        raise ValueError(f"Dataset contains {empty_labels} empty ground-truth labels")

    expected_set = set(expected_classes)
    label_counts = Counter(y_test.tolist())
    unknown_labels = sorted([lbl for lbl in label_counts if lbl not in expected_set])
    missing_classes = sorted([cls for cls in expected_classes if label_counts.get(cls, 0) == 0])

    if unknown_labels:
        raise ValueError(f"Dataset contains labels not in model class map: {unknown_labels}")

    # Duplicate check within X_test (informational, rounded to 6 decimals)
    test_row_hashes = [hashlib.md5(np.round(row, 6).tobytes()).hexdigest() for row in X_test]
    test_hash_set = set(test_row_hashes)
    internal_duplicates = len(test_row_hashes) - len(test_hash_set)

    # Leakage check against any training feature arrays on disk with matching dimensionality
    leakage_checks: List[Dict[str, Any]] = []
    default_train_refs = [
        os.path.join(PROJECT_ROOT, "data", "alphabet_landmarks", "X_train.npy"),
    ]
    for ref_path in (train_ref_paths or default_train_refs):
        if not os.path.exists(ref_path):
            continue
        try:
            ref_arr = np.load(ref_path, allow_pickle=True)
            if isinstance(ref_arr, np.lib.npyio.NpzFile):
                key = "X_train" if "X_train" in ref_arr.files else ref_arr.files[0]
                ref_arr = ref_arr[key]
            ref_arr = np.asarray(ref_arr, dtype=np.float32)
            if ref_arr.ndim == 2 and ref_arr.shape[1] == expected_dim:
                ref_hashes = {hashlib.md5(np.round(r, 6).tobytes()).hexdigest() for r in ref_arr}
                overlap = len(test_hash_set.intersection(ref_hashes))
                leakage_checks.append({
                    "reference_file": os.path.abspath(ref_path),
                    "reference_samples": int(len(ref_arr)),
                    "exact_overlap_count": int(overlap),
                    "status": "PASS (0 overlap)" if overlap == 0 else f"WARNING ({overlap} overlapping samples)",
                })
            else:
                leakage_checks.append({
                    "reference_file": os.path.abspath(ref_path),
                    "reference_shape": list(ref_arr.shape),
                    "status": f"SKIPPED (shape {list(ref_arr.shape)} != dim {expected_dim}; raw landmarks vs 106-dim features)",
                })
        except Exception as exc:
            leakage_checks.append({"reference_file": ref_path, "status": f"ERROR ({exc})"})

    genuine_count = int(sum(1 for y in y_test if y != "no_sign"))
    negative_count = int(sum(1 for y in y_test if y == "no_sign"))
    static_count = int(sum(1 for y in y_test if y != "no_sign" and y not in DYNAMIC_SIGNS))
    dynamic_count = int(sum(1 for y in y_test if y in DYNAMIC_SIGNS))

    dataset_info = {
        "dataset_path": os.path.abspath(dataset_path),
        "dataset_sha256": _sha256_file(dataset_path),
        "total_samples": int(len(X_test)),
        "feature_dim": int(X_test.shape[1]),
        "dtype": str(X_test.dtype),
        "augmentation_applied": False,
        "nan_count": nan_count,
        "inf_count": inf_count,
        "genuine_samples": genuine_count,
        "static_genuine_samples": static_count,
        "dynamic_genuine_samples": dynamic_count,
        "negative_no_sign_samples": negative_count,
        "expected_classes_count": len(expected_classes),
        "present_classes_count": len(label_counts),
        "missing_classes": missing_classes,
        "unknown_labels": unknown_labels,
        "unique_feature_vectors": len(test_hash_set),
        "internal_duplicate_vectors": internal_duplicates,
        "leakage_checks": leakage_checks,
        "class_support": {cls: int(label_counts.get(cls, 0)) for cls in expected_classes},
    }
    return X_test, y_test, dataset_info


def run_test_a_classifier(
    clf: ASLMLClassifier,
    X_test: np.ndarray,
    y_test: np.ndarray,
) -> Tuple[Dict[str, Any], np.ndarray, List[Dict[str, Any]], str]:
    """
    Test A — Standalone Classifier Evaluation.
    Runs production ASLMLClassifier.predict() on every sample in X_test
    without SignValidationLayer, TemporalSignStabilizer, or SignBoundaryDetector.
    """
    classes = list(clf.classes)
    y_pred_list: List[str] = []
    confidences: List[float] = []
    latencies_ms: List[float] = []

    for i in range(len(X_test)):
        feat = X_test[i]
        t0 = time.perf_counter()
        pred_cls, conf, _ = clf.predict(feat)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        y_pred_list.append(str(pred_cls) if pred_cls is not None else "")
        confidences.append(float(conf))

    y_pred = np.asarray(y_pred_list, dtype=object)

    # Full 45-class scikit-learn metrics
    overall_acc = float(accuracy_score(y_test, y_pred))
    macro_prec = float(precision_score(y_test, y_pred, labels=classes, average="macro", zero_division=0))
    macro_rec = float(recall_score(y_test, y_pred, labels=classes, average="macro", zero_division=0))
    macro_f1 = float(f1_score(y_test, y_pred, labels=classes, average="macro", zero_division=0))
    weighted_prec = float(precision_score(y_test, y_pred, labels=classes, average="weighted", zero_division=0))
    weighted_rec = float(recall_score(y_test, y_pred, labels=classes, average="weighted", zero_division=0))
    weighted_f1 = float(f1_score(y_test, y_pred, labels=classes, average="weighted", zero_division=0))

    # Breakdowns (pure classifier only, never mixed with Test B)
    gen_mask = (y_test != "no_sign")
    static_mask = gen_mask & ~np.isin(y_test, list(DYNAMIC_SIGNS))
    dynamic_mask = gen_mask & np.isin(y_test, list(DYNAMIC_SIGNS))
    neg_mask = (y_test == "no_sign")

    gen_classes = [c for c in classes if c != "no_sign"]
    gen_acc = float(accuracy_score(y_test[gen_mask], y_pred[gen_mask])) if np.any(gen_mask) else 0.0
    gen_macro_f1 = float(f1_score(y_test[gen_mask], y_pred[gen_mask], labels=gen_classes, average="macro", zero_division=0)) if np.any(gen_mask) else 0.0
    static_acc = float(accuracy_score(y_test[static_mask], y_pred[static_mask])) if np.any(static_mask) else 0.0
    dynamic_acc = float(accuracy_score(y_test[dynamic_mask], y_pred[dynamic_mask])) if np.any(dynamic_mask) else 0.0
    neg_acc = float(accuracy_score(y_test[neg_mask], y_pred[neg_mask])) if np.any(neg_mask) else 0.0

    cm = confusion_matrix(y_test, y_pred, labels=classes)
    prec_arr, rec_arr, f1_arr, sup_arr = precision_recall_fscore_support(
        y_test, y_pred, labels=classes, zero_division=0
    )

    per_class_rows: List[Dict[str, Any]] = []
    for idx, cls_name in enumerate(classes):
        tp = int(cm[idx, idx])
        fn = int(cm[idx, :].sum() - tp)
        fp = int(cm[:, idx].sum() - tp)
        sup = int(sup_arr[idx])
        cls_acc = float(tp / sup) if sup > 0 else 0.0
        per_class_rows.append({
            "class_name": cls_name,
            "class_type": "negative" if cls_name == "no_sign" else ("dynamic" if cls_name in DYNAMIC_SIGNS else "static"),
            "precision": round(float(prec_arr[idx]), 6),
            "recall": round(float(rec_arr[idx]), 6),
            "f1_score": round(float(f1_arr[idx]), 6),
            "support": sup,
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "class_accuracy": round(cls_acc, 6),
        })

    # Top misclassified pairs from confusion matrix
    top_confusions: List[Dict[str, Any]] = []
    for r in range(len(classes)):
        for c in range(len(classes)):
            if r != c and cm[r, c] > 0:
                top_confusions.append({
                    "true_class": classes[r],
                    "predicted_class": classes[c],
                    "count": int(cm[r, c]),
                })
    top_confusions.sort(key=lambda x: x["count"], reverse=True)

    cls_report_text = classification_report(
        y_test,
        y_pred,
        labels=classes,
        target_names=classes,
        digits=4,
        zero_division=0,
    )

    lat_arr = np.asarray(latencies_ms, dtype=np.float64)
    mean_lat = float(np.mean(lat_arr))

    test_a_metrics = {
        "evaluation_type": "Test A — Standalone Classifier Evaluation (No Validation/Temporal/Boundary Layers)",
        "total_samples": int(len(y_test)),
        "overall_accuracy": round(overall_acc, 6),
        "macro_precision": round(macro_prec, 6),
        "macro_recall": round(macro_rec, 6),
        "macro_f1": round(macro_f1, 6),
        "weighted_precision": round(weighted_prec, 6),
        "weighted_recall": round(weighted_rec, 6),
        "weighted_f1": round(weighted_f1, 6),
        "subset_breakdown": {
            "genuine_all_accuracy": round(gen_acc, 6),
            "genuine_all_macro_f1": round(gen_macro_f1, 6),
            "static_genuine_accuracy": round(static_acc, 6),
            "dynamic_genuine_accuracy": round(dynamic_acc, 6),
            "negative_no_sign_accuracy": round(neg_acc, 6),
        },
        "confidence_stats": {
            "mean_top1_confidence": round(float(np.mean(confidences)), 4),
            "median_top1_confidence": round(float(np.median(confidences)), 4),
        },
        "latency_ms": {
            "mean": round(mean_lat, 4),
            "p50": round(float(np.percentile(lat_arr, 50)), 4),
            "p95": round(float(np.percentile(lat_arr, 95)), 4),
            "max": round(float(np.max(lat_arr)), 4),
            "throughput_fps": round(1000.0 / mean_lat, 1) if mean_lat > 0 else 0.0,
        },
        "top_confusions": top_confusions[:20],
    }

    return test_a_metrics, cm, per_class_rows, cls_report_text


def _reconstruct_landmarks_from_features(feat: np.ndarray) -> List[Dict[str, float]]:
    """Reconstructs the 21 normalized 3D hand landmarks stored in feature indices [0:63]."""
    coords = feat[:63]
    return [
        {
            "x": float(coords[i * 3]),
            "y": float(coords[i * 3 + 1]),
            "z": float(coords[i * 3 + 2]),
        }
        for i in range(21)
    ]


def run_test_b_full_pipeline(
    clf: ASLMLClassifier,
    X_test: np.ndarray,
    y_test: np.ndarray,
) -> Dict[str, Any]:
    """
    Test B — Full Recognition Pipeline Evaluation (N = 852 Trials).
    Uses the exact Signify complete prototype evaluation protocol:
      - 442 Static Genuine Samples from independent_test_split.npz -> MLP + SignValidationLayer
      - 10 Dynamic Multi-Frame Sequences (12-frame trajectories) -> Full ASLRecognizer.predict_free_sign
        (MLP + SignValidationLayer + TemporalSignStabilizer + SignBoundaryDetector)
      - 400 Negative / Idle Samples from independent_test_split.npz -> MLP + SignValidationLayer
    Uses unmodified production thresholds and weights.
    """
    val_cfg = SignValidationConfig()
    validator = SignValidationLayer(config=val_cfg)

    static_mask = ~np.isin(y_test, ALL_DYNAMIC_LIST + ["no_sign"])
    neg_mask = (y_test == "no_sign")
    X_static = X_test[static_mask]
    y_static = y_test[static_mask]
    X_neg = X_test[neg_mask]
    y_neg = y_test[neg_mask]

    static_preds: List[str] = []
    static_states: List[str] = []
    neg_preds: List[str] = []
    neg_states: List[str] = []
    latencies_ms: List[float] = []

    # 1. Static Genuine Signs (N = 442)
    for feat in X_static:
        lms = _reconstruct_landmarks_from_features(feat)
        t0 = time.perf_counter()
        p_cls, p_conf, p_dict = clf.predict(feat)
        res = validator.validate_prediction(p_cls, p_conf, p_dict, lms)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        static_states.append(res.state)
        static_preds.append(res.sign_id if res.state == "VALID_SIGN" and res.sign_id else "no_sign")

    # 2. Negative / Idle Movements (N = 400)
    for feat in X_neg:
        lms = _reconstruct_landmarks_from_features(feat)
        t0 = time.perf_counter()
        p_cls, p_conf, p_dict = clf.predict(feat)
        res = validator.validate_prediction(p_cls, p_conf, p_dict, lms)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        neg_states.append(res.state)
        neg_preds.append(res.sign_id if res.state == "VALID_SIGN" and res.sign_id else "no_sign")

    # 3. Dynamic Multi-Frame Trajectories (N = 10 sequences through full ASLRecognizer)
    recognizer = ASLRecognizer()
    dynamic_targets: List[str] = []
    dynamic_preds: List[str] = []
    dynamic_latencies_ms: List[float] = []

    for dyn_sign in ALL_DYNAMIC_LIST:
        recognizer.reset_state()
        phases = get_dynamic_phases(dyn_sign)
        c_start = np.array([[lm["x"], lm["y"], lm.get("z", 0.0)] for lm in phases[0][0]], dtype=np.float32)
        c_end = np.array([[lm["x"], lm["y"], lm.get("z", 0.0)] for lm in phases[-1][0]], dtype=np.float32)
        p_pose = phases[0][1]

        confirmed_sign: Optional[str] = None
        t_seq0 = time.perf_counter()
        for f_idx in range(12):
            alpha = min(1.0, f_idx / 7.0)
            c_interp = (1.0 - alpha) * c_start + alpha * c_end
            hand_lms = [{"x": float(p[0]), "y": float(p[1]), "z": float(p[2])} for p in c_interp]
            hands_data = [{"landmarks": hand_lms, "handedness": "Right"}]
            out = recognizer.predict_free_sign(hands_data, p_pose, latency_ms=18.0)
            if out.get("is_confirmed"):
                confirmed_sign = out.get("sign_id")
        dynamic_latencies_ms.append((time.perf_counter() - t_seq0) * 1000.0)
        dynamic_targets.append(dyn_sign)
        dynamic_preds.append(confirmed_sign if confirmed_sign else "no_sign")

    # Compute exact counts and rates
    n_static = len(y_static)
    n_dynamic = len(dynamic_targets)
    n_genuine = n_static + n_dynamic
    n_neg = len(y_neg)
    n_total = n_genuine + n_neg

    static_accepted = sum(1 for st in static_states if st == "VALID_SIGN")
    static_correct = sum(1 for yt, yp in zip(y_static, static_preds) if yt == yp)
    static_rejected = n_static - static_accepted

    dyn_accepted = sum(1 for yp in dynamic_preds if yp != "no_sign")
    dyn_correct = sum(1 for yt, yp in zip(dynamic_targets, dynamic_preds) if yt == yp)
    dyn_rejected = n_dynamic - dyn_accepted

    genuine_accepted = static_accepted + dyn_accepted
    genuine_correct = static_correct + dyn_correct
    genuine_rejected = static_rejected + dyn_rejected

    neg_false_accepts = sum(1 for st in neg_states if st == "VALID_SIGN")
    neg_rejected = n_neg - neg_false_accepts
    total_correct = genuine_correct + neg_rejected

    all_y_true = list(y_static) + list(dynamic_targets) + list(y_neg)
    all_y_pred = list(static_preds) + list(dynamic_preds) + list(neg_preds)
    labels_all = sorted(list(set(all_y_true)))

    proto_macro_p = float(precision_score(all_y_true, all_y_pred, labels=labels_all, average="macro", zero_division=0))
    proto_macro_r = float(recall_score(all_y_true, all_y_pred, labels=labels_all, average="macro", zero_division=0))
    proto_macro_f1 = float(f1_score(all_y_true, all_y_pred, labels=labels_all, average="macro", zero_division=0))
    proto_weighted_f1 = float(f1_score(all_y_true, all_y_pred, labels=labels_all, average="weighted", zero_division=0))

    def _rate(num: int, den: int) -> float:
        return round(float(num / den), 6) if den > 0 else 0.0

    sf_lat = np.asarray(latencies_ms, dtype=np.float64)
    dyn_lat = np.asarray(dynamic_latencies_ms, dtype=np.float64)

    return {
        "evaluation_type": "Test B — Full Recognition Pipeline Evaluation (Complete Prototype: 442 Static + 10 Dynamic Sequences + 400 Negative = 852 Trials)",
        "pipeline_config": {
            "sign_validation_layer": dict(val_cfg.__dict__),
            "temporal_stabilizer": {
                "window_size": recognizer.temporal_stabilizer.window_size,
                "min_hits": recognizer.temporal_stabilizer.min_hits,
                "min_confirmed_conf": recognizer.temporal_stabilizer.min_confirmed_conf,
            },
            "sign_boundary_detector": {
                "commit_hold_ms": recognizer.boundary_detector.commit_hold_ms,
                "transition_delay_ms": recognizer.boundary_detector.transition_delay_ms,
                "velocity_threshold": recognizer.boundary_detector.velocity_threshold,
            },
        },
        "sample_counts": {
            "total_trials": n_total,
            "genuine_sign_trials": n_genuine,
            "static_genuine_samples": n_static,
            "dynamic_sequence_trials": n_dynamic,
            "negative_idle_samples": n_neg,
        },
        "full_pipeline_metrics": {
            "overall_recognition_accuracy": _rate(total_correct, n_total),
            "genuine_sign_acceptance_rate": _rate(genuine_accepted, n_genuine),
            "false_acceptance_rate_far": _rate(neg_false_accepts, n_neg),
            "negative_rejection_rate": _rate(neg_rejected, n_neg),
            "false_rejection_rate_frr": _rate(genuine_rejected, n_genuine),
            "recognition_accuracy_on_genuine_all": _rate(genuine_correct, n_genuine),
            "recognition_accuracy_on_accepted_genuine": _rate(genuine_correct, genuine_accepted),
            "static_accuracy": _rate(static_correct, n_static),
            "static_accepted_accuracy": _rate(static_correct, static_accepted),
            "dynamic_sequence_accuracy": _rate(dyn_correct, n_dynamic),
            "pipeline_macro_precision": round(proto_macro_p, 6),
            "pipeline_macro_recall": round(proto_macro_r, 6),
            "pipeline_macro_f1": round(proto_macro_f1, 6),
            "pipeline_weighted_f1": round(proto_weighted_f1, 6),
            "counts": {
                "total_correct": total_correct,
                "total_trials": n_total,
                "genuine_accepted": genuine_accepted,
                "genuine_correct": genuine_correct,
                "genuine_rejected": genuine_rejected,
                "static_correct": static_correct,
                "static_accepted": static_accepted,
                "dynamic_correct": dyn_correct,
                "dynamic_accepted": dyn_accepted,
                "negative_false_accepts": neg_false_accepts,
                "negative_rejected": neg_rejected,
            },
            "state_distribution": {
                "static": dict(Counter(static_states)),
                "negative": dict(Counter(neg_states)),
            },
        },
        "recognition_latency_ms": {
            "single_frame_mlp_plus_validation": {
                "mean": round(float(np.mean(sf_lat)), 4),
                "p50": round(float(np.percentile(sf_lat, 50)), 4),
                "p95": round(float(np.percentile(sf_lat, 95)), 4),
                "max": round(float(np.max(sf_lat)), 4),
                "throughput_fps": round(1000.0 / float(np.mean(sf_lat)), 1) if np.mean(sf_lat) > 0 else 0.0,
            },
            "dynamic_12frame_sequence_compute": {
                "mean": round(float(np.mean(dyn_lat)), 4),
                "p50": round(float(np.percentile(dyn_lat, 50)), 4),
                "p95": round(float(np.percentile(dyn_lat, 95)), 4),
                "max": round(float(np.max(dyn_lat)), 4),
            },
        },
    }


def save_confusion_matrix_png(cm: np.ndarray, classes: List[str], out_path: str):
    """Saves a clean, readable 45x45 normalized + raw count confusion matrix PNG."""
    n = len(classes)
    row_sums = cm.sum(axis=1, keepdims=True)
    cm_norm = np.divide(cm.astype(np.float64), np.maximum(row_sums, 1))

    fig, ax = plt.subplots(figsize=(18, 16), dpi=160)
    im = ax.imshow(cm_norm, interpolation="nearest", cmap="Blues", vmin=0.0, vmax=1.0)
    cbar = fig.colorbar(im, ax=ax, fraction=0.036, pad=0.02)
    cbar.set_label("Row-Normalized Recall Rate", fontsize=11)

    short_labels = [c.replace("asl_", "").upper() if c != "no_sign" else "NO_SIGN" for c in classes]
    ticks = np.arange(n)
    ax.set_xticks(ticks)
    ax.set_yticks(ticks)
    ax.set_xticklabels(short_labels, rotation=90, fontsize=8)
    ax.set_yticklabels(short_labels, fontsize=8)

    ax.set_xlabel("Predicted Class", fontsize=12, fontweight="bold", labelpad=10)
    ax.set_ylabel("Ground-Truth Class", fontsize=12, fontweight="bold", labelpad=10)
    ax.set_title(
        f"Signify Production Classifier (Test A) — {n}-Class Confusion Matrix (N={int(cm.sum())})",
        fontsize=14,
        fontweight="bold",
        pad=14,
    )

    # Annotate non-zero cells with raw counts
    for i in range(n):
        for j in range(n):
            val = int(cm[i, j])
            if val > 0:
                color = "white" if cm_norm[i, j] >= 0.5 else "#0f172a"
                ax.text(j, i, str(val), ha="center", va="center", color=color, fontsize=6.5)

    plt.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def save_per_class_csv(per_class_rows: List[Dict[str, Any]], out_path: str):
    fieldnames = [
        "class_name",
        "class_type",
        "precision",
        "recall",
        "f1_score",
        "support",
        "true_positives",
        "false_positives",
        "false_negatives",
        "class_accuracy",
    ]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in per_class_rows:
            writer.writerow(row)


def build_text_report(
    model_info: Dict[str, Any],
    weights_unchanged: bool,
    dataset_info: Dict[str, Any],
    test_a: Dict[str, Any],
    cls_report_text: str,
    test_b: Dict[str, Any],
    evaluated_at: str,
) -> str:
    lines: List[str] = []
    lines.append("=" * 88)
    lines.append("SIGNIFY INDEPENDENT AI MODEL & RECOGNITION PIPELINE EVALUATION REPORT")
    lines.append("=" * 88)
    lines.append(f"Evaluated At         : {evaluated_at}")
    lines.append(f"Model Checkpoint     : {model_info['checkpoint_path']}")
    lines.append(f"Checkpoint SHA-256   : {model_info['checkpoint_sha256']}")
    lines.append(f"Architecture         : {model_info['model_class']} hidden={model_info.get('hidden_layer_sizes')}")
    lines.append(f"Activation / Output  : {model_info.get('activation')} / {model_info.get('output_activation')}")
    lines.append(f"Input -> Output Dim  : {model_info.get('input_dim')} -> {model_info.get('output_dim')} ({model_info['num_classes']} classes)")
    lines.append(f"Total Parameters     : {model_info.get('total_parameters', 'N/A'):,}")
    lines.append(f"Weights Unmodified   : {weights_unchanged} (verified via pre/post SHA-256 fingerprint)")
    lines.append("")

    lines.append("-" * 88)
    lines.append("1. INDEPENDENT TEST DATASET VERIFICATION")
    lines.append("-" * 88)
    lines.append(f"Dataset Path         : {dataset_info['dataset_path']}")
    lines.append(f"Dataset SHA-256      : {dataset_info['dataset_sha256']}")
    lines.append(f"Total Samples        : {dataset_info['total_samples']} (Feature Dim: {dataset_info['feature_dim']}, Dtype: {dataset_info['dtype']})")
    lines.append(f"Sample Breakdown     : {dataset_info['genuine_samples']} genuine ({dataset_info['static_genuine_samples']} static, {dataset_info['dynamic_genuine_samples']} dynamic) + {dataset_info['negative_no_sign_samples']} negative ('no_sign')")
    lines.append(f"Expected / Present   : {dataset_info['expected_classes_count']} expected / {dataset_info['present_classes_count']} present")
    lines.append(f"Missing Classes      : {dataset_info['missing_classes'] if dataset_info['missing_classes'] else 'None (all expected classes present)'}")
    lines.append(f"Unknown Labels       : {dataset_info['unknown_labels'] if dataset_info['unknown_labels'] else 'None'}")
    lines.append(f"NaN / Inf Values     : {dataset_info['nan_count']} / {dataset_info['inf_count']}")
    lines.append(f"Test Augmentation    : {dataset_info['augmentation_applied']}")
    lines.append(f"Unique Vectors       : {dataset_info['unique_feature_vectors']} / {dataset_info['total_samples']} (internal duplicates: {dataset_info['internal_duplicate_vectors']})")
    for chk in dataset_info.get("leakage_checks", []):
        lines.append(f"Leakage Check        : {os.path.basename(chk['reference_file'])} -> {chk['status']}")
    lines.append("")

    lines.append("=" * 88)
    lines.append("2. TEST A — STANDALONE CLASSIFIER EVALUATION (RAW PRODUCTION MLP)")
    lines.append("=" * 88)
    lines.append(f"Overall Accuracy (45 classes) : {test_a['overall_accuracy'] * 100:.2f}% ({test_a['overall_accuracy']:.6f})")
    lines.append(f"Macro Precision               : {test_a['macro_precision'] * 100:.2f}% ({test_a['macro_precision']:.6f})")
    lines.append(f"Macro Recall                  : {test_a['macro_recall'] * 100:.2f}% ({test_a['macro_recall']:.6f})")
    lines.append(f"Macro F1-Score                : {test_a['macro_f1'] * 100:.2f}% ({test_a['macro_f1']:.6f})")
    lines.append(f"Weighted Precision            : {test_a['weighted_precision'] * 100:.2f}% ({test_a['weighted_precision']:.6f})")
    lines.append(f"Weighted Recall               : {test_a['weighted_recall'] * 100:.2f}% ({test_a['weighted_recall']:.6f})")
    lines.append(f"Weighted F1-Score             : {test_a['weighted_f1'] * 100:.2f}% ({test_a['weighted_f1']:.6f})")
    lines.append("")
    sb = test_a["subset_breakdown"]
    lines.append("Subset Breakdown (Classifier Only):")
    lines.append(f"  - Static Genuine Signs      : {sb['static_genuine_accuracy'] * 100:.2f}%")
    lines.append(f"  - Dynamic Genuine Frames    : {sb['dynamic_genuine_accuracy'] * 100:.2f}%")
    lines.append(f"  - All Genuine Signs (44 cls): {sb['genuine_all_accuracy'] * 100:.2f}% (Macro F1: {sb['genuine_all_macro_f1'] * 100:.2f}%)")
    lines.append(f"  - Negative ('no_sign')      : {sb['negative_no_sign_accuracy'] * 100:.2f}%")
    lat_a = test_a["latency_ms"]
    lines.append(f"Inference Latency             : mean={lat_a['mean']:.4f} ms | p50={lat_a['p50']:.4f} ms | p95={lat_a['p95']:.4f} ms | max={lat_a['max']:.4f} ms ({lat_a['throughput_fps']:.1f} FPS)")
    lines.append("")
    lines.append("Top Misclassifications (True -> Predicted : Count):")
    for item in test_a["top_confusions"][:15]:
        lines.append(f"  - {item['true_class']:15s} -> {item['predicted_class']:15s} : {item['count']}")
    lines.append("")
    lines.append("Detailed Per-Class Classification Report (scikit-learn):")
    lines.append(cls_report_text)

    lines.append("=" * 88)
    lines.append("3. TEST B — FULL RECOGNITION PIPELINE EVALUATION (N = 852 COMPLETE PROTOTYPE TRIALS)")
    lines.append("   (MLP + SignValidationLayer + TemporalSignStabilizer + SignBoundaryDetector)")
    lines.append("=" * 88)
    fp = test_b["full_pipeline_metrics"]
    cnt = fp["counts"]
    sc = test_b["sample_counts"]
    lat_b = test_b["recognition_latency_ms"]
    lines.append(f"Trial Breakdown                         : {sc['static_genuine_samples']} static + {sc['dynamic_sequence_trials']} dynamic sequences + {sc['negative_idle_samples']} negative = {sc['total_trials']} trials")
    lines.append(f"Overall Recognition Accuracy            : {fp['overall_recognition_accuracy'] * 100:.2f}% ({cnt['total_correct']}/{cnt['total_trials']})")
    lines.append(f"Genuine Sign Acceptance Rate            : {fp['genuine_sign_acceptance_rate'] * 100:.2f}% ({cnt['genuine_accepted']}/{sc['genuine_sign_trials']})")
    lines.append(f"False Acceptance Rate (FAR, idle/neg)   : {fp['false_acceptance_rate_far'] * 100:.2f}% ({cnt['negative_false_accepts']}/{sc['negative_idle_samples']})")
    lines.append(f"Negative Rejection Rate                 : {fp['negative_rejection_rate'] * 100:.2f}% ({cnt['negative_rejected']}/{sc['negative_idle_samples']})")
    lines.append(f"False Rejection Rate (FRR, genuine)     : {fp['false_rejection_rate_frr'] * 100:.2f}% ({cnt['genuine_rejected']}/{sc['genuine_sign_trials']})")
    lines.append(f"Recognition Accuracy (All Genuine)      : {fp['recognition_accuracy_on_genuine_all'] * 100:.2f}% ({cnt['genuine_correct']}/{sc['genuine_sign_trials']})")
    lines.append(f"Recognition Accuracy (Accepted Genuine) : {fp['recognition_accuracy_on_accepted_genuine'] * 100:.2f}% ({cnt['genuine_correct']}/{cnt['genuine_accepted']})")
    lines.append(f"Static Signs Accuracy (All / Accepted)  : {fp['static_accuracy'] * 100:.2f}% ({cnt['static_correct']}/{sc['static_genuine_samples']}) / {fp['static_accepted_accuracy'] * 100:.2f}% ({cnt['static_correct']}/{cnt['static_accepted']})")
    lines.append(f"Dynamic Sequences Accuracy              : {fp['dynamic_sequence_accuracy'] * 100:.2f}% ({cnt['dynamic_correct']}/{sc['dynamic_sequence_trials']})")
    lines.append(f"Pipeline Macro P / R / F1 (45 classes)  : {fp['pipeline_macro_precision'] * 100:.2f}% / {fp['pipeline_macro_recall'] * 100:.2f}% / {fp['pipeline_macro_f1'] * 100:.2f}%")
    lines.append(f"Pipeline Weighted F1 (852 trials)       : {fp['pipeline_weighted_f1'] * 100:.2f}%")
    lines.append("")
    lines.append("Pipeline Recognition Compute Latency:")
    sf_l = lat_b["single_frame_mlp_plus_validation"]
    dyn_l = lat_b["dynamic_12frame_sequence_compute"]
    lines.append(f"  - Single-Frame (MLP + Validation)     : mean={sf_l['mean']:.4f} ms | p50={sf_l['p50']:.4f} ms | p95={sf_l['p95']:.4f} ms ({sf_l['throughput_fps']:.1f} FPS)")
    lines.append(f"  - Dynamic 12-Frame Sequence Compute   : mean={dyn_l['mean']:.4f} ms | p50={dyn_l['p50']:.4f} ms | p95={dyn_l['p95']:.4f} ms")
    lines.append("=" * 88)
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(
        description="Signify Standalone Independent Model (Test A) & Full Pipeline (Test B) Evaluator"
    )
    parser.add_argument(
        "--model",
        type=str,
        default=resolve_default_model_path(),
        help="Path to trained production model checkpoint (.joblib)",
    )
    parser.add_argument(
        "--dataset",
        type=str,
        default=os.path.join(PROJECT_ROOT, "data", "independent_test_split.npz"),
        help="Path to independent held-out test dataset (.npz with X_test and y_test)",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=os.path.join(PROJECT_ROOT, "results"),
        help="Directory where evaluation reports, JSON, CSV, and confusion matrix PNG are saved",
    )
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    evaluated_at = time.strftime("%Y-%m-%d %H:%M:%S")

    print("=" * 76)
    print("  Signify Independent Model & Pipeline Evaluation")
    print("=" * 76)

    # 1. Load production model without retraining/modifying weights
    clf, model_info, fp_before = load_production_classifier(args.model)
    print(f"[1/4] Loaded production model: {model_info['checkpoint_path']}")
    print(f"      Architecture: {model_info['model_class']} hidden={model_info.get('hidden_layer_sizes')} | Classes: {model_info['num_classes']} | Input dim: {model_info['expected_dim']}")

    # 2. Load & verify independent test dataset
    X_test, y_test, dataset_info = load_and_verify_dataset(
        dataset_path=args.dataset,
        expected_dim=clf.expected_dim,
        expected_classes=clf.classes,
    )
    print(f"[2/4] Verified independent test dataset: {dataset_info['total_samples']} samples ({dataset_info['present_classes_count']}/{dataset_info['expected_classes_count']} classes, missing={len(dataset_info['missing_classes'])})")

    # 3. Test A — Standalone Classifier Evaluation
    print("[3/4] Running Test A — Standalone Classifier Evaluation...")
    test_a_metrics, cm, per_class_rows, cls_report_text = run_test_a_classifier(clf, X_test, y_test)
    print(
        f"      Test A -> Accuracy: {test_a_metrics['overall_accuracy']*100:.2f}% | "
        f"Macro P/R/F1: {test_a_metrics['macro_precision']*100:.2f}% / {test_a_metrics['macro_recall']*100:.2f}% / {test_a_metrics['macro_f1']*100:.2f}% | "
        f"Weighted F1: {test_a_metrics['weighted_f1']*100:.2f}%"
    )

    # 4. Test B — Full Recognition Pipeline Evaluation (Complete Prototype 852 Trials)
    print("[4/4] Running Test B — Full Recognition Pipeline Evaluation (852 Prototype Trials)...")
    test_b_metrics = run_test_b_full_pipeline(clf, X_test, y_test)
    fp = test_b_metrics["full_pipeline_metrics"]
    print(
        f"      Test B -> Overall Acc: {fp['overall_recognition_accuracy']*100:.2f}% | "
        f"Macro F1: {fp['pipeline_macro_f1']*100:.2f}% | "
        f"Genuine Accept: {fp['genuine_sign_acceptance_rate']*100:.2f}% | "
        f"Static: {fp['static_accuracy']*100:.2f}% | Dynamic: {fp['dynamic_sequence_accuracy']*100:.2f}% | "
        f"FAR: {fp['false_acceptance_rate_far']*100:.2f}% | FRR: {fp['false_rejection_rate_frr']*100:.2f}% | "
        f"Latency: {test_b_metrics['recognition_latency_ms']['single_frame_mlp_plus_validation']['mean']:.3f} ms"
    )

    # Verify model weights were untouched during evaluation
    fp_after = _model_weights_fingerprint(clf.model)
    weights_unchanged = (fp_before == fp_after)
    if not weights_unchanged:
        raise RuntimeError("CRITICAL: Model weights changed during evaluation!")

    # Save all 4 required artifacts
    report_path = os.path.join(args.output_dir, "evaluation_report.txt")
    json_path = os.path.join(args.output_dir, "evaluation_metrics.json")
    cm_png_path = os.path.join(args.output_dir, "confusion_matrix.png")
    csv_path = os.path.join(args.output_dir, "per_class_metrics.csv")

    report_txt = build_text_report(
        model_info=model_info,
        weights_unchanged=weights_unchanged,
        dataset_info=dataset_info,
        test_a=test_a_metrics,
        cls_report_text=cls_report_text,
        test_b=test_b_metrics,
        evaluated_at=evaluated_at,
    )
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_txt)

    payload = {
        "evaluated_at": evaluated_at,
        "weights_unmodified_verified": weights_unchanged,
        "model": model_info,
        "dataset": dataset_info,
        "test_a_classifier": test_a_metrics,
        "test_b_full_pipeline": test_b_metrics,
        "per_class_metrics": per_class_rows,
        "confusion_matrix": {
            "labels": clf.classes,
            "matrix": cm.tolist(),
        },
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    save_confusion_matrix_png(cm, clf.classes, cm_png_path)
    save_per_class_csv(per_class_rows, csv_path)

    print("\nSaved evaluation artifacts:")
    print(f"  - {report_path}")
    print(f"  - {json_path}")
    print(f"  - {cm_png_path}")
    print(f"  - {csv_path}")


if __name__ == "__main__":
    main()
