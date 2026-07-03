import React from "react";

const RIGHT_GESTURES = [
  { icon: "👆", name: "Move Mouse", how: "Point with your right index finger.", keys: ["Move"] },
  { icon: "👌", name: "Left Click", how: "Pinch right thumb and right index finger.", keys: ["Left Click"] },
  { icon: "🤏", name: "Right Click", how: "Touch Index finger + Middle finger tips together.", keys: ["Right Click"] },
  { icon: "✌️", name: "Double Click", how: "Two quick index pinches.", keys: ["Double Click"] },
  { icon: "🖐️", name: "Drag & Drop", how: "Hold the index pinch and move.", keys: ["Drag"] },
  { icon: "↕️", name: "Scroll", how: "4 fingers extended pointing up/down.", keys: ["Scroll Up", "Scroll Down"] },
  { icon: "📸", name: "Screenshot", how: "Three fingers up (index/mid/ring).", keys: ["Screenshot"] },
];

const LEFT_GESTURES = [
  { icon: "👐", name: "Zoom In", how: "Left hand fully open (all 5 fingers extended wide apart). Triggers 'ctrl' + '+'.", keys: ["Zoom In"] },
  { icon: "✊", name: "Zoom Out", how: "Left hand forms a closed fist. Triggers 'ctrl' + '-'.", keys: ["Zoom Out"] },
  { icon: "👍", name: "Volume Up", how: "Left hand \"Thumbs Up\" gesture. Triggers volume up.", keys: ["Volume Up"] },
  { icon: "👎", name: "Volume Down", how: "Left hand \"Thumbs Down\" gesture. Triggers volume down.", keys: ["Volume Down"] },
];

export default function GestureLegend({ activeGesture }) {
  const renderList = (gestures) => (
    <ul className="grid grid-cols-1 gap-2 sm:grid-cols-2">
      {gestures.map((g) => {
        const active = activeGesture && g.keys.includes(activeGesture);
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
  );

  return (
    <div className="rounded-2xl bg-slate-800/40 p-4 ring-1 ring-slate-700/50 backdrop-blur">
      <div className="mb-6">
        <p className="mb-3 text-xs font-medium uppercase tracking-wider text-slate-400">
          RIGHT HAND CONTROLS
        </p>
        {renderList(RIGHT_GESTURES)}
      </div>
      <div>
        <p className="mb-3 text-xs font-medium uppercase tracking-wider text-slate-400">
          LEFT HAND CONTROLS
        </p>
        {renderList(LEFT_GESTURES)}
      </div>
    </div>
  );
}
