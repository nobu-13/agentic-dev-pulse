// Real-browser acceptance of the official build of the registered (APPROVED) data. Not run by Vitest. Plain node:
//   cd site && npm i --no-save playwright
//   build: python3 ../scripts/approved_content_build_verify.py   (writes dist-test/prod-fake-id with the fake ID G-FAKETEST01)
//   serve: mkdir -p dist-test/pages-root && cp -r dist-test/prod-fake-id dist-test/pages-root/agentic-dev-pulse
//          python3 tests/browser/pages_like_server.py dist-test/pages-root 4410 &
//   run:   ADP_BASE_URL=http://localhost:4410/agentic-dev-pulse/ [ADP_CHROMIUM=<chrome>] [ADP_SHOT_DIR=<dir>] node tests/browser/approved-acceptance.playwright.mjs
// Every request that is not to the local server is aborted (page.route), so nothing reaches Google or any other host; the
// attempted URLs are recorded. Widths 360, 375, 390, 768, 1440 in EN and JA. Exit code 1 when any check fails. Writes JSON
// results to ADP_RESULTS (optional).
import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright";
import { CONSENT_VERSION } from "./consent-version.mjs";

const BASE = process.env.ADP_BASE_URL ?? "http://localhost:4410/agentic-dev-pulse/";
const ORIGIN = new URL(BASE).origin;
const WIDTHS = (process.env.ADP_WIDTHS ?? "360,375,390,768,1440").split(",").map(Number);
const SHOTS = process.env.ADP_SHOT_DIR ?? null;
const PAGES = {
  dashboard: "",
  latest: "updates/",
  timeline: "packages/aidlc/",
  release: "updates/aidlc-release-v2.12.0/",
  tagonly: "updates/aidlc-tag-v2.1.4/",
  metaonly: "updates/aidlc-metadata-only-v0.1.0/",
  longterms: "updates/aidlc-release-v2.11.4/",
  privacy: "privacy/",
};

const results = [];
const rec = (ok, name, detail = "") => {
  results.push({ ok, name, detail: String(detail).slice(0, 400) });
  console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? " :: " + String(detail).slice(0, 200) : ""}`);
};

const launch = { args: ["--no-sandbox"] };
if (process.env.ADP_CHROMIUM) launch.executablePath = process.env.ADP_CHROMIUM;
const browser = await chromium.launch(launch);
console.log("browser", browser.version());
if (SHOTS) fs.mkdirSync(SHOTS, { recursive: true });
const external = [];

async function open(width, url, opts = {}) {
  const ctx = await browser.newContext({ viewport: { width, height: opts.height ?? 900 } });
  await ctx.route("**/*", (route) => {
    const u = route.request().url();
    if (u.startsWith(ORIGIN)) return route.continue();
    external.push(u);
    return route.abort();
  });
  if (opts.consent) await ctx.addInitScript((v) => localStorage.setItem("adp-analytics-consent", v), opts.consent);
  const page = await ctx.newPage();
  const errs = [];
  const reqs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  page.on("console", (m) => m.type() === "error" && !/net::ERR_FAILED|Failed to load resource/.test(m.text()) && errs.push(m.text()));
  page.on("request", (r) => reqs.push(r.url()));
  await page.goto(url, { waitUntil: "load" });
  return { ctx, page, errs, reqs };
}
const google = (urls) => urls.filter((u) => /google|gtag|doubleclick/.test(u));

// 1. layout at every width, EN and JA
for (const lang of ["", "ja/"]) {
  for (const w of WIDTHS) {
    for (const [key, p] of Object.entries(PAGES)) {
      const { ctx, page, errs, reqs } = await open(w, BASE + lang + p);
      const label = `${lang || "en/"}${key} @${w}`;
      const m = await page.evaluate(() => {
        const vw = document.documentElement.clientWidth;
        const over = document.documentElement.scrollWidth - vw;
        // The part of an element a reader can see: its box clipped by every ancestor that clips (overflow other than visible).
        // An element that is clipped away completely (collapsed panels, the visually hidden skip link) is not visible.
        const visibleRect = (e) => {
          let r = e.getBoundingClientRect();
          let x1 = r.left, y1 = r.top, x2 = r.right, y2 = r.bottom;
          for (let a = e.parentElement; a && a !== document.documentElement; a = a.parentElement) {
            const cs = getComputedStyle(a);
            if (cs.overflowX !== "visible" || cs.overflowY !== "visible" || cs.clipPath !== "none") {
              const q = a.getBoundingClientRect();
              x1 = Math.max(x1, q.left); y1 = Math.max(y1, q.top); x2 = Math.min(x2, q.right); y2 = Math.min(y2, q.bottom);
            }
          }
          const cs = getComputedStyle(e);
          if (cs.clip && cs.clip !== "auto" && cs.position === "absolute") return null;
          return x2 - x1 > 1 && y2 - y1 > 1 ? { left: x1, top: y1, right: x2, bottom: y2, raw: r } : null;
        };
        const shown = (e) => {
          for (let a = e; a; a = a.parentElement) {
            const cs = getComputedStyle(a);
            if (a.hasAttribute("hidden") || cs.display === "none" || cs.visibility === "hidden" || cs.opacity === "0") return false;
            // content of a closed <details> is not rendered, although Chrome still reports layout boxes for it
            const d = a.parentElement;
            if (d && d.tagName === "DETAILS" && !d.open && a.tagName !== "SUMMARY") return false;
          }
          return true;
        };
        const wide = [...document.querySelectorAll("body *")].filter((e) => {
          if (e.matches(".skip, .skip *")) return false; // skip link: off-screen until focused (checked separately by the existing script)
          if (!shown(e)) return false;
          const v = visibleRect(e);
          if (!v) return false;
          return v.right > vw + 1 || v.left < -1;
        }).slice(0, 5).map((e) => e.tagName.toLowerCase() + "." + String(e.className).slice(0, 40));
        // overlapping text: visible leaf text boxes that intersect (fixed overlays such as the consent bar excluded)
        const leaves = [...document.querySelectorAll("body *")].filter((e) => {
          if (![...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) return false;
          if (!shown(e)) return false;
          for (let a = e; a; a = a.parentElement) if (getComputedStyle(a).position === "fixed") return false;
          return true;
        }).map((e) => [e, visibleRect(e)]).filter(([, v]) => v && v.top < 3000).slice(0, 600)
          // per-line boxes of the element's own text (an inline element that wraps has a union box wider than its text)
          .map(([e, v]) => [e, [...e.childNodes].filter((n) => n.nodeType === 3 && n.textContent.trim()).flatMap((n) => {
            const rg = document.createRange(); rg.selectNodeContents(n);
            return [...rg.getClientRects()].map((q) => ({ left: Math.max(q.left, v.left), right: Math.min(q.right, v.right), top: Math.max(q.top, v.top), bottom: Math.min(q.bottom, v.bottom) }))
              .filter((q) => q.right - q.left > 1 && q.bottom - q.top > 1);
          })]);
        const hits = [];
        for (let i = 0; i < leaves.length && hits.length < 5; i++) for (let j = i + 1; j < leaves.length && hits.length < 5; j++) {
          const [a, la] = leaves[i], [b, lb] = leaves[j];
          if (a.contains(b) || b.contains(a)) continue;
          const hit = la.some((ra) => lb.some((rb) => Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left) > 2 && Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top) > 2));
          if (hit) hits.push(`${a.tagName}.${String(a.className).slice(0, 20)}~${b.tagName}.${String(b.className).slice(0, 20)} "${a.textContent.trim().slice(0, 20)}"/"${b.textContent.trim().slice(0, 20)}"`);
        }
        const banner = !!document.querySelector("[data-banner]");
        return { over, wide, hits, banner, lang: document.documentElement.lang };
      });
      rec(m.over <= 0, `no horizontal overflow ${label}`, `overflow=${m.over}`);
      rec(m.wide.length === 0, `no element outside the viewport ${label}`, m.wide.join(" | "));
      rec(m.hits.length === 0, `no overlapping text ${label}`, m.hits.join(" | "));
      rec(!m.banner, `no preview banner ${label}`);
      rec(m.lang === (lang ? "ja" : "en"), `html lang ${label}`, m.lang);
      rec(errs.length === 0, `no console errors ${label}`, errs.join("|"));
      rec(google(reqs).length === 0, `no Google request before consent ${label}`, google(reqs).join(" "));
      if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${lang ? "ja" : "en"}-${key}-${w}.jpg`), type: "jpeg", quality: 40 });
      await ctx.close();
    }
  }
}

// 2. navigation and language switch
for (const w of [360, 768]) {
  const { ctx, page } = await open(w, BASE);
  const toggle = page.locator("#menu-toggle");
  if (await toggle.isVisible()) {
    await toggle.click();
    rec((await toggle.getAttribute("aria-expanded")) === "true" && (await page.locator("#sidebar a.nav-item").first().isVisible()), `menu opens and shows navigation @${w}`);
    await page.keyboard.press("Escape");
    rec((await toggle.getAttribute("aria-expanded")) === "false", `Escape closes the menu @${w}`);
  } else rec(await page.locator("#sidebar a.nav-item").first().isVisible(), `navigation visible without a menu @${w}`);
  await ctx.close();
}
{
  const { ctx, page } = await open(1440, BASE);
  rec(await page.locator("#sidebar a.nav-item").first().isVisible(), "sidebar navigation visible @1440");
  await ctx.close();
}
for (const key of ["dashboard", "latest", "release", "tagonly", "metaonly", "privacy"]) {
  const p = PAGES[key];
  const { ctx, page } = await open(1440, BASE + p);
  await page.locator("a[data-lang-switch]").first().click();
  await page.waitForLoadState();
  const ja = new URL(page.url()).pathname;
  rec(ja === new URL(BASE).pathname + "ja/" + p, `language switch en to ja keeps ${key}`, ja);
  await page.locator("a[data-lang-switch]").first().click();
  await page.waitForLoadState();
  rec(new URL(page.url()).pathname === new URL(BASE).pathname + p, `language switch ja to en keeps ${key}`, new URL(page.url()).pathname);
  await ctx.close();
}

// 3. article content: Tag-only, Metadata-only, evidence, approval wording
{
  const { ctx, page } = await open(1440, BASE + PAGES.tagonly);
  const links = await page.locator("a").evaluateAll((as) => as.map((a) => a.href));
  rec(links.some((h) => /github\.com\/awslabs\/aidlc-workflows\/commit\/[0-9a-f]{40}$/.test(h)), "Tag-only links the fixed commit of the tag");
  rec(!links.some((h) => h.includes("/releases/tag/")), "Tag-only has no releases/tag link");
  rec((await page.content()).includes("no GitHub Release exists"), "Tag-only says no GitHub Release exists (EN)");
  rec((await page.locator("#evidence, [id^=evidence]").count()) > 0, "Tag-only article has an evidence section");
  await ctx.close();
}
{
  const { ctx, page } = await open(375, BASE + "ja/" + PAGES.metaonly);
  rec((await page.content()).includes("分析なし。"), "Metadata-only says not analyzed (JA)");
  await ctx.close();
}
{
  const { ctx, page } = await open(1440, BASE + PAGES.release);
  const ev = await page.locator("#evidence a[href^='https://github.com/']").count();
  rec(ev > 0, "formal release article links its evidence on github.com", `links=${ev}`);
  rec((await page.content()).includes("Approved for publication"), "review status reads Approved for publication (EN)");
  await ctx.close();
}

// 4. search, filters and paging on Latest Updates
for (const w of [1440, 375]) {
  const { ctx, page } = await open(w, BASE + "updates/");
  const visible = () => page.locator("#updates > *:not([hidden])").count();
  const first = await visible();
  if (w < 768 && (await page.locator("#filter-toggle").isVisible())) await page.locator("#filter-toggle").click();
  await page.fill("#f-search", "v2.12.0");
  await page.waitForTimeout(200);
  const one = await visible();
  rec(one >= 1 && one < first, `search narrows the list @${w}`, `${first} -> ${one}`);
  await page.fill("#f-search", "zzzz-no-such-text");
  await page.waitForTimeout(200);
  rec((await visible()) === 0 && (await page.locator("#no-match").isVisible()), `search without a match shows the notice @${w}`);
  await page.fill("#f-search", "");
  const states = await page.locator("#f-state option").evaluateAll((o) => o.map((x) => x.value).filter(Boolean));
  let narrowed = false;
  for (const s of states) { await page.selectOption("#f-state", s); await page.waitForTimeout(100); if ((await visible()) < first || (await visible()) === 0) narrowed = true; }
  await page.selectOption("#f-state", "");
  rec(narrowed, `analysis state filter narrows the list @${w}`, states.join(","));
  const next = page.locator(".pager a[rel=next], .pager [data-page-next], .pager button").last();
  if (await next.count()) {
    const before = await page.locator("#updates > *:not([hidden]) [data-update-id], #updates > *:not([hidden])").first().getAttribute("data-update-id");
    await next.click();
    await page.waitForTimeout(200);
    const after = await page.locator("#updates > *:not([hidden])").first().getAttribute("data-update-id");
    rec(before !== after, `pager shows another page @${w}`, `${before} -> ${after}`);
  } else rec(first === 34, `all items on one page when there is no pager control @${w}`, `visible=${first}`);
  await ctx.close();
}

// 5. consent and analytics (all external requests aborted)
{
  external.length = 0;
  const { ctx, page, reqs } = await open(390, BASE);
  const bar = page.locator("#adp-consent");
  await page.waitForTimeout(300);
  rec(await bar.isVisible(), "consent bar visible before any choice @390");
  rec(google(reqs).length === 0, "no Google request before a choice");
  const buttons = await bar.locator("button[data-adp-consent]").allTextContents();
  rec(buttons.length === 2, "consent bar has two choices", buttons.join(" / "));
  // reject
  await bar.locator('button[data-adp-consent="denied"]').click();
  await page.waitForTimeout(300);
  rec(google(reqs).length === 0 && (await page.evaluate(() => localStorage.getItem("adp-analytics-consent") ?? "")).includes("denied"), "reject stores denied and sends nothing");
  await page.reload();
  rec(!(await bar.isVisible()), "after reject the bar stays hidden on reload");
  await ctx.close();
}
{
  const { ctx, page, reqs, errs } = await open(1440, BASE + "updates/?q=secret-term");
  await page.waitForTimeout(300);
  await page.locator('#adp-consent button[data-adp-consent="granted"]').click();
  await page.waitForTimeout(800);
  const g = google(reqs);
  rec(g.some((u) => u.includes("googletagmanager.com/gtag/js") && u.includes("G-FAKETEST01")), "accept requests gtag.js with the fake ID only (aborted)", g.join(" "));
  rec(!g.some((u) => u.includes("secret-term")), "no Google request carries the search query");
  rec(!reqs.some((u) => /G-(?!FAKETEST01)[A-Z0-9]{6,}/.test(u)), "no request names a real measurement ID");
  rec(errs.length === 0, "page has no uncaught error when gtag.js is blocked", errs.join("|"));
  await page.fill("#f-search", "v2.11");
  await page.waitForTimeout(200);
  rec((await page.locator("#updates > *:not([hidden])").count()) > 0, "search still works after a blocked gtag.js load");
  await ctx.close();
}
{
  const { ctx, page, reqs } = await open(1440, BASE + "privacy/", { consent: JSON.stringify({ v: CONSENT_VERSION, state: "granted" }) });
  await page.waitForTimeout(500);
  const ctrl = page.locator('[data-adp-consent-settings] button[data-adp-consent="denied"]').first();
  if (await ctrl.count()) {
    await ctrl.click();
    await page.waitForTimeout(300);
    const st = await page.evaluate(() => ({ c: localStorage.getItem("adp-analytics-consent"), dis: Object.keys(window).filter((k) => k.startsWith("ga-disable-")).map((k) => [k, window[k]]) }));
    rec(String(st.c).includes("denied"), "withdrawal on the Privacy page stores denied", JSON.stringify(st));
    rec(st.dis.some(([k, v]) => k === "ga-disable-G-FAKETEST01" && v === true), "withdrawal sets ga-disable for the fake ID", JSON.stringify(st.dis));
  } else rec(false, "withdrawal control found on the Privacy page");
  rec(google(reqs).every((u) => u.includes("G-FAKETEST01") || !/[?&]id=G-/.test(u)), "Privacy page requests name only the fake ID");
  await ctx.close();
}

await browser.close();
const summary = { total: results.length, passed: results.filter((r) => r.ok).length, failed: results.filter((r) => !r.ok).length,
  external_attempted: [...new Set(external)].slice(0, 50), browser: "chromium" };
console.log(JSON.stringify(summary));
if (process.env.ADP_RESULTS) fs.writeFileSync(process.env.ADP_RESULTS, JSON.stringify({ summary, results }, null, 2) + "\n");
process.exit(summary.failed ? 1 : 0);
