import cv2
import time
import pyautogui
import sys

from hand_tracker import HandTracker
from gesture_controller import GestureController
from volume_controller import VolumeController
from utils import draw_volume_bar

# ── Camera ────────────────────────────────────────────────────────────
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("[ERROR] Cannot open webcam.")
    sys.exit(1)

cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap.set(cv2.CAP_PROP_FPS, 30)

tracker = HandTracker(detection_conf=0.75, tracking_conf=0.75)
gesture = GestureController()
volume  = VolumeController()

vol_per        = volume.get_volume_percentage()
pp_flash_until = float('-inf')
FLASH_DURATION = 0.7
fps_time       = None  # set on first frame to avoid garbage spike

# Fixed position for volume bar (top-right area, never overlaps hand)
VOL_BAR_X = 560   # fixed X — right side of 640px frame
VOL_BAR_Y = 320   # fixed Y — middle-lower area

print("Gesture Control — Q or ESC to quit")

while True:
    ok, frame = cap.read()
    if not ok:
        continue

    frame = cv2.flip(frame, 1)
    h, w  = frame.shape[:2]

    results = tracker.process(frame)
    lm_list = tracker.get_landmarks(frame, results)

    gesture_type, value, hand_pos, mode = gesture.detect_gesture(lm_list)
    now = time.time()

    # ── Actions ───────────────────────────────────────────────────────
    if gesture_type == "VOLUME" and value is not None:
        volume.set_volume(value)
        vol_per = volume.get_volume_percentage()

    elif gesture_type == "VOLUME_STABLE":
        vol_per = volume.get_volume_percentage()

    elif gesture_type == "PLAY_PAUSE":
        pyautogui.press("playpause")
        pp_flash_until = now + FLASH_DURATION

    # ── Pinch visual line ─────────────────────────────────────────────
    if lm_list and mode == "PINCH":
        thumb = tuple(lm_list[4][1:])
        index = tuple(lm_list[8][1:])
        cv2.line(frame, thumb, index, (0, 255, 80), 2)
        mid = ((thumb[0]+index[0])//2, (thumb[1]+index[1])//2)
        cv2.circle(frame, mid, 7, (0, 255, 80), -1)

    # ── HUD: idle hint ────────────────────────────────────────────────
    if mode is None:
        cv2.putText(frame, "Pinch = Volume  |  Open Hand = Play/Pause",
                    (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.52,
                    (0, 255, 255), 1, cv2.LINE_AA)

    # ── HUD: mode badge ───────────────────────────────────────────────
    if mode:
        label = "OPEN HAND" if mode == "OPEN_HAND" else mode
        cv2.putText(frame, f"Mode: {label}",
                    (20, 72), cv2.FONT_HERSHEY_SIMPLEX, 0.68,
                    (0, 255, 255), 2, cv2.LINE_AA)

    # ── HUD: volume bar — follows thumb, clamped to stay on-screen ───
    if mode == "PINCH":
        thumb_pos = tuple(lm_list[4][1:]) if lm_list else (VOL_BAR_X, VOL_BAR_Y)
        draw_volume_bar(frame, vol_per, thumb_pos)

    # ── HUD: play/pause flash banner ──────────────────────────────────
    if now < pp_flash_until:
        overlay = frame.copy()
        cv2.rectangle(overlay, (w//2-120, h//2-40),
                      (w//2+120, h//2+40), (0, 0, 0), -1)
        frame = cv2.addWeighted(overlay, 0.55, frame, 0.45, 0)
        cv2.putText(frame, "PLAY / PAUSE",
                    (w//2 - 100, h//2 + 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9,
                    (0, 255, 255), 2, cv2.LINE_AA)

    # ── HUD: FPS ──────────────────────────────────────────────────────
    if fps_time is not None:
        fps = 1 / max(now - fps_time, 1e-6)
        cv2.putText(frame, f"FPS: {int(fps)}",
                    (w - 100, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.52,
                    (160, 160, 160), 1, cv2.LINE_AA)
    fps_time = now

    cv2.imshow("Gesture Control System", frame)
    if cv2.waitKey(1) & 0xFF in (27, ord('q'), ord('Q')):
        break

cap.release()
tracker.hands.close()
cv2.destroyAllWindows()
cv2.waitKey(1)
import os; os._exit(0)