# Project: AI Multimodal Virtual Mouse
# Developer: Mohanapriya Kumar and Priyanka Lingesan
# Institution: Vellore Institute of Technology (VIT)

"""
main.py
=======
FastAPI application exposing REST + WebSocket control of the gesture engine,
and (optionally) serving the built React dashboard so the whole thing runs as
a single desktop executable.

Endpoints
---------
* ``POST /start-camera``  – start the camera + gesture worker thread.
* ``POST /stop-camera``   – stop the worker and release the camera.
* ``POST /calibrate``     – update calibration parameters at runtime.
* ``GET  /status``        – current camera/tracking/gesture/FPS snapshot.
* ``GET  /health``        – liveness probe.
* ``GET  /video-feed``    – MJPEG preview stream (annotated frames).
* ``WS   /ws``            – pushes a state snapshot ~10x/second.

Run locally::

    uvicorn main:app --host 127.0.0.1 --port 8000 --reload
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
import threading
import webbrowser
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from gesture_controller import GestureController
from utils import CalibrationConfig, GestureState, get_logger

logger = get_logger("main")

# --------------------------------------------------------------------------- #
# Shared singletons
# --------------------------------------------------------------------------- #
STATE = GestureState()
DRY_RUN = os.environ.get("VM_DRY_RUN", "0") == "1"
CAMERA_INDEX = int(os.environ.get("VM_CAMERA_INDEX", "0"))
CONTROLLER = GestureController(
    state=STATE, camera_index=CAMERA_INDEX, dry_run=DRY_RUN
)


# --------------------------------------------------------------------------- #
# Pydantic models
# --------------------------------------------------------------------------- #
class CalibrationModel(BaseModel):
    """Calibration parameters accepted by ``POST /calibrate``."""

    frame_margin_x: float = Field(0.15, ge=0.0, le=0.45)
    frame_margin_y: float = Field(0.15, ge=0.0, le=0.45)
    smoothing: float = Field(5.0, ge=1.0, le=20.0)
    pinch_threshold: float = Field(0.10, ge=0.01, le=0.30)
    scroll_sensitivity: float = Field(1.0, ge=0.1, le=5.0)

    def to_config(self) -> CalibrationConfig:
        return CalibrationConfig(**self.model_dump())


class ApiResponse(BaseModel):
    """Generic acknowledgement payload."""

    success: bool
    message: str


# --------------------------------------------------------------------------- #
# WebSocket connection manager
# --------------------------------------------------------------------------- #
class ConnectionManager:
    """Tracks active WebSocket clients and broadcasts state snapshots."""

    def __init__(self) -> None:
        self._connections: List[WebSocket] = []
        self._lock = asyncio.Lock()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._connections.append(ws)
        logger.info("WebSocket connected (%d total).", len(self._connections))

    async def disconnect(self, ws: WebSocket) -> None:
        async with self._lock:
            if ws in self._connections:
                self._connections.remove(ws)
        logger.info("WebSocket disconnected (%d total).", len(self._connections))

    async def broadcast(self, payload: dict) -> None:
        async with self._lock:
            targets = list(self._connections)
        dead: List[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    if ws in self._connections:
                        self._connections.remove(ws)

    @property
    def count(self) -> int:
        return len(self._connections)


MANAGER = ConnectionManager()
_broadcast_task: Optional[asyncio.Task] = None


async def _broadcast_loop() -> None:
    """Continuously push state snapshots to connected WebSocket clients."""
    logger.info("Broadcast loop started.")
    try:
        while True:
            if MANAGER.count > 0:
                await MANAGER.broadcast(STATE.snapshot())
            await asyncio.sleep(0.1)  # ~10 Hz
    except asyncio.CancelledError:  # pragma: no cover
        logger.info("Broadcast loop cancelled.")
        raise


# --------------------------------------------------------------------------- #
# App lifespan
# --------------------------------------------------------------------------- #
@asynccontextmanager
async def lifespan(app: FastAPI):
    global _broadcast_task
    _broadcast_task = asyncio.create_task(_broadcast_loop())
    logger.info("Application startup complete (dry_run=%s).", DRY_RUN)
    logger.info("AI Virtual Mouse System Initialized successfully - Developed by Mohanapriya Kumar and Priyanka Lingesan")
    try:
        yield
    finally:
        if _broadcast_task:
            _broadcast_task.cancel()
            try:
                await _broadcast_task
            except asyncio.CancelledError:
                pass
        CONTROLLER.stop()
        logger.info("Application shutdown complete.")


app = FastAPI(
    title="AI Virtual Mouse Gesture Control System by Mohanapriya Kumar and Priyanka Lingesan",
    description="Control your computer with hand gestures via webcam.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------------------------------- #
# REST endpoints
# --------------------------------------------------------------------------- #
@app.post("/start-camera", response_model=ApiResponse)
async def start_camera() -> ApiResponse:
    """Start the camera and gesture-recognition worker thread."""
    loop = asyncio.get_running_loop()
    started = await loop.run_in_executor(None, CONTROLLER.start)
    if started:
        return ApiResponse(success=True, message="Camera started.")
    return JSONResponse(  # type: ignore[return-value]
        status_code=500,
        content=ApiResponse(
            success=False, message="Failed to start camera (see server logs)."
        ).model_dump(),
    )


@app.post("/stop-camera", response_model=ApiResponse)
async def stop_camera() -> ApiResponse:
    """Stop the worker thread and release the camera."""
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, CONTROLLER.stop)
    return ApiResponse(success=True, message="Camera stopped.")


@app.post("/calibrate", response_model=ApiResponse)
async def calibrate(cfg: CalibrationModel) -> ApiResponse:
    """Update calibration parameters while the system is running."""
    CONTROLLER.update_calibration(cfg.to_config())
    return ApiResponse(success=True, message="Calibration applied.")


@app.get("/status")
async def status() -> dict:
    """Return the full current state snapshot."""
    snap = STATE.snapshot()
    snap["running"] = CONTROLLER.is_running
    snap["clients"] = MANAGER.count
    return snap


@app.get("/health")
async def health() -> dict:
    """Liveness probe."""
    return {"status": "ok", "running": CONTROLLER.is_running, "dry_run": DRY_RUN}


@app.get("/video-feed")
async def video_feed() -> StreamingResponse:
    """MJPEG stream of annotated preview frames."""

    async def generate():
        boundary = b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"
        while True:
            jpeg = CONTROLLER.get_preview_jpeg()
            if jpeg is not None:
                yield boundary + jpeg + b"\r\n"
            await asyncio.sleep(0.04)  # ~25 fps preview cap

    return StreamingResponse(
        generate(), media_type="multipart/x-mixed-replace; boundary=frame"
    )


# --------------------------------------------------------------------------- #
# WebSocket endpoint
# --------------------------------------------------------------------------- #
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket) -> None:
    """Bi-directional WebSocket.

    The server pushes state snapshots via the broadcast loop. Clients may also
    send simple JSON commands: ``{"action": "start"|"stop"|"status"}``.
    """
    await MANAGER.connect(ws)
    try:
        # Send an immediate snapshot so the UI populates instantly.
        await ws.send_json(STATE.snapshot())
        while True:
            try:
                message = await ws.receive_json()
            except Exception:
                # Non-JSON or keepalive ping; ignore and continue.
                await asyncio.sleep(0.05)
                continue

            action = (message or {}).get("action")
            loop = asyncio.get_running_loop()
            if action == "start":
                await loop.run_in_executor(None, CONTROLLER.start)
            elif action == "stop":
                await loop.run_in_executor(None, CONTROLLER.stop)
            await ws.send_json(STATE.snapshot())
    except WebSocketDisconnect:
        await MANAGER.disconnect(ws)
    except Exception as exc:  # pragma: no cover
        logger.error("WebSocket error: %s", exc)
        await MANAGER.disconnect(ws)


# --------------------------------------------------------------------------- #
# Static frontend (for packaged desktop build)
# --------------------------------------------------------------------------- #
def _mount_frontend() -> None:
    """Serve the built React app if ``frontend/dist`` exists.

    When frozen by PyInstaller the assets live next to the executable inside
    ``sys._MEIPASS``; otherwise we look relative to this file.
    """
    candidates = []
    if getattr(sys, "frozen", False):
        candidates.append(os.path.join(getattr(sys, "_MEIPASS", ""), "frontend_dist"))
    candidates.append(
        os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
    )
    for path in candidates:
        if path and os.path.isdir(path):
            app.mount("/", StaticFiles(directory=path, html=True), name="frontend")
            logger.info("Serving frontend from %s", path)
            return
    logger.info("No built frontend found; running API-only.")


_mount_frontend()


# --------------------------------------------------------------------------- #
# Entrypoint (used by the packaged desktop app)
# --------------------------------------------------------------------------- #
def main() -> None:
    import uvicorn

    parser = argparse.ArgumentParser(description="AI Virtual Mouse server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true", help="Do not open a browser")
    args = parser.parse_args()

    url = f"http://{args.host}:{args.port}"
    if not args.no_browser:
        # Open the dashboard shortly after the server comes up.
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()

    logger.info("Starting server at %s", url)
    logger.info("AI Virtual Mouse System Initialized successfully - Developed by Mohanapriya Kumar and Priyanka Lingesan")
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
