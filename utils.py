import cv2

def draw_volume_bar(frame, vol_per, hand_pos):
    h_frame, w_frame = frame.shape[:2]
    x, y = hand_pos

    bar_height = 150
    bar_width  = 20
    margin     = 10

    # Offset bar to the right of the anchor point
    x = x + 20

    # Clamp so bar never goes off-screen
    x = max(margin, min(x, w_frame - bar_width - margin))
    y = max(bar_height + margin, min(y, h_frame - 40))

    top    = y - bar_height
    bottom = y

    # Background outline
    cv2.rectangle(frame, (x, top), (x + bar_width, bottom), (255, 255, 255), 2)

    # Filled volume level
    filled = int((vol_per / 100) * bar_height)
    if filled > 0:
        cv2.rectangle(frame, (x, bottom - filled), (x + bar_width, bottom), (0, 255, 0), -1)

    # Percentage text (clamped so it doesn't go below frame)
    text_y = min(bottom + 25, h_frame - 5)
    cv2.putText(frame, f"{int(vol_per)}%",
                (x - 5, text_y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6, (255, 255, 255), 2)