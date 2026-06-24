// vite.config.js
import { defineConfig } from "file:///sessions/adoring-funny-bohr/mnt/outputs/AI-Virtual-Mouse/frontend/node_modules/vite/dist/node/index.js";
import react from "file:///sessions/adoring-funny-bohr/mnt/outputs/AI-Virtual-Mouse/frontend/node_modules/@vitejs/plugin-react/dist/index.js";
var vite_config_default = defineConfig({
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
        ws: true
      }
    }
  },
  build: {
    outDir: "dist",
    emptyOutDir: true
  }
});
export {
  vite_config_default as default
};
//# sourceMappingURL=data:application/json;base64,ewogICJ2ZXJzaW9uIjogMywKICAic291cmNlcyI6IFsidml0ZS5jb25maWcuanMiXSwKICAic291cmNlc0NvbnRlbnQiOiBbImNvbnN0IF9fdml0ZV9pbmplY3RlZF9vcmlnaW5hbF9kaXJuYW1lID0gXCIvc2Vzc2lvbnMvYWRvcmluZy1mdW5ueS1ib2hyL21udC9vdXRwdXRzL0FJLVZpcnR1YWwtTW91c2UvZnJvbnRlbmRcIjtjb25zdCBfX3ZpdGVfaW5qZWN0ZWRfb3JpZ2luYWxfZmlsZW5hbWUgPSBcIi9zZXNzaW9ucy9hZG9yaW5nLWZ1bm55LWJvaHIvbW50L291dHB1dHMvQUktVmlydHVhbC1Nb3VzZS9mcm9udGVuZC92aXRlLmNvbmZpZy5qc1wiO2NvbnN0IF9fdml0ZV9pbmplY3RlZF9vcmlnaW5hbF9pbXBvcnRfbWV0YV91cmwgPSBcImZpbGU6Ly8vc2Vzc2lvbnMvYWRvcmluZy1mdW5ueS1ib2hyL21udC9vdXRwdXRzL0FJLVZpcnR1YWwtTW91c2UvZnJvbnRlbmQvdml0ZS5jb25maWcuanNcIjtpbXBvcnQgeyBkZWZpbmVDb25maWcgfSBmcm9tIFwidml0ZVwiO1xuaW1wb3J0IHJlYWN0IGZyb20gXCJAdml0ZWpzL3BsdWdpbi1yZWFjdFwiO1xuXG4vLyBUaGUgZGFzaGJvYXJkIHRhbGtzIHRvIHRoZSBGYXN0QVBJIGJhY2tlbmQgb24gcG9ydCA4MDAwLiBEdXJpbmcgYHZpdGUgZGV2YFxuLy8gd2UgcHJveHkgQVBJICsgV2ViU29ja2V0IGNhbGxzIHNvIHRoZSBmcm9udGVuZCBjYW4gdXNlIHJlbGF0aXZlIFVSTHMgYW5kXG4vLyBhdm9pZCBDT1JTIGlzc3Vlcy4gSW4gdGhlIHBhY2thZ2VkIGJ1aWxkIHRoZSBiYWNrZW5kIHNlcnZlcyBgZGlzdC9gIGRpcmVjdGx5LlxuZXhwb3J0IGRlZmF1bHQgZGVmaW5lQ29uZmlnKHtcbiAgcGx1Z2luczogW3JlYWN0KCldLFxuICBzZXJ2ZXI6IHtcbiAgICBwb3J0OiA1MTczLFxuICAgIHByb3h5OiB7XG4gICAgICBcIi9zdGFydC1jYW1lcmFcIjogXCJodHRwOi8vMTI3LjAuMC4xOjgwMDBcIixcbiAgICAgIFwiL3N0b3AtY2FtZXJhXCI6IFwiaHR0cDovLzEyNy4wLjAuMTo4MDAwXCIsXG4gICAgICBcIi9jYWxpYnJhdGVcIjogXCJodHRwOi8vMTI3LjAuMC4xOjgwMDBcIixcbiAgICAgIFwiL3N0YXR1c1wiOiBcImh0dHA6Ly8xMjcuMC4wLjE6ODAwMFwiLFxuICAgICAgXCIvaGVhbHRoXCI6IFwiaHR0cDovLzEyNy4wLjAuMTo4MDAwXCIsXG4gICAgICBcIi92aWRlby1mZWVkXCI6IFwiaHR0cDovLzEyNy4wLjAuMTo4MDAwXCIsXG4gICAgICBcIi93c1wiOiB7XG4gICAgICAgIHRhcmdldDogXCJ3czovLzEyNy4wLjAuMTo4MDAwXCIsXG4gICAgICAgIHdzOiB0cnVlLFxuICAgICAgfSxcbiAgICB9LFxuICB9LFxuICBidWlsZDoge1xuICAgIG91dERpcjogXCJkaXN0XCIsXG4gICAgZW1wdHlPdXREaXI6IHRydWUsXG4gIH0sXG59KTtcbiJdLAogICJtYXBwaW5ncyI6ICI7QUFBd1gsU0FBUyxvQkFBb0I7QUFDclosT0FBTyxXQUFXO0FBS2xCLElBQU8sc0JBQVEsYUFBYTtBQUFBLEVBQzFCLFNBQVMsQ0FBQyxNQUFNLENBQUM7QUFBQSxFQUNqQixRQUFRO0FBQUEsSUFDTixNQUFNO0FBQUEsSUFDTixPQUFPO0FBQUEsTUFDTCxpQkFBaUI7QUFBQSxNQUNqQixnQkFBZ0I7QUFBQSxNQUNoQixjQUFjO0FBQUEsTUFDZCxXQUFXO0FBQUEsTUFDWCxXQUFXO0FBQUEsTUFDWCxlQUFlO0FBQUEsTUFDZixPQUFPO0FBQUEsUUFDTCxRQUFRO0FBQUEsUUFDUixJQUFJO0FBQUEsTUFDTjtBQUFBLElBQ0Y7QUFBQSxFQUNGO0FBQUEsRUFDQSxPQUFPO0FBQUEsSUFDTCxRQUFRO0FBQUEsSUFDUixhQUFhO0FBQUEsRUFDZjtBQUNGLENBQUM7IiwKICAibmFtZXMiOiBbXQp9Cg==
