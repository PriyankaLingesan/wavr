import React from "react";

// Start / Stop control buttons. Disabled appropriately based on camera state
// and a busy flag while a request is in flight.
export default function Controls({ cameraActive, busy, onStart, onStop }) {
  return (
    <div className="rounded-2xl bg-slate-800/40 p-4 ring-1 ring-slate-700/50 backdrop-blur">
      <p className="mb-3 text-xs font-medium uppercase tracking-wider text-slate-400">
        Camera Controls
      </p>
      <div className="grid grid-cols-2 gap-3">
        <button
          onClick={onStart}
          disabled={cameraActive || busy}
          className="flex items-center justify-center gap-2 rounded-xl bg-emerald-500 px-4 py-3 font-semibold text-white transition hover:bg-emerald-400 disabled:cursor-not-allowed disabled:bg-slate-700 disabled:text-slate-400"
        >
          ▶ Start
        </button>
        <button
          onClick={onStop}
          disabled={!cameraActive || busy}
          className="flex items-center justify-center gap-2 rounded-xl bg-rose-500 px-4 py-3 font-semibold text-white transition hover:bg-rose-400 disabled:cursor-not-allowed disabled:bg-slate-700 disabled:text-slate-400"
        >
          ■ Stop
        </button>
      </div>
    </div>
  );
}
