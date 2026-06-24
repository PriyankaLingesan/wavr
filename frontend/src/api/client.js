// client.js
// Lightweight REST client for the FastAPI backend. All paths are relative so
// they work both behind the Vite dev proxy and when served by the packaged
// backend.

async function request(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`${res.status} ${res.statusText} ${text}`.trim());
  }
  const contentType = res.headers.get("content-type") || "";
  return contentType.includes("application/json") ? res.json() : res.text();
}

export const api = {
  startCamera: () => request("/start-camera", { method: "POST" }),
  stopCamera: () => request("/stop-camera", { method: "POST" }),
  getStatus: () => request("/status", { method: "GET" }),
  getHealth: () => request("/health", { method: "GET" }),
  calibrate: (config) =>
    request("/calibrate", {
      method: "POST",
      body: JSON.stringify(config),
    }),
};

// Build the WebSocket URL relative to the current page so it works in dev
// (proxied) and in the packaged app.
export function buildWsUrl() {
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${window.location.host}/ws`;
}
