import React from "react";

// FPS gauge with a colour-coded bar (green = smooth, amber = ok, red = slow).
export default function FpsDisplay({ fps = 0 }) {
  const clamped = Math.max(0, Math.min(60, fps));
  const pct = (clamped / 60) * 100;
  const color =
    fps >= 24 ? "bg-emerald-400" : fps >= 12 ? "bg-amber-400" : "bg-rose-400";

  return (
    <div className="rounded-2xl bg-slate-800/40 p-4 ring-1 ring-slate-700/50 backdrop-blur">
      <div className="flex items-baseline justify-between">
        <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
          Frames / second
        </p>
        <p className="text-2xl font-semibold text-white">{fps.toFixed(1)}</p>
      </div>
      <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-slate-700/60">
        <div
          className={`h-full rounded-full transition-all duration-300 ${color}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
