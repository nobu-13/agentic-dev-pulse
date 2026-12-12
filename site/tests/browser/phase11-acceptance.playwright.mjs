// Phase 1.1 browser acceptance (real Chromium via Playwright; not run by Vitest). Serves a built dist directory itself.
//   ADP_DIST=<dist dir> ADP_CHROMIUM=<chrome> ADP_RESULTS=<out.json> [ADP_WIDTHS=360,375,...] [ADP_PORT=4440] node tests/browser/phase11-acceptance.playwright.mjs
// Per page, language and width: horizontal overflow, consent banner overlap, tap targets under 44 px, unmarked English residue on JA pages,
// console and page errors, HTTP status. Exit code 1 if any hard check fails (overflow, errors, status). Tap targets, banner and residue are reported.
import fs from "node:fs";
import path from "node:path";
import http from "node:http";
import { chromium } from "playwright";

const DIST = path.resolve(process.env.ADP_DIST ?? "dist");
const WIDTHS = (process.env.ADP_WIDTHS ?? "360,375,390,430,768,1024,1440").split(",").map(Number);
const PORT = Number(process.env.ADP_PORT ?? 4440);
const OUT = process.env.ADP_RESULTS ?? "phase11-acceptance.json";
const MIME = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".txt": "text/plain", ".xml": "application/xml" };

const server = http.createServer((req, res) => {
  let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
  let f = path.join(DIST, p);
  if (!f.startsWith(DIST)) { res.writeHead(403).end(); return; }
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, "index.html");
  if (!fs.existsSync(f)) { res.writeHead(404, { "content-type": MIME[".html"] }); res.end(fs.readFileSync(path.join(DIST, "404.html"))); return; }
  res.writeHead(200, { "content-type": MIME[path.extname(f)] ?? "application/octet-stream" });
  res.end(fs.readFileSync(f));
});
await new Promise((r) => server.listen(PORT, r));
const BASE = `http://localhost:${PORT}/`;

const ids = fs.readdirSync(path.join(DIST, "updates")).filter((d) => fs.existsSync(path.join(DIST, "updates", d, "index.html"))).sort();
const common = ["", "updates/", "packages/aidlc/", "packages/kiro/", "about/", "privacy/", "corrections/"];
const pages = [...common, ...ids.map((i) => `updates/${i}/`)];

const browser = await chromium.launch({ executablePath: process.env.ADP_CHROMIUM || undefined, args: ["--no-sandbox"] });
const browserVersion = browser.version();
const results = [];
for (const lang of ["en", "ja"]) {
  for (const w of WIDTHS) {
    const ctx = await browser.newContext({ viewport: { width: w, height: 800 }, locale: lang === "ja" ? "ja-JP" : "en-US" });
    const list = lang === "ja" ? pages.map((p) => "ja/" + p) : pages;
    for (const p of [...list, ...(lang === "en" ? ["__404__"] : [])]) {
      const url = p === "__404__" ? BASE + "no-such-page/" : BASE + p;
      const pg = await ctx.newPage();
      const errs = [];
      pg.on("response", (rs) => { if (rs.status() >= 400 && !(p === "__404__" && rs.url() === url)) errs.push("http " + rs.status() + " " + rs.url().replace(BASE, "/")); });
      pg.on("pageerror", (e) => errs.push("pageerror: " + String(e).slice(0, 200)));
      pg.on("console", (m) => m.type() === "error" && !/Failed to load resource/.test(m.text()) && errs.push("console: " + m.text().slice(0, 200)));
      const r = await pg.goto(url, { waitUntil: "load" });
      const m = await pg.evaluate((isJa) => {
        const vis = (e) => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none"; };
        const small = [...document.querySelectorAll("a,button,summary,input,select,textarea,[role=button]")].filter(vis).filter((e) => {
          if (e.tagName === "A" && e.closest("p,li,td,dd,figcaption") && !e.closest("nav,.pager,[class*=chip],[class*=tag]")) {
            // inline text links inside prose are exempt from the 44 px rule (WCAG 2.5.8 inline exception)
            const cs = getComputedStyle(e); if (cs.display === "inline") return false;
          }
          const r = e.getBoundingClientRect();
          if (r.right <= 0 || r.left < -100) return false; // off-screen skip link, shown on focus only
          if (e.classList.contains("visually-hidden")) return false; // screen-reader-only control, not a pointer target
          return r.height < 43.5 || r.width < 43.5;
        }).map((e) => { const r = e.getBoundingClientRect(); return `${e.tagName.toLowerCase()}|${(e.textContent || e.getAttribute("aria-label") || "").trim().slice(0, 24)}|${Math.round(r.width)}x${Math.round(r.height)}`; });
        const banner = document.querySelector("#adp-consent") ?? [...document.querySelectorAll("[class*=consent],[id*=consent],[class*=cookie],[id*=cookie],[role=dialog]")].find(vis);
        let bn = null;
        if (banner) {
          const br = banner.getBoundingClientRect();
          const main = document.querySelector("main,h1");
          const cover = [...document.querySelectorAll("a,button,input,select,summary,h1")].filter((e) => !banner.contains(e) && vis(e)).filter((e) => {
            const r = e.getBoundingClientRect(); const x = r.left + r.width / 2, y = r.top + r.height / 2;
            if (y < 0 || y > innerHeight) return false; const top = document.elementFromPoint(x, y); return top && banner.contains(top);
          }).length;
          bn = { pos: getComputedStyle(banner).position, h: Math.round(br.height), vh: innerHeight, ratio: +(br.height / innerHeight).toFixed(2), covers_visible_controls: cover, padding_reserved: parseFloat(getComputedStyle(document.body).paddingBottom) >= br.height, has_main: !!main };
        }
        let residue = [];
        if (isJa) {
          const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
          let n; const seen = new Set();
          while ((n = walker.nextNode())) {
            const t = n.nodeValue.trim(); const el = n.parentElement;
            if (!t || !el || el.closest("pre,code,script,style,[lang=en],[data-lang=en],[translate=no]")) continue;
            if (/[\u3040-\u30ff\u3400-\u9fff]/.test(t)) continue;
            if (!/\s/.test(t) || /^https?:/.test(t)) continue; // URLs and identifiers are not prose
            const words = t.match(/[A-Za-z]{3,}/g) || [];
            if (words.length >= 4 && !seen.has(t)) { seen.add(t); residue.push(t.slice(0, 80)); }
          }
        }
        return { overflow: document.documentElement.scrollWidth - innerWidth, small, bn, residue, h1: (document.querySelector("h1")?.textContent || "").trim().slice(0, 60), htmlLang: document.documentElement.lang };
      }, lang === "ja");
      results.push({ lang, w, p, status: r.status(), errs, ...m });
      await pg.close();
    }
    await ctx.close();
  }
}
await browser.close();
server.close();
const bad = results.filter((x) => x.overflow > 1 || x.errs.length || (x.p === "__404__" ? x.status !== 404 : x.status !== 200));
const summary = {
  dist: DIST, browser_version: browserVersion, widths: WIDTHS, page_count: pages.length + 1, checks: results.length,
  overflow_fail: results.filter((x) => x.overflow > 1).length,
  console_error_pages: results.filter((x) => x.errs.length).length,
  status_fail: results.filter((x) => (x.p === "__404__" ? x.status !== 404 : x.status !== 200)).length,
  banner_pages: results.filter((x) => x.bn).length,
  banner_covering_controls_first_viewport: results.filter((x) => x.bn && x.bn.covers_visible_controls > 0).length,
  banner_without_reserved_padding: results.filter((x) => x.bn && x.bn.pos === "fixed" && !x.bn.padding_reserved).length,
  banner_max_height_ratio: Math.max(0, ...results.filter((x) => x.bn).map((x) => x.bn.ratio)),
  small_tap_target_pages: results.filter((x) => x.small.length).length,
  small_tap_target_total: results.reduce((a, x) => a + x.small.length, 0),
  ja_residue_pages: results.filter((x) => x.residue.length).length,
  ja_residue_total_lines: results.reduce((a, x) => a + x.residue.length, 0),
  html_lang_mismatch: results.filter((x) => x.p !== "__404__" && x.htmlLang && x.htmlLang.slice(0, 2) !== x.lang).length,
};
fs.writeFileSync(OUT, JSON.stringify({ summary, results }, null, 1));
console.log(JSON.stringify(summary, null, 1));
process.exit(bad.length ? 1 : 0);
