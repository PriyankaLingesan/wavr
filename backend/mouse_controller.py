# Project: AI Multimodal Virtual Mouse
# Developer: Mohanapriya Kumar and Priyanka Lingesan
# Institution: Vellore Institute of Technology (VIT)

"""
mouse_controller.py
===================
Thin, defensive wrapper around :mod:`pyautogui` that performs the actual OS
mouse / keyboard / volume / screenshot actions requested by the gesture
controller.

Keeping all OS interaction behind this class means:
    * the gesture logic stays pure and testable,
    * we can disable real actions (``dry_run=True``) for unit tests and CI,
    * platform quirks (e.g. macOS screenshot paths) live in one place.
"""

from __future__ import annotations

import os
import platform
import time
from datetime import datetime
from typing import Optional, Tuple

from utils import get_logger

logger = get_logger("mouse_controller")

try:  # PyAutoGUI fails to import on a truly headless box; degrade gracefully.
    import pyautogui

    pyautogui.FAILSAFE = False  # disable the top-left "panic" corner
    pyautogui.PAUSE = 0.0  # we manage our own timing
    _PYAUTOGUI_AVAILABLE = True
except Exception as exc:  # pragma: no cover - environment dependent
    logger.warning("PyAutoGUI unavailable (%s); running in dry-run mode.", exc)
    pyautogui = None  # type: ignore[assignment]
    _PYAUTOGUI_AVAILABLE = False


class MouseController:
    """Execute OS-level pointer actions with debouncing and error handling."""

    def __init__(
        self,
        dry_run: bool = False,
        click_cooldown: float = 0.35,
        screenshot_dir: Optional[str] = None,
    ) -> None:
        """Initialise the controller.

        Args:
            dry_run: If ``True`` no real OS actions are performed (logged only).
            click_cooldown: Minimum seconds between two discrete click actions
                to prevent a single sustained pinch from firing many clicks.
            screenshot_dir: Directory for saved screenshots. Defaults to the
                user's home directory.
        """
        self._dry_run = dry_run or not _PYAUTOGUI_AVAILABLE
        self._click_cooldown = click_cooldown
        # Target local 'screenshots' folder in project directory purely relatively
        self._screenshot_dir = screenshot_dir or "screenshots"
        os.makedirs(self._screenshot_dir, exist_ok=True)
        self._is_dragging = False
        self._last_click_ts = 0.0
        self._last_screenshot_ts = 0.0

        if self._dry_run:
            # Sensible default so mapping logic still works during tests.
            self._screen_w, self._screen_h = 1920, 1080
        else:
            self._screen_w, self._screen_h = pyautogui.size()

        logger.info(
            "MouseController ready (screen=%dx%d, dry_run=%s)",
            self._screen_w,
            self._screen_h,
            self._dry_run,
        )

    # --------------------------------------------------------------------- #
    # Properties
    # --------------------------------------------------------------------- #
    @property
    def screen_size(self) -> Tuple[int, int]:
        return self._screen_w, self._screen_h

    @property
    def is_dragging(self) -> bool:
        return self._is_dragging

    # --------------------------------------------------------------------- #
    # Internal helpers
    # --------------------------------------------------------------------- #
    def _cooldown_elapsed(self) -> bool:
        return (time.perf_counter() - self._last_click_ts) >= self._click_cooldown

    def _mark_click(self) -> None:
        self._last_click_ts = time.perf_counter()

    # --------------------------------------------------------------------- #
    # Movement
    # --------------------------------------------------------------------- #
    def move_to(self, x: float, y: float) -> None:
        """Move the cursor to an absolute screen coordinate."""
        x = max(0, min(self._screen_w - 1, int(x)))
        y = max(0, min(self._screen_h - 1, int(y)))
        if self._dry_run:
            logger.debug("move_to(%d, %d)", x, y)
            return
        try:
            pyautogui.moveTo(x, y, _pause=False)
        except Exception as exc:  # pragma: no cover
            logger.error("move_to failed: %s", exc)

    # --------------------------------------------------------------------- #
    # Clicks
    # --------------------------------------------------------------------- #
    def left_click(self) -> bool:
        """Perform a single left click (respecting cooldown)."""
        if not self._cooldown_elapsed():
            return False
        self._mark_click()
        if self._dry_run:
            logger.info("left_click()")
            return True
        try:
            pyautogui.click(button="left", _pause=False)
            return True
        except Exception as exc:  # pragma: no cover
            logger.error("left_click failed: %s", exc)
            return False

    def right_click(self) -> bool:
        """Perform a single right click (respecting cooldown)."""
        if not self._cooldown_elapsed():
            return False
        self._mark_click()
        if self._dry_run:
            logger.info("right_click()")
            return True
        try:
            pyautogui.click(button="right", _pause=False)
            return True
        except Exception as exc:  # pragma: no cover
            logger.error("right_click failed: %s", exc)
            return False

    def double_click(self) -> bool:
        """Perform a double click (respecting cooldown)."""
        if not self._cooldown_elapsed():
            return False
        self._mark_click()
        if self._dry_run:
            logger.info("double_click()")
            return True
        try:
            pyautogui.doubleClick(_pause=False)
            return True
        except Exception as exc:  # pragma: no cover
            logger.error("double_click failed: %s", exc)
            return False

    # --------------------------------------------------------------------- #
    # Drag & drop
    # --------------------------------------------------------------------- #
    def start_drag(self) -> None:
        """Press and hold the left mouse button to begin a drag."""
        if self._is_dragging:
            return
        self._is_dragging = True
        if self._dry_run:
            logger.info("start_drag()")
            return
        try:
            pyautogui.mouseDown(button="left", _pause=False)
        except Exception as exc:  # pragma: no cover
            logger.error("start_drag failed: %s", exc)

    def stop_drag(self) -> None:
        """Release the left mouse button to end a drag."""
        if not self._is_dragging:
            return
        self._is_dragging = False
        if self._dry_run:
            logger.info("stop_drag()")
            return
        try:
            pyautogui.mouseUp(button="left", _pause=False)
        except Exception as exc:  # pragma: no cover
            logger.error("stop_drag failed: %s", exc)

    # --------------------------------------------------------------------- #
    # Scroll
    # --------------------------------------------------------------------- #
    def scroll(self, amount: int) -> None:
        """Scroll vertically. Positive = up, negative = down."""
        if amount == 0:
            return
        if self._dry_run:
            logger.debug("scroll(%d)", amount)
            return
        try:
            pyautogui.scroll(amount, _pause=False)
        except Exception as exc:  # pragma: no cover
            logger.error("scroll failed: %s", exc)

    # --------------------------------------------------------------------- #
    # Volume
    # --------------------------------------------------------------------- #
    def set_volume_direction(self, direction: int) -> None:
        """Nudge the system volume up (+1) or down (-1) using media keys.

        Using the OS media keys keeps this cross-platform without extra
        native dependencies (e.g. pycaw on Windows).
        """
        if direction == 0:
            return
        key = "volumeup" if direction > 0 else "volumedown"
        if self._dry_run:
            logger.debug("volume %s", key)
            return
        try:
            pyautogui.press(key, _pause=False)
        except Exception as exc:  # pragma: no cover
            logger.error("volume change failed: %s", exc)

    # --------------------------------------------------------------------- #
    # Screenshot
    # --------------------------------------------------------------------- #
    def screenshot(self, cooldown: float = 2.0) -> Optional[str]:
        """Capture a full-screen screenshot and save it to disk.

        Returns the saved file path, or ``None`` if skipped due to cooldown
        or an error.
        """
        now = time.perf_counter()
        if (now - self._last_screenshot_ts) < cooldown:
            return None
        self._last_screenshot_ts = now

        filename = f"suit_snap_{datetime.now():%Y%m%d_%H%M}.png"
        path = os.path.join(self._screenshot_dir, filename)

        if self._dry_run:
            logger.info("screenshot() -> %s", path)
            return path
        try:
            img = pyautogui.screenshot()
            img.save(path)
            logger.info("Saved screenshot to %s", path)
            return path
        except Exception as exc:  # pragma: no cover
            logger.error("screenshot failed: %s", exc)
            return None

    # --------------------------------------------------------------------- #
    # Cleanup
    # --------------------------------------------------------------------- #
    def cleanup(self) -> None:
        """Release any held mouse button so we never leave the OS in a bad
        state when the camera stops mid-drag."""
        if self._is_dragging:
            self.stop_drag()
        logger.info("MouseController cleaned up (platform=%s).", platform.system())
