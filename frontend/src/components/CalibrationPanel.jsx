import React, { useState } from "react";

const DEFAULTS = {
  frame_margin_x: 0.15,
  frame_margin_y: 0.15,
  smoothing: 5.0,
  pinch_threshold: 0.05,
  scroll_sensitivity: 1.0,
};

const FIELDS = [
  { key: "frame_margin_x", label: "Horizontal margin", min: 0, max: 0.45, step: 0.01 },
  { key: "frame_margin_y", label: "Vertical margin", min: 0, max: 0.45, step: 0.01 },
  { key: "smoothing", label: "Cursor smoothing", min: 1, max: 20, step: 0.5 },
  { key: "pinch_threshold", label: "Pinch sensitivity", min: 0.01, max: 0.3, step: 0.01 },
  { key: "scroll_sensitivity", label: "Scroll sensitivity", min: 0.1, max: 5, step: 0.1 },
];

// Slider panel for live calibration. Calls onApply(config) and onReset().
export default function CalibrationPanel({ initial, busy, onApply }) {
  const [config, setConfig] = useState({ ...DEFAULTS, ...(initial || {}) });
  const [saved, setSaved] = useState(false);

  const update = (key, value) => {
    setConfig((c) => ({ ...c, [key]: Number(value) }));
    setSaved(false);
  };

  const apply = async () => {
    await onApply(config);
    setSaved(true);
    setTimeout(() => setSaved(false), 1800);
  };

  const reset = async () => {
    setConfig(DEFAULTS);
    await onApply(DEFAULTS);
    setSaved(true);
    setTimeout(() => setSaved(false), 1800);
  };

  return (
    <div className="rounded-2xl bg-slate-800/40 p-4 ring-1 ring-slate-700/50 backdrop-blur">
      <div className="mb-3 flex items-center justify-between">
        <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
          Calibration
        </p>
        {saved && <span className="text-xs font-medium text-emerald-300">Saved ✓</span>}
      </div>

      <div className="space-y-3">
        {FIELDS.map((f) => (
          <div key={f.key}>
            <div className="flex items-center justify-between text-sm">
              <label className="text-slate-300">{f.label}</label>
              <span className="font-mono text-slate-400">
                {Number(config[f.key]).toFixed(2)}
              </span>
            </div>
            <input
              type="range"
              min={f.min}
              max={f.max}
              step={f.step}
              value={config[f.key]}
              onChange={(e) => update(f.key, e.target.value)}
              className="mt-1 w-full accent-brand-500"
            />
          </div>
        ))}
      </div>

      <div className="mt-4 grid grid-cols-2 gap-3">
        <button
          onClick={apply}
          disabled={busy}
          className="rounded-xl bg-brand-600 px-4 py-2.5 font-semibold text-white transition hover:bg-brand-500 disabled:bg-slate-700 disabled:text-slate-400"
        >
          Apply
        </button>
        <button
          onClick={reset}
          disabled={busy}
          className="rounded-xl bg-slate-700 px-4 py-2.5 font-semibold text-slate-200 transition hover:bg-slate-600 disabled:text-slate-400"
        >
          Reset
        </button>
      </div>
    </div>
  );
}
