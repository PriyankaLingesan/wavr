import React from "react";

// Top banner showing the app title and live WebSocket connection state.
export default function Header({ connected }) {
  return (
    <header className="flex items-center justify-between">
      <div className="flex items-center gap-3">
        <div className="grid h-11 w-11 place-items-center rounded-2xl bg-brand-600/20 ring-1 ring-brand-500/40">
          <span className="text-2xl">🖐️</span>
        </div>
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-white">
            AI Virtual Mouse Gesture Control System
          </h1>
          <p className="text-sm text-slate-400">Developed by: Mohanapriya Kumar and Priyanka Lingesan</p>
        </div>
      </div>

      <div
        className={`flex items-center gap-2 rounded-full px-3 py-1.5 text-sm font-medium ring-1 ${
          connected
            ? "bg-emerald-500/10 text-emerald-300 ring-emerald-500/30"
            : "bg-rose-500/10 text-rose-300 ring-rose-500/30"
        }`}
      >
        <span
          className={`h-2.5 w-2.5 rounded-full ${
            connected ? "bg-emerald-400 animate-pulseGlow" : "bg-rose-400"
          }`}
        />
        {connected ? "Connected" : "Disconnected"}
      </div>
    </header>
  );
}
