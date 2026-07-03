"""
utils.py
========
Shared utilities for the AI Virtual Mouse & Gesture Control System.

Contains:
    * Centralised logging configuration.
    * Geometry helpers (Euclidean distance, interpolation/mapping, clamping).
    * An exponential-moving-average cursor smoother.
    * An FPS meter.
    * Small dataclasses used to communicate state between the camera worker
      thread and the FastAPI / WebSocket layer.

This module is intentionally dependency-light (only NumPy) so that it can be
imported by every other component without creating circular imports.
"""

from __future__ import annotations

import logging
import math
import sys
import time
from dataclasses import dataclass, field, asdict
from threading import Lock
from typing import Any, Dict, List, Tuple

import numpy as np

# --------------------------------------------------------------------------- #
# Logging
# --------------------------------------------------------------------------- #
_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def configure_logging(level: int = logging.INFO) -> None:
    """Configure the root logger exactly once.

    Safe to call multiple times; subsequent calls are no-ops because we check
    for existing handlers on the root logger.

    Args:
        level: Logging level (e.g. ``logging.INFO``, ``logging.DEBUG``).
    """
    root = logging.getLogger()
    if root.handlers:  # already configured
        root.setLevel(level)
        return

    handler = logging.StreamHandler(stream=sys.stdout)
    handler.setFormatter(logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT))
    root.addHandler(handler)
    root.setLevel(level)


def get_logger(name: str) -> logging.Logger:
    """Return a module-scoped logger, ensuring logging is configured."""
    configure_logging()
    return logging.getLogger(name)


# --------------------------------------------------------------------------- #
# Geometry helpers
# --------------------------------------------------------------------------- #
def euclidean_distance(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    """Return the Euclidean distance between two 2-D points."""
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])


def clamp(value: float, low: float, high: float) -> float:
    """Clamp ``value`` into the inclusive range ``[low, high]``."""
    return max(low, min(high, value))


def map_range(
    value: float,
    in_min: float,
    in_max: float,
    out_min: float,
    out_max: float,
) -> float:
    """Linearly map ``value`` from one range to another.

    Equivalent to ``numpy.interp`` for a single value but avoids array
    allocation. The result is clamped to the output range to protect against
    landmarks that drift slightly outside the calibrated active region.
    """
    if in_max == in_min:
        return out_min
    ratio = (value - in_min) / (in_max - in_min)
    mapped = out_min + ratio * (out_max - out_min)
    lo, hi = (out_min, out_max) if out_min <= out_max else (out_max, out_min)
    return clamp(mapped, lo, hi)


# --------------------------------------------------------------------------- #
# Cursor smoothing
# --------------------------------------------------------------------------- #
class CursorSmoother:
    """Exponential-moving-average (EMA) smoother for cursor coordinates.

    Raw fingertip coordinates are noisy because of natural hand tremor and
    per-frame landmark jitter. We apply the recurrence::

        smoothed_t = smoothed_{t-1} + (raw_t - smoothed_{t-1}) / factor

    A larger ``factor`` produces smoother but laggier motion; a smaller factor
    is more responsive but jerkier. ``factor == 1`` disables smoothing.
    """

    def __init__(self, factor: float = 5.0) -> None:
        self._factor = max(1.0, float(factor))
        self._prev_x: float | None = None
        self._prev_y: float | None = None

    @property
    def factor(self) -> float:
        return self._factor

    def set_factor(self, factor: float) -> None:
        """Update the smoothing factor (clamped to ``>= 1``)."""
        self._factor = max(1.0, float(factor))

    def reset(self) -> None:
        """Forget the previous position (used on calibration / re-acquire)."""
        self._prev_x = None
        self._prev_y = None

    def smooth(self, x: float, y: float) -> Tuple[float, float]:
        """Return the smoothed coordinate for the given raw input."""
        if self._prev_x is None or self._prev_y is None:
            self._prev_x, self._prev_y = x, y
            return x, y

        self._prev_x += (x - self._prev_x) / self._factor
        self._prev_y += (y - self._prev_y) / self._factor
        return self._prev_x, self._prev_y


# --------------------------------------------------------------------------- #
# FPS meter
# --------------------------------------------------------------------------- #
class FPSMeter:
    """Compute a smoothed frames-per-second value over a sliding window."""

    def __init__(self, window: int = 30) -> None:
        self._window = max(1, window)
        self._timestamps: List[float] = []

    def tick(self) -> float:
        """Record a frame and return the current FPS estimate."""
        now = time.perf_counter()
        self._timestamps.append(now)
        if len(self._timestamps) > self._window:
            self._timestamps.pop(0)
        if len(self._timestamps) < 2:
            return 0.0
        elapsed = self._timestamps[-1] - self._timestamps[0]
        if elapsed <= 0:
            return 0.0
        return (len(self._timestamps) - 1) / elapsed

    def reset(self) -> None:
        self._timestamps.clear()


# --------------------------------------------------------------------------- #
# Shared state objects
# --------------------------------------------------------------------------- #
@dataclass
class CalibrationConfig:
    """Active-region calibration for landmark-to-screen mapping.

    The webcam frame edges are hard to reach, so we map an inner rectangle
    (the "active region", expressed as fractions of the frame in ``[0, 1]``)
    to the full screen. ``smoothing`` controls the EMA factor and
    ``pinch_threshold`` is the normalised distance below which a pinch is
    registered.
    """

    frame_margin_x: float = 0.15
    frame_margin_y: float = 0.15
    smoothing: float = 5.0
    pinch_threshold: float = 0.10
    scroll_sensitivity: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class GestureState:
    """Snapshot of the controller state, shared with the API/WebSocket layer.

    Access is guarded by an internal :class:`threading.Lock` because the
    camera worker thread writes to it while the asyncio event loop reads it.
    """

    camera_active: bool = False
    tracking: bool = False
    active_gesture: str = "None"
    fps: float = 0.0
    hand_detected: bool = False
    last_updated: float = field(default_factory=time.time)
    calibration: CalibrationConfig = field(default_factory=CalibrationConfig)
    _lock: Lock = field(default_factory=Lock, repr=False)

    def update(self, **kwargs: Any) -> None:
        """Thread-safe partial update of the state fields."""
        with self._lock:
            for key, value in kwargs.items():
                if key.startswith("_"):
                    continue
                if hasattr(self, key):
                    setattr(self, key, value)
            self.last_updated = time.time()

    def snapshot(self) -> Dict[str, Any]:
        """Return a JSON-serialisable copy of the public state."""
        with self._lock:
            return {
                "camera_active": self.camera_active,
                "tracking": self.tracking,
                "active_gesture": self.active_gesture,
                "fps": round(self.fps, 1),
                "hand_detected": self.hand_detected,
                "last_updated": self.last_updated,
                "calibration": self.calibration.to_dict(),
            }
