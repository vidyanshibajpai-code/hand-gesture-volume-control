import math
import time

class GestureController:
    def __init__(self):
        self._smooth_vol   = 0.5
        self.smooth_factor = 0.75
        self._last_sent    = 0.5
        self.DEADZONE      = 0.020

        self.mode          = None
        self.pending_mode  = None
        self.pending_since = 0.0
        self.CONFIRM_DELAY = 0.28

        self._pp_fired     = False
        self.PP_COOLDOWN   = 1.5
        self.last_pp_time  = 0.0

    # ── geometry ──────────────────────────────────────────────────────
    def _dist(self, a, b):
        return math.hypot(b[0]-a[0], b[1]-a[1])

    def _vec(self, a, b):
        """Unit vector from a → b."""
        dx, dy = b[0]-a[0], b[1]-a[1]
        mag = math.hypot(dx, dy) or 1e-6
        return dx/mag, dy/mag

    def _dot(self, u, v):
        return u[0]*v[0] + u[1]*v[1]

    def _finger_extended(self, mcp, pip, tip):
        """
        Rotation-invariant extension check.
        A finger is extended when tip is further from MCP than PIP is,
        AND the tip-PIP segment points in roughly the same direction as
        the MCP-PIP segment (knuckle-to-mid-joint direction = 'up' for
        that finger, regardless of hand rotation).
        """
        # Direction from MCP to PIP defines the finger's 'up' axis
        finger_dir = self._vec(mcp, pip)
        # PIP to tip should align with that direction
        tip_dir = self._vec(pip, tip)
        alignment = self._dot(finger_dir, tip_dir)
        # Also check tip is further from MCP than PIP
        extended_far = self._dist(mcp, tip) > self._dist(mcp, pip)
        return alignment > 0.5 and extended_far   # cos(60°) = 0.5

    def _finger_curled(self, mcp, pip, tip):
        """
        Rotation-invariant curl check.
        Tip is curled back toward the palm: tip is closer to MCP than PIP,
        or tip-PIP direction opposes the MCP-PIP direction.
        """
        finger_dir = self._vec(mcp, pip)
        tip_dir    = self._vec(pip, tip)
        alignment  = self._dot(finger_dir, tip_dir)
        return alignment < 0.2   # finger bends back or sideways

    def _smooth(self, v):
        self._smooth_vol = self._smooth_vol * self.smooth_factor + v * (1 - self.smooth_factor)
        return self._smooth_vol

    # ── main ──────────────────────────────────────────────────────────
    def detect_gesture(self, lm_list):
        """Returns (gesture_type, value, hand_pos, mode_label)"""
        if len(lm_list) < 21:
            self.mode = self.pending_mode = None
            self._pp_fired = False
            return None, None, None, None

        def lm(i): return lm_list[i][1:]

        # Key landmarks
        wrist      = lm(0)
        thumb      = lm(4)    # thumb tip
        index_tip  = lm(8)
        middle_tip = lm(12)
        ring_tip   = lm(16)
        pinky_tip  = lm(20)

        # MCP (knuckle) and PIP (mid-joint) for each finger
        index_mcp,  index_pip  = lm(5),  lm(6)
        middle_mcp, middle_pip = lm(9),  lm(10)
        ring_mcp,   ring_pip   = lm(13), lm(14)
        pinky_mcp,  pinky_pip  = lm(17), lm(18)

        # Thumb uses a different axis: CMC(1)→MCP(2)→IP(3)→tip(4)
        thumb_cmc, thumb_mcp, thumb_ip = lm(1), lm(2), lm(3)

        # ── Rotation-invariant finger states ───────────────────────
        idx_up  = self._finger_extended(index_mcp,  index_pip,  index_tip)
        mid_up  = self._finger_extended(middle_mcp, middle_pip, middle_tip)
        ring_up = self._finger_extended(ring_mcp,   ring_pip,   ring_tip)
        pky_up  = self._finger_extended(pinky_mcp,  pinky_pip,  pinky_tip)

        mid_curled  = self._finger_curled(middle_mcp, middle_pip, middle_tip)
        ring_curled = self._finger_curled(ring_mcp,   ring_pip,   ring_tip)
        pky_curled  = self._finger_curled(pinky_mcp,  pinky_pip,  pinky_tip)

        # ── Pinch distance (normalised by hand size) ───────────────
        raw_dist   = self._dist(thumb, index_tip)
        hand_scale = max(self._dist(wrist, middle_mcp), 1)
        pinch_norm = raw_dist / hand_scale

        # Thumb extended check (for open hand): tip further from wrist than MCP
        thumb_extended = self._dist(wrist, thumb) > self._dist(wrist, thumb_mcp)

        # ── Gesture classification ─────────────────────────────────
        # Open hand: at least 3 of 4 fingers up (relaxed threshold for real-world use)
        fingers_up_count = sum([idx_up, mid_up, ring_up, pky_up])
        all_up = fingers_up_count >= 3

        # TRUE pinch = thumb+index close AND middle/ring/pinky curled
        is_pinch = (
            pinch_norm < 0.50          # slightly more generous threshold
            and mid_curled
            and ring_curled
            and pky_curled
            and not idx_up             # index should not be fully extended
        )

        if all_up:
            raw = "OPEN_HAND"
        elif is_pinch:
            raw = "PINCH"
        else:
            raw = None

        # ── 2-stage confirmation ───────────────────────────────────
        now = time.time()
        if raw != self.pending_mode:
            self.pending_mode  = raw
            self.pending_since = now

        if (now - self.pending_since) >= self.CONFIRM_DELAY:
            self.mode = self.pending_mode

        # ── Execute ────────────────────────────────────────────────

        # OPEN HAND → play/pause (single fire)
        if self.mode == "OPEN_HAND":
            if not self._pp_fired:
                if now - self.last_pp_time >= self.PP_COOLDOWN:
                    self._pp_fired    = True
                    self.last_pp_time = now
                    return "PLAY_PAUSE", None, wrist, "OPEN HAND"
            return None, None, None, "OPEN HAND"
        else:
            self._pp_fired = False

        # PINCH → volume
        if self.mode == "PINCH":
            MIN_D, MAX_D = 0.06, 0.52
            ratio = (pinch_norm - MIN_D) / (MAX_D - MIN_D)
            ratio = max(0.0, min(1.0, ratio))
            ratio = self._smooth(ratio)

            if abs(ratio - self._last_sent) >= self.DEADZONE:
                self._last_sent = ratio
                return "VOLUME", ratio, thumb, "PINCH"
            else:
                return "VOLUME_STABLE", self._last_sent, thumb, "PINCH"

        return None, None, None, None