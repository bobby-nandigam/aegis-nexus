import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Served at the repo-relative base so the static build can be hosted anywhere.
export default defineConfig({
  plugins: [react()],
  base: "./",
  build: { outDir: "dist", sourcemap: false },
});
