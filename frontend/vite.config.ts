import { fileURLToPath, URL } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react-swc";
import { loadEnv } from "vite";
import { defineConfig } from "vitest/config";

const API_PADRAO = "http://localhost:8000";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "PORTAL_");
  const proxy = {
    "/api": {
      target: env.PORTAL_API_URL || API_PADRAO,
      changeOrigin: true,
    },
  };

  return {
    base: "/",
    server: { port: 5173, proxy },
    preview: { port: 4173, proxy },
    resolve: {
      alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
    },
    plugins: [tailwindcss(), react()],
    test: {
      environment: "jsdom",
      setupFiles: ["./src/test/setup.ts"],
      restoreMocks: true,
      css: false,
    },
  };
});
