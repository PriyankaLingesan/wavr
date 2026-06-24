import React from "react";

const GESTURES = [
  { icon: "👆", name: "Move Mouse", how: "Point with your index finger" },
  { icon: "👌", name: "Left Click", how: "Pinch thumb + index finger" },
  { icon: "🤏", name: "Right Click", how: "Pinch thumb + middle finger" },
  { icon: "✌️", name: "Double Click", how: "Two quick index pinches" },
  { icon: "🖐️", name: "Drag & Drop", how: "Hold the index pinch and move" },
  { icon: "↕️", name: "Scroll", how: "Index + middle fingers up/down" },
  { icon: "🔊", name: "Volume", how: "Index + pinky up, vary thumb gap" },
  { icon: "📸", name: "Screenshot", how: "Three fingers up (index/mid/ring)" },
];

// Reference legend mapping each supported gesture to how to perform it,
// highlighting the gesture that is currently active.
export default function GestureLegend({ activeGesture }) {
  return (
    <div className="rounded-2xl bg-slate-800/40 p-4 ring-1 ring-slate-700/50 backdrop-blur">
      <p className="mb-3 text-xs font-medium uppercase tracking-wider text-slate-400">
        Gesture Legend
      </p>
      <ul className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        {GESTURES.map((g) => {
          const active =
            activeGesture &&
            (activeGesture === g.name ||
              activeGesture.replace(/ (Up|Down)$/, "") === g.name ||
              (g.name === "Scroll" && activeGesture.startsWith("Scroll")) ||
              (g.name === "Volume" && activeGesture === "Volume Control") ||
              (g.name === "Move Mouse" && activeGesture === "Move") ||
              (g.name === "Drag & Drop" && activeGesture === "Drag"));
          return (
            <li
              key={g.name}
              className={`flex items-start gap-3 rounded-xl p-2.5 ring-1 transition ${
                active
                  ? "bg-brand-500/15 ring-brand-400/40"
                  : "bg-slate-900/30 ring-slate-700/40"
              }`}
            >
              <span className="text-xl leading-none">{g.icon}</span>
              <div>
                <p className="text-sm font-semibold text-white">{g.name}</p>
                <p className="text-xs text-slate-400">{g.how}</p>
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
