import React from "react";

// Shows the annotated MJPEG preview from /video-feed when the camera is on.
// The <img> src points at the streaming endpoint; a cache-busting key forces
// the browser to (re)connect the stream when the camera starts.
export default function CameraPreview({ cameraActive, streamKey }) {
  return (
    <div className="overflow-hidden rounded-3xl bg-black/40 ring-1 ring-slate-700/50">
      <div className="flex items-center justify-between border-b border-slate-700/50 px-4 py-2.5">
        <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
          Live Preview
        </p>
        <span
          className={`text-xs font-medium ${
            cameraActive ? "text-emerald-300" : "text-slate-500"
          }`}
        >
          {cameraActive ? "● LIVE" : "○ Offline"}
        </span>
      </div>
      <div className="grid aspect-video place-items-center bg-slate-950/60">
        {cameraActive ? (
          <img
            key={streamKey}
            src={`/video-feed?t=${streamKey}`}
            alt="Camera preview with hand landmarks"
            className="h-full w-full object-contain"
          />
        ) : (
          <div className="p-10 text-center">
            <p className="text-5xl">📷</p>
            <p className="mt-3 text-slate-400">
              Start the camera to see live hand tracking
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
