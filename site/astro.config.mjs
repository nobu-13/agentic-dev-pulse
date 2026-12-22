import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "astro/config";
import { build as esbuild } from "esbuild";

// Deployment settings come from the environment so GitHub Pages can use a repository sub-path.
//   ADP_SITE_URL  origin, default http://localhost:4321 (a build without it writes no canonical or hreflang links and marks every page noindex; the official deploy sets it)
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
// Google Analytics client script. Written next to the pages only for the official publication build with a valid
// measurement ID (the same condition as lib/analytics.ts decideAnalytics, before the data checks, which refuse the build
// itself when the data is not published). Every other build gets no analytics file at all.
const analyticsAsset = {
  name: "adp-analytics-asset",
  hooks: {
    "astro:build:done": async ({ dir }) => {
      // Suspension (src/config/analytics-suspension.json, the same file lib/analytics.ts reads): fail closed on anything but false.
      const suspension = JSON.parse(fs.readFileSync(new URL("./src/config/analytics-suspension.json", import.meta.url), "utf8"));
      const eligible =
        (suspension.suspended === false || (process.env.ADP_ANALYTICS_TEST_UNSUSPEND === "1" && process.env.ADP_ANALYTICS_TEST_BUILD === "1" && !!process.env.ADP_OUT_DIR)  /* test builds only, see lib/analytics.ts */) &&
        /^G-[A-Z0-9]{6,12}$/.test((process.env.PUBLIC_GA_MEASUREMENT_ID || "").trim()) &&
        process.env.ADP_REQUIRE_PUBLISHED === "1" &&
        process.env.ADP_PREVIEW_DEPLOY !== "1";
      if (!eligible) return;
      await esbuild({
        entryPoints: [fileURLToPath(new URL("./src/scripts/analytics-client.ts", import.meta.url))],
        outfile: path.join(fileURLToPath(dir), "adp-analytics.js"),
        bundle: true,
        minify: true,
        format: "iife",
        target: "es2019",
        legalComments: "none",
      });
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
  integrations: [previewRobots, analyticsAsset],
  devToolbar: { enabled: false },
});
