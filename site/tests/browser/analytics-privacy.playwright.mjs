// Real-browser reproduction of EN-001 (analytics URL, referrer and Referer leakage). Not run by Vitest. Plain node:
//   cd site && npm i --no-save playwright          (or install playwright in a temp dir and set NODE_PATH)
//   build: ADP_BASE=/agentic-dev-pulse/ ADP_SITE_URL=https://nobu-13.github.io ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../data/site-data \
//          PUBLIC_GA_MEASUREMENT_ID=G-TEST000000 ADP_OUT_DIR=<dir>/dist npm run build
//   serve: mkdir -p <dir>/root && ln -s <dir>/dist <dir>/root/agentic-dev-pulse && python3 tests/browser/pages_like_server.py <dir>/root 4420 &
//   Phase 2.1 (WP13) consent-flow scenarios run after the checks below, once per engine in ADP_ENGINES (default "chromium,webkit"):
//   ADP_TAG=stub (default, local stub tag) or ADP_TAG=real (request the real gtag.js through the network; every collect request is still aborted;
//   the scenario is NOT_EXECUTED when the real loader cannot be fetched). ADP_BASE_URL_NOID / ADP_BASE_URL_PREVIEW point at a build without ID and a
//   preview-deploy build with ID. ADP_SHOTS=<dir> writes consent bar screenshots. A missing engine binary is reported NOT_EXECUTED, never PASS.
//   (The suspension override for test builds is ADP_ANALYTICS_TEST_UNSUSPEND=1 and ADP_ANALYTICS_TEST_BUILD=1 with ADP_OUT_DIR at build time; the JSON file stays suspended.)
//   run:   ADP_BASE_URL=http://localhost:4420/agentic-dev-pulse/ ADP_CHROMIUM=<chrome> HOME=<writable dir> ADP_RESULTS=<out.json> node tests/browser/analytics-privacy.playwright.mjs
//   Result classes: PASS, FAIL, NOT_EXECUTED, and ACCEPTED_RESIDUAL (counted apart, exit code unaffected): webkit + real tag only, exactly one collect page_view
//   initiated by the withdraw click or the navigation to /updates/ right after withdrawal. Leak checks FAIL only on a synthetic VALUE marker
//   (in any param name/value, URL path/host, Referer or POST body); a bare q= or utm_ key or q=(redacted) is informational.
//   Mac runbook for the real tag: docs/design/phase-2.1/mac-real-tag-verification.md
// Safety: every request that is not to the local server is intercepted by page.route and never leaves the machine. The Google
// hosts are answered by a local stub. The stub gtag.js is NOT Google's tag: it replays the dataLayer commands the site issues
// as /g/collect requests (en, dl, dr, page params) so the payload the site hands to the tag, and the Referer header the
// browser attaches, can be captured. Behavior of the real Google tag is NOT observed here (NOT_EXECUTED). Only synthetic
// strings are used. ADP_NEGATIVE_CONTROL=1 injects an unsafe-url policy and is expected to exit 1. ADP_CHROMIUM_ARGS="--disable-features=ReducedReferrerGranularity" makes Chrome behave like a browser whose default
// referrer policy is no-referrer-when-downgrade (full URL in Referer), to show what the page policy has to prevent. Exit code 1 when any check fails.
import fs from "node:fs";
import { chromium, webkit } from "playwright";
import { CONSENT_VERSION } from "./consent-version.mjs";

console.log(`NOTE: checks without an [engine/tag] prefix always use the local stub tag, whatever ADP_TAG is (ADP_TAG=${process.env.ADP_TAG ?? "stub"}). Only lines prefixed [engine/real] test the real tag path.`);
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
// Under ADP_TAG=real the first block of checks (no engine prefix) always runs against the local stub tag, so a PASS there says nothing about the
// real tag. Such lines print NOT_EXECUTED [stub/NO_TAG_LOADED] instead of PASS. A FAIL is always printed as FAIL.
const REAL_MODE = (process.env.ADP_TAG ?? "stub") === "real";
let realLoaderLoaded = false; // set only when a real gtag.js response with status 200 was received
// Separate counts for the closing report. realPass: PASS on a scenario that needed the real tag and whose session received the real gtag.js (status 200).
// noTagPass: PASS on a scenario whose expected outcome is "no Google tag loads" (observed on the real build, evidence about the page, not about the tag).
// stubOnly: observed on the local stub tag only. notExecuted: could not be evaluated. fail: failed.
const tally = { residual: 0, realPass: 0, noTagPass: 0, stubPass: 0, stubOnly: 0, notExecuted: 0, fail: 0 };
const rec = (ok, name, detail = "") => {
  results.push({ ok, name, detail });
  if (!ok) tally.fail++;
  else if (REAL_MODE) tally.stubOnly++;
  else tally.stubPass++;
  const label = !ok ? "FAIL" : REAL_MODE ? "NOT_EXECUTED [stub/NO_TAG_LOADED]" : "PASS";
  const note = ok && REAL_MODE ? `${detail ? detail + " " : ""}(observed on the local stub tag only, real gtag.js not loaded)` : detail;
  console.log(`${label} ${name}${note ? " :: " + note : ""}`);
};

const executablePath = process.env.ADP_CHROMIUM || undefined;
const browser = await chromium.launch({ executablePath, args: ["--no-sandbox", ...(process.env.ADP_CHROMIUM_ARGS ? process.env.ADP_CHROMIUM_ARGS.split(" ") : [])] });
const ctx = await browser.newContext({ locale: "ja-JP" });
await ctx.addInitScript(([k, v]) => {
  try {
    if (!localStorage.getItem(k)) localStorage.setItem(k, v);
  } catch {}
}, ["adp-analytics-consent", JSON.stringify({ v: CONSENT_VERSION, state: "granted" })]);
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


// ---------------------------------------------------------------------------------------------------------------
// Phase 2.1 WP13: consent flow scenarios, per engine. Status values: PASS, FAIL, NOT_EXECUTED.
// ---------------------------------------------------------------------------------------------------------------
const TAG = process.env.ADP_TAG ?? "stub";
const ENGINES = (process.env.ADP_ENGINES ?? "chromium,webkit").split(",").map((x) => x.trim()).filter(Boolean);
const BASE_NOID = process.env.ADP_BASE_URL_NOID;
const BASE_PREVIEW = process.env.ADP_BASE_URL_PREVIEW;
const SHOTS = process.env.ADP_SHOTS;
const flow = [];
// opts.st: pass the session state of a scenario that NEEDS the real tag (collect content, referrer, duplicates, withdrawal after loading). Under
// ADP_TAG=real such a PASS is printed only when that session received the real gtag.js (status 200); otherwise it is NOT_EXECUTED (NO_TAG_LOADED).
// Without opts.st the expected outcome is that no tag loads (0 requests before consent, after reject, bar behavior, builds without a tag): it is an
// ordinary PASS or FAIL on the observation. A FAIL is always printed as FAIL.
const frec = (engine, status, name, detail = "", opts = {}) => {
  if (TAG === "real" && status === "PASS" && opts.st && opts.st.loaderStatus !== 200) {
    detail = `NO_TAG_LOADED: real gtag.js was not loaded in this session (status=${opts.st.loaderStatus}); observation only${detail ? " (" + detail + ")" : ""}`;
    status = "NOT_EXECUTED";
  }
  if (status === "FAIL") tally.fail++;
  else if (status === "ACCEPTED_RESIDUAL") tally.residual++;
  else if (status === "NOT_EXECUTED") tally.notExecuted++;
  else if (TAG === "real") { if (opts.st) tally.realPass++; else tally.noTagPass++; }
  else tally.stubPass++;
  flow.push({ engine, tag: TAG, status, name, detail, ...(opts.attribution ? { attribution: opts.attribution } : {}) });
  console.log(`${status} [${engine}/${TAG}] ${name}${detail ? " :: " + detail : ""}`);
  if (status === "FAIL") results.push({ ok: false, name: `[${engine}] ${name}`, detail });
};
const check = (engine, ok, name, detail = "", opts = {}) => frec(engine, ok ? "PASS" : "FAIL", name, detail, opts);
const GOOGLE_HOST = /(^|\.)(google-analytics\.com|googletagmanager\.com|google\.com|googleadservices\.com|doubleclick\.net|analytics\.google\.com)$/;
const isCollect = (u) => /(^|\.)(google-analytics\.com|google\.com|analytics\.google\.com|doubleclick\.net)$/.test(u.hostname) && (/collect/.test(u.pathname) || u.searchParams.has("en"));
// googletagmanager.com /td and /a are Google tag beacons (not gtag/js). They are always aborted; they are tracked apart from collect requests
// (their URLs are not payloads with dl/dr) but counted wherever a check says "0 requests sent".
const isBeacon = (u) => /(^|\.)googletagmanager\.com$/.test(u.hostname) && /^\/(td|a)(\/|$)/.test(u.pathname);
const sent = (st) => st.collects.length + st.beacons.length;
// A leak is a synthetic VALUE marker, never the mere presence of a q or utm_ key or a (redacted) value.
const VALUE_MARKERS = ["SECRET", "synthetic-q", "synthetic-utm", "synthetic-ref", "synthetic-fragment", SECRET_JA, encodeURIComponent(SECRET_JA)];
const markerIn = (text) => { const t = String(text ?? ""); for (const m of VALUE_MARKERS) { const i = t.indexOf(m); if (i >= 0) return { marker: m, snippet: t.slice(Math.max(0, i - 12), i + m.length + 12) }; } return null; };
const safeDecode = (v) => { try { return decodeURIComponent(v); } catch { return v; } };
// Returns [{field, event, marker, snippet}]. field is the parameter NAME (dl, dr, ep.search_term, en, referer, body[i]:param, url-path, url-host).
function findLeaks(c) {
  const out = [];
  const add = (field, text) => { const h = markerIn(text) ?? markerIn(safeDecode(String(text ?? ""))); if (h) out.push({ field, event: c.params.en ?? "-", ...h }); };
  for (const [k, v] of Object.entries(c.params)) { add(k, k); add(k, v); }
  add("url-path", c.path);
  add("url-host", c.host);
  add("referer", c.referer);
  String(c.body ?? "").split("\n").forEach((line, i) => {
    if (!line) return;
    const parsed = [...new URLSearchParams(line)];
    if (!parsed.length) add(`body[${i}]`, line);
    for (const [k, v] of parsed) { add(`body[${i}]:${k}`, k); add(`body[${i}]:${k}`, v); }
  });
  return out;
}
// Informational only, never a FAIL: params whose value contains a q= or utm_ key, and whether the q value is (redacted).
function describeKeyOnly(c) {
  const notes = [];
  for (const [k, v] of Object.entries(c.params)) {
    const val = String(v);
    const q = val.match(/[?&#]q=([^&#]*)/);
    if (q) notes.push(`${k} has q key, q value ${safeDecode(q[1]) === "(redacted)" ? "is (redacted)" : "is not (redacted)"}`);
    if (/[?&#]utm_/.test(val)) notes.push(`${k} has utm_ key`);
    if (/[?#]/.test(val)) notes.push(`${k} contains ? or #`);
  }
  return notes;
}
const fmtLeak = (c, i, l) => `collect[${i}] ${c.action ?? "?"} host=${c.host} en=${l.event} param=${l.field} marker=${l.marker} snippet="${l.snippet}"`;

async function launchEngine(name) {
  try {
    if (name === "chromium") return await chromium.launch({ executablePath: process.env.ADP_CHROMIUM || undefined, args: ["--no-sandbox"] });
    if (name === "webkit") return await webkit.launch({ executablePath: process.env.ADP_WEBKIT || undefined });
    return { error: `unknown engine ${name}` };
  } catch (e) {
    return { error: String(e.message ?? e).split("\n")[0] };
  }
}

async function session(browser, { stored, viewport } = {}) {
  const context = await browser.newContext({ locale: "en-US", viewport: viewport ?? { width: 1280, height: 800 } });
  if (stored) await context.addInitScript(([k, v]) => { try { if (!localStorage.getItem(k)) localStorage.setItem(k, v); } catch {} }, ["adp-analytics-consent", JSON.stringify({ v: CONSENT_VERSION, state: stored })]);
  // st.log records every collect/beacon at the moment the browser initiates it (context "request" event), with a monotonic sequence number and
// the harness action that was running. The route handler below records later (after awaiting the headers), so it is not used for ordering.
const st = { google: [], collects: [], beacons: [], loaderStatus: null, aborted: 0, log: [], seq: 0, action: "start", page: null };
  context.on("request", (req) => {
    let u;
    try { u = new URL(req.url()); } catch { return; }
    if (!GOOGLE_HOST.test(u.hostname) || !(isCollect(u) || isBeacon(u))) return;
    let frame = "";
    try { frame = req.frame().url(); } catch {}
    st.log.push({ seq: ++st.seq, t: Date.now(), action: st.action, kind: isBeacon(u) ? "beacon" : "collect", host: u.hostname, en: u.searchParams.get("en"), frame: frame.replace(/^https?:\/\/[^/]+/, "").split(/[?#]/)[0] });
  });
  await context.route("**/*", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    if (url.protocol === "data:" || url.protocol === "blob:" || /^(localhost|127\.0\.0\.1)$/.test(url.hostname)) return route.continue();
    if (GOOGLE_HOST.test(url.hostname)) {
      const rec = { method: req.method(), url: req.url(), host: url.hostname, path: url.pathname, params: Object.fromEntries(url.searchParams), referer: (await req.allHeaders())["referer"] ?? null, body: req.postData() ?? "", action: st.action, at: Date.now() };
      st.google.push(rec);
      if (url.hostname === "www.googletagmanager.com" && url.pathname === "/gtag/js") {
        if (TAG === "real") {
          try {
            const r = await route.fetch({ timeout: 15000 });
            st.loaderStatus = r.status();
            if (r.status() === 200) realLoaderLoaded = true;
            return route.fulfill({ response: r });
          } catch (e) {
            st.loaderStatus = "error:" + String(e.message ?? e).split("\n")[0];
            return route.abort();
          }
        }
        st.loaderStatus = 200;
        return route.fulfill({ status: 200, contentType: "application/javascript", body: STUB_GTAG });
      }
      if (isCollect(url)) st.collects.push(rec);
      else if (isBeacon(url)) st.beacons.push(rec);
      st.aborted++;
      return route.abort();
    }
    return route.abort();
  });
  const page = await context.newPage();
  return { context, page, st };
}
// ACCEPTED_RESIDUAL only for exactly one WebKit real-tag collect page_view initiated by the withdraw click or the first navigation away. Anything else is a FAIL.
const acceptedResidual = (engine, loaderOk, after) => engine === "webkit" && TAG === "real" && loaderOk && after.length === 1 && after[0].kind === "collect" && after[0].en === "page_view" && ["withdraw-click", "after-withdraw-navigate-updates"].includes(after[0].action);
const act = (st, name) => { st.action = name; };
const fmtLog = (l) => `#${l.seq} ${l.action} ${l.kind}:${l.en ?? "-"}@${l.host} page=${l.frame}`;
const rich = (base) => `${base}updates/?q=synthetic-q-SECRET&utm_source=synthetic-utm-SECRET&utm_campaign=synthetic#synthetic-fragment-SECRET`;
const REF = "https://referrer.example/x?q=synthetic-ref-SECRET";
const pv = (st) => st.collects.filter((c) => c.params.en === "page_view");
const leaky = (st) => st.collects.filter((c) => findLeaks(c).length > 0);
const leakDetail = (st, from = 0) => {
  const leaks = st.collects.flatMap((c, i) => findLeaks(c).map((l) => fmtLeak(c, i, l) + (i < from ? " [carried over from an earlier step]" : "")));
  const notes = st.collects.flatMap((c, i) => describeKeyOnly(c).map((n) => `collect[${i}] en=${c.params.en} ${n}`));
  return `${leaks.length ? "REAL_VALUE_SENT: " + leaks.join(" | ") : "KEY_ONLY: no synthetic value marker found"}${notes.length ? " key-only notes (informational): " + notes.join("; ") : ""}`;
};

async function runEngine(engine) {
  const browser = await launchEngine(engine);
  if (browser.error) {
    for (const n of ["0 Google requests before consent", "0 Google requests after reject", "one page_view and no duplicate", "no query/utm/referrer query in dl/dr", "0 requests after withdrawal", "search unaffected", "consent bar equal buttons, non-modal"]) frec(engine, "NOT_EXECUTED", n, `browser unavailable: ${browser.error}`);
    return;
  }
  try {
    // 1. before consent (query, utm, fragment, external referrer)
    let s = await session(browser);
    await s.page.goto(rich(BASE), { waitUntil: "load", referer: REF });
    await s.page.waitForTimeout(1500);
    check(engine, s.st.google.length === 0, "0 Google requests before consent (rich URL, external referrer with query)", `google requests=${s.st.google.length}`);
    const bar = s.page.locator("#adp-consent");
    check(engine, await bar.isVisible(), "consent bar visible before a choice");
    const btns = await s.page.locator("#adp-consent button").evaluateAll((els) => els.map((e) => { const r = e.getBoundingClientRect(); return { cls: e.className, w: Math.round(r.width), h: Math.round(r.height), fs: getComputedStyle(e).fontSize, bg: getComputedStyle(e).backgroundColor, color: getComputedStyle(e).color }; }));
    check(engine, btns.length === 2 && btns[0].cls === btns[1].cls && btns[0].h === btns[1].h && btns[0].fs === btns[1].fs && btns[0].bg === btns[1].bg && btns[0].color === btns[1].color, "Accept and Reject have the same class, height, font size and colors", JSON.stringify(btns));
    const modal = await s.page.evaluate(() => ({ dialog: !!document.querySelector("dialog[open],[role=dialog],[aria-modal=true]"), main: (() => { const r = document.getElementById("main").getBoundingClientRect(); return r.height > 100; })(), pos: getComputedStyle(document.getElementById("adp-consent")).position, inert: !!document.querySelector("[inert]") }));
    check(engine, !modal.dialog && modal.main && !modal.inert, "consent bar is non-modal (no dialog, nothing inert, article area laid out)", JSON.stringify(modal));
    const linkOk = await s.page.locator("main a[href]").first().isEnabled().catch(() => false);
    check(engine, linkOk, "article links stay usable while the bar is open");
    await s.context.close();
    // 2. reject
    s = await session(browser);
    await s.page.goto(rich(BASE), { waitUntil: "load", referer: REF });
    await s.page.locator('#adp-consent [data-adp-consent="denied"]').click();
    await s.page.waitForTimeout(1200);
    await s.page.reload({ waitUntil: "load" });
    await s.page.goto(`${BASE}about/`, { waitUntil: "load" });
    await s.page.waitForTimeout(1200);
    check(engine, s.st.google.length === 0, "0 Google requests after reject, reload and navigation", `google requests=${s.st.google.length}`);
    check(engine, !(await s.page.locator("#adp-consent").isVisible()), "consent bar stays closed after reject");
    await s.context.close();
    // 3. accept: single page_view, sanitized dl/dr
    s = await session(browser);
    await s.page.goto(rich(BASE), { waitUntil: "load", referer: REF });
    act(s.st, "accept");
    await s.page.locator('#adp-consent [data-adp-consent="granted"]').click();
    await s.page.waitForTimeout(TAG === "real" ? 5000 : 2000);
    const loaderOk = s.st.loaderStatus === 200;
    if (TAG === "real" && !loaderOk) {
      for (const n of ["one page_view and no duplicate", "no query/utm/referrer query in dl/dr", "0 requests after withdrawal (real tag)"]) frec(engine, "NOT_EXECUTED", n, `real gtag.js not fetched, status=${s.st.loaderStatus}`);
    } else {
      const byHost = {};
      for (const c of pv(s.st)) byHost[c.host] = (byHost[c.host] ?? 0) + 1;
      check(engine, pv(s.st).length >= 1 && Object.values(byHost).every((n) => n === 1), "one page_view per destination, no duplicate (no automatic page_view)", JSON.stringify(byHost), { st: s.st });
      check(engine, s.st.collects.length > 0 && leaky(s.st).length === 0, "no query, utm, fragment or referrer query in any collect request", `${leakDetail(s.st)} || ${s.st.collects.map((c) => `${c.params.en} dl=${c.params.dl} dr=${c.params.dr ?? ""}`).join(" | ")}`, { st: s.st });
      check(engine, s.st.google.every((g) => g.referer === null || g.referer === new URL(BASE).origin + "/"), "Google requests carry no Referer beyond the origin", [...new Set(s.st.google.map((g) => String(g.referer)))].join(","), { st: s.st });
    }
    // 4. search still works with the tag active
    if (!(TAG === "real" && !loaderOk)) {
      const before = s.st.collects.length;
      act(s.st, "search");
      await s.page.goto(`${BASE}`, { waitUntil: "load" });
      if (await s.page.locator("#search-toggle").isVisible().catch(() => false)) await s.page.locator("#search-toggle").click();
      await s.page.locator("#gs-q").fill("synthetic-search-SECRET");
      await s.page.locator("#global-search").evaluate((f) => f.requestSubmit());
      await s.page.waitForURL(/updates\/\?q=/);
      await s.page.waitForTimeout(TAG === "real" ? 4000 : 1500);
      const url = s.page.url();
      // In analytics builds the site keeps the term out of the address (UpdatesPage.astro) and still applies it.
      const state = await s.page.evaluate(() => ({ inputs: [...document.querySelectorAll("input")].map((i) => i.value), text: document.querySelector("main").innerText.length }));
      check(engine, !/SECRET/.test(url) && state.inputs.includes("synthetic-search-SECRET") && state.text > 50, "search still works with analytics accepted (term applied, results page renders, address has no term)", `${url} inputs=${JSON.stringify(state.inputs)}`, { st: s.st });
      const fresh = s.st.collects.slice(before);
      check(engine, leaky(s.st).length === 0, "search term never reaches a collect request", `step 4 new collects=${fresh.length} (check is cumulative over step 3 and step 4 collects, index < ${before} is step 3) ${leakDetail(s.st, before)}`, { st: s.st });
    }
    // 5. withdrawal from the Privacy page
    // Assertion: no collect or beacon request is INITIATED after the withdrawal action completed. Requests initiated before it (for example the
    // second destination of a page_view of the Privacy page) are legitimate and reported apart. Ordering uses the request-initiation log (st.log).
    act(s.st, "privacy-load");
    await s.page.goto(`${BASE}privacy/`, { waitUntil: "load" });
    await s.page.waitForTimeout(TAG === "real" ? 3000 : 1000);
    const n0 = sent(s.st);
    const seq0 = s.st.seq;
    act(s.st, "withdraw-click");
    // The click handler stores "denied" and reloads the page (location.reload()). Wait for that reload with the page 'load' event, not a fixed timeout.
    // Requests the reload itself causes (including a hit flushed at pagehide) are initiated after the click and stay in the "after withdrawal" set.
    const reloaded = s.page.waitForEvent("load");
    await s.page.locator('[data-adp-consent-settings] [data-adp-consent="denied"]').click();
    const markSeq = s.st.seq; // everything initiated up to the end of the click belongs to before the withdrawal took effect
    await reloaded;
    act(s.st, "after-withdraw-navigate-updates");
    await s.page.goto(`${BASE}updates/`, { waitUntil: "load" });
    const link = s.page.locator("a[data-adp-link-kind]").first();
    if (await link.count()) { act(s.st, "after-withdraw-tracked-link"); await link.evaluate((a) => { a.removeAttribute("target"); a.addEventListener("click", (e) => e.preventDefault(), true); }); await link.click({ force: true }); }
    act(s.st, "after-withdraw-navigate-about");
    await s.page.goto(`${BASE}about/`, { waitUntil: "load" });
    await s.page.waitForTimeout(TAG === "real" ? 4000 : 1500);
    act(s.st, "end");
    const lateBefore = s.st.log.filter((l) => l.seq > seq0 && l.seq <= markSeq);
    const afterMark = s.st.log.filter((l) => l.seq > markSeq);
    const attribution = { total: s.st.log.length, atSnapshot: seq0, atWithdrawComplete: markSeq, sequence: s.st.log };
    if (TAG === "real" && !loaderOk) frec(engine, "NOT_EXECUTED", "0 requests after withdrawal", "real gtag.js not fetched");
    else if (acceptedResidual(engine, loaderOk, afterMark)) frec(engine, "ACCEPTED_RESIDUAL", "0 collect requests after withdrawal (settings on Privacy page, then pages and a tracked link)", `strict reading not met, accepted: one already-queued page_view flushed by WebKit while leaving the page after withdrawal. entry: ${fmtLog(afterMark[0])} initiated before withdrawal=${markSeq} sequence=[${s.st.log.map(fmtLog).join("; ")}]`, { st: s.st, attribution });
    else check(engine, afterMark.length === 0, "0 collect requests after withdrawal (settings on Privacy page, then pages and a tracked link)", `initiated before withdrawal=${markSeq}${lateBefore.length ? ` (of which ${lateBefore.length} initiated between the counter snapshot and the click completing: ${lateBefore.map(fmtLog).join("; ")})` : ""} initiated after withdrawal=${afterMark.length}${afterMark.length ? ` [${afterMark.map(fmtLog).join("; ")}]` : ""} snapshot-counter before=${n0} after=${sent(s.st)} beacons=${s.st.beacons.length} sequence=[${s.st.log.map(fmtLog).join("; ")}]`, { st: s.st, attribution });
    await s.context.close();
    // 6. accept then withdraw in the same tick (pending event must not be sent)
    s = await session(browser);
    await s.page.goto(rich(BASE), { waitUntil: "load", referer: REF });
    act(s.st, "accept-and-withdraw-same-tick");
    await s.page.evaluate(() => { document.querySelector('#adp-consent [data-adp-consent="granted"]').click(); document.querySelector('#adp-consent [data-adp-consent="denied"]')?.click(); document.querySelectorAll('[data-adp-consent="denied"]').forEach((b) => b.click()); });
    await s.page.waitForTimeout(TAG === "real" ? 5000 : 2000);
    if (TAG === "real" && s.st.loaderStatus !== 200) frec(engine, "NOT_EXECUTED", "0 collect requests when withdrawn immediately after accepting", `real gtag.js not fetched, status=${s.st.loaderStatus}`);
    else check(engine, sent(s.st) === 0, "0 collect requests when withdrawn immediately after accepting (queued page_view discarded)", `collects=${s.st.collects.length} loader=${s.st.loaderStatus}`, { st: s.st });
    await s.context.close();
    // 7. dev/preview-like builds
    for (const [label, b] of [["build without measurement ID", BASE_NOID], ["preview deployment build with ID", BASE_PREVIEW]]) {
      if (!b) { frec(engine, "NOT_EXECUTED", `0 requests, ${label}`, "base URL not provided"); continue; }
      s = await session(browser, { stored: "granted" });
      await s.page.goto(rich(b), { waitUntil: "load", referer: REF });
      await s.page.waitForTimeout(1200);
      const barCount = await s.page.locator("#adp-consent").count();
      check(engine, s.st.google.length === 0 && barCount === 0, `0 Google requests and no consent bar, ${label} (stored consent granted)`, `google=${s.st.google.length} bar=${barCount}`);
      await s.context.close();
    }
    // 8. screenshots
    if (SHOTS) {
      fs.mkdirSync(SHOTS, { recursive: true });
      for (const [lang, prefix] of [["en", ""], ["ja", "ja/"]]) {
        for (const [vp, size] of [["desktop", { width: 1280, height: 800 }], ["mobile", { width: 390, height: 844 }]]) {
          s = await session(browser, { viewport: size });
          await s.page.goto(`${BASE}${prefix}`, { waitUntil: "load" });
          await s.page.waitForTimeout(500);
          await s.page.screenshot({ path: `${SHOTS}/consent-bar-${lang}-${vp}-${engine}.png` });
          await s.context.close();
        }
      }
      frec(engine, "PASS", "screenshots written", SHOTS);
    }
  } finally {
    await browser.close();
  }
}
for (const e of ENGINES) await runEngine(e);
if (TAG === "real") {
  // The real tag needs googletagmanager.com. State it explicitly so the report cannot be read as a pass.
  console.log("real tag mode: scenarios that need the real gtag.js are NOT_EXECUTED when the loader status is not 200");
  console.log(`real tag mode: real gtag.js loaded (status 200) in this run = ${realLoaderLoaded}. ${realLoaderLoaded ? "" : "NO_TAG_LOADED: no line above is evidence about the real tag. "}Engines not run are listed as NOT_EXECUTED.`);
}

const out = { base: BASE, chromium_args: process.env.ADP_CHROMIUM_ARGS ?? "", chromium_executable: executablePath ?? "playwright default", document_referrer_seen: docReferrerSeen, requests: captured, external_hosts: [...new Set(external.map((e) => e.host))], storage, results, flow };
if (process.env.ADP_RESULTS) fs.writeFileSync(process.env.ADP_RESULTS, JSON.stringify(out, null, 2));
const failed = results.filter((r) => !r.ok).length;
// Exit code: 1 when any check failed. In real mode 2 when no check failed but some check could not be evaluated (NOT_EXECUTED) or no real-tag
// check passed, so a run that did not exercise the real tag is never mistaken for success. 0 otherwise.
if (REAL_MODE) {
  console.log(`real tag counts: real-tag PASS=${tally.realPass}, no-tag-expected PASS=${tally.noTagPass}, stub-only (not real tag)=${tally.stubOnly}, ACCEPTED_RESIDUAL=${tally.residual}, NOT_EXECUTED=${tally.notExecuted}, FAIL=${failed}`);
  console.log(failed ? `${failed} failed` : tally.notExecuted > 0 || tally.realPass === 0 ? "no failures, but the real tag run is incomplete (NOT_EXECUTED present or no real-tag PASS)" : "no failures; every real-tag check was executed");
} else {
  console.log(`${tally.stubPass} passed (local stub tag), ACCEPTED_RESIDUAL=${tally.residual}, ${failed} failed`);
}
process.exit(failed ? 1 : REAL_MODE && (tally.notExecuted > 0 || tally.realPass === 0) ? 2 : 0);
