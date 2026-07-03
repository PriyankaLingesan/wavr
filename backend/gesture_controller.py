# Project: AI Multimodal Virtual Mouse
# Developer: Mohanapriya Kumar and Priyanka Lingesan
# Institution: Vellore Institute of Technology (VIT)

"""
gesture_controller.py
======================
The heart of the system. Runs a dedicated worker thread that:

    1. grabs frames from the webcam,
    2. detects a single hand with MediaPipe Hands,
    3. interprets the 21 landmarks into a discrete gesture,
    4. drives the OS pointer via :class:`MouseController`,
    5. publishes a thread-safe :class:`GestureState` snapshot for the API,
    6. optionally renders an annotated preview frame (landmarks, labels, FPS).

Design notes
------------
* **Threading** – OpenCV's ``VideoCapture.read()`` is a blocking call. We run
  the whole capture→detect→act pipeline on a background ``threading.Thread`` so
  the FastAPI event loop is never blocked. The thread is controlled by a
  ``threading.Event`` (``_stop_event``) for clean shutdown, and shared state is
  guarded by the lock inside :class:`GestureState`.

* **Gesture state machine** – Raw per-frame classifications are noisy. A small
  finite-state machine debounces transitions: a candidate gesture must persist
  for ``_DEBOUNCE_FRAMES`` frames before it becomes "active", and pinch
  release / double-pinch timing is tracked explicitly so we can distinguish a
  single click, a double click, and a drag.
"""

from __future__ import annotations

import threading
import time
from enum import Enum
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from mouse_controller import MouseController
from utils import (
    CalibrationConfig,
    CursorSmoother,
    FPSMeter,
    GestureState,
    euclidean_distance,
    get_logger,
    map_range,
)

logger = get_logger("gesture_controller")

try:
    import mediapipe as mp

    _MEDIAPIPE_AVAILABLE = True
except Exception as exc:  # pragma: no cover
    logger.error("MediaPipe import failed: %s", exc)
    mp = None  # type: ignore[assignment]
    _MEDIAPIPE_AVAILABLE = False


# MediaPipe hand landmark indices (see MediaPipe Hands documentation).
WRIST = 0
THUMB_TIP = 4
INDEX_MCP = 5
INDEX_PIP = 6
INDEX_TIP = 8
MIDDLE_MCP = 9
MIDDLE_PIP = 10
MIDDLE_TIP = 12
RING_MCP = 13
RING_PIP = 14
RING_TIP = 16
PINKY_MCP = 17
PINKY_PIP = 18
PINKY_TIP = 20


class Gesture(str, Enum):
    """Discrete gestures recognised by the system."""

    NONE = "None"
    MOVE = "Move"
    LEFT_CLICK = "Left Click"
    RIGHT_CLICK = "Right Click"
    DOUBLE_CLICK = "Double Click"
    DRAG = "Drag"
    SCROLL_UP = "Scroll Up"
    SCROLL_DOWN = "Scroll Down"
    SCREENSHOT = "Screenshot"
    ZOOM_IN = "Zoom In"
    ZOOM_OUT = "Zoom Out"
    VOLUME_UP = "Volume Up"
    VOLUME_DOWN = "Volume Down"


class GestureController:
    """Webcam-driven hand-gesture controller running on a worker thread."""

    _DEBOUNCE_FRAMES = 2          # frames a gesture must persist to activate
    _DOUBLE_CLICK_WINDOW = 0.45   # seconds between pinches for a double click
    _DRAG_HOLD_FRAMES = 6         # pinch frames before a click becomes a drag

    def __init__(
        self,
        state: GestureState,
        camera_index: int = 0,
        frame_width: int = 640,
        frame_height: int = 480,
        max_fps: int = 60,
        dry_run: bool = False,
        draw_overlay: bool = True,
    ) -> None:
        self._state = state
        self._camera_index = camera_index
        self._frame_width = frame_width
        self._frame_height = frame_height
        self._min_frame_interval = 1.0 / max_fps if max_fps > 0 else 0.0
        self._draw_overlay = draw_overlay

        self._mouse = MouseController(dry_run=dry_run)
        self._smoother = CursorSmoother(factor=state.calibration.smoothing)
        self._fps_meter = FPSMeter(window=30)

        # Threading primitives.
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._cap: Optional[cv2.VideoCapture] = None

        # Latest annotated frame (JPEG bytes) for optional preview streaming.
        self._frame_lock = threading.Lock()
        self._latest_jpeg: Optional[bytes] = None

        # MediaPipe handles (created lazily on start).
        self._hands = None
        self._mp_draw = None
        self._mp_styles = None

        # State-machine bookkeeping.
        self._candidate = Gesture.NONE
        self._candidate_count = 0

        # Smoothed distances for pinch and touch gestures to prevent jitter
        self._smooth_thumb_index = 1.0
        self._smooth_thumb_middle = 1.0
        self._smooth_index_middle = 1.0

        # State tracking for pinch click/drag/double click machine
        self._is_pinched = False
        self._pinch_start_time = 0.0
        self._last_quick_pinch_release_time = 0.0
        self._is_double_clicking = False
        self._is_right_clicking = False
        self._drag_active = False

        # Stark Tech Hologram Suit Constructor HUD variables
        self._last_volume_ts = 0.0
        self._last_zoom_ts = 0.0

    # --------------------------------------------------------------------- #
    # Lifecycle
    # --------------------------------------------------------------------- #
    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> bool:
        """Start the worker thread. Returns ``True`` if it started (or was
        already running)."""
        if self.is_running:
            logger.info("Controller already running.")
            return True
        if not _MEDIAPIPE_AVAILABLE:
            logger.error("Cannot start: MediaPipe is not available.")
            return False

        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run, name="gesture-worker", daemon=True
        )
        self._thread.start()
        logger.info("Gesture worker thread started.")
        return True

    def stop(self) -> None:
        """Signal the worker thread to stop and wait for it to finish."""
        if not self.is_running:
            self._state.update(
                camera_active=False, tracking=False, active_gesture=Gesture.NONE.value
            )
            return
        logger.info("Stopping gesture worker thread...")
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=5.0)
        self._thread = None
        logger.info("Gesture worker thread stopped.")

    def update_calibration(self, config: CalibrationConfig) -> None:
        """Apply a new calibration configuration at runtime."""
        self._state.calibration = config
        self._smoother.set_factor(config.smoothing)
        self._smoother.reset()
        logger.info("Calibration updated: %s", config.to_dict())

    def get_preview_jpeg(self) -> Optional[bytes]:
        """Return the most recent annotated frame encoded as JPEG, if any."""
        with self._frame_lock:
            return self._latest_jpeg

    # --------------------------------------------------------------------- #
    # Camera setup
    # --------------------------------------------------------------------- #
    def _open_camera(self) -> bool:
        self._cap = cv2.VideoCapture(self._camera_index)
        if not self._cap or not self._cap.isOpened():
            logger.error("Failed to open camera index %d.", self._camera_index)
            return False
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._frame_width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._frame_height)
        self._cap.set(cv2.CAP_PROP_FPS, 30)
        # A small buffer reduces latency between real motion and processed frame.
        try:
            self._cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except Exception:  # pragma: no cover - not all backends support it
            pass
        logger.info("Camera %d opened.", self._camera_index)
        return True

    def _init_mediapipe(self) -> None:
        self._hands = mp.solutions.hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            model_complexity=0,  # complexity 0 is fastest; good for real time
            min_detection_confidence=0.7,
            min_tracking_confidence=0.6,
        )
        self._mp_draw = mp.solutions.drawing_utils
        self._mp_styles = mp.solutions.drawing_styles

    # --------------------------------------------------------------------- #
    # Worker loop
    # --------------------------------------------------------------------- #
    def _run(self) -> None:
        """Main worker loop. Runs until ``_stop_event`` is set."""
        if not self._open_camera():
            self._state.update(camera_active=False, tracking=False)
            return

        try:
            self._init_mediapipe()
        except Exception as exc:  # pragma: no cover
            logger.error("MediaPipe init failed: %s", exc)
            self._release()
            return

        self._state.update(
            camera_active=True, tracking=True, active_gesture=Gesture.NONE.value
        )
        self._fps_meter.reset()
        last_frame_ts = 0.0

        while not self._stop_event.is_set():
            # Frame-rate cap to avoid burning CPU when the camera is fast.
            now = time.perf_counter()
            if self._min_frame_interval and (now - last_frame_ts) < self._min_frame_interval:
                time.sleep(0.001)
                continue
            last_frame_ts = now

            ok, frame = self._cap.read()  # type: ignore[union-attr]
            if not ok or frame is None:
                logger.warning("Empty frame received; skipping.")
                time.sleep(0.01)
                continue

            try:
                self._process_frame(frame)
            except Exception as exc:  # pragma: no cover - keep loop alive
                logger.exception("Frame processing error: %s", exc)

            fps = self._fps_meter.tick()
            self._state.update(fps=fps)

        self._release()

    # --------------------------------------------------------------------- #
    # Frame processing
    # --------------------------------------------------------------------- #
    def _process_frame(self, frame: np.ndarray) -> None:
        # Mirror so the preview behaves like a mirror (intuitive for the user).
        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self._hands.process(rgb)  # type: ignore[union-attr]
        rgb.flags.writeable = True

        hand_detected = bool(results.multi_hand_landmarks)
        gesture = Gesture.NONE

        if hand_detected:
            landmarks = results.multi_hand_landmarks[0]
            pts = self._landmarks_to_pixels(landmarks, w, h)
            self._latest_pts = pts
            hand_label = "Right"
            if results.multi_handedness:
                hand_label = results.multi_handedness[0].classification[0].label
            gesture = self._interpret(pts, w, h, hand_label)
            if self._draw_overlay:
                self._mp_draw.draw_landmarks(  # type: ignore[union-attr]
                    frame,
                    landmarks,
                    mp.solutions.hands.HAND_CONNECTIONS,
                    self._mp_styles.get_default_hand_landmarks_style(),
                    self._mp_styles.get_default_hand_connections_style(),
                )
        else:
            # No hand: make sure we are not stuck mid-drag.
            if self._mouse.is_dragging:
                self._mouse.stop_drag()
            self._smoother.reset()
            self._candidate = Gesture.NONE
            self._candidate_count = 0
            self._is_pinched = False
            self._is_double_clicking = False
            self._is_right_clicking = False
            self._drag_active = False
            self._smooth_thumb_index = 1.0
            self._smooth_index_middle = 1.0
            self._latest_pts = {}

        self._state.update(
            hand_detected=hand_detected, active_gesture=gesture.value, tracking=True
        )

        if self._draw_overlay:
            self._render_overlay(frame, gesture, hand_detected)
            self._encode_preview(frame)

    def _landmarks_to_pixels(
        self, landmarks, w: int, h: int
    ) -> Dict[int, Tuple[float, float]]:
        """Convert normalised MediaPipe landmarks to pixel coordinates."""
        pts: Dict[int, Tuple[float, float]] = {}
        for idx, lm in enumerate(landmarks.landmark):
            pts[idx] = (lm.x * w, lm.y * h)
        return pts

    # --------------------------------------------------------------------- #
    # Finger-state helpers
    # --------------------------------------------------------------------- #
    @staticmethod
    def _finger_up(pts: Dict[int, Tuple[float, float]], tip: int, pip: int) -> bool:
        """A finger is "up" when its tip is above (smaller y) its PIP joint."""
        return pts[tip][1] < pts[pip][1]

    def _fingers_up(self, pts: Dict[int, Tuple[float, float]]) -> List[bool]:
        """Return up/down booleans for [index, middle, ring, pinky]."""
        return [
            self._finger_up(pts, INDEX_TIP, INDEX_PIP),
            self._finger_up(pts, MIDDLE_TIP, MIDDLE_PIP),
            self._finger_up(pts, RING_TIP, RING_PIP),
            self._finger_up(pts, PINKY_TIP, PINKY_PIP),
        ]

    @staticmethod
    def _is_finger_extended_up(pts: Dict[int, Tuple[float, float]], tip: int, pip: int, mcp: int) -> bool:
        """A finger is extended UP when tip y < pip y < mcp y."""
        return pts[tip][1] < pts[pip][1] < pts[mcp][1]

    @staticmethod
    def _is_finger_extended_down(pts: Dict[int, Tuple[float, float]], tip: int, pip: int, mcp: int) -> bool:
        """A finger is extended DOWN when tip y > pip y > mcp y."""
        return pts[tip][1] > pts[pip][1] > pts[mcp][1]

    def _is_4_fingers_pointing_up(self, pts: Dict[int, Tuple[float, float]]) -> bool:
        """Verify Index, Middle, Ring, Pinky are all extended and pointing UP relative to MCPs and wrist."""
        for tip, pip, mcp in [
            (INDEX_TIP, INDEX_PIP, INDEX_MCP),
            (MIDDLE_TIP, MIDDLE_PIP, MIDDLE_MCP),
            (RING_TIP, RING_PIP, RING_MCP),
            (PINKY_TIP, PINKY_PIP, PINKY_MCP)
        ]:
            # Finger must be extended (not folded)
            if self._is_finger_folded(pts, tip, mcp):
                return False
            # Finger tip must be above the MCP and wrist
            if pts[tip][1] >= pts[mcp][1] or pts[tip][1] >= pts[WRIST][1]:
                return False
        return True

    def _is_4_fingers_pointing_down(self, pts: Dict[int, Tuple[float, float]]) -> bool:
        """Verify Index, Middle, Ring, Pinky are all extended and pointing DOWN relative to MCPs and wrist."""
        for tip, pip, mcp in [
            (INDEX_TIP, INDEX_PIP, INDEX_MCP),
            (MIDDLE_TIP, MIDDLE_PIP, MIDDLE_MCP),
            (RING_TIP, RING_PIP, RING_MCP),
            (PINKY_TIP, PINKY_PIP, PINKY_MCP)
        ]:
            # Finger must be extended (not folded)
            if self._is_finger_folded(pts, tip, mcp):
                return False
            # Finger tip must be below the MCP and wrist
            if pts[tip][1] <= pts[mcp][1] or pts[tip][1] <= pts[WRIST][1]:
                return False
        return True

    def _is_finger_folded(self, pts: Dict[int, Tuple[float, float]], tip: int, mcp: int) -> bool:
        hand_size = euclidean_distance(pts[WRIST], pts[INDEX_MCP]) or 1.0
        return (euclidean_distance(pts[tip], pts[mcp]) / hand_size) < 0.6

    def _is_thumbs_up(self, pts: Dict[int, Tuple[float, float]]) -> bool:
        # Other fingers folded
        if not (self._is_finger_folded(pts, INDEX_TIP, INDEX_MCP) and
                self._is_finger_folded(pts, MIDDLE_TIP, MIDDLE_MCP) and
                self._is_finger_folded(pts, RING_TIP, RING_MCP) and
                self._is_finger_folded(pts, PINKY_TIP, PINKY_MCP)):
            return False
        # Thumb extended and tip is above thumb MCP
        hand_size = euclidean_distance(pts[WRIST], pts[INDEX_MCP]) or 1.0
        thumb_extended = (euclidean_distance(pts[THUMB_TIP], pts[INDEX_MCP]) / hand_size) > 0.6
        thumb_up = pts[THUMB_TIP][1] < pts[2][1]
        return thumb_extended and thumb_up

    def _is_thumbs_down(self, pts: Dict[int, Tuple[float, float]]) -> bool:
        # Other fingers folded
        if not (self._is_finger_folded(pts, INDEX_TIP, INDEX_MCP) and
                self._is_finger_folded(pts, MIDDLE_TIP, MIDDLE_MCP) and
                self._is_finger_folded(pts, RING_TIP, RING_MCP) and
                self._is_finger_folded(pts, PINKY_TIP, PINKY_MCP)):
            return False
        # Thumb extended and tip is below thumb MCP
        hand_size = euclidean_distance(pts[WRIST], pts[INDEX_MCP]) or 1.0
        thumb_extended = (euclidean_distance(pts[THUMB_TIP], pts[INDEX_MCP]) / hand_size) > 0.6
        thumb_down = pts[THUMB_TIP][1] > pts[2][1]
        return thumb_extended and thumb_down

    def _normalised_pinch(
        self, pts: Dict[int, Tuple[float, float]], tip_a: int, tip_b: int, w: int, h: int
    ) -> float:
        """Pinch distance normalised by hand size (palm width).

        Normalising by the wrist→index-MCP distance makes the pinch threshold
        invariant to how close the hand is to the camera.
        """
        raw = euclidean_distance(pts[tip_a], pts[tip_b])
        hand_size = euclidean_distance(pts[WRIST], pts[INDEX_MCP]) or 1.0
        return raw / hand_size

    # --------------------------------------------------------------------- #
    # Gesture interpretation + state machine
    # --------------------------------------------------------------------- #
    def _interpret(
        self, pts: Dict[int, Tuple[float, float]], w: int, h: int, hand_label: str
    ) -> Gesture:
        cfg = self._state.calibration
        hand_size = euclidean_distance(pts[WRIST], pts[INDEX_MCP]) or 1.0

        # Print hand label and calibration info dynamically
        if not hasattr(self, "_calibration_counter"):
            self._calibration_counter = 0
        self._calibration_counter += 1
        if self._calibration_counter % 10 == 0:
            thumb_index_dist = self._normalised_pinch(pts, THUMB_TIP, INDEX_TIP, w, h)
            print(
                f"[CALIBRATION] Hand: {hand_label} - Thumb-Index Dist Raw: {thumb_index_dist:.4f}, "
                f"Threshold: {cfg.pinch_threshold:.4f}"
            )

        if hand_label == "Left":
            # ------------------------------------------------------------- #
            # LEFT HAND CONTROLS
            # ------------------------------------------------------------- #
            
            # Helper states for left hand
            thumb_extended = (euclidean_distance(pts[THUMB_TIP], pts[INDEX_MCP]) / hand_size) > 0.6
            index_extended = not self._is_finger_folded(pts, INDEX_TIP, INDEX_MCP)
            middle_extended = not self._is_finger_folded(pts, MIDDLE_TIP, MIDDLE_MCP)
            ring_extended = not self._is_finger_folded(pts, RING_TIP, RING_MCP)
            pinky_extended = not self._is_finger_folded(pts, PINKY_TIP, PINKY_MCP)

            # Zoom In: Left hand fully open (all 5 fingers extended wide apart)
            if thumb_extended and index_extended and middle_extended and ring_extended and pinky_extended:
                now = time.perf_counter()
                if now - self._last_zoom_ts > 0.3:
                    self._last_zoom_ts = now
                    try:
                        import pyautogui
                        pyautogui.hotkey("ctrl", "+", _pause=False)
                    except Exception as exc:
                        logger.error("Zoom In failed: %s", exc)
                return Gesture.ZOOM_IN

            # Zoom Out: Left hand forms a closed fist
            thumb_folded = (euclidean_distance(pts[THUMB_TIP], pts[INDEX_MCP]) / hand_size) < 0.5
            index_folded = self._is_finger_folded(pts, INDEX_TIP, INDEX_MCP)
            middle_folded = self._is_finger_folded(pts, MIDDLE_TIP, MIDDLE_MCP)
            ring_folded = self._is_finger_folded(pts, RING_TIP, RING_MCP)
            pinky_folded = self._is_finger_folded(pts, PINKY_TIP, PINKY_MCP)

            if thumb_folded and index_folded and middle_folded and ring_folded and pinky_folded:
                now = time.perf_counter()
                if now - self._last_zoom_ts > 0.3:
                    self._last_zoom_ts = now
                    try:
                        import pyautogui
                        pyautogui.hotkey("ctrl", "-", _pause=False)
                    except Exception as exc:
                        logger.error("Zoom Out failed: %s", exc)
                return Gesture.ZOOM_OUT

            # Volume Up: Left hand "Thumbs Up" gesture
            if self._is_thumbs_up(pts):
                if self._is_pinched:
                    self._is_pinched = False
                    self._drag_active = False
                    self._mouse.stop_drag()
                now = time.perf_counter()
                if now - self._last_volume_ts > 0.2:
                    self._last_volume_ts = now
                    self._mouse.set_volume_direction(+1)
                return Gesture.VOLUME_UP

            # Volume Down: Left hand "Thumbs Down" gesture
            if self._is_thumbs_down(pts):
                if self._is_pinched:
                    self._is_pinched = False
                    self._drag_active = False
                    self._mouse.stop_drag()
                now = time.perf_counter()
                if now - self._last_volume_ts > 0.2:
                    self._last_volume_ts = now
                    self._mouse.set_volume_direction(-1)
                return Gesture.VOLUME_DOWN

        elif hand_label == "Right":
            # ------------------------------------------------------------- #
            # RIGHT HAND CONTROLS
            # ------------------------------------------------------------- #
            
            # Calculate raw normalized distances
            thumb_index_dist = self._normalised_pinch(pts, THUMB_TIP, INDEX_TIP, w, h)
            index_middle_dist = self._normalised_pinch(pts, INDEX_TIP, MIDDLE_TIP, w, h)

            # Smooth distances using exponential moving average (EMA)
            self._smooth_thumb_index = self._smooth_thumb_index * 0.7 + thumb_index_dist * 0.3
            self._smooth_index_middle = self._smooth_index_middle * 0.7 + index_middle_dist * 0.3

            # Finger extension states for screenshot / scroll
            index_extended = not self._is_finger_folded(pts, INDEX_TIP, INDEX_MCP)
            middle_extended = not self._is_finger_folded(pts, MIDDLE_TIP, MIDDLE_MCP)
            ring_extended = not self._is_finger_folded(pts, RING_TIP, RING_MCP)
            pinky_folded = self._is_finger_folded(pts, PINKY_TIP, PINKY_MCP)

            is_left_click_pinch = self._smooth_thumb_index < cfg.pinch_threshold

            # Screenshot Gesture: Index, Middle, Ring extended UP, Pinky curled down
            if index_extended and middle_extended and ring_extended and pinky_folded:
                if pts[INDEX_TIP][1] < pts[WRIST][1]:
                    if self._is_pinched:
                        self._is_pinched = False
                        self._drag_active = False
                        self._mouse.stop_drag()
                    self._mouse.screenshot()
                    return Gesture.SCREENSHOT

            # Scrolling Gestures: 4 fingers extended pointing UP / DOWN
            if self._is_4_fingers_pointing_up(pts):
                if self._is_pinched:
                    self._is_pinched = False
                    self._drag_active = False
                    self._mouse.stop_drag()
                scroll_amount = int(12 * cfg.scroll_sensitivity)
                scroll_amount = max(1, scroll_amount)
                self._mouse.scroll(scroll_amount)
                return Gesture.SCROLL_UP

            if self._is_4_fingers_pointing_down(pts):
                if self._is_pinched:
                    self._is_pinched = False
                    self._drag_active = False
                    self._mouse.stop_drag()
                scroll_amount = int(12 * cfg.scroll_sensitivity)
                scroll_amount = max(1, scroll_amount)
                self._mouse.scroll(-scroll_amount)
                return Gesture.SCROLL_DOWN

            # Right Click: Touch Index finger + Middle finger tips together
            is_right_click_touch = self._smooth_index_middle < cfg.pinch_threshold
            if is_right_click_touch:
                if self._is_pinched:
                    self._is_pinched = False
                    self._drag_active = False
                    self._mouse.stop_drag()
                if not self._is_right_clicking:
                    self._is_right_clicking = True
                    self._mouse.right_click()
                return Gesture.RIGHT_CLICK
            else:
                self._is_right_clicking = False

            # Left Click, Double Click & Drag: Thumb and Index pinch
            if is_left_click_pinch:
                now = time.perf_counter()
                if not self._is_pinched:
                    self._is_pinched = True
                    self._pinch_start_time = now
                    self._drag_active = False

                # Move cursor while pinching
                self._move_cursor(pts, w, h, cfg)

                # Check if duration exceeds 400ms to activate drag
                pinch_duration = now - self._pinch_start_time
                if pinch_duration >= 0.4:
                    if not self._drag_active:
                        self._mouse.start_drag()  # mouseDown engaged
                        self._drag_active = True
                    return Gesture.DRAG
                else:
                    return Gesture.LEFT_CLICK
            else:
                if self._is_pinched:
                    self._is_pinched = False
                    now = time.perf_counter()
                    if self._drag_active:
                        self._mouse.stop_drag()  # mouseUp released
                        self._drag_active = False
                    else:
                        # Quick pinch release -> click logic
                        pinch_duration = now - self._pinch_start_time
                        if pinch_duration < 0.4:
                            time_since_last_release = now - self._last_quick_pinch_release_time
                            if time_since_last_release <= 0.5:
                                # Double click triggered on second quick release
                                self._mouse.double_click()
                                self._last_quick_pinch_release_time = 0.0
                            else:
                                # Single left click triggered on quick release
                                self._mouse.left_click()
                                self._last_quick_pinch_release_time = now

                # Default: move cursor with index finger if extended
                if pts[INDEX_TIP][1] < pts[INDEX_PIP][1] and index_extended:
                    self._move_cursor(pts, w, h, cfg)
                    return Gesture.MOVE

        return Gesture.NONE

    # --------------------------------------------------------------------- #
    # Action helpers
    # --------------------------------------------------------------------- #
    def _move_cursor(
        self, pts: Dict[int, Tuple[float, float]], w: int, h: int, cfg: CalibrationConfig
    ) -> None:
        """Map the index fingertip to a screen coordinate and move there."""
        fx, fy = pts[INDEX_TIP]
        screen_w, screen_h = self._mouse.screen_size

        # Active region (inner rectangle of the frame) -> full screen.
        x_min = cfg.frame_margin_x * w
        x_max = (1.0 - cfg.frame_margin_x) * w
        y_min = cfg.frame_margin_y * h
        y_max = (1.0 - cfg.frame_margin_y) * h

        target_x = map_range(fx, x_min, x_max, 0, screen_w)
        target_y = map_range(fy, y_min, y_max, 0, screen_h)

        sx, sy = self._smoother.smooth(target_x, target_y)
        self._mouse.move_to(sx, sy)

    # --------------------------------------------------------------------- #
    # Overlay rendering
    # --------------------------------------------------------------------- #
    def _render_overlay(
        self, frame: np.ndarray, gesture: Gesture, hand_detected: bool
    ) -> None:
        h, w = frame.shape[:2]
        cfg = self._state.calibration

        # Active region rectangle.
        x1, y1 = int(cfg.frame_margin_x * w), int(cfg.frame_margin_y * h)
        x2, y2 = int((1 - cfg.frame_margin_x) * w), int((1 - cfg.frame_margin_y) * h)
        cv2.rectangle(frame, (x1, y1), (x2, y2), (80, 200, 120), 1)

        snapshot = self._state.snapshot()
        status = "TRACKING" if hand_detected else "SEARCHING"
        status_color = (80, 220, 120) if hand_detected else (60, 60, 220)

        cv2.rectangle(frame, (0, 0), (w, 40), (30, 30, 30), -1)
        cv2.putText(
            frame, f"Gesture: {gesture.value}", (10, 27),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA,
        )
        cv2.putText(
            frame, f"FPS: {snapshot['fps']:.1f}", (w - 120, 27),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (80, 200, 120), 2, cv2.LINE_AA,
        )
        cv2.putText(
            frame, status, (w - 120, h - 15),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, status_color, 2, cv2.LINE_AA,
        )



    def _encode_preview(self, frame: np.ndarray) -> None:
        ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
        if ok:
            with self._frame_lock:
                self._latest_jpeg = buf.tobytes()

    # --------------------------------------------------------------------- #
    # Cleanup
    # --------------------------------------------------------------------- #
    def _release(self) -> None:
        """Release the camera, MediaPipe and OS resources."""
        try:
            self._mouse.cleanup()
        except Exception:  # pragma: no cover
            pass
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:  # pragma: no cover
                pass
            self._cap = None
        if self._hands is not None:
            try:
                self._hands.close()
            except Exception:  # pragma: no cover
                pass
            self._hands = None
        self._state.update(
            camera_active=False, tracking=False, active_gesture=Gesture.NONE.value,
            hand_detected=False,
        )
        with self._frame_lock:
            self._latest_jpeg = None
        logger.info("Resources released.")
