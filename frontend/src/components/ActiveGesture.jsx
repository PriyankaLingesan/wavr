import React from "react";

const GESTURE_ICONS = {
  None: "✋",
  Move: "👆",
  "Left Click": "👌",
  "Right Click": "🤏",
  "Double Click": "✌️",
  Drag: "🖐️",
  "Scroll Up": "⬆️",
  "Scroll Down": "⬇️",
  "Volume Control": "🔊",
  Screenshot: "📸",
};

// Large hero card highlighting the gesture currently recognised.
export default function ActiveGesture({ gesture = "None", handDetected = false }) {
  const icon = GESTURE_ICONS[gesture] || "✋";
  const isActive = gesture && gesture !== "None";

  return (
    <div className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-brand-700/30 to-slate-900/40 p-6 ring-1 ring-brand-500/30 backdrop-blur">
      <p className="text-xs font-medium uppercase tracking-wider text-brand-200/80">
        Active Gesture
      </p>
      <div className="mt-3 flex items-center gap-4">
        <div
          className={`grid h-20 w-20 place-items-center rounded-2xl text-5xl ring-1 transition ${
            isActive
              ? "bg-brand-500/20 ring-brand-400/40"
              : "bg-slate-700/30 ring-slate-600/40"
          }`}
        >
          {icon}
        </div>
        <div>
          <p className="text-3xl font-bold text-white">{gesture}</p>
          <p
            className={`mt-1 text-sm font-medium ${
              handDetected ? "text-emerald-300" : "text-slate-400"
            }`}
          >
            {handDetected ? "Hand detected" : "No hand in frame"}
          </p>
        </div>
      </div>
    </div>
  );
}
