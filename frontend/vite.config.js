import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In dev, forward API calls to the FastAPI server so the browser only talks to one address (no CORS setup needed).
// Running locally the API is on localhost:8000. In Docker Compose it is the "api" service, set via VITE_PROXY_TARGET.
const target = process.env.VITE_PROXY_TARGET || "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 3000,
    // usePolling lets hot reload work for files mounted into Docker on Windows/macOS
    watch: { usePolling: true },
    proxy: { "/predict": target, "/health": target, "/assess": target },
  },
});
