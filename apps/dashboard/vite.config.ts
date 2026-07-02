import path from "path";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: { "@": path.resolve(__dirname, "./src") },
  },
  server: {
    host: "0.0.0.0",
    port: 5173,
    proxy: {
      "/api": {
        // In Docker use API_PROXY_TARGET=http://api:8000; local dev defaults to localhost.
        target: process.env.API_PROXY_TARGET || "http://localhost:8000",
        changeOrigin: true,
        timeout: 120_000,
        proxyTimeout: 120_000,
      },
      "/health": {
        target: process.env.API_PROXY_TARGET || "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
