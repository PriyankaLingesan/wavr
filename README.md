# 🖐️ AI Virtual Mouse & Gesture Control System

Control your computer using only hand gestures captured through a webcam. A
MediaPipe + OpenCV vision engine recognises gestures in real time, a FastAPI
backend drives the OS pointer and streams live state over WebSockets, and a
React (Vite + Tailwind) dashboard gives you full control and visual feedback.
The whole thing packages into a single double-clickable desktop app — no Python
required for end users.

---

## Table of Contents

1. [Overview](#overview)
2. [Features](#features)
3. [Architecture](#architecture)
4. [Folder Structure](#folder-structure)
5. [Installation](#installation)
6. [Running Locally](#running-locally)
7. [Gesture Guide](#gesture-guide)
8. [Calibration Guide](#calibration-guide)
9. [API Documentation](#api-documentation)
10. [WebSocket Documentation](#websocket-documentation)
11. [Gesture Logic Explanation](#gesture-logic-explanation)
12. [Threading Architecture](#threading-architecture)
13. [Packaging Instructions](#packaging-instructions)
14. [Troubleshooting](#troubleshooting)
15. [Extending Gestures](#extending-gestures)
16. [Future Improvements](#future-improvements)

---

## Overview

The system turns a standard webcam into a touch-free input device. Your hand is
tracked at 21 landmarks per frame by **MediaPipe Hands**; those landmarks are
interpreted by a debounced **finite-state machine** into discrete gestures
(move, click, drag, scroll, volume, screenshot). Recognised actions are executed
on the operating system through **PyAutoGUI**.

A **FastAPI** server wraps the engine so it can be started/stopped and monitored
from a browser, and pushes live telemetry (active gesture, FPS, camera/tracking
state) to the **React** dashboard over a **WebSocket**. Because the backend can
also serve the compiled frontend, the entire application ships as one
**PyInstaller** executable for Windows, macOS, and Linux.

---

## Features

**Gesture recognition**

- Move Mouse — index-finger tracking with smoothing
- Left Click — thumb + index pinch
- Right Click — thumb + middle pinch
- Double Click — two quick pinches
- Drag & Drop — hold a pinch and move
- Scroll — index + middle fingers, up/down
- Volume Control — thumb-to-index distance
- Screenshot — three fingers up

**Engine quality**

- Smooth cursor movement (exponential moving average)
- FPS optimisation (frame-rate cap, low-complexity model, single-hand tracking)
- Calibration mode (active-region margins, smoothing, pinch & scroll sensitivity)
- On-frame gesture labels, landmark visualisation, tracking status and FPS overlay
- Type hints, OOP design, structured logging, defensive error handling, and
  deterministic resource cleanup throughout

**Dashboard**

- Camera status, tracking status, hand-detected indicator
- Live FPS gauge and active-gesture hero card
- Start / Stop controls and a live calibration panel
- Gesture legend that highlights the current gesture
- Live MJPEG preview with rendered hand landmarks
- Real-time updates over WebSocket with auto-reconnect

---

## Architecture

```
┌──────────────────────────┐         WebSocket (state @ ~10 Hz)
│   React Dashboard (Vite)  │◀───────────────────────────────────┐
│   Tailwind UI components  │   REST: /start-camera /stop-camera  │
└────────────┬─────────────┘         /calibrate /status /health  │
             │  HTTP + WS                                          │
             ▼                                                     │
┌──────────────────────────────────────────────────────────────┐ │
│                       FastAPI (main.py)                        │ │
│  REST endpoints • WebSocket /ws • MJPEG /video-feed • static   │─┘
│            broadcast loop (asyncio, ~10 Hz)                    │
└────────────┬─────────────────────────────────────────────────┘
             │ start()/stop() via run_in_executor
             ▼
┌──────────────────────────────────────────────────────────────┐
│             GestureController (worker thread)                  │
│  OpenCV capture → MediaPipe Hands → gesture state machine      │
│  → MouseController (PyAutoGUI)   → GestureState (thread-safe)  │
└──────────────────────────────────────────────────────────────┘
```

The capture/inference/action pipeline runs on a dedicated **background thread**
so the asyncio event loop is never blocked. Shared state lives in a single
lock-guarded `GestureState` object that the worker writes and the API reads.

---

## Folder Structure

```
AI-Virtual-Mouse/
├── backend/
│   ├── main.py                # FastAPI app: REST, WebSocket, MJPEG, static serving
│   ├── gesture_controller.py  # Camera worker thread + MediaPipe + state machine
│   ├── mouse_controller.py    # PyAutoGUI wrapper (clicks, drag, scroll, volume, shot)
│   ├── utils.py               # Logging, geometry, smoothing, FPS, shared state
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js         # Dev proxy to backend (HTTP + WS)
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   ├── public/
│   │   └── vite.svg
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── index.css
│       ├── api/client.js          # REST client + WS URL builder
│       ├── hooks/useWebSocket.js  # Auto-reconnecting WebSocket hook
│       └── components/
│           ├── Header.jsx
│           ├── StatusCard.jsx
│           ├── FpsDisplay.jsx
│           ├── ActiveGesture.jsx
│           ├── Controls.jsx
│           ├── CalibrationPanel.jsx
│           ├── GestureLegend.jsx
│           └── CameraPreview.jsx
├── build_exe.py               # Cross-platform build orchestrator
├── virtual_mouse.spec         # PyInstaller spec (bundles MediaPipe + frontend)
├── build_windows.bat
├── build_macos.sh
├── build_linux.sh
├── .gitignore
└── README.md
```

---

## Installation

### Prerequisites

- **Python 3.9 – 3.12**
- **Node.js 18+ / npm** (only needed to build the dashboard)
- A working **webcam**
- OS permissions: macOS requires **Camera** + **Accessibility**; Linux requires
  **X11** (or XWayland) for pointer control.

### 1. Backend

```bash
cd AI-Virtual-Mouse/backend
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Frontend

```bash
cd AI-Virtual-Mouse/frontend
npm install
```

---

## Running Locally

Open two terminals.

**Terminal 1 — backend**

```bash
cd backend
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 — frontend**

```bash
cd frontend
npm run dev
```

Open <http://localhost:5173>. The Vite dev server proxies all REST and WebSocket
calls to the backend on port 8000, so there are no CORS issues. Click **Start**,
raise your hand to the camera, and begin gesturing.

> **Headless / CI:** set `VM_DRY_RUN=1` to log actions instead of moving the real
> cursor, and `VM_CAMERA_INDEX=N` to choose a different camera.

---

## Gesture Guide

| Gesture | How to perform it | Action |
|---|---|---|
| **Move** | Point with your **index finger** | Cursor follows your fingertip |
| **Left Click** | Pinch **thumb + index** together | Single left click |
| **Right Click** | Pinch **thumb + middle** together | Single right click |
| **Double Click** | Two quick **index pinches** within ~0.45 s | Double click |
| **Drag & Drop** | Hold the **index pinch** and move; release to drop | Press-move-release |
| **Scroll** | Raise **index + middle** fingers; point up to scroll up, down to scroll down | Scroll wheel |
| **Volume** | Raise **index + pinky** (🤘); widen the thumb–index gap to raise, narrow to lower | Volume up/down |
| **Screenshot** | Raise **three fingers** (index + middle + ring) | Saves a PNG to your home folder |

Tips: keep your hand inside the green **active-region** rectangle, use good
lighting, and keep the palm roughly facing the camera.

---

## Calibration Guide

Open the **Calibration** panel in the dashboard. Changes apply live via
`POST /calibrate`.

- **Horizontal / Vertical margin** — shrinks the camera region mapped to the
  full screen. Larger margins mean you move your hand less to cross the screen.
- **Cursor smoothing** — higher = smoother but laggier; lower = snappier but
  jitterier. Start around `5`.
- **Pinch sensitivity** — normalised distance below which a pinch registers.
  Increase if clicks don't trigger; decrease if they trigger by accident.
- **Scroll sensitivity** — multiplier on scroll speed.

Recommended first pass: margins `0.15`, smoothing `5`, pinch `0.05`, scroll `1.0`.
Click **Apply** to save, **Reset** to return to defaults.

---

## API Documentation

Base URL (local): `http://127.0.0.1:8000`. Interactive docs at `/docs`.

| Method | Path | Body | Description |
|---|---|---|---|
| `POST` | `/start-camera` | – | Start the camera + worker thread. |
| `POST` | `/stop-camera` | – | Stop the worker and release the camera. |
| `POST` | `/calibrate` | `CalibrationModel` | Update calibration at runtime. |
| `GET` | `/status` | – | Full state snapshot. |
| `GET` | `/health` | – | Liveness probe. |
| `GET` | `/video-feed` | – | MJPEG stream of annotated frames. |

**`CalibrationModel`**

```json
{
  "frame_margin_x": 0.15,
  "frame_margin_y": 0.15,
  "smoothing": 5.0,
  "pinch_threshold": 0.05,
  "scroll_sensitivity": 1.0
}
```

**`GET /status` response**

```json
{
  "camera_active": true,
  "tracking": true,
  "active_gesture": "Left Click",
  "fps": 28.4,
  "hand_detected": true,
  "last_updated": 1718700000.12,
  "calibration": { "frame_margin_x": 0.15, "...": "..." },
  "running": true,
  "clients": 1
}
```

**`POST` responses** use a common shape: `{ "success": true, "message": "Camera started." }`.

Example:

```bash
curl -X POST http://127.0.0.1:8000/start-camera
curl http://127.0.0.1:8000/status
curl -X POST http://127.0.0.1:8000/calibrate \
     -H "Content-Type: application/json" \
     -d '{"smoothing": 7, "pinch_threshold": 0.06}'
```

---

## WebSocket Documentation

**Endpoint:** `ws://<host>/ws`

On connect the server immediately sends one state snapshot, then the broadcast
loop pushes a snapshot roughly **10 times per second** to every client. The
payload matches the `/status` object (minus `running`/`clients`).

Clients may send control commands as JSON:

```json
{ "action": "start" }   // start the camera
{ "action": "stop"  }   // stop the camera
{ "action": "status" }  // request an immediate snapshot
```

The React `useWebSocket` hook handles connection, JSON parsing, and
exponential-backoff reconnection automatically.

---

## Gesture Logic Explanation

### 1. MediaPipe landmark detection

`mediapipe.solutions.hands.Hands` is configured for real-time use:
`max_num_hands=1`, `model_complexity=0` (fastest), and detection/tracking
confidences of `0.7`/`0.6`. Each processed frame yields up to 21 normalised
landmarks `(x, y, z)` in `[0, 1]`. We convert them to pixel coordinates:

```python
px = landmark.x * frame_width
py = landmark.y * frame_height
```

The frame is mirrored (`cv2.flip(frame, 1)`) so the preview behaves like a real
mirror, which is far more intuitive to control.

### 2. Landmark-to-screen coordinate mapping

The edges of a camera frame are awkward to reach, so we map an inner **active
region** (configurable margins) to the full screen. For the index fingertip:

```python
x_min = margin_x * w;  x_max = (1 - margin_x) * w
y_min = margin_y * h;  y_max = (1 - margin_y) * h
screen_x = map_range(fx, x_min, x_max, 0, screen_w)   # clamped
screen_y = map_range(fy, y_min, y_max, 0, screen_h)   # clamped
```

`map_range` is a clamped linear interpolation, so landmarks that drift slightly
outside the region never push the cursor off-screen.

### 3. Pinch distance calculation

A raw pixel distance between two fingertips depends on how close the hand is to
the camera. We **normalise by hand size** (wrist → index-MCP distance) so the
threshold is scale-invariant:

```python
raw       = euclidean_distance(tip_a, tip_b)
hand_size = euclidean_distance(WRIST, INDEX_MCP) or 1.0
pinch     = raw / hand_size           # compared against pinch_threshold
```

### 4. Cursor smoothing formula

Raw fingertips jitter from natural tremor and per-frame landmark noise. We apply
an **exponential moving average**:

```
smoothed_t = smoothed_{t-1} + (raw_t - smoothed_{t-1}) / factor
```

A larger `factor` is smoother but laggier; `factor = 1` disables smoothing. The
smoother is reset whenever the hand is lost or re-acquired to avoid a "snap".

### 5. Gesture state machine

Per-frame classifications are noisy, so a small FSM debounces them:

- **Finger up/down** is decided by comparing each tip's `y` to its PIP joint.
- **Screenshot** (3 fingers up) and **scroll** (index+middle) and **volume**
  (index+pinky) are stateless poses recognised directly.
- **Pinch** drives the click/drag/double-click logic:
  - A pinch held for `DRAG_HOLD_FRAMES` becomes a **drag** (`mouseDown` … move …
    `mouseUp` on release).
  - A short pinch that releases registers a **left click** and arms a
    double-click window (`DOUBLE_CLICK_WINDOW = 0.45 s`).
  - A second pinch inside that window becomes a **double click**.
- The `MouseController` enforces a **click cooldown** so a single sustained
  pinch can't fire dozens of clicks, and guarantees any held button is released
  when the hand leaves the frame.

### 6. FPS optimisation

- `model_complexity=0` and single-hand tracking minimise inference cost.
- A configurable **frame-rate cap** (`max_fps`) prevents the loop from burning
  CPU when the camera delivers frames faster than needed.
- `CAP_PROP_BUFFERSIZE = 1` reduces latency between real motion and the
  processed frame.
- The RGB buffer is marked non-writeable before inference, which lets MediaPipe
  skip a copy.
- A sliding-window `FPSMeter` reports a smoothed frame rate.

---

## Threading Architecture

OpenCV's `VideoCapture.read()` is a **blocking** call, and MediaPipe inference is
CPU-heavy. Running either on the asyncio event loop would freeze the API and
WebSocket. The design separates concerns onto three execution contexts:

1. **Camera worker thread** (`GestureController._run`) — a `daemon` thread that
   owns the camera and MediaPipe, runs the capture → detect → interpret → act
   loop, and writes results into the shared `GestureState`. It is controlled by
   a `threading.Event` (`_stop_event`) for cooperative, clean shutdown.

2. **Asyncio event loop** (FastAPI/uvicorn) — handles HTTP, the WebSocket, and a
   `broadcast` task that reads `GestureState` ~10×/second and pushes it to
   clients. Blocking `start()`/`stop()` calls are dispatched with
   `loop.run_in_executor(...)` so the loop is never blocked.

3. **Shared state** — a single `GestureState` dataclass guarded by a
   `threading.Lock`. The worker calls `update(...)`; the API calls `snapshot()`.
   The latest annotated JPEG is shared under a separate lock for the MJPEG feed.

**Lifecycle & cleanup:** `stop()` sets the event and `join()`s the thread.
`_release()` always runs at loop exit to release the camera, close MediaPipe, and
end any in-progress drag — so the OS is never left in a bad state, even on crash
or abrupt stop. The FastAPI `lifespan` handler cancels the broadcast task and
stops the controller on shutdown.

---

## Packaging Instructions

The app ships as a single executable so non-technical users never install
Python. Packaging uses **PyInstaller** driven by `virtual_mouse.spec`, which
bundles MediaPipe's model assets and the compiled React dashboard.

**One command per platform** (from the project root):

| Platform | Command | Output |
|---|---|---|
| Windows | `build_windows.bat` | `dist/AI-Virtual-Mouse/AI-Virtual-Mouse.exe` + `dist/AI-Virtual-Mouse-windows.zip` |
| macOS | `chmod +x build_macos.sh && ./build_macos.sh` | `dist/AI-Virtual-Mouse.app` + `dist/AI-Virtual-Mouse-macos.zip` |
| Linux | `chmod +x build_linux.sh && ./build_linux.sh` | `dist/AI-Virtual-Mouse/AI-Virtual-Mouse` + `dist/AI-Virtual-Mouse-linux.zip` |

Each script creates a virtual environment and then runs `build_exe.py`, which:

1. verifies the Python/Node toolchain,
2. installs `backend/requirements.txt`,
3. runs `npm ci`/`npm install` and `npm run build` to produce `frontend/dist`,
4. runs `pyinstaller virtual_mouse.spec`,
5. zips the result into a platform-named archive.

**Distribution:** hand the user the `.zip`. They unzip it and double-click the
executable (Windows/Linux) or the `.app` (macOS). It launches the local server
and opens the dashboard in their default browser automatically. No terminal, no
Python, no Node.

> **macOS notes:** the bundle declares `NSCameraUsageDescription` and
> `NSAppleEventsUsageDescription`. On first run, grant **Camera** and
> **Accessibility** under *System Settings → Privacy & Security*. For an
> unsigned build, right-click → **Open** the first time.
>
> **Build on the target OS:** PyInstaller is not a cross-compiler — build the
> Windows binary on Windows, the macOS app on macOS, etc.

---

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| "Failed to open camera" | Another app is using the webcam, or wrong index. Set `VM_CAMERA_INDEX=1`. Close Zoom/Teams. |
| Cursor doesn't move | Grant OS permissions (macOS Accessibility; Linux needs X11). Make sure the camera is **Started** and a hand is detected. |
| Clicks fire repeatedly | Increase the click cooldown or lower **pinch sensitivity** in Calibration. |
| Jittery cursor | Increase **smoothing**; improve lighting; keep the whole hand in frame. |
| Cursor too sensitive / can't reach edges | Increase the active-region **margins** in Calibration. |
| Low FPS | Close other CPU-heavy apps; reduce camera resolution; ensure `model_complexity=0`. |
| WebSocket shows "Disconnected" | Backend not running on port 8000, or blocked by a firewall. It auto-reconnects once the backend is up. |
| macOS "app can't be opened" | Right-click → **Open**, then confirm. Grant Camera + Accessibility. |
| Linux: no module `libGL` | `sudo apt install -y libgl1 libglib2.0-0 scrot python3-tk`. |
| MediaPipe import error in packaged app | Rebuild — the spec's `collect_data_files("mediapipe")` must include the model assets. |

---

## Extending Gestures

The gesture vocabulary is intentionally centralised, so adding a gesture is
small and local:

1. **Add an enum member** in `backend/gesture_controller.py`:

   ```python
   class Gesture(str, Enum):
       ...
       PEACE = "Peace"
   ```

2. **Add detection logic** in `GestureController._interpret(...)`. Use the
   `_fingers_up(...)` helper and/or `_normalised_pinch(...)` to define the pose,
   then call the appropriate `MouseController` action and `return Gesture.PEACE`.

3. **(Optional) Add an OS action** in `backend/mouse_controller.py` if the
   gesture needs a new behaviour (keep all OS calls behind this class).

4. **Add it to the dashboard legend** in
   `frontend/src/components/GestureLegend.jsx` (icon, name, instructions) and, if
   you want a custom emoji on the hero card, to `ActiveGesture.jsx`.

Because the API simply reports `active_gesture` as a string, no API or WebSocket
changes are needed for new gestures to appear live in the UI.

---

## Future Improvements

- Two-handed gestures (e.g. pinch-zoom, rotate).
- Per-user gesture profiles persisted to disk.
- A trained classifier (e.g. a small MLP over landmark features) to replace the
  heuristic poses for higher accuracy and custom gestures.
- Native volume control via `pycaw` (Windows) / CoreAudio (macOS) for precise
  levels instead of media-key nudges.
- Dwell-to-click and on-screen gesture hints for accessibility.
- GPU-accelerated inference and adaptive resolution for higher FPS.
- Code-signed / notarised installers (`.msi`, signed `.app`, `.AppImage`).

---

### License

Provided as-is for educational and personal use. Review your OS automation and
camera-privacy policies before deploying widely.
