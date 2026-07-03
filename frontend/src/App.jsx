import React, { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "./api/client.js";
import { useWebSocket } from "./hooks/useWebSocket.js";
import Header from "./components/Header.jsx";
import StatusCard from "./components/StatusCard.jsx";
import FpsDisplay from "./components/FpsDisplay.jsx";
import ActiveGesture from "./components/ActiveGesture.jsx";
import Controls from "./components/Controls.jsx";
import CalibrationPanel from "./components/CalibrationPanel.jsx";
import GestureLegend from "./components/GestureLegend.jsx";
import CameraPreview from "./components/CameraPreview.jsx";

export default function App() {
  const { connected, state, send } = useWebSocket();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [streamKey, setStreamKey] = useState(0);

  // Derived view-model from the latest WebSocket snapshot.
  const view = useMemo(
    () => ({
      cameraActive: state?.camera_active ?? false,
      tracking: state?.tracking ?? false,
      handDetected: state?.hand_detected ?? false,
      gesture: state?.active_gesture ?? "None",
      fps: state?.fps ?? 0,
      calibration: state?.calibration,
    }),
    [state]
  );

  // Re-mount the preview stream whenever the camera transitions to active.
  useEffect(() => {
    if (view.cameraActive) setStreamKey((k) => k + 1);
  }, [view.cameraActive]);

  const withBusy = useCallback(async (fn) => {
    setBusy(true);
    setError(null);
    try {
      await fn();
    } catch (e) {
      setError(e.message || "Request failed");
    } finally {
      setBusy(false);
    }
  }, []);

  const handleStart = () =>
    withBusy(async () => {
      await api.startCamera();
      send({ action: "status" });
    });

  const handleStop = () =>
    withBusy(async () => {
      await api.stopCamera();
      send({ action: "status" });
    });

  const handleCalibrate = (config) =>
    withBusy(async () => {
      await api.calibrate(config);
    });

  return (
    <div className="mx-auto min-h-full max-w-6xl px-4 py-6 sm:px-6">
      <Header connected={connected} />

      {error && (
        <div className="mt-4 rounded-xl bg-rose-500/10 px-4 py-3 text-sm text-rose-200 ring-1 ring-rose-500/30">
          {error}
        </div>
      )}

      {/* Metric cards */}
      <section className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <StatusCard
          label="Camera"
          value={view.cameraActive ? "On" : "Off"}
          active={view.cameraActive}
          accent="emerald"
          icon="📷"
        />
        <StatusCard
          label="Tracking"
          value={view.tracking ? "Active" : "Idle"}
          active={view.tracking}
          accent="brand"
          icon="🎯"
        />
        <StatusCard
          label="Hand"
          value={view.handDetected ? "Detected" : "—"}
          active={view.handDetected}
          accent="amber"
          icon="🖐️"
        />
        <FpsDisplay fps={view.fps} />
      </section>

      {/* Main grid */}
      <section className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <ActiveGesture gesture={view.gesture} handDetected={view.handDetected} />
          <CameraPreview cameraActive={view.cameraActive} streamKey={streamKey} />
          <GestureLegend activeGesture={view.gesture} />
        </div>

        <div className="space-y-4">
          <Controls
            cameraActive={view.cameraActive}
            busy={busy}
            onStart={handleStart}
            onStop={handleStop}
          />
          <CalibrationPanel
            initial={view.calibration}
            busy={busy}
            onApply={handleCalibrate}
          />
        </div>
      </section>

      <footer className="mt-8 pb-4 text-center text-xs text-slate-500">
        Developed by: Mohanapriya Kumar and Priyanka Lingesan | AI Virtual Mouse &amp; Gesture Control System · OpenCV · MediaPipe · FastAPI · React
      </footer>
    </div>
  );
}
