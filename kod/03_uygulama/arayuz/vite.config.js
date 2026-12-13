import { defineConfig } from "vite";
import { resolve } from "node:path";

// Geliştirme: vite (5173) -> /api ve /modeller FastAPI'ye (8000). Dağıtım: FastAPI dist/'i kendisi sunar (tek port).
export default defineConfig({
  server: { proxy: { "/api": "http://127.0.0.1:8000", "/modeller": "http://127.0.0.1:8000" } },
  build: { rollupOptions: { input: { ana: resolve(import.meta.dirname, "index.html"), tutarlilik: resolve(import.meta.dirname, "tutarlilik.html") } } },
});
