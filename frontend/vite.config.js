import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  // usePolling lets hot reload work for files mounted into Docker on Windows/macOS
  server: { host: true, port: 3000, watch: { usePolling: true } },
});
