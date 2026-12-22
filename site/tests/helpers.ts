import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

export const SITE_ROOT = path.resolve(__dirname, "..");
export const FIXTURES = path.join(__dirname, "fixtures");
export const SITE_URL = "https://example.test";

/** update ids of the published records whose package is "aidlc" (data/site-data/updates/*.json record.package), sorted. Records of other packages are not counted. */
export function aidlcIds(dataDir: string = path.resolve(SITE_ROOT, "..", "data", "site-data")): string[] {
  const dir = path.join(dataDir, "updates");
  return fs
    .readdirSync(dir)
    .filter((f) => f.endsWith(".json"))
    .filter((f) => JSON.parse(fs.readFileSync(path.join(dir, f), "utf8")).record?.package === "aidlc")
    .map((f) => f.slice(0, -".json".length))
    .sort();
}

export interface BuildResult {
  out: string;
  status: number | null;
  log: string;
}

/** Runs a real `astro build` into dist-test/<name> with the given data directory and base path. */
export async function build(name: string, opts: { data?: string; base: string; strict?: boolean; requirePublished?: boolean; env?: Record<string, string> }): Promise<BuildResult> {
  const out = path.join(SITE_ROOT, "dist-test", name);
  fs.rmSync(out, { recursive: true, force: true });
  const env: NodeJS.ProcessEnv = {
    ...process.env,
    ASTRO_TELEMETRY_DISABLED: "1",
    ADP_BASE: opts.base,
    ADP_SITE_URL: SITE_URL,
    ADP_OUT_DIR: out,
    // Second signal for the test-only unsuspend override (see astro.config.mjs); only set when the test run itself opts in.
    ...(process.env.ADP_ANALYTICS_TEST_UNSUSPEND === "1" ? { ADP_ANALYTICS_TEST_BUILD: "1" } : {}),
  };
  // Vitest exports BASE_URL, MODE and friends. Vite would read them as its own settings in the child build.
  for (const k of Object.keys(env)) if (/^(BASE_URL|MODE|DEV|PROD|SSR|NODE_ENV|VITEST.*|VITE_.*)$/.test(k)) delete env[k];
  delete env.ADP_STRICT;
  if (opts.data) env.ADP_SITE_DATA = opts.data;
  else delete env.ADP_SITE_DATA;
  if (opts.strict) env.ADP_STRICT = "1";
  delete env.ADP_REQUIRE_PUBLISHED;
  if (opts.requirePublished) env.ADP_REQUIRE_PUBLISHED = "1";
  delete env.ADP_PREVIEW_DEPLOY;
  // A real measurement ID in the shell must never reach a test build. Tests pass a fake one through opts.env.
  delete env.PUBLIC_GA_MEASUREMENT_ID;
  Object.assign(env, opts.env ?? {});
  // Async spawn keeps the worker event loop free so Vitest can answer its RPC calls during the build.
  return new Promise<BuildResult>((resolve, reject) => {
    const child = spawn(process.execPath, [path.join(SITE_ROOT, "node_modules/astro/astro.js"), "build"], {
      cwd: SITE_ROOT, env, stdio: ["ignore", "pipe", "pipe"],
    });
    let stdout = "";
    let stderr = "";
    child.stdout.setEncoding("utf8").on("data", (d: string) => { stdout += d; });
    child.stderr.setEncoding("utf8").on("data", (d: string) => { stderr += d; });
    child.on("error", reject);
    child.on("close", (status) => resolve({ out, status, log: stdout + stderr }));
  });
}

export function walk(dir: string): string[] {
  const res: string[] = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) res.push(...walk(p));
    else res.push(p);
  }
  return res;
}

export const htmlFiles = (out: string) => walk(out).filter((f) => f.endsWith(".html"));
export const read = (out: string, rel: string) => fs.readFileSync(path.join(out, rel), "utf8");

/** All href/src values in an HTML document. */
export function refs(html: string): string[] {
  const res: string[] = [];
  const re = /\s(?:href|src)="([^"]*)"/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(html))) res.push(m[1]);
  return res;
}

/** Internal reference, as a path starting with "/", or null for external, mailto and fragment-only ones. */
export function internalPath(ref: string): string | null {
  if (ref.startsWith(SITE_URL)) return ref.slice(SITE_URL.length) || "/";
  if (/^[a-z][a-z0-9+.-]*:/i.test(ref) || ref.startsWith("//")) return null;
  if (ref.startsWith("#") || ref === "") return null;
  return ref;
}

export function resolveFile(out: string, base: string, p: string): string | null {
  const clean = p.split("#")[0].split("?")[0];
  const b = base.replace(/\/+$/, "");
  if (b && !(clean === b || clean.startsWith(b + "/"))) return null;
  let rel = clean.slice(b.length).replace(/^\/+/, "");
  if (rel === "" || rel.endsWith("/")) rel += "index.html";
  const file = path.join(out, rel);
  return fs.existsSync(file) ? file : null;
}

/**
 * Which optional filters the Latest Updates page must render for a data set: one with fewer than two real options cannot
 * narrow anything and is left out. Derived from the loaded data, not from a hard-coded list.
 */
export function expectedFilterIds(items: { package: string; source_type: string; state: string; primary_category: string | null; related_categories: string[] }[], products: string[]): string[] {
  const n = (values: string[]) => new Set(values.filter((v) => v !== "")).size;
  const ids = ["f-period"];
  if (n(items.map((i) => i.package)) >= 2) ids.push("f-package");
  if (n(products) >= 2) ids.push("f-product");
  if (n(items.map((i) => i.source_type)) >= 2) ids.push("f-type");
  if (n(items.flatMap((i) => [i.primary_category ?? "", ...i.related_categories])) >= 2) ids.push("f-category");
  if (n(items.map((i) => i.state)) >= 2) ids.push("f-state");
  return ids;
}
export const ALL_FILTER_IDS = ["f-package", "f-product", "f-type", "f-period", "f-category", "f-state"];
