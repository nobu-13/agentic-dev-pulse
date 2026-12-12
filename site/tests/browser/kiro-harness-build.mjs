// Generates a self-contained browser harness for the scoped product view page (WP7.1-F). The output is ONE JavaScript file
// holding a single `async (page) => {...}` function expression, for a remote Playwright runner that cannot reach local ports
// or file:// URLs (MCP browser_run_code_unsafe). Built HTML, CSS and JS are embedded as base64 (deduplicated); fonts are not
// embedded (requests for them get a same-origin 404 and the system font is used). Each named dist is served on its own
// fake origin https://<name>.adp-preview.invalid/ through page.route; every other request is aborted and recorded.
//
// Usage (from site/):
//   node tests/browser/kiro-harness-build.mjs acceptance --out <file.js> ready=dist-test/wp71-ready empty=dist-test/wp71-empty ...
//       -> async (page) => {...} returning {summary, checks:[{name,ok,detail}], attempted_external:[...], ...}
//   node tests/browser/kiro-harness-build.mjs navigate --out <file.js> --page ja/kiro/ --width 375 [--height 812] [--nojs] ready=dist-test/wp71-ready
//       -> installs the routes, sets the viewport and opens the page (for a separate screenshot step); returns {url,status,...}
// Options: --base /agentic-dev-pulse/ (the ADP_BASE the dists were built with), --max-bytes 2000000.
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { decodeB64Utf8, makeRouter, navigateOnly, resolveRequest, runAcceptance, installRoutes } from "./kiro-acceptance.playwright.mjs";

export const HARNESS_HOST = "adp-preview.invalid";
export const PAGES = [["kiro/", "en", "ja/kiro/", "ja"], ["ja/kiro/", "ja", "kiro/", "en"]];
const TYPES = { ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".json": "application/json", ".svg": "image/svg+xml", ".txt": "text/plain; charset=utf-8" };
const ASSET_EXT = /\.(css|js|svg)$/;

const decodeEntities = (s) => s.replace(/&(#x[0-9a-f]+|#\d+|amp|lt|gt|quot|apos);/gi, (_, e) => {
  const k = e.toLowerCase();
  if (k[0] === "#") return String.fromCodePoint(k[1] === "x" ? parseInt(k.slice(2), 16) : parseInt(k.slice(1), 10));
  return { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'" }[k];
});
/** Visible text of an HTML fragment, whitespace-normalised. */
export const textOf = (html) => decodeEntities(html.replace(/<[^>]*>/g, "")).replace(/\s+/g, " ").trim();
const first = (re, s) => { const m = re.exec(s); return m ? m[1] : null; };

/** What the harness expects on one built page, read from the built HTML (so the browser checks that the DOM agrees). */
export function expectations(html, [rel, lang, counterpart, counterpartLang]) {
  const h = html.replace(/ data-astro-cid-[a-z0-9]+/g, "");
  const main = first(/<main\b[^>]*>([\s\S]*)<\/main>/, h) ?? "";
  const state = /data-pv="empty"/.test(main) ? "empty" : /data-pv="error"/.test(main) ? "error" : "ready";
  const divisions = [...main.matchAll(/<button\b[^>]*data-division="([^"]+)"/g)].map((m) => m[1]).filter((d) => d !== "all");
  const status = Object.fromEntries([...main.matchAll(/data-product="([^"]+)" data-status="([^"]+)"/g)].map((m) => [m[1], m[2]]));
  const itemsIn = {};
  for (const m of main.matchAll(/<article\b[^>]*data-pv-item[^>]*data-division="([^"]+)"/g)) itemsIn[m[1]] = (itemsIn[m[1]] ?? 0) + 1;
  const noteFor = Object.fromEntries([...main.matchAll(/<p data-pv-filter-note="([^"]+)"[^>]*>([\s\S]*?)<\/p>/g)].map((m) => [m[1], textOf(m[2])]));
  const without = divisions.filter((d) => !itemsIn[d]);
  const pick = ["UNKNOWN", "NOT_COVERED", "UNSUPPORTED_DECLARED"].map((s) => without.find((d) => status[d] === s)).find(Boolean) ?? without[0] ?? null;
  return {
    path: rel, lang, counterpart, counterpartLang, state,
    h1: textOf(first(/<h1\b[^>]*>([\s\S]*?)<\/h1>/, h) ?? ""),
    emptyH: textOf(first(/data-pv="empty"[\s\S]*?<h2\b[^>]*>([\s\S]*?)<\/h2>/, main) ?? ""),
    emptyBodyStart: textOf(first(/data-pv="empty"[\s\S]*?<\/h2>\s*<p\b[^>]*>([\s\S]*?)<\/p>/, main) ?? "").slice(0, 24),
    notComplete: textOf(first(/<p\b[^>]*data-pv="not-complete"[^>]*>([\s\S]*?)<\/p>/, main) ?? ""),
    unsupported: (main.match(/data-scope-unsupported=/g) ?? []).length,
    items: (main.match(/<article\b[^>]*data-pv-item/g) ?? []).length,
    divisions, itemsIn, noteFor,
    withItems: divisions.find((d) => itemsIn[d]) ?? null,
    withoutItems: pick,
    // An unbreakable ASCII run in visible text (CJK text wraps by itself). Script and style bodies are not text, and tags
    // separate text nodes (WP7.1-F real-browser run: the inline filter script made every page look like a long-text page).
    long: /[\x21-\x7e]{80,}/.test(textOf(main.replace(/<(script|style|template)\b[\s\S]*?<\/\1>/gi, " ").replace(/<[^>]*>/g, " "))),
  };
}

/** Reads the Kiro pages and their CSS/JS from each named dist. pairs: [[name, distDir], ...]. */
/** Code points of a unicode-range descriptor intersect `cps` (a Set of numbers). No descriptor means the whole range. */
export function rangeHits(descriptor, cps) {
  if (!descriptor) return true;
  for (const part of descriptor.split(",")) {
    const m = /^\s*U\+([0-9A-F?]+)(?:-([0-9A-F]+))?\s*$/i.exec(part);
    if (!m) continue;
    const lo = parseInt(m[1].replace(/\?/g, "0"), 16);
    const hi = m[2] ? parseInt(m[2], 16) : parseInt(m[1].replace(/\?/g, "F"), 16);
    for (const c of cps) if (c >= lo && c <= hi) return true;
  }
  return false;
}

/**
 * Optional (--fonts): inline into the CSS, as data: URLs, the woff2 subsets whose unicode-range covers a code point of the
 * pages' visible text. The remote runner has no Buffer, so binary bodies cannot go through the router; data: URLs need no
 * request. Added after the WP7.1-F run showed CJK glyphs as tofu without fonts (the remote browser has no CJK system font).
 */
export function inlineFonts(css, cssRel, dir, base, cps) {
  const used = [];
  const out = css.replace(/@font-face\s*{[^}]*}/g, (block) => {
    const range = (/unicode-range\s*:\s*([^;}]+)/i.exec(block) ?? [])[1];
    if (!rangeHits(range, cps)) return block;
    return block.replace(/url\(\s*["']?([^"')]+\.woff2)["']?\s*\)/g, (whole, u) => {
      const rel = u.startsWith(base) ? u.slice(base.length) : path.posix.join(path.posix.dirname(cssRel), u);
      const abs = path.join(dir, rel.split(/[?#]/)[0]);
      if (!fs.existsSync(abs)) return whole;
      used.push(rel.split(/[?#]/)[0]);
      return `url(data:font/woff2;base64,${fs.readFileSync(abs).toString("base64")})`;
    });
  });
  return { css: out, used };
}

const visibleText = (html) => textOf(html.replace(/<(script|style|template)\b[\s\S]*?<\/\1>/gi, " ").replace(/<[^>]*>/g, " "));

export function collectData(pairs, { base = "/agentic-dev-pulse/", fonts = false } = {}) {
  if (!base.startsWith("/") || !base.endsWith("/")) throw new Error(`--base must start and end with "/": ${base}`);
  const blobs = {};
  const put = (buf) => { const k = crypto.createHash("sha256").update(buf).digest("hex").slice(0, 16); blobs[k] ??= buf.toString("base64"); return k; };
  const sites = [];
  for (const [name, dir] of pairs) {
    if (!/^[a-z0-9][a-z0-9-]{0,40}$/.test(name ?? "")) throw new Error(`site name must be lower-case letters, digits and "-": ${name}`);
    if (sites.some((s) => s.name === name)) throw new Error(`duplicate site name: ${name}`);
    if (!dir || !fs.existsSync(dir)) throw new Error(`dist not found for ${name}: ${dir}`);
    const files = {};
    const skipped = new Set();
    const pages = [];
    const addFile = (rel) => {
      const abs = path.join(dir, rel);
      if (files[rel] || !fs.existsSync(abs)) return false;
      files[rel] = { type: TYPES[path.extname(rel)] ?? "application/octet-stream", blob: put(fs.readFileSync(abs)) };
      return true;
    };
    const cps = new Set();
    for (const p of PAGES) {
      const abs = path.join(dir, p[0], "index.html");
      if (fs.existsSync(abs)) for (const ch of visibleText(fs.readFileSync(abs, "utf8"))) cps.add(ch.codePointAt(0));
    }
    for (const p of PAGES) {
      if (!addFile(p[0] + "index.html")) continue;
      const html = fs.readFileSync(path.join(dir, p[0], "index.html"), "utf8");
      pages.push(expectations(html, p));
      for (const m of html.matchAll(/\s(?:href|src)="([^"]+)"/g)) {
        if (!m[1].startsWith(base)) continue;
        const rel = m[1].slice(base.length).split(/[?#]/)[0];
        if (ASSET_EXT.test(rel) && addFile(rel) && rel.endsWith(".css")) {
          let css = fs.readFileSync(path.join(dir, rel), "utf8");
          if (fonts) {
            const r = inlineFonts(css, rel, dir, base, cps);
            css = r.css;
            files[rel] = { ...files[rel], blob: put(Buffer.from(css, "utf8")) };
          }
          for (const u of css.matchAll(/url\(\s*["']?([^"')]+)["']?\s*\)/g)) {
            if (u[1].startsWith("data:")) continue;
            const target = u[1].startsWith(base) ? u[1].slice(base.length) : path.posix.join(path.posix.dirname(rel), u[1]);
            skipped.add(target.split(/[?#]/)[0]); // fonts and images referenced by CSS are not embedded
          }
        }
      }
    }
    if (!pages.length) throw new Error(`${name}: ${dir} has no kiro/index.html or ja/kiro/index.html (was it built with ADP_KIRO_VIEW?)`);
    sites.push({ name, files, skipped: [...skipped].sort(), pages });
  }
  return { host: HARNESS_HOST, base, sites, blobs };
}

const fn = (f) => f.toString();
const RUNTIME = () => [
  `const resolveRequest = ${fn(resolveRequest)};`,
  `const decodeB64Utf8 = ${fn(decodeB64Utf8)};`,
  `const makeRouter = ${fn(makeRouter)};`,
  `const installRoutes = ${fn(installRoutes)};`,
].join("\n");

/** Source of the single `async (page) => {...}` function expression. */
export function harnessSource(data, mode = "acceptance", target = null) {
  if (mode === "acceptance") {
    return `async (page) => {
// Generated by site/tests/browser/kiro-harness-build.mjs (WP7.1-F). SYNTHETIC preview only. Sites: ${data.sites.map((s) => s.name).join(", ")}.
const DATA = ${JSON.stringify(data)};
${RUNTIME()}
const runAcceptance = ${fn(runAcceptance)};
return await runAcceptance(page, DATA, makeRouter(DATA, resolveRequest, decodeB64Utf8));
}
`;
  }
  if (mode === "navigate") {
    if (!target || !data.sites.some((s) => s.name === target.site)) throw new Error("navigate needs a target site that is in the data");
    return `async (page) => {
// Generated by site/tests/browser/kiro-harness-build.mjs (WP7.1-F). Opens ${target.site}:${target.path} at ${target.width}x${target.height}${target.nojs ? " without scripts" : ""}.
const DATA = ${JSON.stringify(data)};
${RUNTIME()}
const navigateOnly = ${fn(navigateOnly)};
return await navigateOnly(page, DATA, makeRouter(DATA, resolveRequest, decodeB64Utf8), ${JSON.stringify(target)});
}
`;
  }
  throw new Error(`unknown mode: ${mode}`);
}

export function parseArgs(argv) {
  const [mode, ...rest] = argv;
  const o = { mode, out: null, base: "/agentic-dev-pulse/", page: "kiro/", width: 1440, height: null, nojs: false, fonts: false, maxBytes: 2_000_000, sites: [] };
  for (let i = 0; i < rest.length; i++) {
    const a = rest[i];
    const val = () => { if (i + 1 >= rest.length) throw new Error(`${a} needs a value`); return rest[++i]; };
    if (a === "--out") o.out = val();
    else if (a === "--base") o.base = val();
    else if (a === "--page") o.page = val();
    else if (a === "--width") o.width = Number(val());
    else if (a === "--height") o.height = Number(val());
    else if (a === "--max-bytes") o.maxBytes = Number(val());
    else if (a === "--nojs") o.nojs = true;
    else if (a === "--fonts") o.fonts = true;
    else if (a.startsWith("--")) throw new Error(`unknown option ${a}`);
    else o.sites.push(a.split(/=(.*)/s).slice(0, 2));
  }
  if (!["acceptance", "navigate"].includes(o.mode)) throw new Error("mode must be acceptance or navigate");
  if (!o.out) throw new Error("--out is required");
  if (!o.sites.length) throw new Error("at least one name=distDir is required");
  if (o.mode === "navigate") {
    if (o.sites.length !== 1) throw new Error("navigate takes exactly one name=distDir");
    if (!PAGES.some((p) => p[0] === o.page)) throw new Error(`--page must be one of ${PAGES.map((p) => p[0]).join(", ")}`);
    if (!(o.width > 0)) throw new Error("--width must be a positive number");
    o.height ??= o.width >= 1024 ? 900 : o.width >= 768 ? 1024 : 812;
  }
  return o;
}

export function main(argv) {
  const o = parseArgs(argv);
  const data = collectData(o.sites, { base: o.base, fonts: o.fonts === true });
  const target = o.mode === "navigate" ? { site: o.sites[0][0], path: o.page, width: o.width, height: o.height, nojs: o.nojs } : null;
  const src = harnessSource(data, o.mode, target);
  new Function(`return (${src});`); // throws on a syntax error before anything is written
  const bytes = Buffer.byteLength(src);
  if (bytes > o.maxBytes) throw new Error(`harness is ${bytes} bytes, above --max-bytes ${o.maxBytes}`);
  fs.mkdirSync(path.dirname(path.resolve(o.out)), { recursive: true });
  fs.writeFileSync(o.out, src);
  return { out: o.out, bytes, sites: data.sites.map((s) => ({ name: s.name, pages: s.pages.map((p) => `${p.path} (${p.state})`), files: Object.keys(s.files).length, skipped: s.skipped.length })) };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    console.log(JSON.stringify(main(process.argv.slice(2)), null, 1));
  } catch (e) {
    console.error(`kiro-harness-build: ${e.message}`);
    process.exit(2);
  }
}
