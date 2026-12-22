// Real-browser check of search state under history navigation in analytics builds (the search term is kept out of the address).
// Not run by Vitest. Plain node, same setup as analytics-privacy.playwright.mjs:
//   build: ADP_BASE=/agentic-dev-pulse/ ADP_SITE_URL=https://nobu-13.github.io ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../data/site-data \
//          PUBLIC_GA_MEASUREMENT_ID=G-TEST000000 ADP_OUT_DIR=<dir>/dist npm run build
//   serve: mkdir -p <dir>/root && ln -s <dir>/dist <dir>/root/agentic-dev-pulse && python3 tests/browser/pages_like_server.py <dir>/root 4430 &
//   run:   ADP_BASE_URL=http://localhost:4430/agentic-dev-pulse/ ADP_CHROMIUM=<chrome> HOME=<writable dir> ADP_RESULTS=<out.json> node tests/browser/search-history.playwright.mjs
// Safety: every request that is not to the local server is intercepted and never leaves the machine. The Google hosts are answered by a
// local stub (a replay of the dataLayer commands as /g/collect requests, NOT Google's tag). Only synthetic strings are used.
// Records the request order (strip of an incoming ?q= vs the tag script request). Exit code 1 when any check fails.
import fs from "node:fs";
import { chromium } from "playwright";
import { CONSENT_VERSION } from "./consent-version.mjs";

const BASE = process.env.ADP_BASE_URL ?? "http://localhost:4430/agentic-dev-pulse/";
const ORIGIN = new URL(BASE).origin;
const ID = "G-TEST000000";
const TERM = "synthetic-history-SECRET";
const INCOMING = "synthetic-incoming-SECRET";
const MARKERS = ["SECRET", "synthetic-history", "synthetic-incoming"];

const STUB_GTAG = `(function(){
  var id=${JSON.stringify(ID)}, cfg={};
  function send(en,p){
    var o={v:"2",tid:id,en:en,dl:(p&&p.page_location)||cfg.page_location||location.href,dr:(p&&p.page_referrer)||cfg.page_referrer||document.referrer};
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

const browser = await chromium.launch({ executablePath: process.env.ADP_CHROMIUM || undefined, args: ["--no-sandbox"] });
const ctx = await browser.newContext({ locale: "en-US" });
await ctx.addInitScript(([k, v]) => {
  try { if (!localStorage.getItem(k)) localStorage.setItem(k, v); } catch {}
}, ["adp-analytics-consent", JSON.stringify({ v: CONSENT_VERSION, state: "granted" })]);

const captured = [];
const order = []; // request order, plus address changes
let seq = 0;
await ctx.route("**/*", async (route) => {
  const req = route.request();
  const url = new URL(req.url());
  if (url.origin === ORIGIN) return route.continue();
  const headers = await req.allHeaders();
  const entry = { seq: ++seq, method: req.method(), url: req.url(), referer: headers["referer"] ?? null };
  captured.push(entry);
  if (url.hostname === "www.googletagmanager.com" && url.pathname === "/gtag/js") {
    order.push({ event: "tag-script-request", seq: entry.seq, pageUrlAtRequest: page.url() });
    return route.fulfill({ status: 200, contentType: "application/javascript", body: STUB_GTAG });
  }
  if (url.hostname === "www.google-analytics.com") return route.fulfill({ status: 204, body: "" });
  return route.abort();
});

const page = await ctx.newPage();
const hasQ = (u) => new URL(u).searchParams.has("q");

// A. Incoming ?q=: the form is filled, the address is stripped, and the ordering against the tag request is recorded.
await page.addInitScript(() => {
  const orig = history.replaceState.bind(history);
  window.__strip = null;
  history.replaceState = (...a) => {
    const had = location.search.includes("q=");
    const r = orig(...a);
    if (window.__strip === null && had && !location.search.includes("q=")) window.__strip = performance.now();
    return r;
  };
});
await page.goto(`${BASE}updates/?q=${encodeURIComponent(INCOMING)}`, { waitUntil: "load" });
await page.waitForTimeout(800);
const search = page.locator("#f-search");
rec((await search.inputValue()) === INCOMING, "incoming ?q= fills the search box");
rec(!hasQ(page.url()), "incoming ?q= is stripped from the address", page.url());
const tagReq = order.find((o) => o.event === "tag-script-request");
rec(!!tagReq, "tag script request observed (consented, stub)");
if (tagReq) {
  rec(!hasQ(tagReq.pageUrlAtRequest), "page address at the time of the tag script request has no q", tagReq.pageUrlAtRequest);
  console.log(`ORDER tag-script-request pageUrlAtRequest=${tagReq.pageUrlAtRequest}`);
}
const timing = await page.evaluate(() => ({
  stripAt: window.__strip,
  tagStart: (performance.getEntriesByType("resource").find((e) => e.name.includes("googletagmanager.com/gtag/js")) ?? {}).startTime ?? null,
}));
order.push({ event: "timing-ms", ...timing });
rec(timing.stripAt !== null, "strip of the incoming ?q= recorded", JSON.stringify(timing));
// Measurement only: whether the strip ran before the tag script request was issued. Reported, not asserted.
console.log(`ORDER strip-before-tag-request=${timing.tagStart === null || timing.stripAt === null ? "unknown" : timing.stripAt <= timing.tagStart} ${JSON.stringify(timing)}`);

// B. Type a synthetic term, change a filter (pushState), go Back and Forward.
await search.fill("");
await page.waitForTimeout(100);
const unfilteredCount = (await page.locator("#result-count").textContent())?.trim();
const unfilteredRows = await page.locator("#updates > li:not([hidden])").count();
await search.fill(TERM);
await page.waitForTimeout(200);
rec(!hasQ(page.url()), "typing does not write q to the address", page.url());
const total = async () => (await page.locator("#result-count").textContent()) ?? "";
const visibleRows = async () => page.locator("#updates > li:not([hidden])").count();
const beforeRows = await visibleRows();
const beforeCount = (await total()).trim();
await page.locator("#f-sort").selectOption("oldest");
await page.waitForTimeout(200);
rec(page.url().includes("sort=oldest"), "sort change pushes a history entry", page.url());
rec(!hasQ(page.url()), "address still has no q after the filter change", page.url());
await page.goBack();
await page.waitForTimeout(300);
rec((await search.inputValue()) === TERM, "Back restores the search box", await search.inputValue());
rec(unfilteredRows !== beforeRows && unfilteredCount !== beforeCount, "the synthetic term changes the result list (precondition)", `${unfilteredCount} -> ${beforeCount}`);
rec((await total()).trim() === beforeCount && (await visibleRows()) === beforeRows, "Back restores the results", `${beforeCount} / ${await total()}`);
rec(!hasQ(page.url()), "address has no q after Back", page.url());
await page.goForward();
await page.waitForTimeout(300);
rec((await search.inputValue()) === TERM, "Forward keeps the search box", await search.inputValue());
rec(!hasQ(page.url()), "address has no q after Forward", page.url());

// C. Nothing captured may contain a synthetic term (any URL, dl, dr, Referer).
await page.waitForTimeout(500);
const leaks = (s) => (s == null ? [] : MARKERS.filter((m) => s.includes(m) || decodeURIComponent(s.replace(/\+/g, "%20")).includes(m)));
const bad = captured.filter((c) => [...leaks(c.url), ...leaks(c.referer)].length > 0);
rec(captured.length > 0, "external requests observed (all intercepted)", `count=${captured.length}`);
rec(bad.length === 0, "no synthetic term in any captured URL (dl, dr included) or Referer", `leaking=${bad.length}`);
await browser.close();

const out = { base: BASE, order, requests: captured, results };
if (process.env.ADP_RESULTS) fs.writeFileSync(process.env.ADP_RESULTS, JSON.stringify(out, null, 2));
const failed = results.filter((r) => !r.ok).length;
console.log(`${results.length - failed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
