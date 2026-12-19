// Browser matrix for the shared scope and collection UI (WP8-A FEAT-004).
// Products AI-DLC and Kiro x languages JA/EN x viewports 1440/768/375. It serves built dists from a local static server
// (this runs in a throwaway clone, outside Vitest) and records the check counts by product, language and viewport.
//
// Usage (from site/ of a throwaway clone):
//   PW_CORE=/path/to/node_modules/playwright-core/index.mjs ADP_CHROMIUM=/path/to/chrome-headless-shell \
//   node tests/browser/scope-matrix.playwright.mjs --base /agentic-dev-pulse/ prod=<dist> [preview=<dist>] [real=<dist>]
// `prod` is the production build (required). `preview` is a preview build with a SYNTHETIC Kiro view (optional).
// `real` is a production build with an approved REAL Kiro view, only ever made in an isolated clone (optional).
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { pathToFileURL } from "node:url";

const args = process.argv.slice(2);
const baseIdx = args.indexOf("--base");
const BASE = baseIdx >= 0 ? args.splice(baseIdx, 2)[1] : "/agentic-dev-pulse/";
const dists = Object.fromEntries(args.map((a) => a.split(/=(.*)/s).slice(0, 2)));
if (!dists.prod) throw new Error("prod=<dist> is required");
const { chromium } = await import(pathToFileURL(process.env.PW_CORE).href);

const TYPES = { ".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".json": "application/json", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".woff": "font/woff", ".txt": "text/plain", ".xml": "application/xml" };
function serve(dir) {
  const server = http.createServer((req, res) => {
    let p = decodeURIComponent((req.url ?? "/").split("?")[0]);
    if (!p.startsWith(BASE)) { res.writeHead(404).end("nf"); return; }
    p = p.slice(BASE.length);
    let f = path.join(dir, p);
    if (!f.startsWith(dir)) { res.writeHead(403).end(); return; }
    if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, "index.html");
    if (!fs.existsSync(f)) { res.writeHead(404).end("nf"); return; }
    res.writeHead(200, { "content-type": TYPES[path.extname(f)] ?? "application/octet-stream" }).end(fs.readFileSync(f));
  });
  return new Promise((r) => server.listen(0, "127.0.0.1", () => r({ server, origin: `http://127.0.0.1:${server.address().port}` })));
}

const BANNED = ["許可待ち", "許可済み", "利用許諾確認中", "Permission Pending", "Permission Granted"];
const VIEWPORTS = [1440, 768, 375];
const PRODUCTS = [["AI-DLC", "packages/aidlc/"], ["Kiro", "packages/kiro/"]];
const LABELS = { en: ["In Scope", "Out of Scope"], ja: ["対象", "対象外"] };

const results = [];
const counts = {};
const add = (key, name, ok, detail) => {
  const c = (counts[key] ??= { pass: 0, fail: 0 });
  c[ok ? "pass" : "fail"]++;
  results.push({ key, name, ok, detail: ok ? undefined : detail });
};

const browser = await chromium.launch({ args: ["--no-sandbox"], executablePath: process.env.ADP_CHROMIUM });
const servers = {};
for (const [k, d] of Object.entries(dists)) servers[k] = await serve(path.resolve(d));

async function probe(page) {
  return page.evaluate(() => {
    const txt = document.body.innerText;
    const pills = [...document.querySelectorAll("[data-scope-label]")].map((e) => [e.getAttribute("data-scope-label"), e.textContent.trim()]);
    const fam = getComputedStyle(document.body).fontFamily;
    const sw = document.documentElement.scrollWidth;
    const unnamed = [...document.querySelectorAll("button, a, input, select")].filter((e) => !(e.textContent.trim() || e.getAttribute("aria-label") || e.getAttribute("title") || e.getAttribute("placeholder") || e.querySelector("img[alt]"))).length;
    return {
      lang: document.documentElement.lang, h1: document.querySelectorAll("h1").length, main: document.querySelectorAll("main").length,
      txt, pills, fam, overflow: sw - window.innerWidth, unnamed,
      noAlt: [...document.querySelectorAll("img")].filter((i) => !i.hasAttribute("alt")).length,
      dupIds: (() => { const s = new Set(); let n = 0; for (const e of document.querySelectorAll("[id]")) { if (s.has(e.id)) n++; s.add(e.id); } return n; })(),
      overall: document.querySelector("[data-overall-completeness]")?.getAttribute("data-overall-completeness") ?? null,
      statuses: [...document.querySelectorAll("[data-collection-status]")].map((e) => e.getAttribute("data-collection-status")),
      sourceSummary: document.querySelector("[data-source-summary]")?.textContent ?? null,
      switchHref: [...document.querySelectorAll("a")].find((a) => /^(EN|JA|English|日本語)$/.test(a.textContent.trim()) || a.hasAttribute("hreflang") && a.closest("nav,header"))?.getAttribute("href") ?? null,
      articleLinks: [...new Set([...document.querySelectorAll("a[href*='updates/']")].map((a) => a.getAttribute("href")).filter((h) => /updates\/[^/]+\/?$/.test(h)))],
    };
  });
}

for (const [product, rel] of PRODUCTS) {
  for (const lang of ["en", "ja"]) {
    for (const w of VIEWPORTS) {
      const key = `${product}/${lang}/${w}`;
      const ctx = await browser.newContext({ viewport: { width: w, height: 900 } });
      const page = await ctx.newPage();
      const origin = servers.prod.origin;
      const url = `${origin}${BASE}${lang === "ja" ? "ja/" : ""}${rel}`;
      const resp = await page.goto(url, { waitUntil: "load" });
      add(key, "page loads", resp?.status() === 200, resp?.status());
      const pr = await probe(page);
      const [inL, outL] = LABELS[lang];
      add(key, "scope pills use the required labels only", pr.pills.length > 0 && pr.pills.every(([s, t]) => t === (s === "IN_SCOPE" ? inL : outL)), pr.pills.slice(0, 3));
      add(key, "an In Scope source is labelled", pr.pills.some(([s, t]) => s === "IN_SCOPE" && t === inL), pr.pills.length);
      add(key, "an Out of Scope source is labelled", pr.pills.some(([s, t]) => s === "OUT_OF_SCOPE" && t === outL), pr.pills.length);
      add(key, "no removed permission label", BANNED.every((b) => !pr.txt.includes(b)), BANNED.filter((b) => pr.txt.includes(b)));
      add(key, "collection status shown apart from scope", pr.statuses.length > 0, pr.statuses.length);
      add(key, "source summary (coverage) present", !!pr.sourceSummary, pr.sourceSummary);
      if (product === "Kiro") add(key, "overall completeness shown with per-division status", pr.overall !== null && pr.statuses.length > 1, pr.overall);
      add(key, "document language", pr.lang === lang, pr.lang);
      if (lang === "ja") add(key, "JA font family includes Noto Sans JP", /Noto Sans JP/i.test(pr.fam), pr.fam);
      add(key, "no horizontal overflow", pr.overflow <= 0, pr.overflow);
      add(key, "a11y: one h1, one main, named controls, img alt, unique ids", pr.h1 === 1 && pr.main === 1 && pr.unnamed === 0 && pr.noAlt === 0 && pr.dupIds === 0, { h1: pr.h1, main: pr.main, unnamed: pr.unnamed, noAlt: pr.noAlt, dup: pr.dupIds });
      // language switch: follow the counterpart link
      const sw = await page.evaluate(() => { const a = [...document.querySelectorAll("a[data-lang-switch]")].find((x) => x.getAttribute("href")); return a ? a.getAttribute("href") : null; });
      if (sw) {
        const r2 = await page.goto(new URL(sw, page.url()).href, { waitUntil: "load" });
        const l2 = await page.evaluate(() => document.documentElement.lang);
        add(key, "language switch opens the counterpart", r2?.status() === 200 && l2 === (lang === "en" ? "ja" : "en"), { status: r2?.status(), l2 });
      } else add(key, "language switch opens the counterpart", false, "no switch link found");
      if (product === "AI-DLC") {
        let ok = pr.articleLinks.length > 0;
        for (const h of pr.articleLinks.slice(0, 5)) ok = ok && (await page.request.get(new URL(h, url).href)).status() === 200;
        add(key, "article links resolve", ok, pr.articleLinks.length);
      }
      await ctx.close();
    }
  }
}

// Kiro view page: SYNTHETIC only in a preview build, a REAL candidate only when approved.
async function viewPage(distKey, lang, w, expect) {
  const key = `${expect.name}/${lang}/${w}`;
  const ctx = await browser.newContext({ viewport: { width: w, height: 900 } });
  const page = await ctx.newPage();
  const resp = await page.goto(`${servers[distKey].origin}${BASE}${lang === "ja" ? "ja/" : ""}kiro/`, { waitUntil: "load" });
  add(key, "view page loads", resp?.status() === 200, resp?.status());
  const probeV = await page.evaluate(() => ({
    sample: !!document.querySelector('[data-pv="sample"]'), approved: !!document.querySelector('[data-pv="approved"]'), err: !!document.querySelector('[data-pv="error"]'),
    items: document.querySelectorAll("[data-pv-item]").length, overflow: document.documentElement.scrollWidth - window.innerWidth, lang: document.documentElement.lang,
    links: [...document.querySelectorAll("[data-pv-item] a[href^='https://']")].length, h1: document.querySelectorAll("h1").length,
  }));
  add(key, `${expect.name} marker`, expect.sample ? probeV.sample && !probeV.approved : probeV.approved && !probeV.sample, probeV);
  add(key, "items and source links shown", probeV.items > 0 && probeV.links > 0 && !probeV.err, probeV);
  add(key, "no horizontal overflow", probeV.overflow <= 0, probeV.overflow);
  add(key, "language and single h1", probeV.lang === lang && probeV.h1 === 1, probeV);
  await ctx.close();
}
for (const lang of ["en", "ja"]) for (const w of VIEWPORTS) {
  if (dists.preview) await viewPage("preview", lang, w, { name: "Kiro SYNTHETIC preview view", sample: true });
  if (dists.real) await viewPage("real", lang, w, { name: "Kiro REAL candidate view", sample: false });
}
// Production must carry no Kiro view page unless a REAL approved view was built into it.
for (const lang of ["", "ja/"]) {
  const r = await (await browser.newContext()).request.get(`${servers.prod.origin}${BASE}${lang}kiro/`);
  add(`production/${lang || "en/"}`, "no synthetic Kiro view page in the production build", r.status() === 404, r.status());
}
await browser.close();
for (const s of Object.values(servers)) s.server.close();
const failed = results.filter((r) => !r.ok);
console.log(JSON.stringify({ counts, failed, total: results.length, passed: results.length - failed.length }, null, 1));
process.exit(failed.length ? 1 : 0);
