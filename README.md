# MacBook Air-Controller PRO & Fairy Lights Web

A professional-grade gesture-based interface for macOS system control and an interactive web experience using MediaPipe.

## 🚀 Features

### MacBook Air-Controller (Python)
- **Precise Mouse Control**: High-fidelity cursor movement using index finger tracking.
- **Smart Click System**: Pinch gestures for left/right click and dragging.
- **System Hotkeys**: Trigger Mission Control, App Switcher, and Desktop with 4-5 finger gestures.
- **Advanced Smoothing**: Professional interpolation for a jitter-free experience.
- **Visual HUD**: Real-time neon-purple hand skeleton and status overlay.

### Fairy Lights Web (HTML/JS)
- **High-DPI Visuals**: Razor-sharp interactive lights for modern displays.
- **Hand-Driven Parallax**: Dynamic starfield background that responds to your hand position.
- **Fluid Animation**: Physics-based "light strings" with glow effects.

## 🛠️ Setup

1. **Install Dependencies**:
   ```bash
   pip install mediapipe opencv-python pyautogui screeninfo
   ```

2. **Run System Controller**:
   ```bash
   python3 gesture_mouse.py
   ```

3. **Open Web App**:
   Open `fairy-lights-handtrack.html` in any modern browser.

## 🎮 Gestures

| Action | Gesture |
| :--- | :--- |
| **Move Cursor** | Point with Index Finger |
| **Left Click** | Pinch Index + Thumb |
| **Right Click** | Pinch Middle + Thumb |
| **Drag & Drop** | Pinch Ring + Thumb |
| **Scroll** | Index + Middle close together |
| **Mission Control** | 4 Fingers Up (High in frame) |
| **App Switcher** | 4 Fingers Up (Low in frame) |
| **Show Desktop** | Full Palm (5 Fingers) |

---
Created with ❤️ for MacBook users.
