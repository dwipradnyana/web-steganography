import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [vue()],
  // During development, Flask runs next to Vite.
  server: { proxy: { "/api": "http://127.0.0.1:5000" } },
});
