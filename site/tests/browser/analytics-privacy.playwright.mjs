// Real-browser reproduction of EN-001 (analytics URL, referrer and Referer leakage). Not run by Vitest. Plain node:
//   cd site && npm i --no-save playwright          (or install playwright in a temp dir and set NODE_PATH)
//   build: ADP_BASE=/agentic-dev-pulse/ ADP_SITE_URL=https://nobu-13.github.io ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../data/site-data \
//          PUBLIC_GA_MEASUREMENT_ID=G-TEST000000 ADP_OUT_DIR=<dir>/dist npm run build
//   serve: mkdir -p <dir>/root && ln -s <dir>/dist <dir>/root/agentic-dev-pulse && python3 tests/browser/pages_like_server.py <dir>/root 4420 &
//   run:   ADP_BASE_URL=http://localhost:4420/agentic-dev-pulse/ ADP_CHROMIUM=<chrome> HOME=<writable dir> ADP_RESULTS=<out.json> node tests/browser/analytics-privacy.playwright.mjs
// Safety: every request that is not to the local server is intercepted by page.route and never leaves the machine. The Google
// hosts are answered by a local stub. The stub gtag.js is NOT Google's tag: it replays the dataLayer commands the site issues
// as /g/collect requests (en, dl, dr, page params) so the payload the site hands to the tag, and the Referer header the
// browser attaches, can be captured. Behavior of the real Google tag is NOT observed here (NOT_EXECUTED). Only synthetic
// strings are used. ADP_NEGATIVE_CONTROL=1 injects an unsafe-url policy and is expected to exit 1. ADP_CHROMIUM_ARGS="--disable-features=ReducedReferrerGranularity" makes Chrome behave like a browser whose default
// referrer policy is no-referrer-when-downgrade (full URL in Referer), to show what the page policy has to prevent. Exit code 1 when any check fails.
import fs from "node:fs";
import { chromium } from "playwright";

const BASE = process.env.ADP_BASE_URL ?? "http://localhost:4420/agentic-dev-pulse/";
const ORIGIN = new URL(BASE).origin;
const ID = "G-TEST000000";
const SECRET_Q = "synthetic-query-SECRET";
const SECRET_JA = "合成検索語SECRET";
const SECRET_HASH = "synthetic-fragment-SECRET";
const SECRET_REF = "synthetic-ref-SECRET";
const MARKERS = ["SECRET", encodeURIComponent(SECRET_JA), "synthetic-query", "synthetic-fragment", "synthetic-ref"];

const STUB_GTAG = `(function(){
  var id=${JSON.stringify(ID)}, cfg={};
  function send(en,p){
    var o={v:"2",tid:id,en:en,dl:(p&&p.page_location)||cfg.page_location||location.href,dr:(p&&p.page_referrer)||cfg.page_referrer||document.referrer};
    for(var k in (p||{})) if(k!=="page_location"&&k!=="page_referrer") o["ep."+k]=p[k];
    fetch("https://www.google-analytics.com/g/collect?"+new URLSearchParams(o).toString(),{method:"POST",mode:"no-cors"});
  }
  function handle(a){ if(!a||a[0]==="js"||a[0]==="consent")return; if(a[0]==="config"){cfg=a[2]||{};return;} if(a[0]==="event")send(a[1],a[2]); }
  var dl=window.dataLayer=window.dataLayer||[]; dl.forEach(handle);
  dl.push=function(){ for(var i=0;i<arguments.length;i++) handle(arguments[i]); return Array.prototype.push.apply(this,arguments); };
})();`;

const results = [];
const rec = (ok, name, detail = "") => {
  results.push({ ok, name, detail });
  console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? " :: " + detail : ""}`);
};

const executablePath = process.env.ADP_CHROMIUM || undefined;
const browser = await chromium.launch({ executablePath, args: ["--no-sandbox", ...(process.env.ADP_CHROMIUM_ARGS ? process.env.ADP_CHROMIUM_ARGS.split(" ") : [])] });
const ctx = await browser.newContext({ locale: "ja-JP" });
await ctx.addInitScript(([k, v]) => {
  try {
    if (!localStorage.getItem(k)) localStorage.setItem(k, v);
  } catch {}
}, ["adp-analytics-consent", JSON.stringify({ v: 1, state: "granted" })]);
const captured = [];
const external = [];
await ctx.route("**/*", async (route) => {
  const req = route.request();
  const url = new URL(req.url());
  if (url.origin === ORIGIN) {
    // Negative control: ADP_NEGATIVE_CONTROL=1 injects referrer policy unsafe-url so the checks must FAIL (proves they can detect a leak).
    if (process.env.ADP_NEGATIVE_CONTROL === "1" && req.resourceType() === "document") {
      const r = await route.fetch();
      const body = (await r.text()).replace(/<meta name="referrer"[^>]*>/, "").replace("<head>", '<head><meta name="referrer" content="unsafe-url">');
      return route.fulfill({ response: r, body });
    }
    return route.continue();
  }
  const headers = await req.allHeaders();
  const entry = { method: req.method(), url: req.url(), host: url.hostname, referer: headers["referer"] ?? null };
  external.push(entry);
  if (url.hostname === "www.googletagmanager.com" && url.pathname === "/gtag/js") {
    captured.push({ kind: "loader", ...entry });
    return route.fulfill({ status: 200, contentType: "application/javascript", body: STUB_GTAG });
  }
  if (url.hostname === "www.google-analytics.com") {
    captured.push({ kind: "collect", ...entry, params: Object.fromEntries(url.searchParams) });
    return route.fulfill({ status: 204, body: "" });
  }
  return route.abort();
});

const page = await ctx.newPage();
// 1. A referring page with a query and a fragment (same origin), then an in-page navigation to the search results page.
const docReferrerSeen = [];
// Navigate with a real in-page navigation so document.referrer is set from the about page.
await page.goto(`${BASE}about/?ref=${SECRET_REF}#h-${SECRET_REF}`, { waitUntil: "load" });
await page.evaluate((u) => { location.href = u; }, `${BASE}updates/?q=${encodeURIComponent(SECRET_Q)}&x=${encodeURIComponent(SECRET_JA)}#${SECRET_HASH}`);
await page.waitForURL(/updates\/\?q=/);
await page.waitForTimeout(800);
docReferrerSeen.push(await page.evaluate(() => document.referrer));
// 2. The header search form (GET ?q=) with unicode input.
await page.goto(`${BASE}`, { waitUntil: "load" });
await page.waitForTimeout(300);
const form = page.locator("#global-search");
if (await page.locator("#search-toggle").isVisible().catch(() => false)) await page.locator("#search-toggle").click();
await page.locator("#gs-q").fill(SECRET_JA);
await form.evaluate((f) => f.requestSubmit());
await page.waitForURL(/updates\/\?q=/);
await page.waitForTimeout(800);
docReferrerSeen.push(await page.evaluate(() => document.referrer));
// 3. A tracked outbound link click (target is aborted by the route handler).
await page.goto(`${BASE}`, { waitUntil: "load" });
await page.waitForTimeout(300);
const link = page.locator("a[data-adp-link-kind]").first();
if (await link.count()) {
  await link.evaluate((a) => { a.removeAttribute("target"); a.addEventListener("click", (e) => e.preventDefault(), true); });
  await link.click({ force: true });
}
await page.waitForTimeout(800);
const storage = await page.evaluate(() => ({ ls: Object.keys(localStorage), cookie: document.cookie }));
await browser.close();

const collects = captured.filter((c) => c.kind === "collect");
const loaders = captured.filter((c) => c.kind === "loader");
rec(loaders.length > 0, "loader request observed", `count=${loaders.length}`);
rec(collects.length > 0, "collect requests observed", `count=${collects.length}`);
const leaks = (s) => (s == null ? [] : MARKERS.filter((m) => s.includes(m) || decodeURIComponent(s.replace(/\+/g, "%20")).includes(m)));
let bad = 0;
for (const c of captured) {
  const hits = [...leaks(c.url), ...leaks(c.referer)];
  if (hits.length) bad++;
}
rec(bad === 0, "no search string, query or fragment in any captured URL or Referer header", `leaking requests=${bad}`);
for (const c of collects) {
  const dl = c.params.dl ?? "";
  const dr = c.params.dr ?? "";
  rec(!/[?#]/.test(dl), `dl has no ? or # (${c.params.en})`, dl);
  rec(!/[?#]/.test(dr), `dr has no ? or # (${c.params.en})`, dr);
}
for (const c of captured) {
  const ref = c.referer;
  rec(ref === null || ref === `${ORIGIN}/` , `Referer is empty or origin only (${c.kind})`, String(ref));
}
rec(external.every((e) => ["www.googletagmanager.com", "www.google-analytics.com"].includes(e.host) || e.method === "GET"), "external hosts contacted (all intercepted)", [...new Set(external.map((e) => e.host))].join(","));
rec(collects.every((c) => ["page_view", "adp_external_source_click", "adp_discussions_click"].includes(c.params.en)), "only the three documented events", collects.map((c) => c.params.en).join(","));
rec(!storage.cookie.includes("_ga"), "no GA cookie set by the site code with the stub tag", storage.cookie);

const out = { base: BASE, chromium_args: process.env.ADP_CHROMIUM_ARGS ?? "", chromium_executable: executablePath ?? "playwright default", document_referrer_seen: docReferrerSeen, requests: captured, external_hosts: [...new Set(external.map((e) => e.host))], storage, results };
if (process.env.ADP_RESULTS) fs.writeFileSync(process.env.ADP_RESULTS, JSON.stringify(out, null, 2));
const failed = results.filter((r) => !r.ok).length;
console.log(`${results.length - failed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
