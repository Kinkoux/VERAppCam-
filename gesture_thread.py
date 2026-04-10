"""
gesture_thread.py
QThread that reads the webcam, detects hand gestures via MediaPipe Tasks API
(mediapipe >= 0.10), and emits signals for the rest of the app to consume.

Supports two gesture types:
  - Static  : finger pattern matching (held for hold_duration)
  - Swipe   : horizontal wrist movement (right-to-left / left-to-right)
"""

import os
import sys
import time
from collections import deque
import cv2
import numpy as np
import mediapipe as mp
from PyQt5.QtCore import QThread, pyqtSignal

_VisionRunningMode  = mp.tasks.vision.RunningMode
_HandLandmarker     = mp.tasks.vision.HandLandmarker
_HandLandmarkerOpts = mp.tasks.vision.HandLandmarkerOptions
_BaseOptions        = mp.tasks.BaseOptions
_DrawUtils          = mp.tasks.vision.drawing_utils
_DrawSpec           = mp.tasks.vision.drawing_utils.DrawingSpec
_HandConnections    = mp.tasks.vision.HandLandmarksConnections.HAND_CONNECTIONS


def _hex_to_bgr(hex_color: str) -> tuple:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (b, g, r)

# Model file lives next to the exe (frozen) or next to this script (dev)
if getattr(sys, 'frozen', False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_MODEL_PATH = os.path.join(_BASE_DIR, "hand_landmarker.task")

# ── Swipe tuning constants ────────────────────────────────────────────────────
_SWIPE_WINDOW   = 0.5   # seconds of wrist-position history to keep
_SWIPE_MIN_DX   = 0.35  # minimum normalized displacement (35% of frame width)
_SWIPE_MIN_SPD  = 0.60  # minimum speed (normalized units / second)
_SWIPE_COOLDOWN = 1.0   # seconds between consecutive swipe triggers


class GestureThread(QThread):
    gesture_triggered = pyqtSignal(str, str)   # (gesture_key, command)
    frame_ready       = pyqtSignal(np.ndarray)
    status_changed    = pyqtSignal(str)
    running_changed   = pyqtSignal(bool)

    # ── MediaPipe landmark indices ────────────────────────────────────────
    _FINGER_JOINTS = [(8,6),(12,10),(16,14),(20,18)]   # (tip, pip) per finger
    _THUMB_TIP = 4
    _THUMB_IP  = 3

    def __init__(self, config_manager, macro_runner):
        super().__init__()
        self.config  = config_manager
        self.macro   = macro_runner
        self._active = False

    # ── Public API ────────────────────────────────────────────────────────
    def start_engine(self):
        self._active = True
        if not self.isRunning():
            self.start()

    def stop_engine(self):
        self._active = False

    # ── Main loop ─────────────────────────────────────────────────────────
    def run(self):
        self.running_changed.emit(True)
        s = self.config.settings

        cam_idx    = s.get("camera_index", 0)
        hold_dur   = s.get("hold_duration", 1.2)
        cooldown   = s.get("cooldown", 2.5)
        confidence = s.get("confidence", 0.75)

        if not os.path.exists(_MODEL_PATH):
            self.status_changed.emit("❌ Model file not found: hand_landmarker.task")
            self.running_changed.emit(False)
            return

        cap = cv2.VideoCapture(cam_idx)
        if not cap.isOpened():
            self.status_changed.emit("❌ Camera not found")
            self.running_changed.emit(False)
            return

        options = _HandLandmarkerOpts(
            base_options=_BaseOptions(model_asset_path=_MODEL_PATH),
            running_mode=_VisionRunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=confidence,
            min_hand_presence_confidence=confidence,
            min_tracking_confidence=confidence,
        )

        # ── Static gesture state ──────────────────────────────────────────
        current_gesture = None
        gesture_start   = time.time()
        last_trigger    = 0.0

        # ── Swipe gesture state ───────────────────────────────────────────
        wrist_history = deque()   # (timestamp, x_normalized)
        last_swipe    = 0.0

        accent     = self.config.accent_color          # e.g. "#00e08a"
        hud_bgr    = _hex_to_bgr(accent)
        hud_dim    = tuple(int(c * 0.7) for c in hud_bgr)
        _lm_spec   = _DrawSpec(color=hud_bgr,  thickness=2, circle_radius=4)
        _conn_spec = _DrawSpec(color=hud_dim,   thickness=2)

        with _HandLandmarker.create_from_options(options) as landmarker:
            while self._active and cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break

                frame = cv2.flip(frame, 1)
                h, w  = frame.shape[:2]
                now   = time.time()
                ts_ms = int(now * 1000)

                rgb      = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                result   = landmarker.detect_for_video(mp_image, ts_ms)

                detected_key = None

                if result.hand_landmarks and result.handedness:
                    lm_list    = result.hand_landmarks[0]
                    handedness = result.handedness[0][0].category_name

                    _DrawUtils.draw_landmarks(
                        frame, lm_list, _HandConnections,
                        landmark_drawing_spec=_lm_spec,
                        connection_drawing_spec=_conn_spec,
                    )

                    # ── Static gesture matching ───────────────────────────
                    finger_states = self._get_finger_states(lm_list, handedness)
                    detected_key  = self.config.match_fingers(finger_states)

                    # ── Swipe detection ───────────────────────────────────
                    wrist_x = lm_list[0].x
                    wrist_history.append((now, wrist_x))

                    # Drop history older than the swipe window
                    while wrist_history and now - wrist_history[0][0] > _SWIPE_WINDOW:
                        wrist_history.popleft()

                    if len(wrist_history) >= 3 and (now - last_swipe) > _SWIPE_COOLDOWN:
                        t0, x0 = wrist_history[0]
                        t1, x1 = wrist_history[-1]
                        dx = x1 - x0
                        dt = max(t1 - t0, 0.01)  # avoid div/0, no min dt gate
                        if True:
                            speed = abs(dx) / dt
                            if abs(dx) >= _SWIPE_MIN_DX and speed >= _SWIPE_MIN_SPD:
                                # dx < 0 → user swiped right-to-left (sağdan sola)
                                # dx > 0 → user swiped left-to-right (soldan sağa)
                                swipe_key = "swipe_left" if dx < 0 else "swipe_right"
                                swipe_cfg = self.config.gestures.get(swipe_key, {})
                                if swipe_cfg.get("enabled", True):
                                    cmd = swipe_cfg.get("command", "nothing")
                                    self.gesture_triggered.emit(swipe_key, cmd)
                                    self.macro.execute(cmd)
                                    last_swipe = now
                                    wrist_history.clear()

                                    # HUD feedback for swipe
                                    arrow = "⟵" if swipe_key == "swipe_left" else "⟶"
                                    label = f"{arrow} {swipe_cfg.get('name', swipe_key)}"
                                    cv2.putText(frame, label, (12, 70),
                                                cv2.FONT_HERSHEY_SIMPLEX, 1.0,
                                                hud_bgr, 2, cv2.LINE_AA)
                else:
                    wrist_history.clear()   # no hand → reset swipe history

                # ── Static gesture hold logic ─────────────────────────────
                if detected_key == current_gesture and detected_key is not None:
                    held     = now - gesture_start
                    progress = min(held / hold_dur, 1.0)

                    if held >= hold_dur and (now - last_trigger) > cooldown:
                        gesture_data = self.config.gestures.get(detected_key, {})
                        command      = gesture_data.get("command", "nothing")
                        self.gesture_triggered.emit(detected_key, command)
                        self.macro.execute(command)
                        last_trigger  = now
                        gesture_start = now

                    bar_color = hud_bgr if progress < 1.0 else tuple(min(255, int(c * 1.15)) for c in hud_bgr)
                    cv2.rectangle(frame, (0, h - 12), (int(w * progress), h), bar_color, -1)

                    g     = self.config.gestures.get(detected_key, {})
                    label = f"{g.get('emoji','')} {g.get('name', detected_key)}"
                    cv2.putText(frame, label, (12, 38),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.1,
                                hud_bgr, 2, cv2.LINE_AA)
                    self.status_changed.emit(f"{label}  {'▓' * int(progress * 10)}")
                else:
                    current_gesture = detected_key
                    gesture_start   = now
                    if detected_key is None:
                        self.status_changed.emit("Listening…")

                if detected_key is None and not result.hand_landmarks:
                    cv2.putText(frame, "No hand detected", (12, 38),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                                (120, 120, 120), 1, cv2.LINE_AA)

                self.frame_ready.emit(frame.copy())

        cap.release()
        self._active = False
        self.running_changed.emit(False)
        self.status_changed.emit("Stopped")

    # ── Finger state detection ─────────────────────────────────────────────
    def _get_finger_states(self, lm_list, handedness: str) -> list:
        """
        Returns [thumb, index, middle, ring, pinky] where 1=extended, 0=bent.
        Frame is flipped, so 'Left' label = visually right hand on screen.
        """
        states = []
        tip = lm_list[self._THUMB_TIP]
        ip  = lm_list[self._THUMB_IP]
        if handedness == "Left":
            states.append(1 if tip.x < ip.x else 0)
        else:
            states.append(1 if tip.x > ip.x else 0)
        for tip_idx, pip_idx in self._FINGER_JOINTS:
            states.append(1 if lm_list[tip_idx].y < lm_list[pip_idx].y else 0)
        return states
