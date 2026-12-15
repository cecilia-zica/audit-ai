import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The panel is served from the same origin as the API through this proxy, so the
// backend needs no CORS configuration and document images load without a second host.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": { target: "http://localhost:8000", changeOrigin: true, rewrite: (p) => p.replace(/^\/api/, "") },
    },
  },
});
