"""
Architecture Benchmarking Script:
Evaluates candidate machine learning architectures on real ASL hand landmark data.
Measures Accuracy, Macro F1, Training Time, Forward Inference Latency, and Memory Footprint.
"""

import time
import os
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, f1_score

def run_benchmark():
    # Load real digits dataset
    digits_path = "data/real_digits_landmarks.npz"
    if not os.path.exists(digits_path):
        print(f"Dataset {digits_path} not found.")
        return

    data = np.load(digits_path)
    X = data["features"]
    y = data["labels"]

    print(f"Loaded real dataset: {X.shape[0]} samples, {X.shape[1]} features, {len(np.unique(y))} classes.")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    candidates = {
        "Deep MLP (512, 256, 128)": MLPClassifier(
            hidden_layer_sizes=(512, 256, 128),
            activation="relu",
            solver="adam",
            max_iter=300,
            random_state=42,
            early_stopping=True,
            n_iter_no_change=15
        ),
        "Deep MLP (256, 128, 64)": MLPClassifier(
            hidden_layer_sizes=(256, 128, 64),
            activation="relu",
            solver="adam",
            max_iter=300,
            random_state=42,
            early_stopping=True,
            n_iter_no_change=15
        ),
        "Random Forest (150 trees)": RandomForestClassifier(
            n_estimators=150,
            max_depth=20,
            random_state=42,
            n_jobs=-1
        ),
        "HistGradientBoosting": HistGradientBoostingClassifier(
            max_iter=150,
            random_state=42
        )
    }

    print("\n" + "="*80)
    print(f"{'Candidate Architecture':<30} | {'Test Acc':<9} | {'Macro F1':<9} | {'Train(s)':<8} | {'Infer(ms)':<9}")
    print("="*80)

    results = {}
    for name, model in candidates.items():
        # Measure training time
        t_start = time.time()
        model.fit(X_train, y_train)
        t_train = time.time() - t_start

        # Measure forward inference latency over 500 single-sample passes
        preds = model.predict(X_test)
        acc = accuracy_score(y_test, preds)
        f1 = f1_score(y_test, preds, average="macro")

        t_infer_start = time.time()
        n_iters = 500
        for i in range(n_iters):
            idx = i % len(X_test)
            _ = model.predict(X_test[idx:idx+1])
        t_infer = (time.time() - t_infer_start) / n_iters * 1000.0

        results[name] = {
            "accuracy": acc,
            "macro_f1": f1,
            "train_time_sec": t_train,
            "infer_latency_ms": t_infer
        }

        print(f"{name:<30} | {acc*100:>7.2f}% | {f1*100:>7.2f}% | {t_train:>7.2f}s | {t_infer:>8.3f}ms")

    print("="*80)
    return results

if __name__ == "__main__":
    run_benchmark()
