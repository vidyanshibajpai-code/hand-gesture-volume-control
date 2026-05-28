# 🖐️ Hand Gesture Volume & Media Controller

Control your system volume and media playback using nothing but your hand and a webcam — powered by **MediaPipe** and **OpenCV**.

---

## ✨ Features

| Gesture | Action |
|---|---|
| 🤏 **Pinch** (thumb + index finger close together) | Adjust system volume |
| ✋ **Open Hand** (all four fingers extended) | Play / Pause media |

- Real-time hand landmark detection via MediaPipe
- Smooth, debounced gesture recognition (no flickering)
- On-screen volume bar and mode labels
- FPS counter for performance monitoring
- Cross-platform: **Windows**, **macOS**, **Linux**

---

## 📁 Project Structure

```
gesture-control/
├── main.py               # Entry point — camera loop & UI
├── hand_tracker.py       # MediaPipe hand landmark detection
├── gesture_controller.py # Gesture logic (pinch, open hand)
├── volume_controller.py  # Cross-platform audio control
├── utils.py              # Drawing helpers (volume bar)
└── requirements.txt      # Python dependencies
```

---

## 🖥️ Requirements

- Python **3.8 – 3.11** (MediaPipe 0.10.x does **not** support Python 3.12+)
- A working webcam
- Windows / macOS / Linux

---

## ⚙️ Installation

### 1. Clone / download the project

```bash
git clone https://github.com/tanyabajpai/gesture-control.git
cd gesture-control
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

> **Windows users only** — `pycaw` and `comtypes` are included in `requirements.txt` automatically via the platform marker.
>
> **Linux users** — install ALSA utils for volume control:
> ```bash
> sudo apt install alsa-utils
> ```
> **macOS users** — `osascript` is built-in; no extra steps needed.

---

## 🚀 Running

```bash
python main.py
```

Press **Q** or **ESC** to quit.

---

## 🕹️ How to Use

### 🔊 Volume Control — Pinch Gesture
1. Bring your **thumb tip and index fingertip together** (pinch).
2. While pinching, **rotate / move your hand** — the angle between your thumb, wrist, and index finger maps to volume (0 → 100%).
3. A green volume bar appears near your hand showing the current level.

### ⏯️ Play / Pause — Open Hand Gesture
1. Extend **all four fingers** (index, middle, ring, pinky) upward.
2. Hold the pose briefly — media play/pause fires once per gesture with an 0.8 s cooldown to prevent double-triggering.

---

## 🐛 Common Issues & Fixes

| Problem | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: pycaw` | Package not installed | `pip install pycaw comtypes` (Windows only) |
| `ModuleNotFoundError: pyautogui` | Missing from old requirements | `pip install pyautogui` |
| `mediapipe` install fails | Python 3.12+ not supported | Use Python 3.10 or 3.11 |
| Volume doesn't change on Linux | `amixer` not found | `sudo apt install alsa-utils` |
| Camera not opening | Wrong device index | Change `cv2.VideoCapture(0)` → `cv2.VideoCapture(1)` in `main.py` |
| Open Hand never triggers | Mode lock delay conflict | Already fixed — `MODE_DELAY` in `main.py` reduced to 0.15 s |
| Volume jumps on mode switch | Shared smoothing state | Already fixed — per-mode `smooth()` in `gesture_controller.py` |
| Low FPS | CPU overload | Lower camera resolution: add `cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)` |

---

## 🔧 Configuration

All tunable constants are at the top of their respective files:

| File | Variable | Default | Description |
|---|---|---|---|
| `gesture_controller.py` | `smooth_factor` | `0.75` | Volume smoothing (higher = smoother but slower) |
| `gesture_controller.py` | `lock_delay` | `0.3 s` | Time before a new mode is confirmed |
| `gesture_controller.py` | `cooldown` | `0.8 s` | Minimum time between play/pause triggers |
| `gesture_controller.py` | `pinch_dist` threshold | `60 px` | Max pixel distance to count as a pinch |
| `main.py` | `MODE_DELAY` | `0.15 s` | Delay before mode label updates on screen |

---

## 🧠 Architecture

```
Webcam frame
    │
    ▼
HandTracker.process()         ← MediaPipe RGB inference
    │
    ▼
HandTracker.get_landmarks()   ← 21 (x, y) landmark points
    │
    ▼
GestureController.detect_gesture()
    ├── OPEN HAND → "PLAY_PAUSE"
    └── PINCH     → "VOLUME" + ratio (0.0–1.0)
          │
          ▼
    VolumeController.set_volume(ratio)   ← pycaw / osascript / amixer
          │
          ▼
    pyautogui.press("playpause")         ← media key simulation
          │
          ▼
    OpenCV HUD overlay + cv2.imshow()
```

---

## 📄 License

MIT License — free to use, modify, and distribute.