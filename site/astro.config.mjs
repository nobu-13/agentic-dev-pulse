import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "astro/config";

// Deployment settings come from the environment so GitHub Pages can use a repository sub-path.
//   ADP_SITE_URL  origin, default http://localhost:4321
//   ADP_BASE      base path, default "/" (GitHub Pages project site: "/agentic-dev-pulse/")
//   ADP_OUT_DIR   output directory, default "dist"
// Preview deployment only (ADP_PREVIEW_DEPLOY=1): writes a Disallow-all robots.txt. The official build writes nothing.
const previewRobots = {
  name: "adp-preview-robots",
  hooks: {
    "astro:build:done": ({ dir }) => {
      if (process.env.ADP_PREVIEW_DEPLOY !== "1") return;
      const text = "# SYNTHETIC preview. This file is a request to crawlers, not access control.\nUser-agent: *\nDisallow: /\n";
      fs.writeFileSync(path.join(fileURLToPath(dir), "robots.txt"), text);
    },
  },
};
const base = process.env.ADP_BASE || "/";
export default defineConfig({
  site: process.env.ADP_SITE_URL || "http://localhost:4321",
  base,
  outDir: process.env.ADP_OUT_DIR || "dist",
  output: "static",
  trailingSlash: "always",
  build: { format: "directory" },
  integrations: [previewRobots],
  devToolbar: { enabled: false },
});
