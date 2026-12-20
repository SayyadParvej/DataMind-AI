import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
  ],

  // Browser compatibility for dependencies
  // that reference the Node.js global variable.
  define: {
    global: "globalThis",
  },
});