import cv2
import mediapipe as mp

class HandTracker:
    def __init__(self, detection_conf=0.7, tracking_conf=0.7):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=2,                        # detect both hands
            min_detection_confidence=detection_conf,
            min_tracking_confidence=tracking_conf
        )
        self.mp_draw = mp.solutions.drawing_utils

    def process(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        return self.hands.process(rgb)

    def get_landmarks(self, frame, results):
        """
        Returns lm_list for the BEST hand (prefer dominant/largest hand).
        Falls back gracefully if no hand detected.
        """
        if not results.multi_hand_landmarks:
            return []

        best_hand = None
        best_hand_info = None
        best_size = 0

        for idx, hand in enumerate(results.multi_hand_landmarks):
            h, w, _ = frame.shape

            # Build landmark list for this hand
            lm_list = []
            for id_, lm in enumerate(hand.landmark):
                cx, cy = int(lm.x * w), int(lm.y * h)
                lm_list.append((id_, cx, cy))

            # Use wrist→middle-MCP distance as a proxy for hand size
            # (bigger = closer to camera = more reliable)
            wrist = lm_list[0][1:]
            mid_mcp = lm_list[9][1:]
            size = ((wrist[0]-mid_mcp[0])**2 + (wrist[1]-mid_mcp[1])**2) ** 0.5

            # Get handedness label
            label = "Unknown"
            if results.multi_handedness and idx < len(results.multi_handedness):
                label = results.multi_handedness[idx].classification[0].label

            if size > best_size:
                best_size  = size
                best_hand  = (hand, lm_list)
                best_hand_info = label

        if best_hand is None:
            return []

        hand, lm_list = best_hand

        # Draw landmarks with color-coded handedness
        color = (0, 200, 255) if best_hand_info == "Right" else (255, 150, 0)
        self.mp_draw.draw_landmarks(
            frame, hand, self.mp_hands.HAND_CONNECTIONS,
            self.mp_draw.DrawingSpec(color=color, thickness=2, circle_radius=4),
            self.mp_draw.DrawingSpec(color=(255, 255, 255), thickness=2)
        )

        # Show hand label on screen
        if lm_list:
            wrist_px = lm_list[0][1:]
            cv2.putText(frame, best_hand_info,
                        (wrist_px[0] - 20, wrist_px[1] + 25),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2, cv2.LINE_AA)

        return lm_list