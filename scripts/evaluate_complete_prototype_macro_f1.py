"""
Script to compute exact Prototype Macro F1 across all possible formal definitions:
1. Framework A: 45 sign classes (rejections are TNs or FNs; false acceptances from negatives penalize precision)
2. Framework B: 46 classes (45 sign classes + 1 explicit rejection 'no_sign' class)
3. Framework C: 45 sign classes evaluated on genuine signs (N = 452, without negative gestures)
4. Framework D: Standalone single-frame baseline vs Complete Pipeline
"""

import os
import sys
import numpy as np
import joblib
from collections import defaultdict
from sklearn.metrics import classification_report, f1_score, precision_score, recall_score, confusion_matrix

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.sign_validation_layer import SignValidationLayer, SignValidationConfig
from app.asl_recognizer import ASLRecognizer
from scripts.train_improved_mlp import get_dynamic_phases

ALL_DYNAMICS = [
    "asl_j", "asl_z", "asl_hello", "asl_goodbye", "asl_thank_you",
    "asl_please", "asl_sorry", "asl_yes", "asl_no", "asl_help"
]

def evaluate_complete_prototype_macro_f1():
    npz_path = os.path.join(BASE_DIR, "data", "independent_test_split.npz")
    model_path = os.path.join(BASE_DIR, "app", "models", "asl_classifier_improved_v3.joblib")

    test_data = np.load(npz_path, allow_pickle=True)
    X_test = test_data["X_test"]
    y_test = test_data["y_test"]
    classes = list(test_data["classes"])

    model_dict = joblib.load(model_path)
    model = model_dict["model"]
    m_classes = list(model_dict["classes"])

    # 1. Separate test partitions from independent_test_split.npz
    static_mask = ~np.isin(y_test, ALL_DYNAMICS + ["no_sign"])
    neg_mask = (y_test == "no_sign")

    X_static = X_test[static_mask]
    y_static = y_test[static_mask]
    X_neg = X_test[neg_mask]
    y_neg = y_test[neg_mask]

    print("=" * 80)
    print("EMPIRICAL EVALUATION OF COMPLETE PROTOTYPE (N = 852 TRIALS)")
    print("=" * 80)
    print(f"Static Genuine Test Samples: {len(y_static)}")
    print(f"Negative Gesture Samples:     {len(y_neg)}")
    print(f"Dynamic Trajectory Sequences: {len(ALL_DYNAMICS)}")
    print(f"Total Trials:                 {len(y_static) + len(y_neg) + len(ALL_DYNAMICS)}")

    # 2. Complete Pipeline Execution on Static Signs
    validator = SignValidationLayer(config=SignValidationConfig(min_confidence=0.65, min_margin=0.15))

    static_preds = []
    static_states = []
    for feat in X_static:
        probs = model.predict_proba(feat.reshape(1, -1))[0]
        top_i = int(np.argmax(probs))
        p_cls = m_classes[top_i]
        p_conf = float(probs[top_i])
        p_dict = {m_classes[i]: float(probs[i]) for i in range(len(m_classes))}
        coords = feat[:63]
        lms = [{'x': float(coords[i*3]), 'y': float(coords[i*3+1]), 'z': float(coords[i*3+2])} for i in range(21)]
        res = validator.validate_prediction(p_cls, p_conf, p_dict, lms)
        static_states.append(res.state)
        # If valid sign accepted, prediction is sign_id; if rejected, prediction is 'no_sign' (or rejected)
        if res.state == "VALID_SIGN":
            static_preds.append(res.sign_id)
        else:
            static_preds.append("no_sign")

    # 3. Complete Pipeline Execution on Negative Gestures
    neg_preds = []
    neg_states = []
    for feat in X_neg:
        probs = model.predict_proba(feat.reshape(1, -1))[0]
        top_i = int(np.argmax(probs))
        p_cls = m_classes[top_i]
        p_conf = float(probs[top_i])
        p_dict = {m_classes[i]: float(probs[i]) for i in range(len(m_classes))}
        coords = feat[:63]
        lms = [{'x': float(coords[i*3]), 'y': float(coords[i*3+1]), 'z': float(coords[i*3+2])} for i in range(21)]
        res = validator.validate_prediction(p_cls, p_conf, p_dict, lms)
        neg_states.append(res.state)
        if res.state == "VALID_SIGN":
            neg_preds.append(res.sign_id)
        else:
            neg_preds.append("no_sign")

    # 4. Complete Pipeline Execution on 10 Dynamic Sequences
    recognizer = ASLRecognizer()
    dynamic_preds = []
    dynamic_targets = []
    for dyn_sign in ALL_DYNAMICS:
        recognizer.temporal_stabilizer.reset()
        recognizer.boundary_detector.reset()
        phases = get_dynamic_phases(dyn_sign)
        c_start = np.array([[lm['x'], lm['y'], lm.get('z', 0.0)] for lm in phases[0][0]], dtype=np.float32)
        c_end = np.array([[lm['x'], lm['y'], lm.get('z', 0.0)] for lm in phases[-1][0]], dtype=np.float32)
        p_pose = phases[0][1]

        confirmed_sign = None
        for f_idx in range(12):
            alpha = min(1.0, f_idx / 7.0)
            c_interp = (1.0 - alpha) * c_start + alpha * c_end
            hand_lms = [{'x': float(p[0]), 'y': float(p[1]), 'z': float(p[2])} for p in c_interp]
            hands_data = [{"landmarks": hand_lms, "handedness": "Right"}]
            out = recognizer.predict_free_sign(hands_data, p_pose, latency_ms=18.0)
            if out.get("is_confirmed"):
                confirmed_sign = out.get("sign_id")

        dynamic_targets.append(dyn_sign)
        dynamic_preds.append(confirmed_sign if confirmed_sign else "no_sign")

    # 5. Accuracy / Success Rate Check
    static_correct = sum(1 for yt, yp in zip(y_static, static_preds) if yt == yp)
    neg_correct = sum(1 for yt, yp in zip(y_neg, neg_preds) if yt == yp)
    dyn_correct = sum(1 for yt, yp in zip(dynamic_targets, dynamic_preds) if yt == yp)

    total_correct = static_correct + neg_correct + dyn_correct
    total_trials = len(y_static) + len(y_neg) + len(dynamic_targets)
    success_rate = total_correct / total_trials

    print("\n" + "=" * 80)
    print("SUCCESS RATE REPRODUCTION (ACCURACY)")
    print("=" * 80)
    print(f"Static Signs:     {static_correct:>3} / {len(y_static):>3} correct ({static_correct/len(y_static)*100:.2f}%)")
    print(f"Dynamic Signs:    {dyn_correct:>3} / {len(dynamic_targets):>3} correct ({dyn_correct/len(dynamic_targets)*100:.2f}%)")
    print(f"Negative Gestures:{neg_correct:>3} / {len(y_neg):>3} rejected ({neg_correct/len(y_neg)*100:.2f}%)")
    print(f"TOTAL:            {total_correct:>3} / {total_trials:>3} passed ({success_rate*100:.4f}% -> {round(success_rate*100, 2):.2f}%)")

    # -------------------------------------------------------------
    # FRAMEWORK B: 46-Class Multiclass Evaluation (45 Signs + 'no_sign')
    # -------------------------------------------------------------
    all_y_true_46 = list(y_static) + list(dynamic_targets) + list(y_neg)
    all_y_pred_46 = list(static_preds) + list(dynamic_preds) + list(neg_preds)

    labels_46 = sorted(list(set(all_y_true_46)))
    macro_f1_46 = f1_score(all_y_true_46, all_y_pred_46, labels=labels_46, average="macro", zero_division=0)
    macro_p_46 = precision_score(all_y_true_46, all_y_pred_46, labels=labels_46, average="macro", zero_division=0)
    macro_r_46 = recall_score(all_y_true_46, all_y_pred_46, labels=labels_46, average="macro", zero_division=0)
    weighted_f1_46 = f1_score(all_y_true_46, all_y_pred_46, labels=labels_46, average="weighted", zero_division=0)

    print("\n" + "=" * 80)
    print("FRAMEWORK B: 46-CLASS EVALUATION (45 ASL Signs + 1 Background 'no_sign' Class)")
    print("=" * 80)
    print(f"Classes evaluated:    {len(labels_46)} classes")
    print(f"Total samples:        {len(all_y_true_46)}")
    print(f"Macro F1 Score:       {macro_f1_46 * 100:.2f}% ({macro_f1_46:.4f})")
    print(f"Macro Precision:      {macro_p_46 * 100:.2f}% ({macro_p_46:.4f})")
    print(f"Macro Recall:         {macro_r_46 * 100:.2f}% ({macro_r_46:.4f})")
    print(f"Weighted F1 Score:    {weighted_f1_46 * 100:.2f}% ({weighted_f1_46:.4f})")

    # -------------------------------------------------------------
    # FRAMEWORK A: 45 Sign Classes Evaluation (ASL Vocabulary Only)
    # Per-class TP, FP, FN computed over all 852 trials
    # -------------------------------------------------------------
    # In this framework, for each of the 45 sign classes:
    # TP_c: ground truth is c, model predicts c
    # FP_c: ground truth is NOT c (could be another sign or a negative gesture), model predicts c
    # FN_c: ground truth is c, model predicts something else or rejects (no_sign)
    all_sign_classes = sorted([c for c in labels_46 if c != "no_sign"])
    per_class_f1_45 = {}
    per_class_p_45 = {}
    per_class_r_45 = {}

    for c in all_sign_classes:
        tp = sum(1 for yt, yp in zip(all_y_true_46, all_y_pred_46) if yt == c and yp == c)
        fp = sum(1 for yt, yp in zip(all_y_true_46, all_y_pred_46) if yt != c and yp == c)
        fn = sum(1 for yt, yp in zip(all_y_true_46, all_y_pred_46) if yt == c and yp != c)

        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0

        per_class_p_45[c] = prec
        per_class_r_45[c] = rec
        per_class_f1_45[c] = f1

    macro_f1_45 = np.mean(list(per_class_f1_45.values()))
    macro_p_45 = np.mean(list(per_class_p_45.values()))
    macro_r_45 = np.mean(list(per_class_r_45.values()))

    print("\n" + "=" * 80)
    print("FRAMEWORK A: 45 TARGET SIGN CLASSES (All 852 trials, Negative False Accepts Penalize Precision)")
    print("=" * 80)
    print(f"Classes evaluated:    {len(all_sign_classes)} ASL classes")
    print(f"Macro F1 Score:       {macro_f1_45 * 100:.2f}% ({macro_f1_45:.4f})")
    print(f"Macro Precision:      {macro_p_45 * 100:.2f}% ({macro_p_45:.4f})")
    print(f"Macro Recall:         {macro_r_45 * 100:.2f}% ({macro_r_45:.4f})")

    # -------------------------------------------------------------
    # FRAMEWORK C: Genuine Signs Benchmark (N = 452: 442 static + 10 dynamic)
    # -------------------------------------------------------------
    genuine_y_true = list(y_static) + list(dynamic_targets)
    genuine_y_pred = list(static_preds) + list(dynamic_preds)
    genuine_classes = sorted(list(set(genuine_y_true)))

    per_class_f1_gen = {}
    for c in genuine_classes:
        tp = sum(1 for yt, yp in zip(genuine_y_true, genuine_y_pred) if yt == c and yp == c)
        fp = sum(1 for yt, yp in zip(genuine_y_true, genuine_y_pred) if yt != c and yp == c)
        fn = sum(1 for yt, yp in zip(genuine_y_true, genuine_y_pred) if yt == c and yp != c)

        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0
        per_class_f1_gen[c] = f1

    macro_f1_gen = np.mean(list(per_class_f1_gen.values()))
    print("\n" + "=" * 80)
    print("FRAMEWORK C: GENUINE SIGNS ONLY (N = 452 Trials: 442 Static + 10 Dynamic)")
    print("=" * 80)
    print(f"Macro F1 Score:       {macro_f1_gen * 100:.2f}% ({macro_f1_gen:.4f})")

    # Print Per-Class Table for Framework A / B
    print("\n" + "=" * 80)
    print("PER-CLASS METRICS FOR COMPLETE PROTOTYPE (Framework A - 45 Classes):")
    print("=" * 80)
    print(f"{'Class':<16} {'Support':>7} {'TP':>4} {'FP':>4} {'FN':>4} {'Precision':>10} {'Recall':>10} {'F1-Score':>10}")
    print("-" * 80)
    for c in all_sign_classes:
        sup = sum(1 for yt in all_y_true_46 if yt == c)
        tp = sum(1 for yt, yp in zip(all_y_true_46, all_y_pred_46) if yt == c and yp == c)
        fp = sum(1 for yt, yp in zip(all_y_true_46, all_y_pred_46) if yt != c and yp == c)
        fn = sum(1 for yt, yp in zip(all_y_true_46, all_y_pred_46) if yt == c and yp != c)
        p = per_class_p_45[c]
        r = per_class_r_45[c]
        f1 = per_class_f1_45[c]
        print(f"{c:<16} {sup:>7} {tp:>4} {fp:>4} {fn:>4} {p*100:>9.2f}% {r*100:>9.2f}% {f1*100:>9.2f}%")

    print("-" * 80)
    print(f"{'OVERALL MEAN':<16} {len(all_y_true_46):>7} {total_correct:>4} {'-':>4} {'-':>4} {macro_p_45*100:>9.2f}% {macro_r_45*100:>9.2f}% {macro_f1_45*100:>9.2f}%")
    print("=" * 80)

if __name__ == "__main__":
    evaluate_complete_prototype_macro_f1()
