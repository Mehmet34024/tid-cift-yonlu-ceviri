// MediaPipe WASM dosyalarını public/wasm'a kopyalar (internetsiz çalışma; CDN kullanılmaz).
import { cpSync, mkdirSync } from "node:fs";
mkdirSync("public/wasm", { recursive: true });
cpSync("node_modules/@mediapipe/tasks-vision/wasm", "public/wasm", { recursive: true });
console.log("wasm -> public/wasm");
