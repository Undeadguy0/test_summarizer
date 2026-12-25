import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

// В dev-режиме запросы /api проксируются на локальный uvicorn (порт 8000),
// поэтому фронтенд обращается к /api/summarize и локально, и на Vercel.
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});
