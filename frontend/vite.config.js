import {cpSync} from "node:fs";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss(),{name:"vision",writeBundle(){cpSync("node_modules/@mediapipe/tasks-vision/wasm","dist/wasm",{recursive:true})}}],
});