// Browser checks for the dashboard UI (not run by Vitest; needs a browser). Run with plain node:
//   cd site && npm i --no-save playwright && npx playwright install chromium   (package.json stays unchanged)
//   build and serve the sites, then
//   ADP_SITES='final=http://localhost:4401/,tmpl=http://localhost:4402/,many=http://localhost:4403/,zeta=http://localhost:4404/' \
//   ADP_SHOT_DIR=../docs/design/phase-1/ui-redesign/screenshots node tests/browser/viewports.playwright.mjs
// Optional: ADP_CHROMIUM=<path to chrome or chrome-headless-shell>, ADP_WIDTHS=360,375,768,1024,1440, ADP_NO_SHOTS=1.
// Site keys: final = real preview with analyzed records and packages aidlc and kiro, tmpl = default data (TEMPLATE records),
// many = tests/fixtures/many (long text), zeta = many with kiro renamed to a package without a definition (synthetic).
// Exit code 1 when any check fails. Every printed line is a check that ran in a real browser.
import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright";

const SITES = Object.fromEntries((process.env.ADP_SITES ?? "final=http://localhost:4401/").split(",").map((s) => s.split(/=(.*)/s).slice(0, 2)));
const WIDTHS = (process.env.ADP_WIDTHS ?? "360,375,768,1024,1440").split(",").map(Number);
const SHOTS = process.env.ADP_NO_SHOTS ? null : process.env.ADP_SHOT_DIR ?? null;
const SHOT_MAX_H = 2400; // screenshots show the top 2400 px of each page to keep the size moderate
const ANALYZED = "updates/aidlc-release-v2.11.5/";

const PAGES = {
  final: ["", "updates/", ANALYZED, "packages/aidlc/", "packages/kiro/"],
  tmpl: ["", "updates/", "updates/__FIRST__/", "packages/aidlc/"],
  many: ["", "updates/", "updates/__FIRST__/", "packages/aidlc/", "packages/kiro/"],
  zeta: ["packages/zeta/"],
};

const results = [];
const rec = (ok, name, detail = "") => {
  results.push({ ok, name, detail });
  console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? " :: " + detail : ""}`);
};

const launch = { args: ["--no-sandbox"] };
if (process.env.ADP_CHROMIUM) launch.executablePath = process.env.ADP_CHROMIUM;
const browser = await chromium.launch(launch);
console.log("browser", browser.version());
if (SHOTS) fs.mkdirSync(SHOTS, { recursive: true });

async function open(width, url) {
  const ctx = await browser.newContext({ viewport: { width, height: 900 } });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  page.on("console", (m) => m.type() === "error" && errs.push(m.text()));
  await page.goto(url);
  return { ctx, page, errs };
}
const slug = (s) => s.replace(/[^a-z0-9]+/gi, "-").replace(/^-|-$/g, "") || "home";

async function firstUpdate(base) {
  const r = await fetch(base + "updates/");
  const m = (await r.text()).match(/href="[^"]*?\/?updates\/([^/"]+)\/"/);
  return m ? m[1] : null;
}

for (const [key, base] of Object.entries(SITES)) {
  const first = await firstUpdate(base);
  const pages = (PAGES[key] ?? [""]).map((p) => p.replace("__FIRST__", first ?? "")).filter((p) => !p.includes("updates//"));
  for (const lang of ["", "ja/"]) {
    for (const w of WIDTHS) {
      for (const p of pages) {
        const url = base + lang + p;
        const { ctx, page, errs } = await open(w, url);
        const label = `${key} ${lang || "en/"}${p || "home"} @${w}`;
        const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
        rec(over <= 0, `no horizontal overflow ${label}`, `overflow=${over}`);
        if (over > 0) {
          const culprits = await page.evaluate(() => [...document.querySelectorAll("body *")].filter((e) => e.getBoundingClientRect().right > innerWidth + 1).slice(0, 5).map((e) => e.tagName + "." + e.className));
          console.log("  culprits", culprits.join(" | "));
        }
        rec(errs.length === 0, `no console errors ${label}`, errs.join("|"));
        if (SHOTS) {
          const f = path.join(SHOTS, `${key}-${lang ? "ja" : "en"}-${slug(p)}-${w}.jpg`);
          const h = await page.evaluate(() => document.documentElement.scrollHeight);
          await page.screenshot({ path: f, type: "jpeg", quality: 40, fullPage: true, clip: { x: 0, y: 0, width: w, height: Math.min(h, SHOT_MAX_H) } });
        }
        await ctx.close();
      }
    }
  }
}

// Interaction checks on the primary sites.
const final = SITES.final;
const many = SITES.many;
if (final) {
  for (const w of [360, 375, 768]) {
    const { ctx, page } = await open(w, final);
    const toggle = page.locator("#menu-toggle");
    const sidebar = page.locator("#sidebar");
    rec(await toggle.isVisible(), `menu toggle visible @${w}`);
    await toggle.click();
    rec((await toggle.getAttribute("aria-expanded")) === "true" && (await sidebar.getAttribute("data-open")) !== null, `menu opens @${w}`);
    if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `final-en-menu-open-${w}.jpg`), type: "jpeg", quality: 45 });
    rec(await sidebar.locator("a.nav-item").first().isVisible(), `nav items visible when open @${w}`);
    await page.keyboard.press("Escape");
    rec((await toggle.getAttribute("aria-expanded")) === "false", `Escape closes menu @${w}`);
    await ctx.close();
  }
  {
    const { ctx, page } = await open(1440, final);
    rec(!(await page.locator("#menu-toggle").isVisible()), "menu toggle hidden at 1440");
    const box = await page.locator("#sidebar").boundingBox();
    rec(!!box && Math.abs(box.width - 240) <= 1, "sidebar is 240px wide at 1440", `width=${box?.width}`);
    const bg = await page.evaluate(() => [getComputedStyle(document.body).backgroundColor, getComputedStyle(document.querySelector("#sidebar")).backgroundColor]);
    rec(bg[0] === "rgb(16, 16, 20)" && bg[1] === "rgb(25, 25, 31)", "canvas #101014 and sidebar #19191F", bg.join(" / "));
    await ctx.close();
  }
  // keyboard focus visibility
  for (const w of [375, 1440]) {
    const { ctx, page } = await open(w, final + "updates/");
    let ok = true, seen = 0, bad = "";
    for (let i = 0; i < 12; i++) {
      await page.keyboard.press("Tab");
      const info = await page.evaluate(() => {
        const e = document.activeElement;
        if (!e || e === document.body) return null;
        const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
        const visible = r.width > 0 && r.height > 0;
        const outline = cs.outlineStyle !== "none" && parseFloat(cs.outlineWidth) > 0;
        const shadow = cs.boxShadow !== "none";
        return { tag: e.tagName + (e.id ? "#" + e.id : "") + "." + String(e.className).slice(0, 30), visible, ring: outline || shadow };
      });
      if (!info || !info.visible) continue;
      seen++;
      if (!info.ring) { ok = false; bad = info.tag; }
    }
    rec(ok && seen >= 4, `Tab focus shows a ring on ${seen} focused controls @${w}`, bad);
    await ctx.close();
  }
  // skip link is the first Tab stop
  {
    const { ctx, page } = await open(1440, final);
    await page.keyboard.press("Tab");
    const t = await page.evaluate(() => document.activeElement?.getAttribute("href") ?? document.activeElement?.tagName);
    rec(/main/.test(t ?? ""), "first Tab stop is the skip link", String(t));
    await ctx.close();
  }
  // language switch keeps the page
  for (const p of ["", "updates/", ANALYZED, "packages/aidlc/"]) {
    const { ctx, page } = await open(1440, final + p);
    await page.locator("a[data-lang-switch]").click();
    await page.waitForLoadState();
    const u = new URL(page.url()).pathname;
    rec(u === "/ja/" + p, `language switch en to ja keeps page ${p || "home"}`, u);
    await page.locator("a[data-lang-switch]").click();
    await page.waitForLoadState();
    rec(new URL(page.url()).pathname === "/" + p, `language switch ja to en keeps page ${p || "home"}`);
    await ctx.close();
  }
}
if (many) {
  // filters narrow the list (Latest Updates, desktop and mobile with the filter panel)
  for (const w of [1440, 375]) {
    const { ctx, page } = await open(w, many + "updates/");
    const count = () => page.locator("#updates > *:not([hidden])").count();
    const all = await count();
    if (w < 768) {
      const t = page.locator("#filter-toggle");
      rec(await t.isVisible(), `filter toggle visible @${w}`);
      await t.click();
      rec((await t.getAttribute("aria-expanded")) === "true" && (await page.locator("#filter-panel").isVisible()), `filter panel opens @${w}`);
      if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `many-en-filter-open-${w}.jpg`), type: "jpeg", quality: 45 });
    }
    await page.fill("#f-search", "zzzz-no-such-text");
    const none = await count();
    rec(none === 0 && (await page.locator("#no-match").isVisible()), `search with no match empties the list and shows the notice @${w}`, `${all} -> ${none}`);
    await page.fill("#f-search", "");
    const states = await page.locator("#f-state option").evaluateAll((o) => o.map((x) => x.value).filter(Boolean));
    let narrowed = false;
    for (const s of states) {
      await page.selectOption("#f-state", s);
      const n = await count();
      if (n < all) narrowed = true;
    }
    rec(narrowed || states.length === 0, `analysis state filter narrows the list @${w}`, `total=${all} states=${states.join(",")}`);
    await page.selectOption("#f-state", "");
    rec((await count()) === Math.min(all, 10) || (await count()) === all, `clearing the filter restores the list @${w}`);
    await ctx.close();
  }
  // long text: nothing sticks out of cards
  {
    const { ctx, page } = await open(360, many + "updates/");
    const bad = await page.evaluate(() => [...document.querySelectorAll(".card, .card *")].filter((e) => e.getBoundingClientRect().right > innerWidth + 1).length);
    rec(bad === 0, "many dataset: no element wider than the viewport on Latest Updates @360", `bad=${bad}`);
    await ctx.close();
  }
}

await browser.close();
const failed = results.filter((r) => !r.ok);
console.log(`\n${results.length - failed.length} passed, ${failed.length} failed`);
process.exit(failed.length ? 1 : 0);
