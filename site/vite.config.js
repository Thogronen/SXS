import { defineConfig } from "vite";

export default defineConfig({
  base: "./",                                  // the built files work from any folder on any static host
  server: { fs: { allow: [".."] } },           // the pages and engine live beside this folder (web, engine)
  worker: { format: "es" },
});
