import React from "react";

// Generic metric card used for Camera state, Tracking state, etc.
export default function StatusCard({ label, value, active, accent = "brand", icon }) {
  const accents = {
    brand: "from-brand-600/20 to-brand-500/5 ring-brand-500/30 text-brand-200",
    emerald: "from-emerald-600/20 to-emerald-500/5 ring-emerald-500/30 text-emerald-200",
    amber: "from-amber-600/20 to-amber-500/5 ring-amber-500/30 text-amber-200",
    rose: "from-rose-600/20 to-rose-500/5 ring-rose-500/30 text-rose-200",
  };
  const tone = active ? accents[accent] : "from-slate-700/30 to-slate-700/5 ring-slate-600/40 text-slate-300";

  return (
    <div className={`rounded-2xl bg-gradient-to-br ${tone} p-4 ring-1 backdrop-blur`}>
      <div className="flex items-center justify-between">
        <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
          {label}
        </p>
        {icon ? <span className="text-lg">{icon}</span> : null}
      </div>
      <p className="mt-2 text-2xl font-semibold text-white">{value}</p>
    </div>
  );
}
