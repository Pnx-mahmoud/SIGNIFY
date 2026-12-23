# Smart ASL Learning Platform (Dual-AI Neuro-Symbolic & Edge Vision Stack)

An interactive, high-performance web platform for learning and translating **American Sign Language (ASL)** with real-time feedback, engineered for sub-50ms response times.

---

## 🚀 Key Highlights & Architecture

- **Dual-AI Neuro-Symbolic Inference Engine:**
  - **Machine Learning (MLP Neural Network):** Trained scikit-learn Multi-Layer Perceptron (`MLPClassifier(128, 64)`) operating on a 69-dimensional scale-, rotation-, and translation-invariant landmark vector for instantaneous sign classification ($0.17$ ms inference).
  - **Deterministic Biomechanical Rules:** Precise finger angle, curl state, and palm-orientation heuristics that provide fine-grained motor guidance (e.g., *"Tuck your thumb closer to index base"*).
  - **Generative AI ASL Tutor (SignSage):** Real-time conversational tutoring powered by Google Gemini, answering questions about hand formation, motor ergonomics, and Deaf culture etiquette.
- **Biomechanical Hand Skeleton Tracking:**
  - **Aspect-Ratio Compensated Canvas:** Dynamic projection mapping solves coordinate shearing across any browser window aspect ratio.
  - **Velocity-Adaptive Smoothing Filter:** Exponential smoothing ($\alpha \in [0.35, 0.85]$) that eliminates camera sensor jitter without introducing movement latency.
  - **Multi-Hand Stability:** Automatic dominant hand pinning with secondary hands highlighted in subtle translucent cyan.
- **Dual Learning & Translation Modalities:**
  - **Guided Curriculum Practice:** 20 core ASL signs (13 static alphabet letters/digits + 7 dynamic conversational phrases like *"Hello"*, *"Thank You"*, *"Please"*, *"Sorry"*, *"Yes"*, *"No"*, *"Help"*) featuring vector SVG illustrations and transparent ghost alignment guides.
  - **Live Free Practice & Translation Ribbon:** Unguided fingerspelling and continuous signing with automatic character appending, hold debouncer, backspace/space/clear controls, and spoken audio playback via Web Speech API.
- **Raspberry Pi 4 Edge Capture Node:**
  - Dedicated Python streaming client (`rpi_edge_streamer.py`) utilizing `Picamera2` (IMX219) or USB UVC cameras with hardware ISP JPEG encoding.
  - Ultra-compact 16-byte binary WebSocket packet structure (`!IdHH`) for latency-free edge-to-server video relay.

---

## ⚡ Quickstart Guide

### 1. Requirements
Ensure Python 3.10+ is installed:
```bash
pip install -r requirements.txt
```

### 2. Launch the Web Platform

#### Option A: One-Click Desktop Shortcut (Recommended)
Double-click the **`Smart ASL Platform`** shortcut on your Desktop, or run:
```bash
launch.bat
```
*(Automatically starts the local server and opens your default browser at `http://localhost:8000`)*.

#### Option B: Manual Startup
```bash
python run.py
```
Open your browser at: **[http://localhost:8000](http://localhost:8000)**

### 3. Connect Raspberry Pi 4 (Optional Edge Capture)
On the Raspberry Pi 4 with camera attached:
```bash
python rpi_edge_streamer.py --server ws://<SERVER_IP>:8000/ws/stream
```

---

## 🧪 Verification & Benchmark Suites

Run automated test suites to verify system health and performance:

```bash
# 1. Complete End-to-End System Benchmark (API, WebSocket, Free Practice, Trajectories, Latency)
python verify_e2e_integration.py

# 2. MediaPipe Vision & Landmark Extraction Suite
python verify_mediapipe.py

# 3. Dual-AI Architecture & MLP Classifier Suite
python verify_ai_systems.py

# 4. Educational Visual Guides & SVG Reference Suite
python verify_visual_education.py
```

---

## 📁 Repository Structure

```
d:\New folder (2)\
  ├── app/
  │   ├── asl_recognizer.py      # Core recognition engine (static geometry, dynamic trajectories, free mode)
  │   ├── curriculum.py          # 20-sign ASL curriculum dictionary & visual guides
  │   ├── landmark_engine.py     # MediaPipe Tasks Hand & Pose extraction
  │   ├── landmark_features.py   # 69-dimensional invariant feature vector extractor
  │   ├── ml_classifier.py       # Scikit-learn MLP Neural Network inference loader
  │   ├── gemini_tutor.py        # SignSage conversational AI tutor powered by Gemini
  │   ├── session_manager.py     # Practice coordinator, scoring, hold timer & state machines
  │   ├── main.py                # FastAPI ASGI server, REST endpoints & binary/JSON WebSocket hub
  │   ├── models/                # Trained weights (asl_classifier.joblib, mediapipe task models)
  │   ├── static/
  │   │   ├── css/styles.css     # Glassmorphism dark UI, HUD gauges, responsive studio layout
  │   │   └── js/
  │   │       ├── app.js         # Client WebSocket coordinator, LandmarkSmoother, translation ribbon
  │   │       └── sign_svgs.js   # 20 vector SVG anatomical hand illustrations
  │   └── templates/
  │       └── index.html         # Responsive Tailwind CSS learning interface
  ├── rpi_edge_streamer.py       # Raspberry Pi 4 Picamera2 binary WebSocket streaming client
  ├── train_asl_model.py         # MLP Neural Network training & synthetic feature generator
  ├── run.py                     # ASGI server entrypoint
  ├── verify_e2e_integration.py  # End-to-end 5-stage benchmark suite
  ├── verify_ai_systems.py       # Dual-AI architecture verification suite
  ├── verify_mediapipe.py        # MediaPipe landmark extraction verification
  ├── verify_visual_education.py # Curriculum visual assets verification
  ├── requirements.txt           # Python dependencies
  └── PROJECT_PLAN.md            # Architectural specification & roadmap
```

---

## 🎮 Interactive Controls & Hotkeys

- **Viewport Toolbar:**
  - 🔄 **Mirror**: Flips video feed and skeleton coordinates horizontally for intuitive mirror signing.
  - 🦴 **Skeleton**: Toggles real-time skeleton overlay on/off.
  - 🎨 **Style**: Swaps between *Neon Glow* (vibrant soft-glow joints) and *Tech Wire* (clean high-contrast lines).
  - 📹 **Camera**: Selects between local webcam and edge network stream.
- **Keyboard Shortcuts:**
  - <kbd>Space</kbd>: Start / Stop practice session
  - <kbd>&rarr;</kbd>: Next sign in curriculum
  - <kbd>&larr;</kbd>: Previous sign in curriculum
  - <kbd>M</kbd>: Trigger error simulation for coaching advice
- **Translation Controls (Free Mode):**
  - <kbd>⌫</kbd> Backspace character
  - <kbd>␣</kbd> Add space
  - <kbd>🗑️</kbd> Clear sentence ribbon
  - <kbd>🔊</kbd> Speak translated sentence aloud (TTS)
