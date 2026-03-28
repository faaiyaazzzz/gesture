"""
MacBook Air-Controller - Professional Edition
A gesture-based interface for system control using MediaPipe Tasks.
"""

import time
import cv2
import mediapipe as mp
import numpy as np
import pyautogui
from screeninfo import get_monitors
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# --- Configuration ---
SMOOTHING = 4
CLICK_THRESHOLD = 0.08
SCROLL_THRESHOLD = 0.12
DRAG_THRESHOLD = 0.06
GESTURE_TIMEOUT = 1.0
MODEL_PATH = 'hand_landmarker.task'
FRAME_REDUCTION = 80

# Colors (BGR)
C_PURPLE = (255, 100, 255)
C_CYAN = (255, 255, 100)
C_WHITE = (255, 255, 255)
C_BLACK = (20, 20, 20)
C_NEON = (180, 255, 180)
C_RED = (100, 100, 255)

# PyAutoGUI Setup
pyautogui.PAUSE = 0
pyautogui.FAILSAFE = True


class GestureController:
    """Main controller for hand gesture recognition and system actions."""

    def __init__(self):
        self.monitor = get_monitors()[0]
        self.screen_w = self.monitor.width
        self.screen_h = self.monitor.height

        self.ploc_x, self.ploc_y = 0, 0
        self.cloc_x, self.cloc_y = 0, 0

        self.is_clicked = False
        self.is_right_clicked = False
        self.is_dragging = False
        self.last_gesture_time = 0

        self.status_msg = "INITIALIZING"
        self.status_color = C_WHITE

        self.landmarker = self._init_landmarker()
        self.cap = self._init_camera()

    def _init_landmarker(self):
        """Initializes the MediaPipe Hand Landmarker."""
        base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=0.5,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5
        )
        return vision.HandLandmarker.create_from_options(options)

    def _init_camera(self):
        """Initializes the system camera."""
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        return cap

    def get_finger_states(self, landmarks):
        """Returns a list of boolean states for fingers."""
        tips = [8, 12, 16, 20]
        states = []
        for tip_idx in tips:
            # Finger is up if tip is higher than the joint below it
            states.append(landmarks[tip_idx].y < landmarks[tip_idx - 2].y)
        return states

    def draw_ui(self, img, landmarks=None):
        """Draws the professional HUD and hand skeleton."""
        # Translucent Header
        overlay = img.copy()
        cv2.rectangle(overlay, (0, 0), (640, 55), C_BLACK, -1)
        cv2.addWeighted(overlay, 0.7, img, 0.3, 0, img)

        # Status Text
        cv2.putText(
            img, f"MODE: {self.status_msg}", (20, 35),
            cv2.FONT_HERSHEY_DUPLEX, 0.7, self.status_color, 1, cv2.LINE_AA
        )

        # Inset Mapping Guide
        cv2.rectangle(
            img, (FRAME_REDUCTION, FRAME_REDUCTION),
            (640 - FRAME_REDUCTION, 480 - FRAME_REDUCTION),
            C_PURPLE, 1, cv2.LINE_AA
        )

        if landmarks:
            # Draw skeleton
            self._draw_skeleton(img, landmarks)

    def _draw_skeleton(self, img, landmarks):
        """Draws hand connections and nodes."""
        connections = [
            (0, 1), (1, 2), (2, 3), (3, 4),  # Thumb
            (0, 5), (5, 6), (6, 7), (7, 8),  # Index
            (5, 9), (9, 10), (10, 11), (11, 12),  # Middle
            (9, 13), (13, 14), (14, 15), (15, 16),  # Ring
            (13, 17), (17, 18), (18, 19), (19, 20),  # Pinky
            (0, 17)  # Palm
        ]
        for start, end in connections:
            p1 = (int(landmarks[start].x * 640), int(landmarks[start].y * 480))
            p2 = (int(landmarks[end].x * 640), int(landmarks[end].y * 480))
            cv2.line(img, p1, p2, C_PURPLE, 1, cv2.LINE_AA)

        for lm in landmarks:
            px, py = int(lm.x * 640), int(lm.y * 480)
            cv2.circle(img, (px, py), 2, C_WHITE, -1, cv2.LINE_AA)

    def process_frame(self):
        """Main loop iteration for frame processing."""
        success, img = self.cap.read()
        if not success:
            return False

        img = cv2.flip(img, 1)
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img_rgb)

        timestamp_ms = int(time.time() * 1000)
        results = self.landmarker.detect_for_video(mp_image, timestamp_ms)

        self.status_msg = "IDLE"
        self.status_color = C_WHITE
        active_landmarks = None

        if results.hand_landmarks:
            active_landmarks = results.hand_landmarks[0]
            self._handle_gestures(img, active_landmarks)

        self.draw_ui(img, active_landmarks)
        cv2.imshow("MacBook Air-Controller", img)
        return cv2.waitKey(1) & 0xFF != ord('q')

    def _handle_gestures(self, img, landmarks):
        """Logic for mapping landmarks to system actions."""
        thumb = landmarks[4]
        index = landmarks[8]
        middle = landmarks[12]
        ring = landmarks[16]

        states = self.get_finger_states(landmarks)
        fingers_up = sum(states)
        curr_time = time.time()

        # Movement Mapping (Use index tip as base)
        ix, iy = index.x * 640, index.y * 480
        tx = np.interp(ix, (FRAME_REDUCTION, 640 - FRAME_REDUCTION),
                       (0, self.screen_w))
        ty = np.interp(iy, (FRAME_REDUCTION, 480 - FRAME_REDUCTION),
                       (0, self.screen_h))

        # Smoothing
        self.cloc_x = self.ploc_x + (tx - self.ploc_x) / SMOOTHING
        self.cloc_y = self.ploc_y + (ty - self.ploc_y) / SMOOTHING

        # GESTURE EXCLUSIVITY LOGIC
        # 1. MOUSE MODE (Only if Index finger is up OR Index+Middle are up)
        if fingers_up <= 2 and states[0]:
            self._handle_mouse(index, thumb, middle, ring, img, states)

        # 2. SYSTEM GESTURES (Only if 4 or 5 fingers are up)
        elif (fingers_up >= 3 and
              (curr_time - self.last_gesture_time) > GESTURE_TIMEOUT):
            self._handle_system(fingers_up, index, curr_time)

        # 3. IDLE (Reset if no gesture)
        else:
            if self.is_dragging:
                pyautogui.mouseUp()
                self.is_dragging = False
            self.status_msg = "IDLE"

        self.ploc_x, self.ploc_y = self.cloc_x, self.cloc_y

    def _handle_mouse(self, index, thumb, middle, ring, img, states):
        """Handles cursor movement and clicking."""
        # Only move cursor if ONLY the index finger is up
        if states == [True, False, False, False]:
            try:
                pyautogui.moveTo(self.cloc_x, self.cloc_y, _pause=False)
            except pyautogui.FailSafeException:
                pass
            self.status_msg = "MOVING"

        # --- Pinches (Added Gestures) ---
        # Work even if only one finger is 'up' since pinches lower the tip

        # Left Click (Index + Thumb)
        if np.hypot(index.x - thumb.x, index.y - thumb.y) < CLICK_THRESHOLD:
            if not self.is_clicked:
                pyautogui.click()
                self.is_clicked = True
            self.status_msg, self.status_color = "CLICK", C_NEON
            cv2.circle(img, (int(index.x * 640),
                             int(index.y * 480)), 20, C_NEON, 2)
        else:
            self.is_clicked = False

        # Right Click (Middle + Thumb)
        if np.hypot(middle.x - thumb.x, middle.y - thumb.y) < CLICK_THRESHOLD:
            if not self.is_right_clicked:
                pyautogui.rightClick()
                self.is_right_clicked = True
            self.status_msg, self.status_color = "RIGHT CLICK", C_RED
        else:
            self.is_right_clicked = False

        # Drag Mode (Ring + Thumb)
        if np.hypot(ring.x - thumb.x, ring.y - thumb.y) < DRAG_THRESHOLD:
            if not self.is_dragging:
                pyautogui.mouseDown()
                self.is_dragging = True
            self.status_msg, self.status_color = "DRAGGING", C_CYAN
        else:
            if self.is_dragging:
                pyautogui.mouseUp()
                self.is_dragging = False

        # Scroll (Index + Middle) - Only if both are 'up' and close
        if states[0] and states[1]:
            d_scroll = np.hypot(index.x - middle.x, index.y - middle.y)
            if d_scroll < SCROLL_THRESHOLD:
                diff = self.ploc_y - self.cloc_y
                if abs(diff) > 15:
                    pyautogui.scroll(int(diff * 0.4))
                    self.status_msg, self.status_color = "SCROLLING", C_CYAN

    def _handle_system(self, count, index, curr_time):
        """Handles macOS system hotkeys."""
        if count == 4:
            if index.y < 0.2:
                pyautogui.hotkey('ctrl', 'up')
                self.status_msg = "MISSION CONTROL"
            elif index.y > 0.6:
                pyautogui.hotkey('command', 'tab')
                self.status_msg = "APP SWITCHER"
            self.status_color = C_PURPLE
            self.last_gesture_time = curr_time
        elif count == 5:
            pyautogui.hotkey('fn', 'f11')
            self.status_msg = "DESKTOP"
            self.status_color = C_WHITE
            self.last_gesture_time = curr_time

    def run(self):
        """Starts the main application loop."""
        print("--- MacBook Air-Controller: PRO Edition ---")
        try:
            while self.process_frame():
                pass
        finally:
            self.cap.release()
            cv2.destroyAllWindows()


if __name__ == "__main__":
    controller = GestureController()
    controller.run()
