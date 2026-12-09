// Browser checks for the dashboard UI (not run by Vitest; needs a browser). Run with plain node:
//   cd site && npm i --no-save playwright && npx playwright install chromium   (package.json stays unchanged)
//   build and serve the sites, then
//   ADP_SITES='final=http://localhost:4401/,tmpl=http://localhost:4402/,many=http://localhost:4403/,zeta=http://localhost:4404/' \
//   ADP_SHOT_DIR=../docs/design/phase-1/ui-redesign/screenshots node tests/browser/viewports.playwright.mjs
// Checks: overflow and console errors at 360, 375, 768, 1024, 1440 (EN and JA) on every page of every site, menu and search toggles,
// keyboard focus, language switch, then the dashboard checks (see dashboardChecks): header title, global search, URL state with
// back and forward, Featured height, first Latest updates row at 1440x900, Quick Summary and Technical Analysis reach, accordion by
// keyboard, filters, Product Lineup, compact sources, tap targets, at 1440x900, 1440x1080 and 375x812 in EN and JA.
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

async function open(width, url, height = 900) {
  const ctx = await browser.newContext({ viewport: { width, height } });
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
        // stretched card links draw the ring on their ::after box
        const after = getComputedStyle(e, "::after");
        const afterRing = after.outlineStyle !== "none" && parseFloat(after.outlineWidth) > 0;
        return { tag: e.tagName + (e.id ? "#" + e.id : "") + "." + String(e.className).slice(0, 30), visible, ring: outline || shadow || afterRing };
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

// ---- Dashboard checks (final-polish). Sizes: 1440x900, 1440x1080, 375x812; English and Japanese. ----
const VPS = [[1440, 900], [1440, 1080], [375, 812]];
const FEATURED_MAX = { "": 300, "ja/": 320 }; // measured 282 px (EN) and 306 px (JA); JA sentences are longer
const top = (page, sel) => page.evaluate((s) => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return { top: r.top + scrollY, bottom: r.bottom + scrollY, h: r.height }; }, sel);

async function dashboardChecks(key, base, lang, [w, h]) {
  const L = lang ? "ja" : "en";
  const tag = `${key} ${L} @${w}x${h}`;
  const wide = w >= 1024;
  // header title is not repeated: no heading in the top bar, exactly one h1 in main, and the top bar text does not repeat it (Overview, Latest Updates, packages)
  for (const p of ["", "updates/", "packages/aidlc/", "packages/kiro/", ANALYZED]) {
    const { ctx, page } = await open(w, base + lang + p, h);
    const r = await page.evaluate(() => ({
      topHeadings: document.querySelectorAll(".topbar h1, .topbar h2, .topbar h3").length,
      h1: [...document.querySelectorAll("h1")].map((e) => e.closest("main") ? e.innerText.split("\n")[0].trim() : "OUTSIDE_MAIN"),
      top: [...document.querySelectorAll(".topbar .breadcrumb li")].map((e) => e.innerText.trim()),
      // text of the top bar outside the breadcrumb (the breadcrumb leaf names the current page by design)
      rest: [...document.querySelectorAll(".topbar > :not(.breadcrumb):not(form):not(.topbar-end):not(.brand)")].map((e) => e.innerText.trim()).join(" "),
    }));
    const dupTop = r.h1.some((x) => x && r.rest.includes(x));
    rec(r.topHeadings === 0 && r.h1.length === 1 && r.h1[0] !== "OUTSIDE_MAIN" && !dupTop, `header title not duplicated ${p || "home"} ${tag}`, `h1=${r.h1} crumbs=${r.top.join(">")}`);
    await ctx.close();
  }
  // Overview: Featured height, first Latest updates row, no duplicated package name list overflow
  {
    const { ctx, page } = await open(w, base + lang, h);
    const f = await top(page, ".featured");
    rec(!!f && f.h <= (wide ? FEATURED_MAX[lang] : 560), `Featured card height ${tag}`, `h=${f?.h}`);
    const row = await top(page, "#latest .lrow");
    if (w === 1440 && h === 900) rec(!!row && row.bottom <= 900, `first Latest updates row is above the fold ${tag}`, `bottom=${row?.bottom}`);
    else rec(!!row, `Latest updates row exists ${tag}`, `top=${row?.top}`);
    const head = await top(page, "#latest-h");
    if (w === 1440 && h === 900) rec(!!head && head.bottom <= 900, `Latest updates heading is above the fold ${tag}`, `bottom=${head?.bottom}`);
    const stats = await page.locator(".stat, [data-stat]").count();
    rec(stats >= 4 || (await page.locator("main .stats > *").count()) >= 4, `four summary cards ${tag}`, `n=${stats}`);
    await ctx.close();
  }
  // Article: Quick Summary first, Technical Analysis reachable
  {
    const { ctx, page } = await open(w, base + lang + ANALYZED, h);
    const q = await top(page, "#quick-summary"), t = await top(page, "#technical"), tt = await top(page, "#tech-h");
    rec(!!q && !!t && q.top < t.top, `Quick Summary comes before Technical Analysis ${tag}`, `q=${q?.top} t=${t?.top}`);
    if (w === 1440) rec(!!tt && tt.top < 900, `Technical Analysis heading within 900px ${tag}`, `top=${tt?.top}`);
    else rec(!!q && q.top < h, `Quick Summary within the first screen on a phone ${tag}`, `top=${q?.top}`);
    // order of main sections
    const order = await page.evaluate(() => [...document.querySelectorAll("main section[id]")].map((e) => e.id).filter((i) => ["quick-summary", "technical", "impact", "compat", "evidence", "ai-label"].includes(i)));
    rec(order.join(",") === "quick-summary,technical,impact,compat,evidence,ai-label", `article section order ${tag}`, order.join(","));
    // accordion by keyboard: focus a closed group summary, Enter opens, Space closes
    const idx = await page.evaluate(() => [...document.querySelectorAll("details.group")].findIndex((d) => !d.open));
    if (idx >= 0) {
      const sum = page.locator("details.group").nth(idx).locator("summary").first();
      await sum.focus();
      await page.keyboard.press("Enter");
      const opened = await page.locator("details.group").nth(idx).evaluate((d) => d.open);
      await page.keyboard.press("Space");
      const closed = await page.locator("details.group").nth(idx).evaluate((d) => !d.open);
      rec(opened && closed, `accordion opens with Enter and closes with Space ${tag}`);
    } else rec(true, `accordion: every group open by default, nothing to toggle ${tag}`);
    // first group open, states are text
    if (wide) {
      const first = await page.locator("details.group").first().evaluate((d) => d.open);
      rec(first, `first Technical Analysis group is open ${tag}`);
    } else {
      // phone: groups collapse, except those with UNKNOWN items or security notes (data-keep-open)
      const st = await page.evaluate(() => [...document.querySelectorAll("details.group")].map((d) => ({ keep: d.hasAttribute("data-keep-open"), open: d.open })));
      rec(st.length > 0 && st.every((x) => x.open === x.keep), `phone: groups collapsed unless they hold UNKNOWN or security items ${tag}`, JSON.stringify(st.map((x) => +x.open)));
    }
    const kindText = await page.evaluate(() => [...document.querySelectorAll(".kind")].every((e) => /FACT|INFERENCE|UNKNOWN|事実|推論|不明/.test(e.textContent ?? "")) && document.querySelectorAll(".kind").length > 0);
    rec(kindText, `FACT / INFERENCE / UNKNOWN labels carry text ${tag}`);
    await ctx.close();
  }
  // Package pages: lineup
  {
    const { ctx, page } = await open(w, base + lang + "packages/kiro/", h);
    const tiles = await page.evaluate(() => [...document.querySelectorAll("#lineup .tile-card")].map((e) => { const r = e.getBoundingClientRect(); return { top: Math.round(r.top), w: Math.round(r.width) }; }));
    const rows = new Set(tiles.map((t) => t.top)).size;
    if (w >= 1024) rec(tiles.length === 5 && rows === 1, `Kiro Product Lineup is one row of five ${tag}`, `n=${tiles.length} rows=${rows}`);
    else rec(tiles.length === 5 && rows <= 3, `Kiro Product Lineup wraps in at most 3 rows on a phone ${tag}`, `n=${tiles.length} rows=${rows} widths=${tiles.map((t) => t.w)}`);
    const names = await page.locator("#lineup .tile-card strong").allInnerTexts();
    rec(names.length === 5 && names.every((n) => !/^[a-z_]+$/.test(n)), `lineup shows display names ${tag}`, names.join(","));
    // compact sources: closed by default, open with keyboard shows Source ID
    const open0 = await page.locator("#sources details.src[open]").count();
    rec(open0 === 0, `source rows are collapsed by default ${tag}`, `open=${open0}`);
    const s0 = page.locator("#sources details.src summary").first();
    await s0.focus(); await page.keyboard.press("Enter");
    rec(await page.locator("#sources details.src").first().evaluate((d) => d.open && /\w/.test(d.querySelector("code")?.textContent ?? "")), `source row opens by keyboard and shows the Source ID ${tag}`);
    await ctx.close();
  }
  {
    const { ctx, page } = await open(w, base + lang + "packages/aidlc/", h);
    rec((await page.locator("#lineup").count()) === 0, `AI-DLC has no Product Lineup ${tag}`);
    rec((await page.locator("h1").first().innerText()).includes("AI-DLC"), `AI-DLC display name in the page title ${tag}`);
    await ctx.close();
  }
  // Mobile tap targets and mobile search
  if (!wide) {
    const { ctx, page } = await open(w, base + lang, h);
    for (const sel of ["#menu-toggle", "#search-toggle"]) {
      const bx = await page.locator(sel).boundingBox();
      rec(!!bx && bx.width >= 44 && bx.height >= 44, `tap target ${sel} is at least 44px ${tag}`, `${bx?.width}x${bx?.height}`);
    }
    await page.locator("#search-toggle").click();
    rec((await page.locator("#search-toggle").getAttribute("aria-expanded")) === "true" && (await page.locator("#gs-q").isVisible()), `search opens from the top bar icon ${tag}`);
    await page.fill("#gs-q", "kiro");
    await page.keyboard.press("Enter");
    await page.waitForURL(/updates\/\?q=kiro/);
    rec(new URL(page.url()).searchParams.get("q") === "kiro", `phone search lands on Latest Updates with q ${tag}`, page.url());
    const t = page.locator("#filter-toggle");
    rec((await t.isVisible()) && (await page.locator("#filter-panel").isHidden()), `filters collapsed behind a button on a phone ${tag}`);
    const bx = await t.boundingBox();
    rec(!!bx && bx.height >= 44, `filter button tap height ${tag}`, `h=${bx?.height}`);
    await ctx.close();
  }
}

async function searchAndStateChecks(key, base, lang) {
  const tag = `${key} ${lang ? "ja" : "en"}`;
  const upd = new RegExp(`/${lang}updates\\/\\?`);
  // global search flow from Overview (desktop)
  {
    const { ctx, page } = await open(1440, base + lang);
    await page.fill("#gs-q", "AIDLC");
    await page.keyboard.press("Enter");
    await page.waitForURL(upd);
    const u = new URL(page.url());
    rec(u.searchParams.get("q") === "AIDLC", `global search goes to Latest Updates with q ${tag}`, page.url());
    rec((await page.inputValue("#f-search")) === "AIDLC", `page search box shows the global query ${tag}`);
    const n = await page.locator("#updates > *:not([hidden])").count();
    rec(n > 0, `global search shows matching updates ${tag}`, `n=${n}`);
    // the page search edits the URL, language switch keeps the query
    await page.fill("#f-search", "zzzz-none");
    await page.waitForFunction(() => location.search.includes("zzzz-none"));
    rec(await page.locator("#no-match").isVisible(), `no-match notice shows for an unknown term ${tag}`);
    const href = await page.locator("a[data-lang-switch]").getAttribute("href");
    rec(href.includes("q=zzzz-none"), `language switch keeps the query string ${tag}`, href);
    await ctx.close();
  }
  // global search from a package page and the article page
  for (const p of ["packages/kiro/", ANALYZED]) {
    const { ctx, page } = await open(1440, base + lang + p);
    await page.fill("#gs-q", "doctor");
    await page.keyboard.press("Enter");
    await page.waitForURL(upd);
    rec(new URL(page.url()).searchParams.get("q") === "doctor", `global search works from ${p} ${tag}`);
    await ctx.close();
  }
}

async function urlStateChecks(base, lang) {
  const tag = `many ${lang ? "ja" : "en"}`;
  const { ctx, page } = await open(1440, base + lang + "updates/");
  const count = () => page.locator("#updates > *:not([hidden])").count();
  const all = await count();
  const pkgs = await page.locator("#f-package option").evaluateAll((o) => o.map((x) => x.value).filter(Boolean));
  rec(pkgs.length >= 2, `package filter has real choices ${tag}`, pkgs.join(","));
  const emptyFilters = await page.evaluate(() => [...document.querySelectorAll("#filter-panel select")].filter((s) => s.options.length <= 1 && s.name !== "period").map((s) => s.name));
  rec(emptyFilters.length === 0 || (await page.locator("#filter-panel [data-field]").evaluateAll((e, n) => e.filter((x) => n.includes(x.dataset.field)).every((x) => x.hidden || x.querySelector("select").disabled), emptyFilters)), `filters without real choices are hidden or disabled ${tag}`, emptyFilters.join(","));
  await page.selectOption("#f-package", pkgs[0]);
  await page.waitForFunction((v) => location.search.includes("package=" + v), pkgs[0]);
  const a = await count();
  rec(a > 0 && a <= all, `package filter narrows and writes the URL ${tag}`, `${all} -> ${a}`);
  await page.selectOption("#f-sort", "oldest");
  await page.waitForFunction(() => location.search.includes("sort=oldest"));
  const firstOldest = await page.locator("#updates > *:not([hidden])").first().innerText();
  await page.goBack();
  await page.waitForFunction(() => !location.search.includes("sort=oldest"));
  rec((await page.inputValue("#f-sort")) === "newest", `back restores the previous sort ${tag}`, page.url());
  await page.goForward();
  await page.waitForFunction(() => location.search.includes("sort=oldest"));
  rec((await page.inputValue("#f-sort")) === "oldest" && (await page.inputValue("#f-package")) === pkgs[0], `forward restores sort and package ${tag}`);
  const firstOldest2 = await page.locator("#updates > *:not([hidden])").first().innerText();
  rec(firstOldest === firstOldest2, `list after forward equals the list before back ${tag}`);
  // clear
  await page.click("#f-clear");
  await page.waitForFunction(() => location.search === "");
  rec((await count()) >= Math.min(all, 10) && (await page.inputValue("#f-package")) === "", `Clear filters resets the form and the URL ${tag}`);
  // keyboard on a native select: ArrowDown changes the value
  await page.focus("#f-period");
  const before = await page.inputValue("#f-period");
  await page.keyboard.press("ArrowDown");
  const after = await page.inputValue("#f-period");
  rec(before !== after && /period=/.test(page.url()), `period select works by keyboard and updates the URL ${tag}`, `${before} -> ${after} ${page.url()}`);
  await ctx.close();
  // deep link restore, page clamp
  const c2 = await open(1440, base + lang + `updates/?package=${pkgs[0]}&sort=oldest&page=99`);
  rec((await c2.page.inputValue("#f-package")) === pkgs[0] && (await c2.page.inputValue("#f-sort")) === "oldest", `deep link restores the state ${tag}`);
  rec((await c2.page.locator("#updates > *:not([hidden])").count()) > 0, `a page past the end is clamped ${tag}`);
  await c2.ctx.close();
  // aggregate: donut or list with a total equal to the dataset
  const c3 = await open(1440, base + lang + "updates/");
  const tot = Number(await c3.page.locator("#donut-total").innerText());
  const shown = Number((await c3.page.locator("#result-count").innerText()).match(/\d+/)[0]);
  rec(tot === shown, `By package total equals the unfiltered result count ${tag}`, `${tot} vs ${shown}`);
  await c3.ctx.close();
}

for (const [key, base] of Object.entries(SITES)) {
  if (key !== "final") continue;
  for (const lang of ["", "ja/"]) {
    for (const vp of VPS) await dashboardChecks(key, base, lang, vp);
    await searchAndStateChecks(key, base, lang);
  }
}
if (SITES.many) for (const lang of ["", "ja/"]) await urlStateChecks(SITES.many, lang);
if (SITES.zeta) {
  for (const lang of ["", "ja/"]) for (const vp of VPS) {
    const { ctx, page, errs } = await open(vp[0], SITES.zeta + lang + "packages/zeta/", vp[1]);
    const tag = `zeta ${lang ? "ja" : "en"} @${vp.join("x")}`;
    rec((await page.locator("h1").first().innerText()).includes("Zeta"), `synthetic package shows a readable name ${tag}`);
    rec((await page.locator("#lineup").count()) === 0, `synthetic package has no Product Lineup ${tag}`);
    rec((await page.locator("#updates .update, #updates li").count()) > 0, `synthetic package lists its updates ${tag}`);
    rec((await page.locator("#sources, #completeness, #updates").count()) >= 1 && errs.length === 0, `synthetic package renders the generic sections without errors ${tag}`, errs.join("|"));
    const over = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    rec(over <= 0, `synthetic package no overflow ${tag}`, `overflow=${over}`);
    if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `pkg-zeta-${lang ? "ja" : "en"}-${vp.join("x")}.jpg`), type: "jpeg", quality: 70, fullPage: vp[0] === 375 || vp[1] === 1080 });
    await ctx.close();
  }
}
// Screenshots at the three main sizes (representative set, JPEG)
if (SHOTS && SITES.final) {
  const shots = [["home", ""], ["updates", "updates/"], ["article", ANALYZED], ["pkg-aidlc", "packages/aidlc/"], ["pkg-kiro", "packages/kiro/"]];
  for (const lang of ["", "ja/"]) for (const [w, h] of VPS) for (const [n, p] of shots) {
    const { ctx, page } = await open(w, SITES.final + lang + p, h);
    await page.screenshot({ path: path.join(SHOTS, `${n}-${lang ? "ja" : "en"}-${w}x${h}.jpg`), type: "jpeg", quality: 70, fullPage: w === 375 || h === 1080 });
    await ctx.close();
  }
}

await browser.close();
const failed = results.filter((r) => !r.ok);
console.log(`\n${results.length - failed.length} passed, ${failed.length} failed`);
process.exit(failed.length ? 1 : 0);
