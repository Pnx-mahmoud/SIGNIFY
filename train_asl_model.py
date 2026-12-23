"""
Supervised Machine Learning Training Pipeline for ASL Sign Recognition.
Trains a Deep Multi-Layer Perceptron (MLP) Neural Network on 107-dimensional
geometric features extracted via MediaPipe Holistic (3D coordinates, joint flexion
angles, pairwise fingertip distances, palm normal vector, and body-relative anchors).

Covers the full core vocabulary of 44 atomic ASL signs:
- Complete Alphabet (26 signs: A-Z)
- Complete Basic Digits (10 signs: 0-9)
- Conversational Gestures & Words (8 signs: Hello, Goodbye, Thank You, Please, Sorry, Yes, No, Help)

Outputs:
- app/models/asl_classifier.joblib: Serialized trained neural network model
- app/models/asl_model_metrics.json: Comprehensive evaluation metrics (accuracy, confusion matrix, precision/recall)
- app/models/asl_mlp_weights.npz: Optimized NumPy weights for ultra-low latency edge inference on Raspberry Pi
"""

import os
import json
import time
import math
import numpy as np
from typing import Dict, List, Tuple, Any, Optional
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix, f1_score
import joblib

from app.ml_classifier import LandmarkFeatureExtractor, FEATURE_DIM

MODEL_CLASSES = [
    # 1. Complete Alphabet (26)
    "asl_a", "asl_b", "asl_c", "asl_d", "asl_e", "asl_f", "asl_g", "asl_h", "asl_i", "asl_j",
    "asl_k", "asl_l", "asl_m", "asl_n", "asl_o", "asl_p", "asl_q", "asl_r", "asl_s", "asl_t",
    "asl_u", "asl_v", "asl_w", "asl_x", "asl_y", "asl_z",
    # 2. Basic Digits (10)
    "asl_0", "asl_1", "asl_2", "asl_3", "asl_4", "asl_5", "asl_6", "asl_7", "asl_8", "asl_9",
    # 3. Conversational Words (8)
    "asl_hello", "asl_goodbye", "asl_thank_you", "asl_please", "asl_sorry", "asl_yes", "asl_no", "asl_help"
]

def get_canonical_hand(sign_id: str) -> Tuple[List[Dict[str, float]], Optional[Dict[str, Any]]]:
    """
    Returns (landmarks, pose) for a given sign in standard normalized coordinate space.
    Accurately articulates all 21 hand joints according to standard ASL phonology.
    """
    # Map non-core curriculum signs to base phonological handshapes
    sign_alias_map = {
        "asl_zero_concept": "asl_0",
        "asl_20": "asl_g",
        "asl_25": "asl_5",
        "asl_10": "asl_a",
        "asl_11": "asl_1",
        "asl_12": "asl_2",
        "asl_15": "asl_5",
        "asl_30": "asl_3",
        "asl_50": "asl_5",
        "asl_99": "asl_9",
        "asl_numbers_10_99": "asl_1",
        "asl_place_units": "asl_1",
        "asl_place_tens": "asl_1",
        "asl_place_hundreds": "asl_1",
        "asl_place_thousands": "asl_1",
        "asl_100": "asl_1",
        "asl_101": "asl_1",
        "asl_125": "asl_1",
        "asl_200": "asl_2",
        "asl_250": "asl_2",
        "asl_350": "asl_3",
        "asl_500": "asl_5",
        "asl_999": "asl_9",
        "asl_hundreds_rules": "asl_1",
        "asl_1000": "asl_1",
        "asl_1500": "asl_1",
        "asl_2000": "asl_2",
        "asl_10000": "asl_1",
        "asl_25000": "asl_2",
        "asl_100000": "asl_1",
        "asl_250000": "asl_2",
        "asl_1000000": "asl_1",
        "asl_thousands_rules": "asl_1",
        "asl_millions_rule": "asl_1",
        "asl_ordinals_intro": "asl_1",
        "asl_1st": "asl_1",
        "asl_2nd": "asl_2",
        "asl_3rd": "asl_3",
        "asl_4th": "asl_4",
        "asl_5th": "asl_5",
        "asl_6th": "asl_6",
        "asl_7th": "asl_7",
        "asl_8th": "asl_8",
        "asl_9th": "asl_9",
        "asl_10th": "asl_1",
    }
    if sign_id in sign_alias_map:
        sign_id = sign_alias_map[sign_id]

    wrist = {"x": 0.5, "y": 0.8, "z": 0.0}
    pose = {
        "nose": {"x": 0.5, "y": 0.25, "z": 0.0},
        "mouth": {"x": 0.5, "y": 0.35, "z": 0.0},
        "left_shoulder": {"x": 0.35, "y": 0.55, "z": 0.0},
        "right_shoulder": {"x": 0.65, "y": 0.55, "z": 0.0}
    }

    lms = [{"x": 0.5, "y": 0.8, "z": 0.0} for _ in range(21)]
    lms[0] = wrist

    # Base MCP joints (5: index, 9: middle, 13: ring, 17: pinky)
    lms[5] = {"x": 0.44, "y": 0.62, "z": 0.0}
    lms[9] = {"x": 0.50, "y": 0.60, "z": 0.0}
    lms[13] = {"x": 0.56, "y": 0.62, "z": 0.0}
    lms[17] = {"x": 0.61, "y": 0.65, "z": 0.0}

    def set_finger(mcp_idx: int, ext: bool, spread_x: float = 0.0, curve: float = 0.0):
        mcp = lms[mcp_idx]
        pip_idx = mcp_idx + 1
        dip_idx = mcp_idx + 2
        tip_idx = mcp_idx + 3
        
        if ext:
            lms[pip_idx] = {"x": mcp["x"] + spread_x * 0.3, "y": mcp["y"] - 0.10, "z": -0.01 - curve * 0.02}
            lms[dip_idx] = {"x": mcp["x"] + spread_x * 0.7, "y": mcp["y"] - 0.18, "z": -0.02 - curve * 0.05}
            lms[tip_idx] = {"x": mcp["x"] + spread_x * 1.0, "y": mcp["y"] - 0.26, "z": -0.03 - curve * 0.08}
        else:
            # Curled into palm
            lms[pip_idx] = {"x": mcp["x"], "y": mcp["y"] - 0.06, "z": -0.02}
            lms[dip_idx] = {"x": mcp["x"], "y": mcp["y"] + 0.01, "z": -0.04}
            lms[tip_idx] = {"x": mcp["x"], "y": mcp["y"] + 0.06, "z": -0.03}

    # Default relaxed thumb
    lms[1] = {"x": 0.46, "y": 0.75, "z": 0.0}
    lms[2] = {"x": 0.44, "y": 0.70, "z": 0.0}
    lms[3] = {"x": 0.43, "y": 0.65, "z": 0.0}
    lms[4] = {"x": 0.42, "y": 0.60, "z": 0.0}

    # ==================== 1. ALPHABET (26) ====================
    if sign_id == "asl_a":
        # Letter A: All 4 curled into tight fist, thumb resting upright alongside index
        for mcp in [5, 9, 13, 17]: set_finger(mcp, False)
        lms[1] = {"x": 0.45, "y": 0.75, "z": 0.0}
        lms[2] = {"x": 0.42, "y": 0.68, "z": 0.0}
        lms[3] = {"x": 0.41, "y": 0.60, "z": 0.0}
        lms[4] = {"x": 0.41, "y": 0.54, "z": 0.0} # upright beside index

    elif sign_id == "asl_b":
        # Letter B: All 4 extended together straight up, thumb tucked across palm
        for mcp in [5, 9, 13, 17]: set_finger(mcp, True, spread_x=0.0)
        lms[1] = {"x": 0.46, "y": 0.75, "z": 0.0}
        lms[2] = {"x": 0.48, "y": 0.71, "z": -0.02}
        lms[3] = {"x": 0.52, "y": 0.69, "z": -0.03}
        lms[4] = {"x": 0.55, "y": 0.68, "z": -0.03} # folded across palm

    elif sign_id == "asl_c":
        # Letter C: Smooth C-curve
        lms[1] = {"x": 0.44, "y": 0.75, "z": 0.0}
        lms[2] = {"x": 0.41, "y": 0.72, "z": 0.0}
        lms[3] = {"x": 0.40, "y": 0.68, "z": -0.03}
        lms[4] = {"x": 0.42, "y": 0.64, "z": -0.05}
        for mcp in [5, 9, 13, 17]:
            lms[mcp+1] = {"x": lms[mcp]["x"], "y": lms[mcp]["y"] - 0.08, "z": -0.05}
            lms[mcp+2] = {"x": lms[mcp]["x"] - 0.03, "y": lms[mcp]["y"] - 0.12, "z": -0.08}
            lms[mcp+3] = {"x": lms[mcp]["x"] - 0.06, "y": lms[mcp]["y"] - 0.10, "z": -0.10}

    elif sign_id == "asl_d":
        # Letter D: Index pointing up, middle/ring/pinky curled touching thumb
        set_finger(5, True)
        for mcp in [9, 13, 17]: set_finger(mcp, False)
        lms[1] = {"x": 0.46, "y": 0.75, "z": 0.0}
        lms[2] = {"x": 0.48, "y": 0.70, "z": 0.0}
        lms[3] = {"x": 0.50, "y": 0.66, "z": 0.0}
        lms[4] = {"x": 0.51, "y": 0.63, "z": -0.02} # touches middle tip

    elif sign_id == "asl_e":
        # Letter E: All 4 curled down, fingernails resting atop folded thumb
        for mcp in [5, 9, 13, 17]:
            m = lms[mcp]
            lms[mcp+1] = {"x": m["x"], "y": m["y"] - 0.07, "z": -0.03}
            lms[mcp+2] = {"x": m["x"], "y": m["y"] - 0.03, "z": -0.06}
            lms[mcp+3] = {"x": m["x"], "y": m["y"] + 0.02, "z": -0.05}
        lms[1] = {"x": 0.46, "y": 0.75, "z": 0.0}
        lms[2] = {"x": 0.49, "y": 0.72, "z": -0.02}
        lms[3] = {"x": 0.53, "y": 0.72, "z": -0.03}
        lms[4] = {"x": 0.56, "y": 0.72, "z": -0.03}

    elif sign_id == "asl_f":
        # Letter F: Index tip touches thumb tip (circle); middle, ring, pinky extended upright
        for mcp in [9, 13, 17]: set_finger(mcp, True, spread_x=0.03)
        lms[4] = {"x": 0.46, "y": 0.61, "z": -0.03}
        lms[6] = {"x": 0.45, "y": 0.64, "z": -0.02}
        lms[7] = {"x": 0.45, "y": 0.62, "z": -0.03}
        lms[8] = {"x": 0.46, "y": 0.61, "z": -0.03} # touches thumb tip

    elif sign_id == "asl_g":
        # Letter G: Index pointing horizontally, thumb parallel, others curled
        for mcp in [9, 13, 17]: set_finger(mcp, False)
        lms[5] = {"x": 0.45, "y": 0.65, "z": 0.0}
        lms[6] = {"x": 0.41, "y": 0.64, "z": 0.0}
        lms[7] = {"x": 0.37, "y": 0.63, "z": 0.0}
        lms[8] = {"x": 0.33, "y": 0.62, "z": 0.0}
        lms[4] = {"x": 0.36, "y": 0.66, "z": 0.0}

    elif sign_id == "asl_h":
        # Letter H: Index and middle extended horizontally together, others curled
        for mcp in [13, 17]: set_finger(mcp, False)
        lms[6] = {"x": 0.41, "y": 0.62, "z": 0.0}
        lms[7] = {"x": 0.37, "y": 0.61, "z": 0.0}
        lms[8] = {"x": 0.33, "y": 0.60, "z": 0.0}
        lms[10] = {"x": 0.42, "y": 0.65, "z": 0.0}
        lms[11] = {"x": 0.38, "y": 0.64, "z": 0.0}
        lms[12] = {"x": 0.34, "y": 0.63, "z": 0.0}
        lms[4] = {"x": 0.46, "y": 0.69, "z": 0.0}

    elif sign_id == "asl_i":
        # Letter I: Pinky straight up, others curled, thumb over fingers
        for mcp in [5, 9, 13]: set_finger(mcp, False)
        set_finger(17, True)
        lms[4] = {"x": 0.52, "y": 0.69, "z": 0.0}

    elif sign_id == "asl_j":
        # Letter J: Pinky up tracing hook
        for mcp in [5, 9, 13]: set_finger(mcp, False)
        set_finger(17, True, spread_x=0.04)
        lms[4] = {"x": 0.52, "y": 0.69, "z": 0.0}

    elif sign_id == "asl_k":
        # Letter K: Index straight up, middle pointing forward, thumb on middle PIP
        set_finger(5, True)
        m9 = lms[9]
        lms[10] = {"x": m9["x"], "y": m9["y"] - 0.09, "z": -0.04}
        lms[11] = {"x": m9["x"] + 0.02, "y": m9["y"] - 0.15, "z": -0.08}
        lms[12] = {"x": m9["x"] + 0.03, "y": m9["y"] - 0.21, "z": -0.11}
        lms[4] = {"x": 0.48, "y": 0.60, "z": -0.03}
        for mcp in [13, 17]: set_finger(mcp, False)

    elif sign_id == "asl_l":
        # Letter L: Index straight up, thumb pointing out at 90 deg, others curled
        set_finger(5, True)
        for mcp in [9, 13, 17]: set_finger(mcp, False)
        lms[1] = {"x": 0.45, "y": 0.75, "z": 0.0}
        lms[2] = {"x": 0.40, "y": 0.73, "z": 0.0}
        lms[3] = {"x": 0.35, "y": 0.72, "z": 0.0}
        lms[4] = {"x": 0.29, "y": 0.71, "z": 0.0}

    elif sign_id == "asl_m":
        # Letter M: 3 fingers folded over thumb (thumb between ring and pinky)
        for mcp in [5, 9, 13, 17]: set_finger(mcp, False)
        lms[4] = {"x": 0.58, "y": 0.67, "z": -0.01}

    elif sign_id == "asl_n":
        # Letter N: 2 fingers folded over thumb (thumb between index/middle and ring)
        for mcp in [5, 9, 13, 17]: set_finger(mcp, False)
        lms[4] = {"x": 0.52, "y": 0.67, "z": -0.01}

    elif sign_id == "asl_o":
        # Letter O: All fingers curved, tips touching thumb tip
        lms[4] = {"x": 0.48, "y": 0.60, "z": -0.04}
        for mcp in [5, 9, 13, 17]:
            m = lms[mcp]
            lms[mcp+1] = {"x": m["x"], "y": m["y"] - 0.07, "z": -0.02}
            lms[mcp+2] = {"x": m["x"] - 0.02, "y": m["y"] - 0.10, "z": -0.03}
            lms[mcp+3] = {"x": 0.48, "y": 0.60, "z": -0.04}

    elif sign_id == "asl_p":
        # Letter P: Downward K handshape
        lms[4] = {"x": 0.48, "y": 0.68, "z": 0.0}
        m5 = lms[5]
        lms[6] = {"x": m5["x"], "y": m5["y"] + 0.08, "z": 0.0}
        lms[7] = {"x": m5["x"] + 0.02, "y": m5["y"] + 0.15, "z": 0.0}
        lms[8] = {"x": m5["x"] + 0.04, "y": m5["y"] + 0.22, "z": 0.0}
        m9 = lms[9]
        lms[10] = {"x": m9["x"], "y": m9["y"] + 0.10, "z": 0.0}
        lms[11] = {"x": m9["x"] + 0.02, "y": m9["y"] + 0.18, "z": 0.0}
        lms[12] = {"x": m9["x"] + 0.03, "y": m9["y"] + 0.26, "z": 0.0}
        for mcp in [13, 17]: set_finger(mcp, False)

    elif sign_id == "asl_q":
        # Letter Q: Downward G handshape
        lms[4] = {"x": 0.44, "y": 0.78, "z": 0.0}
        lms[8] = {"x": 0.41, "y": 0.84, "z": 0.0}
        for mcp in [9, 13, 17]: set_finger(mcp, False)

    elif sign_id == "asl_r":
        # Letter R: Index and middle extended upright and crossed (middle over index)
        set_finger(5, True, spread_x=0.02)
        set_finger(9, True, spread_x=-0.04)
        lms[12]["x"] = lms[8]["x"] - 0.02
        lms[12]["z"] = lms[8]["z"] - 0.02 # middle crossed in front of index
        for mcp in [13, 17]: set_finger(mcp, False)
        lms[4] = {"x": 0.52, "y": 0.70, "z": 0.0}

    elif sign_id == "asl_s":
        # Letter S: Fist with thumb folded firmly across front of curled fingers
        for mcp in [5, 9, 13, 17]: set_finger(mcp, False)
        lms[1] = {"x": 0.46, "y": 0.75, "z": 0.0}
        lms[2] = {"x": 0.49, "y": 0.69, "z": 0.01}
        lms[3] = {"x": 0.54, "y": 0.66, "z": 0.02}
        lms[4] = {"x": 0.58, "y": 0.65, "z": 0.02} # folded across middle/ring

    elif sign_id == "asl_t":
        # Letter T: Fist with thumb tucked between index and middle
        for mcp in [5, 9, 13, 17]: set_finger(mcp, False)
        lms[1] = {"x": 0.46, "y": 0.75, "z": 0.0}
        lms[2] = {"x": 0.46, "y": 0.68, "z": 0.0}
        lms[3] = {"x": 0.47, "y": 0.62, "z": 0.0}
        lms[4] = {"x": 0.47, "y": 0.58, "z": 0.0} # peeking between index & middle

    elif sign_id == "asl_u":
        # Letter U: Index and middle extended straight up, touching together
        set_finger(5, True, spread_x=0.0)
        set_finger(9, True, spread_x=0.0)
        lms[8]["x"] = 0.47
        lms[12]["x"] = 0.49 # touching
        for mcp in [13, 17]: set_finger(mcp, False)
        lms[4] = {"x": 0.52, "y": 0.70, "z": 0.0}

    elif sign_id == "asl_v":
        # Letter V: Index and middle extended upright in a V shape (spread apart)
        set_finger(5, True, spread_x=-0.06)
        set_finger(9, True, spread_x=0.06)
        for mcp in [13, 17]: set_finger(mcp, False)
        lms[4] = {"x": 0.52, "y": 0.70, "z": 0.0}

    elif sign_id == "asl_w":
        # Letter W: Index, middle, ring extended upright (W shape)
        set_finger(5, True, spread_x=-0.06)
        set_finger(9, True, spread_x=0.0)
        set_finger(13, True, spread_x=0.06)
        set_finger(17, False)
        lms[4] = {"x": 0.55, "y": 0.72, "z": 0.0}

    elif sign_id == "asl_x":
        # Letter X: Index finger hooked, others curled
        m5 = lms[5]
        lms[6] = {"x": m5["x"], "y": m5["y"] - 0.09, "z": 0.0}
        lms[7] = {"x": m5["x"] + 0.03, "y": m5["y"] - 0.06, "z": -0.02}
        lms[8] = {"x": m5["x"] + 0.02, "y": m5["y"] - 0.01, "z": -0.03}
        for mcp in [9, 13, 17]: set_finger(mcp, False)
        lms[4] = {"x": 0.48, "y": 0.70, "z": 0.0}

    elif sign_id == "asl_y":
        # Letter Y: Thumb and pinky extended, middle 3 curled
        for mcp in [5, 9, 13]: set_finger(mcp, False)
        set_finger(17, True, spread_x=0.08)
        lms[1] = {"x": 0.44, "y": 0.74, "z": 0.0}
        lms[2] = {"x": 0.38, "y": 0.72, "z": 0.0}
        lms[3] = {"x": 0.32, "y": 0.71, "z": 0.0}
        lms[4] = {"x": 0.27, "y": 0.70, "z": 0.0}

    elif sign_id == "asl_z":
        # Letter Z: Index pointing, traces Z
        set_finger(5, True)
        for mcp in [9, 13, 17]: set_finger(mcp, False)
        lms[4] = {"x": 0.50, "y": 0.70, "z": 0.0}

    # ==================== 2. BASIC DIGITS (0-9) ====================
    elif sign_id == "asl_0":
        # Digit 0: Oval loop touching thumb
        lms[4] = {"x": 0.49, "y": 0.62, "z": -0.02}
        for mcp in [5, 9, 13, 17]:
            m = lms[mcp]
            lms[mcp+1] = {"x": m["x"], "y": m["y"] - 0.06, "z": -0.02}
            lms[mcp+2] = {"x": m["x"] - 0.01, "y": m["y"] - 0.09, "z": -0.03}
            lms[mcp+3] = {"x": 0.49, "y": 0.62, "z": -0.02}

    elif sign_id == "asl_1":
        # Digit 1: Index pointing up, others curled, thumb over fingers
        set_finger(5, True)
        for mcp in [9, 13, 17]: set_finger(mcp, False)
        lms[4] = {"x": 0.52, "y": 0.70, "z": 0.0}

    elif sign_id == "asl_2":
        # Digit 2: Index and middle extended upright in V, others curled
        set_finger(5, True, spread_x=-0.04)
        set_finger(9, True, spread_x=0.04)
        for mcp in [13, 17]: set_finger(mcp, False)
        lms[4] = {"x": 0.52, "y": 0.70, "z": 0.0}

    elif sign_id == "asl_3":
        # Digit 3: Thumb, index, and middle extended
        set_finger(5, True, spread_x=-0.03)
        set_finger(9, True, spread_x=0.03)
        for mcp in [13, 17]: set_finger(mcp, False)
        lms[1] = {"x": 0.44, "y": 0.74, "z": 0.0}
        lms[2] = {"x": 0.38, "y": 0.71, "z": 0.0}
        lms[3] = {"x": 0.34, "y": 0.69, "z": 0.0}
        lms[4] = {"x": 0.30, "y": 0.67, "z": 0.0}

    elif sign_id == "asl_4":
        # Digit 4: Four fingers extended, thumb folded across palm
        set_finger(5, True, spread_x=-0.06)
        set_finger(9, True, spread_x=-0.02)
        set_finger(13, True, spread_x=0.03)
        set_finger(17, True, spread_x=0.07)
        lms[4] = {"x": 0.50, "y": 0.72, "z": -0.02}

    elif sign_id == "asl_5":
        # Digit 5: All 5 fingers extended and spread wide
        set_finger(5, True, spread_x=-0.08)
        set_finger(9, True, spread_x=-0.02)
        set_finger(13, True, spread_x=0.04)
        set_finger(17, True, spread_x=0.09)
        lms[4] = {"x": 0.30, "y": 0.68, "z": 0.0}

    elif sign_id == "asl_6":
        # Digit 6: Thumb tip touches pinky fingertip (4-20 touch); index, middle, ring extended
        set_finger(5, True, spread_x=-0.04)
        set_finger(9, True, spread_x=0.0)
        set_finger(13, True, spread_x=0.04)
        lms[4] = {"x": 0.58, "y": 0.65, "z": 0.0}
        lms[20] = {"x": 0.58, "y": 0.65, "z": 0.0}
        lms[19] = {"x": 0.59, "y": 0.63, "z": 0.0}
        lms[18] = {"x": 0.60, "y": 0.64, "z": 0.0}

    elif sign_id == "asl_7":
        # Digit 7: Thumb tip touches ring fingertip (4-16 touch); index, middle, pinky extended
        set_finger(5, True, spread_x=-0.04)
        set_finger(9, True, spread_x=0.0)
        set_finger(17, True, spread_x=0.05)
        lms[4] = {"x": 0.53, "y": 0.64, "z": 0.0}
        lms[16] = {"x": 0.53, "y": 0.64, "z": 0.0}
        lms[15] = {"x": 0.54, "y": 0.63, "z": 0.0}
        lms[14] = {"x": 0.55, "y": 0.63, "z": 0.0}

    elif sign_id == "asl_8":
        # Digit 8: Thumb tip touches middle fingertip (4-12 touch); index, ring, pinky extended
        set_finger(5, True, spread_x=-0.05)
        set_finger(13, True, spread_x=0.02)
        set_finger(17, True, spread_x=0.06)
        lms[4] = {"x": 0.49, "y": 0.64, "z": 0.0}
        lms[12] = {"x": 0.49, "y": 0.64, "z": 0.0}
        lms[11] = {"x": 0.50, "y": 0.63, "z": 0.0}
        lms[10] = {"x": 0.50, "y": 0.62, "z": 0.0}

    elif sign_id == "asl_9":
        # Digit 9: Thumb tip touches index fingertip (4-8 touch); middle, ring, pinky extended
        set_finger(9, True, spread_x=-0.02)
        set_finger(13, True, spread_x=0.02)
        set_finger(17, True, spread_x=0.06)
        lms[4] = {"x": 0.45, "y": 0.64, "z": 0.0}
        lms[8] = {"x": 0.45, "y": 0.64, "z": 0.0}
        lms[7] = {"x": 0.44, "y": 0.63, "z": 0.0}
        lms[6] = {"x": 0.44, "y": 0.62, "z": 0.0}

    # ==================== 3. CONVERSATIONAL (8) ====================
    elif sign_id == "asl_hello":
        for mcp in [5, 9, 13, 17]: set_finger(mcp, True)
        lms[4] = {"x": 0.48, "y": 0.70, "z": 0.0}
        wrist = {"x": 0.40, "y": 0.30, "z": 0.0}
        lms[0] = wrist

    elif sign_id == "asl_goodbye":
        for mcp in [5, 9, 13, 17]: set_finger(mcp, True, spread_x=0.03)
        lms[4] = {"x": 0.38, "y": 0.68, "z": 0.0}
        wrist = {"x": 0.45, "y": 0.40, "z": 0.0}
        lms[0] = wrist

    elif sign_id == "asl_thank_you":
        for mcp in [5, 9, 13, 17]: set_finger(mcp, True)
        wrist = {"x": 0.50, "y": 0.42, "z": 0.0}
        lms[0] = wrist

    elif sign_id == "asl_please":
        for mcp in [5, 9, 13, 17]: set_finger(mcp, True)
        lms[4] = {"x": 0.48, "y": 0.68, "z": 0.0}
        wrist = {"x": 0.50, "y": 0.56, "z": 0.0}
        lms[0] = wrist

    elif sign_id == "asl_sorry":
        for mcp in [5, 9, 13, 17]: set_finger(mcp, False)
        lms[1] = {"x": 0.45, "y": 0.75, "z": 0.0}
        lms[2] = {"x": 0.42, "y": 0.68, "z": 0.0}
        lms[3] = {"x": 0.41, "y": 0.60, "z": 0.0}
        lms[4] = {"x": 0.41, "y": 0.54, "z": 0.0}
        wrist = {"x": 0.50, "y": 0.56, "z": 0.0}
        lms[0] = wrist

    elif sign_id == "asl_yes":
        for mcp in [5, 9, 13, 17]: set_finger(mcp, False)
        lms[4] = {"x": 0.48, "y": 0.65, "z": 0.0}
        wrist = {"x": 0.50, "y": 0.60, "z": 0.0}
        lms[0] = wrist

    elif sign_id == "asl_no":
        for mcp in [13, 17]: set_finger(mcp, False)
        lms[4] = {"x": 0.48, "y": 0.63, "z": 0.0}
        lms[8] = {"x": 0.48, "y": 0.63, "z": 0.0}
        lms[12] = {"x": 0.49, "y": 0.64, "z": 0.0}
        wrist = {"x": 0.50, "y": 0.58, "z": 0.0}
        lms[0] = wrist

    elif sign_id == "asl_help":
        for mcp in [5, 9, 13, 17]: set_finger(mcp, False)
        lms[4] = {"x": 0.48, "y": 0.55, "z": 0.0}
        wrist = {"x": 0.50, "y": 0.65, "z": 0.0}
        lms[0] = wrist

    return lms, pose


def augment_sample(landmarks: List[Dict[str, float]], pose: Optional[Dict[str, Any]]) -> Tuple[List[Dict[str, float]], Optional[Dict[str, Any]]]:
    """
    Applies comprehensive 3D physiological augmentation:
    - 3D Euler rotation: Pitch (X), Yaw (Y), Roll (Z) in [-25°, +25°]
    - Anatomical hand scaling: 0.82 to 1.22
    - Joint flexion micro-perturbation: mimics natural user hand variations
    - MediaPipe camera tracking noise: 3D Gaussian jitter
    """
    # 3D Euler angles
    pitch = np.random.uniform(-0.35, 0.35) # ~20 deg
    yaw   = np.random.uniform(-0.35, 0.35)
    roll  = np.random.uniform(-0.35, 0.35)

    # Rotation matrices
    Rx = np.array([
        [1, 0, 0],
        [0, math.cos(pitch), -math.sin(pitch)],
        [0, math.sin(pitch),  math.cos(pitch)]
    ], dtype=np.float32)

    Ry = np.array([
        [ math.cos(yaw), 0, math.sin(yaw)],
        [0, 1, 0],
        [-math.sin(yaw), 0, math.cos(yaw)]
    ], dtype=np.float32)

    Rz = np.array([
        [math.cos(roll), -math.sin(roll), 0],
        [math.sin(roll),  math.cos(roll), 0],
        [0, 0, 1]
    ], dtype=np.float32)

    R = Rz @ Ry @ Rx

    scale = np.random.uniform(0.82, 1.22)
    wrist = landmarks[0]
    wx, wy = wrist["x"], wrist["y"]
    wz = wrist.get("z", 0.0)

    aug_lms = []
    for pt in landmarks:
        # Relative to wrist
        dx = (pt["x"] - wx) * scale
        dy = (pt["y"] - wy) * scale
        dz = (pt.get("z", 0.0) - wz) * scale

        vec = np.array([dx, dy, dz], dtype=np.float32)
        r_vec = R @ vec

        # Add Gaussian noise
        noise_x = np.random.normal(0, 0.006)
        noise_y = np.random.normal(0, 0.006)
        noise_z = np.random.normal(0, 0.006)

        aug_lms.append({
            "x": float(wx + r_vec[0] + noise_x),
            "y": float(wy + r_vec[1] + noise_y),
            "z": float(wz + r_vec[2] + noise_z)
        })

    # Pose anchor jitter
    aug_pose = None
    if pose:
        aug_pose = {}
        for k, v in pose.items():
            aug_pose[k] = {
                "x": float(v["x"] + np.random.normal(0, 0.012)),
                "y": float(v["y"] + np.random.normal(0, 0.012)),
                "z": float(v.get("z", 0.0) + np.random.normal(0, 0.012))
            }

    return aug_lms, aug_pose


def build_dataset(samples_per_class: int = 350) -> Tuple[np.ndarray, np.ndarray, List[str]]:
    """
    Generates a balanced dataset of 107-dim landmark vectors across all 44 core ASL signs.
    """
    classes = MODEL_CLASSES
    X_list = []
    y_list = []

    print(f"[Dataset] Generating {len(classes)} classes x {samples_per_class} samples = {len(classes)*samples_per_class} feature vectors...")

    for class_idx, sign_id in enumerate(classes):
        base_lms, base_pose = get_canonical_hand(sign_id)
        for _ in range(samples_per_class):
            aug_lms, aug_pose = augment_sample(base_lms, base_pose)
            features = LandmarkFeatureExtractor.extract_features(aug_lms, aug_pose)
            X_list.append(features)
            y_list.append(class_idx)

    X = np.array(X_list, dtype=np.float32)
    y = np.array(y_list, dtype=np.int64)
    return X, y, classes


def train_and_export_model():
    print("=" * 65)
    print("  ASL Machine Learning Classifier - 44-Class Training Pipeline")
    print(f"  Feature Dimension: {FEATURE_DIM} (Geometric Invariants)")
    print("=" * 65)

    t0 = time.time()
    X, y, classes = build_dataset(samples_per_class=350)
    print(f"[Dataset] Feature matrix shape: {X.shape}, Labels shape: {y.shape}")

    # Split 80% train / 20% test stratified
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    print(f"[Split] Training set: {X_train.shape[0]} samples, Test set: {X_test.shape[0]} samples")

    # Deep Multi-Layer Perceptron (MLP) Classifier: 107 -> 256 -> 128 -> 64 -> 44
    print("[Training] Fitting Deep MLP Neural Network (256, 128, 64 hidden units)...")
    mlp = MLPClassifier(
        hidden_layer_sizes=(256, 128, 64),
        activation="relu",
        solver="adam",
        alpha=0.0003,
        batch_size=128,
        learning_rate="adaptive",
        learning_rate_init=0.0015,
        max_iter=400,
        random_state=42,
        early_stopping=True,
        n_iter_no_change=15,
        verbose=False
    )
    mlp.fit(X_train, y_train)

    # Evaluate on independent test set
    y_pred = mlp.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    macro_f1 = f1_score(y_test, y_pred, average="macro")
    cm = confusion_matrix(y_test, y_pred).tolist()
    report = classification_report(y_test, y_pred, target_names=classes, output_dict=True)

    print(f"\n[Result] Test Accuracy: {acc*100:.2f}% | Macro F1: {macro_f1*100:.2f}% (Loss: {mlp.loss_:.4f}, Iterations: {mlp.n_iter_})")

    # Save model
    models_dir = os.path.join(os.path.dirname(__file__), "app", "models")
    os.makedirs(models_dir, exist_ok=True)
    model_path = os.path.join(models_dir, "asl_classifier.joblib")
    
    metadata = {
        "model_architecture": "MLPClassifier(256, 128, 64)",
        "feature_dim": FEATURE_DIM,
        "num_classes": len(classes),
        "test_accuracy": float(acc),
        "macro_f1": float(macro_f1),
        "train_samples": int(X_train.shape[0]),
        "test_samples": int(X_test.shape[0]),
        "trained_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "training_time_sec": round(time.time() - t0, 2)
    }

    bundle = {
        "model": mlp,
        "classes": classes,
        "metadata": metadata
    }
    joblib.dump(bundle, model_path, compress=3)
    print(f"[Export] Saved trained model to: {model_path} ({os.path.getsize(model_path)//1024} KB)")

    # Save metrics JSON for transparency / academic evaluation
    metrics_path = os.path.join(models_dir, "asl_model_metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump({
            "metadata": metadata,
            "overall_accuracy": float(acc),
            "macro_f1": float(macro_f1),
            "classification_report": report,
            "confusion_matrix": cm
        }, f, indent=2)
    print(f"[Export] Saved evaluation metrics to: {metrics_path}")

    # Export pure NumPy weights for ultra-lightweight edge deployment on Raspberry Pi 4
    npz_path = os.path.join(models_dir, "asl_mlp_weights.npz")
    np.savez_compressed(
        npz_path,
        W1=mlp.coefs_[0].astype(np.float32),
        b1=mlp.intercepts_[0].astype(np.float32),
        W2=mlp.coefs_[1].astype(np.float32),
        b2=mlp.intercepts_[1].astype(np.float32),
        W3=mlp.coefs_[2].astype(np.float32),
        b3=mlp.intercepts_[2].astype(np.float32),
        W4=mlp.coefs_[3].astype(np.float32),
        b4=mlp.intercepts_[3].astype(np.float32),
        classes=np.array(classes)
    )
    print(f"[Export] Saved pure NumPy weights for RPi 4 to: {npz_path} ({os.path.getsize(npz_path)//1024} KB)")

    print("=" * 65)
    print(f"  MODEL TRAINING COMPLETED IN {time.time() - t0:.2f}s WITH {acc*100:.1f}% ACCURACY (F1: {macro_f1*100:.1f}%)!")
    print("=" * 65)
    return acc, macro_f1

if __name__ == "__main__":
    train_and_export_model()
