"""
Extracts MediaPipe Hand Landmarks from real human hand images in the Sign-Language-Digits-Dataset.
Saves raw 21x3 coordinates, feature vectors, and labels.
"""

import os
import sys
import time
import cv2
import numpy as np

# Ensure app is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.landmark_engine import landmark_engine_instance
from app.ml_classifier import LandmarkFeatureExtractor

DATASET_DIR = "data/digits_dataset/Sign-Language-Digits-Dataset-master/Dataset"
OUTPUT_PATH = "data/real_digits_landmarks.npz"

def main():
    if not os.path.exists(DATASET_DIR):
        print(f"Error: Dataset directory {DATASET_DIR} not found.")
        return

    all_landmarks = []
    all_features = []
    all_labels = []
    failed_counts = {str(i): 0 for i in range(10)}
    total_counts = {str(i): 0 for i in range(10)}

    t0 = time.time()
    print("Starting MediaPipe landmark extraction across all 10 ASL digits...")

    for digit in sorted(os.listdir(DATASET_DIR)):
        digit_dir = os.path.join(DATASET_DIR, digit)
        if not os.path.isdir(digit_dir):
            continue

        label = f"asl_{digit}"
        image_files = sorted(os.listdir(digit_dir))
        total_counts[digit] = len(image_files)

        print(f"Processing Digit '{digit}' ({len(image_files)} images)...")

        for fname in image_files:
            img_path = os.path.join(digit_dir, fname)
            frame = cv2.imread(img_path)
            if frame is None:
                failed_counts[digit] += 1
                continue

            res = landmark_engine_instance.process_frame(frame, detect_pose=False)
            if res["has_hand"] and len(res["hands"]) > 0:
                lms = res["hands"][0]["landmarks"]
                raw_coords = np.array([[lm["x"], lm["y"], lm.get("z", 0.0)] for lm in lms], dtype=np.float32)
                feats = LandmarkFeatureExtractor.extract_features(lms, pose=None)

                all_landmarks.append(raw_coords)
                all_features.append(feats)
                all_labels.append(label)
            else:
                failed_counts[digit] += 1

    dt = time.time() - t0
    all_landmarks = np.array(all_landmarks, dtype=np.float32)
    all_features = np.array(all_features, dtype=np.float32)
    all_labels = np.array(all_labels)

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    np.savez_compressed(
        OUTPUT_PATH,
        landmarks=all_landmarks,
        features=all_features,
        labels=all_labels
    )

    total_images = sum(total_counts.values())
    total_success = len(all_labels)
    print(f"\nExtraction complete in {dt:.1f}s!")
    print(f"Successfully extracted {total_success}/{total_images} real hand landmark samples ({total_success/total_images*100:.1f}%)")
    print(f"Saved extracted landmarks to {OUTPUT_PATH} (Shape: {all_features.shape})")

    print("\nPer-digit yield:")
    for d in sorted(total_counts.keys()):
        tot = total_counts[d]
        fail = failed_counts[d]
        succ = tot - fail
        pct = (succ / tot * 100) if tot > 0 else 0
        print(f"  Digit {d}: {succ}/{tot} ({pct:.1f}%)")

if __name__ == "__main__":
    main()
