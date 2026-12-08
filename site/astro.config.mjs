import { defineConfig } from "astro/config";

// Deployment settings come from the environment so GitHub Pages can use a repository sub-path.
//   ADP_SITE_URL  origin, default http://localhost:4321
//   ADP_BASE      base path, default "/" (GitHub Pages project site: "/agentic-dev-pulse/")
//   ADP_OUT_DIR   output directory, default "dist"
const base = process.env.ADP_BASE || "/";
export default defineConfig({
  site: process.env.ADP_SITE_URL || "http://localhost:4321",
  base,
  outDir: process.env.ADP_OUT_DIR || "dist",
  output: "static",
  trailingSlash: "always",
  build: { format: "directory" },
  devToolbar: { enabled: false },
});
