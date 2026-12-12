/// <reference types="vitest/config" />
import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  const envDir = "..";
  const keys = ["FRONTEND_URL", "VITE_API_URL"];
  const env = { ...loadEnv("example", envDir, keys), ...loadEnv(mode, envDir, keys) };
  const url = new URL(env.FRONTEND_URL);
  if (url.protocol !== "http:" || !url.port || url.pathname !== "/" || url.search || url.hash || url.username) {
    throw new Error("FRONTEND_URL must be http://host:port");
  }
  const server = { host: url.hostname, port: Number(url.port), strictPort: true };
  return {
    envDir,
    define: { "import.meta.env.VITE_API_URL": JSON.stringify(env.VITE_API_URL) },
    server,
    preview: server,
    plugins: [react()],
    test: { environment: "node", include: ["src/**/*.test.ts"] },
  };
});
