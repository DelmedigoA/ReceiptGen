import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import path from "node:path";
import { fileURLToPath } from "node:url";

const rootDir = path.dirname(fileURLToPath(import.meta.url));
const catalogApi = process.env.RECEIPTGEN_API_URL ?? "http://127.0.0.1:8765";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { proxy: { "/api": catalogApi } },
  preview: { proxy: { "/api": catalogApi } },
  resolve: {
    alias: { "@": path.join(rootDir, "src") },
  },
});
