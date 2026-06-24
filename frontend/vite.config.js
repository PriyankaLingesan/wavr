import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The dashboard talks to the FastAPI backend on port 8000. During `vite dev`
// we proxy API + WebSocket calls so the frontend can use relative URLs and
// avoid CORS issues. In the packaged build the backend serves `dist/` directly.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/start-camera": "http://127.0.0.1:8000",
      "/stop-camera": "http://127.0.0.1:8000",
      "/calibrate": "http://127.0.0.1:8000",
      "/status": "http://127.0.0.1:8000",
      "/health": "http://127.0.0.1:8000",
      "/video-feed": "http://127.0.0.1:8000",
      "/ws": {
        target: "ws://127.0.0.1:8000",
        ws: true,
      },
    },
  },
  build: {
    outDir: "dist",
    emptyOutDir: true,
  },
});
