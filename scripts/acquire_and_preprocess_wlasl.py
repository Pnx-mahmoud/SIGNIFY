"""
External Dataset Acquisition and Preprocessing Pipeline for Signify (Stages 4 & 5).
Acquires real-world ASL video instances from WLASL (World-Level ASL Dataset),
downloads clipped video segments via yt-dlp, extracts MediaPipe landmarks,
and produces standardized 106-dimensional feature vectors tagged with signer IDs
for zero-data-leakage training.
"""

import os
import sys
import json
import time
import math
import subprocess
import numpy as np
import cv2
from typing import Dict, List, Any, Optional

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.landmark_engine import LandmarkEngine
from app.ml_classifier import LandmarkFeatureExtractor

TARGET_GLOSS_MAP = {
    "hello": "asl_hello",
    "thank you": "asl_thank_you",
    "thanks": "asl_thank_you",
    "please": "asl_please",
    "sorry": "asl_sorry",
    "yes": "asl_yes",
    "no": "asl_no",
    "help": "asl_help",
    "goodbye": "asl_goodbye",
    "bye": "asl_goodbye",
    "j": "asl_j"
}

def acquire_and_preprocess(max_instances_per_gloss: int = 8):
    wlasl_json_path = os.path.join(BASE_DIR, "data", "wlasl", "WLASL_v0.3.json")
    if not os.path.exists(wlasl_json_path):
        raise FileNotFoundError(f"WLASL catalog not found at {wlasl_json_path}")

    with open(wlasl_json_path, "r", encoding="utf-8") as f:
        catalog = json.load(f)

    # Filter entries matching target glosses
    target_entries = []
    for entry in catalog:
        g = entry["gloss"].lower()
        if g in TARGET_GLOSS_MAP:
            target_entries.append((g, TARGET_GLOSS_MAP[g], entry["instances"]))

    print(f"[WLASL Acquisition] Found {len(target_entries)} matching gloss entries in catalog.")

    temp_clip_dir = os.path.join(BASE_DIR, "scratch", "wlasl_clips")
    os.makedirs(temp_clip_dir, exist_ok=True)

    engine = LandmarkEngine()

    all_features: List[np.ndarray] = []
    all_labels: List[str] = []
    all_signers: List[int] = []
    all_video_ids: List[str] = []
    all_splits: List[str] = []

    per_class_counts: Dict[str, int] = {v: 0 for v in set(TARGET_GLOSS_MAP.values())}
    successful_videos: Dict[str, int] = {v: 0 for v in set(TARGET_GLOSS_MAP.values())}

    total_attempts = 0
    total_successes = 0

    for gloss_name, sign_id, instances in target_entries:
        print(f"\n--- Processing '{gloss_name}' -> '{sign_id}' (Total instances in catalog: {len(instances)}) ---")
        instances_to_process = instances[:max_instances_per_gloss]

        for inst in instances_to_process:
            total_attempts += 1
            vid_id = inst["video_id"]
            url = inst["url"]
            fps = inst.get("fps", 25)
            f_start = inst.get("frame_start", 1)
            f_end = inst.get("frame_end", -1)
            signer_id = inst.get("signer_id", total_attempts)
            split = inst.get("split", "train")

            clip_filename = f"{vid_id}.mp4"
            clip_path = os.path.join(temp_clip_dir, clip_filename)

            if f_end > f_start:
                start_sec = max(0.0, (f_start - 4) / fps)
                end_sec = (f_end + 4) / fps
            else:
                start_sec = 0.0
                end_sec = 6.0

            cmd = [
                "yt-dlp",
                "-f", "bestvideo[height<=360]/bestvideo/best",
                "--no-playlist",
                "--download-sections", f"*{start_sec:.1f}-{end_sec:.1f}",
                "-P", temp_clip_dir,
                "-o", clip_filename,
                "--force-overwrites",
                url
            ]

            try:
                # 20 second timeout per clip download
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=25.0)
                if res.returncode != 0 or not os.path.exists(clip_path):
                    # Clip might be removed or private
                    continue

                # Process video frames with MediaPipe
                cap = cv2.VideoCapture(clip_path)
                frame_count = 0
                valid_frames_in_clip = 0

                while True:
                    ret, frame = cap.read()
                    if not ret:
                        break
                    frame_count += 1
                    cv_res = engine.process_frame(frame)
                    hands = cv_res.get("hands", [])
                    if hands and len(hands[0].get("landmarks", [])) >= 21:
                        hand_lms = hands[0]["landmarks"]
                        pose = cv_res.get("pose")
                        feat = LandmarkFeatureExtractor.extract_features(hand_lms, pose=pose, version=2)

                        all_features.append(feat)
                        all_labels.append(sign_id)
                        all_signers.append(signer_id)
                        all_video_ids.append(vid_id)
                        all_splits.append(split)

                        valid_frames_in_clip += 1
                        per_class_counts[sign_id] += 1

                cap.release()

                if valid_frames_in_clip > 0:
                    total_successes += 1
                    successful_videos[sign_id] += 1
                    print(f"  [OK] Video {vid_id} (Signer {signer_id}): Extracted {valid_frames_in_clip}/{frame_count} frames.")
                else:
                    print(f"  [SKIP] Video {vid_id}: No hand landmarks detected across {frame_count} frames.")

            except subprocess.TimeoutExpired:
                print(f"  [TIMEOUT] Download timed out for video {vid_id}")
            except Exception as e:
                print(f"  [ERROR] Video {vid_id}: {str(e)}")
            finally:
                if os.path.exists(clip_path):
                    try:
                        os.remove(clip_path)
                    except Exception:
                        pass

    out_npz = os.path.join(BASE_DIR, "data", "wlasl_extracted_features.npz")
    np.savez_compressed(
        out_npz,
        features=np.array(all_features, dtype=np.float32),
        labels=np.array(all_labels, dtype=object),
        signers=np.array(all_signers, dtype=np.int32),
        video_ids=np.array(all_video_ids, dtype=object),
        splits=np.array(all_splits, dtype=object)
    )

    print("\n" + "=" * 60)
    print("WLASL DATASET ACQUISITION AND PREPROCESSING SUMMARY")
    print("=" * 60)
    print(f"Total Video Clips Attempted: {total_attempts}")
    print(f"Successful Clips Extracted:   {total_successes}")
    print(f"Total Extracted Frames:       {len(all_features)}")
    print(f"Feature Dimension:            {all_features[0].shape[0] if all_features else 0}")
    print(f"Output File:                  {out_npz}")
    print("\nPer-Sign Breakdown:")
    for sign_id, count in sorted(per_class_counts.items()):
        vids = successful_videos[sign_id]
        print(f"  {sign_id:15s}: {count:5d} frames across {vids} independent videos")
    print("=" * 60)

if __name__ == "__main__":
    acquire_and_preprocess(max_instances_per_gloss=7)
