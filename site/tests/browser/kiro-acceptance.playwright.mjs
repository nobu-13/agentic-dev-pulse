// Browser acceptance checks for the SYNTHETIC preview of the scoped product view page (/kiro/ and /ja/kiro/). WP7.1-F.
// Needs no local server: built files are embedded in the harness and served through page.route on a fake origin
// https://<site>.adp-preview.invalid/ (one sub-domain per built dist). Every other request is aborted and recorded.
//
// The functions below are self-contained (no module-scope references, no require/import, no timers) because
// kiro-harness-build.mjs embeds their source with Function.prototype.toString into ONE `async (page) => {...}` file that a
// remote Playwright (MCP browser_run_code_unsafe) can run. Not run by Vitest (tests/kiro-harness.test.ts checks the
// routing logic and that the generated file parses).
//
// Local use (optional, when Playwright is installed; package.json stays unchanged):
//   cd site && npm i --no-save playwright && npx playwright install chromium
//   node tests/browser/kiro-acceptance.playwright.mjs ready=dist-test/wp71-ready empty=dist-test/wp71-empty ...
// Exit code 1 when any check fails.
import { pathToFileURL } from "node:url";

/** Maps a request URL to an embedded file. Pure; also used by the harness inside the remote browser runner. */
export function resolveRequest(url, data) {
  // No WHATWG URL here: the remote runner (MCP browser_run_code_unsafe) is a VM context without the URL global (observed
  // in WP7.1-F: every request was classified external). Strict hand parser: https only, no userinfo, no port.
  const m = typeof url === "string" ? /^([A-Za-z][A-Za-z0-9+.-]*):\/\/([^/?#]*)([^?#]*)(\?[^#]*)?(#.*)?$/.exec(url) : null;
  if (!m) return { kind: "external" };
  const protocol = m[1].toLowerCase();
  const authority = m[2].toLowerCase();
  const suffix = "." + data.host;
  if (protocol !== "https" || authority.indexOf("@") >= 0 || authority.indexOf(":") >= 0 || !authority.endsWith(suffix)) return { kind: "external" };
  const name = authority.slice(0, -suffix.length);
  const site = data.sites.find((s) => s.name === name);
  if (!site) return { kind: "external" };
  const rawPath = m[3] === "" ? "/" : m[3];
  const query = m[4] ? m[4].slice(1) : "";
  const nojs = query.split("&").some((kv) => kv.split("=")[0] === "adp-nojs");
  let p;
  try {
    p = decodeURIComponent(rawPath);
  } catch (e) {
    return { kind: "missing", site: name, path: rawPath };
  }
  // Dot segments are never resolved; a path that contains one is not an embedded file.
  if (p.split("/").some((seg) => seg === ".." || seg === ".")) return { kind: "missing", site: name, path: p };
  if (!p.startsWith(data.base)) return { kind: "missing", site: name, path: p };
  let rel = p.slice(data.base.length);
  if (rel === "" || rel.endsWith("/")) rel += "index.html";
  if (Object.prototype.hasOwnProperty.call(site.files, rel)) return { kind: "file", site: name, path: rel, file: site.files[rel], nojs };
  if (site.skipped.indexOf(rel) >= 0) return { kind: "skipped", site: name, path: rel };
  return { kind: "missing", site: name, path: rel };
}

/** Base64 to a UTF-8 string without Buffer, atob or TextDecoder (the remote runner may be a bare VM context). */
export function decodeB64Utf8(b64) {
  if (typeof Buffer !== "undefined") return Buffer.from(b64, "base64").toString("utf8");
  const A = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  const bytes = [];
  let buf = 0;
  let bits = 0;
  for (let i = 0; i < b64.length; i++) {
    const v = A.indexOf(b64[i]);
    if (v < 0) continue;
    buf = (buf << 6) | v;
    bits += 6;
    if (bits >= 8) { bits -= 8; bytes.push((buf >> bits) & 255); }
  }
  let out = "";
  for (let i = 0; i < bytes.length;) {
    const b = bytes[i];
    let cp;
    if (b < 0x80) { cp = b; i += 1; }
    else if (b < 0xe0) { cp = ((b & 31) << 6) | (bytes[i + 1] & 63); i += 2; }
    else if (b < 0xf0) { cp = ((b & 15) << 12) | ((bytes[i + 1] & 63) << 6) | (bytes[i + 2] & 63); i += 3; }
    else { cp = ((b & 7) << 18) | ((bytes[i + 1] & 63) << 12) | ((bytes[i + 2] & 63) << 6) | (bytes[i + 3] & 63); i += 4; }
    out += String.fromCodePoint(cp);
  }
  return out;
}

/** A page.route handler serving the embedded files. Records external attempts, same-origin misses and skipped assets. */
export function makeRouter(data, resolve, decode) {
  const state = { attempted_external: [], missing: [], skipped: [], served: [] };
  const cache = {};
  const body = (blob) => (cache[blob] === undefined ? (cache[blob] = decode(data.blobs[blob])) : cache[blob]);
  const handler = async (route) => {
    const url = route.request().url();
    const r = resolve(url, data);
    if (r.kind === "external") {
      state.attempted_external.push(url);
      return route.abort("blockedbyclient");
    }
    if (r.kind !== "file") {
      (r.kind === "skipped" ? state.skipped : state.missing).push(r.site + ":" + r.path);
      return route.fulfill({ status: 404, contentType: "text/plain; charset=utf-8", body: "not embedded in the harness" });
    }
    state.served.push(r.site + ":" + r.path);
    let text = body(r.file.blob);
    // ?adp-nojs serves the page without any script, to check the no-JavaScript fallback of the filter.
    if (r.nojs && r.file.type.indexOf("text/html") === 0) text = text.replace(/<script\b[\s\S]*?<\/script>/gi, "");
    return route.fulfill({ status: 200, contentType: r.file.type, body: text });
  };
  return { handler, state };
}

/** Installs the router (replacing earlier harness routes on this page). */
export async function installRoutes(page, router) {
  if (typeof page.unrouteAll === "function") await page.unrouteAll({ behavior: "ignoreErrors" }).catch(() => {});
  await page.route("**/*", router.handler);
}

/** Routes, sets the viewport and opens one page, so a separate screenshot tool can capture it. */
export async function navigateOnly(page, data, router, target) {
  await installRoutes(page, router);
  await page.setViewportSize({ width: target.width, height: target.height });
  const url = "https://" + target.site + "." + data.host + data.base + target.path + (target.nojs ? "?adp-nojs=1" : "");
  const resp = await page.goto(url, { waitUntil: "load" });
  await page.evaluate(() => window.scrollTo(0, 0));
  return { url, status: resp ? resp.status() : null, attempted_external: router.state.attempted_external, missing: router.state.missing };
}

/** Runs every check on every embedded site, page and width. Returns {checks:[{name,ok,detail}], attempted_external:[...], ...}. */
export async function runAcceptance(page, data, router) {
  const checks = [];
  const add = (name, ok, detail) => checks.push({ name, ok: !!ok, detail: detail === undefined ? "" : typeof detail === "string" ? detail : JSON.stringify(detail) });
  const errors = [];
  const onError = (e) => errors.push(String(e && e.message ? e.message : e));
  page.on("pageerror", onError);
  await installRoutes(page, router);
  const widths = [["desktop", 1440, 900], ["tablet", 768, 1024], ["mobile", 375, 812]];

  // Collected in the browser. Self-contained: it is serialised by Playwright.
  const inspect = () => {
    const parse = (s) => {
      const m = /^(?:rgba?|color)\((?:srgb\s+)?([^)]*)\)$/.exec(String(s).trim());
      if (!m) return null;
      const parts = m[1].replace(/\//g, " ").replace(/,/g, " ").split(/\s+/).filter(Boolean);
      const srgb = /^color\(/.test(String(s).trim());
      const ch = parts.slice(0, 3).map((x) => (x.endsWith("%") ? (parseFloat(x) / 100) * 255 : srgb ? parseFloat(x) * 255 : parseFloat(x)));
      const a = parts[3] === undefined ? 1 : parts[3].endsWith("%") ? parseFloat(parts[3]) / 100 : parseFloat(parts[3]);
      return [ch[0], ch[1], ch[2], a];
    };
    const over = (top, under) => [0, 1, 2].map((i) => top[i] * top[3] + under[i] * (1 - top[3]));
    const bgOf = (el) => {
      const layers = [];
      for (let e = el; e; e = e.parentElement) {
        const c = parse(getComputedStyle(e).backgroundColor);
        if (c && c[3] > 0) { layers.push(c); if (c[3] >= 1) break; }
      }
      let base = [255, 255, 255];
      for (let i = layers.length - 1; i >= 0; i--) base = over(layers[i], base);
      return base;
    };
    const lum = (c) => { const f = (v) => { const s = v / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
    const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
    const visible = (el) => !!el && el.getClientRects().length > 0 && getComputedStyle(el).visibility !== "hidden";
    const vw = document.documentElement.clientWidth;
    const contrast = [];
    const sel = ["h1", "main .lead", "[data-pv=not-complete]", "[data-whole-product-coverage]", ".pv-status", "[data-pv=source]", "[data-pv=source] a", ".pv-type-fact", ".pv-type-ai", ".badge-sample", "[data-pv=empty] h2", "[data-pv=empty] p", "[data-pv=insight] h4", "[data-pv=facts] h4", "[data-pv-filter] button[aria-pressed=true]", "[data-pv-filter] button[aria-pressed=false]", "[data-lang-switch]"];
    for (const s of sel) {
      const el = [...document.querySelectorAll(s)].find(visible);
      if (!el) continue;
      const fg = parse(getComputedStyle(el).color);
      const bg = bgOf(el);
      const fgc = fg ? over(fg, bg) : null;
      contrast.push({ sel: s, ratio: fgc ? Math.round(ratio(fgc, bg) * 100) / 100 : null });
    }
    const offenders = [...document.querySelectorAll("main *")].filter((e) => visible(e) && e.getBoundingClientRect().right > vw + 1).slice(0, 5)
      .map((e) => e.tagName.toLowerCase() + (e.className && typeof e.className === "string" ? "." + e.className.split(" ")[0] : "") + ":" + Math.round(e.getBoundingClientRect().right));
    const clipped = [...document.querySelectorAll("[data-pv], [data-pv-item]")].filter((e) => visible(e) && e.scrollWidth > e.clientWidth + 1).map((e) => e.getAttribute("data-pv") || "item");
    const longEls = [];
    const walker = document.createTreeWalker(document.querySelector("main") || document.body, NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      if (!/[\x21-\x7e]{80,}/.test(n.nodeValue || "")) continue;
      const el = n.parentElement;
      if (!visible(el)) continue;
      const r = el.getBoundingClientRect();
      const lh = parseFloat(getComputedStyle(el).lineHeight) || 20;
      longEls.push({ tag: el.tagName.toLowerCase(), inside: r.left >= -1 && r.right <= vw + 1, lines: Math.round(r.height / lh) });
    }
    const q = (s) => document.querySelector(s);
    const txt = (s) => (q(s) ? q(s).textContent.replace(/\s+/g, " ").trim() : "");
    const fact = q(".pv-type-fact");
    const ai = q(".pv-type-ai");
    const items = [...document.querySelectorAll("[data-pv-item]")];
    return {
      lang: document.documentElement.getAttribute("lang"),
      h1: document.querySelectorAll("h1").length,
      h1Text: txt("h1"),
      headings: [...document.querySelectorAll("h1,h2,h3,h4,h5,h6")].filter(visible).map((h) => Number(h.tagName[1])),
      main: document.querySelectorAll("main").length,
      scrollWidth: document.documentElement.scrollWidth,
      innerWidth: window.innerWidth,
      offenders, clipped, longEls, contrast,
      empty: !!q("[data-pv=empty]"), emptyH: txt("[data-pv=empty] h2"), emptyBody: txt("[data-pv=empty] p"),
      error: !!q("[data-pv=error]"),
      scope: visible(q("[data-pv=scope]")), coverage: visible(q("[data-pv=coverage]")),
      notComplete: txt("[data-pv=not-complete]"), notCompleteVisible: visible(q("[data-pv=not-complete]")),
      wholeFalse: !!q("[data-whole-product-coverage=false]"),
      unsupported: document.querySelectorAll("[data-scope-unsupported]").length,
      covered: document.querySelectorAll("[data-status=COVERED]").length,
      items: items.length,
      itemsVisible: items.filter(visible).length,
      itemsWithSource: items.filter((i) => { const a = i.querySelector("[data-pv=source] a"); return a && /^https:\/\//.test(a.getAttribute("href") || "") && visible(a); }).length,
      factInInsight: [...document.querySelectorAll("[data-pv=insight] [data-type=SOURCE_FACT]")].length,
      insightInFacts: [...document.querySelectorAll("[data-pv=facts] [data-type=ORIGINAL_INSIGHT], [data-pv=facts] [data-type=TECHNICAL_INTERPRETATION]")].length,
      factStyle: fact ? getComputedStyle(fact).borderTopStyle + "/" + getComputedStyle(fact).color : null,
      aiStyle: ai ? getComputedStyle(ai).borderTopStyle + "/" + getComputedStyle(ai).color : null,
      filterVisible: visible(q("[data-pv-filter]")),
      langSwitch: q("a[data-lang-switch]") ? q("a[data-lang-switch]").getAttribute("href") : null,
    };
  };

  const focusInfo = () => {
    const a = document.activeElement;
    if (!a || a === document.body) return null;
    const cs = getComputedStyle(a);
    return {
      division: a.getAttribute("data-division"),
      inFilter: !!a.closest("[data-pv-filter]"),
      focusVisible: a.matches(":focus-visible"),
      outline: cs.outlineStyle !== "none" && parseFloat(cs.outlineWidth) > 0 ? cs.outlineStyle + " " + cs.outlineWidth + " " + cs.outlineColor : "",
      shadow: cs.boxShadow !== "none" ? cs.boxShadow : "",
    };
  };

  const filterState = () => {
    const vis = (el) => el.getClientRects().length > 0;
    const items = [...document.querySelectorAll("[data-pv-item]")];
    const live = document.querySelector("[data-pv-filter-live]");
    return {
      visibleDivisions: items.filter(vis).map((i) => i.getAttribute("data-division")),
      pressed: [...document.querySelectorAll("[data-pv-filter] button[aria-pressed=true]")].map((b) => b.getAttribute("data-division")),
      live: live ? live.textContent.replace(/\s+/g, " ").trim() : null,
    };
  };

  for (const site of data.sites) {
    const origin = "https://" + site.name + "." + data.host;
    for (const pg of site.pages) {
      const exp = pg; // expectations recorded by kiro-harness-build.mjs collectData from the built HTML
      for (const [wname, w, h] of widths) {
        const tag = site.name + " " + pg.path + " @" + w + " (" + wname + ")";
        await page.setViewportSize({ width: w, height: h });
        errors.length = 0;
        const resp = await page.goto(origin + data.base + pg.path, { waitUntil: "load" });
        add("status 200 " + tag, resp && resp.status() === 200, resp ? String(resp.status()) : "no response");
        const i = await page.evaluate(inspect);
        add("lang attribute " + tag, i.lang === exp.lang, i.lang);
        add("exactly one h1 " + tag, i.h1 === 1 && i.h1Text === exp.h1, i.h1 + " " + i.h1Text);
        const skips = i.headings.filter((lv, k) => k > 0 && lv > i.headings[k - 1] + 1);
        add("heading order without skips " + tag, i.headings[0] === 1 && skips.length === 0, i.headings.join(","));
        add("one main landmark " + tag, i.main === 1, String(i.main));
        add("no horizontal overflow " + tag, i.scrollWidth <= i.innerWidth, { scrollWidth: i.scrollWidth, innerWidth: i.innerWidth, offenders: i.offenders });
        add("no clipped Kiro section " + tag, i.clipped.length === 0, i.clipped);
        const low = i.contrast.filter((c) => c.ratio === null || c.ratio < 4.5);
        add("text contrast >= 4.5:1 " + tag, i.contrast.length > 0 && low.length === 0, low.length ? low : i.contrast.map((c) => c.sel + "=" + c.ratio).join(" "));
        add("never shows an error state " + tag, !i.error);
        if (exp.state === "empty") {
          add("empty state explicit " + tag, i.empty && i.emptyH === exp.emptyH && i.emptyBody.indexOf(exp.emptyBodyStart) === 0, i.emptyH);
          add("empty state claims no collection " + tag, i.items === 0 && !i.coverage && i.covered === 0 && !i.filterVisible, { items: i.items, coverage: i.coverage, covered: i.covered });
        } else {
          add("scope, coverage and not-complete sentence shown " + tag, i.scope && i.coverage && i.notCompleteVisible && i.notComplete === exp.notComplete && i.wholeFalse, i.notComplete);
          add("unsupported divisions listed " + tag, i.unsupported === exp.unsupported, String(i.unsupported));
          add("source attribution on every item " + tag, i.items === exp.items && i.itemsWithSource === exp.items, i.itemsWithSource + "/" + i.items);
          add("fact and insight separated and styled differently " + tag, i.factInInsight === 0 && i.insightInFacts === 0 && i.factStyle && i.aiStyle && i.factStyle !== i.aiStyle, i.factStyle + " | " + i.aiStyle);
          add("filter revealed by script, all items shown " + tag, i.filterVisible && i.itemsVisible === exp.items, i.itemsVisible + "/" + exp.items);
        }
        if (exp.long) add("long text wraps inside the viewport " + tag, i.longEls.length > 0 && i.longEls.every((e) => e.inside), i.longEls);
        add("no page errors " + tag, errors.length === 0, errors.slice(0, 3));

        if (exp.state === "ready") {
          // Keyboard: Tab to the filter, then Tab between its buttons, Enter and Space activate (native buttons).
          // Start from the skip link (first focusable element), so the walk covers the page in tab order.
          await page.evaluate(() => { const s = document.querySelector("a.skip") || document.querySelector("a[href]"); if (s) s.focus(); window.scrollTo(0, 0); });
          let f = null;
          for (let n = 0; n < 250; n++) {
            await page.keyboard.press("Tab");
            f = await page.evaluate(focusInfo);
            if (f && f.inFilter) break;
          }
          add("filter reachable by Tab " + tag, f && f.inFilter && f.division === "all", f);
          add("visible focus indicator on the filter " + tag, f && f.focusVisible && (f.outline || f.shadow), f);
          const order = exp.divisions;
          const go = async (target) => {
            const cur = (await page.evaluate(focusInfo)) || {};
            const from = ["all"].concat(order).indexOf(cur.division);
            const to = ["all"].concat(order).indexOf(target);
            for (let k = 0; k < Math.abs(to - from); k++) await page.keyboard.press(to > from ? "Tab" : "Shift+Tab");
            return (await page.evaluate(focusInfo)) || {};
          };
          if (exp.withItems) {
            const g = await go(exp.withItems);
            await page.keyboard.press("Enter");
            const s = await page.evaluate(filterState);
            add("filter by keyboard (Enter) shows only " + exp.withItems + " " + tag, g.division === exp.withItems && s.pressed.join() === exp.withItems && s.visibleDivisions.length === exp.itemsIn[exp.withItems] && s.visibleDivisions.every((d) => d === exp.withItems) && s.live === "", s);
          }
          if (exp.withoutItems) {
            const g = await go(exp.withoutItems);
            await page.keyboard.press("Space");
            const s = await page.evaluate(filterState);
            add("filter by keyboard (Space) on a division without items explains its status " + tag, g.division === exp.withoutItems && s.visibleDivisions.length === 0 && s.live === exp.noteFor[exp.withoutItems], s);
          }
          await go("all");
          await page.keyboard.press("Enter");
          const s = await page.evaluate(filterState);
          add("filter back to All by keyboard " + tag, s.visibleDivisions.length === exp.items && s.pressed.join() === "all", s);
        }
      }

      // Once per page at desktop width: no-JavaScript fallback and the language switch.
      await page.setViewportSize({ width: 1440, height: 900 });
      if (exp.state === "ready") {
        await page.goto(origin + data.base + pg.path + "?adp-nojs=1", { waitUntil: "load" });
        const n = await page.evaluate(inspect);
        add("without JavaScript all items are shown and the filter stays hidden " + site.name + " " + pg.path, n.itemsVisible === exp.items && !n.filterVisible, { itemsVisible: n.itemsVisible, filterVisible: n.filterVisible });
      }
      await page.goto(origin + data.base + pg.path, { waitUntil: "load" });
      const i = await page.evaluate(inspect);
      add("language switch points to the counterpart " + site.name + " " + pg.path, i.langSwitch === data.base + exp.counterpart, i.langSwitch);
      await Promise.all([page.waitForURL(origin + data.base + exp.counterpart), page.click("a[data-lang-switch]")]).catch((e) => add("language switch navigation error " + site.name + " " + pg.path, false, String(e)));
      const j = await page.evaluate(inspect);
      add("language switch opens the counterpart page " + site.name + " " + pg.path, j.lang === exp.counterpartLang && j.h1 === 1, j.lang);
    }
  }
  page.off("pageerror", onError);
  add("no request outside the harness origin", router.state.attempted_external.length === 0, router.state.attempted_external.slice(0, 10));
  const failed = checks.filter((c) => !c.ok).length;
  return { summary: { total: checks.length, passed: checks.length - failed, failed }, checks, attempted_external: router.state.attempted_external, missing_same_origin: [...new Set(router.state.missing)], skipped_assets: [...new Set(router.state.skipped)].length };
}

// Optional local run with an installed Playwright: node tests/browser/kiro-acceptance.playwright.mjs name=distDir ...
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const { collectData } = await import("./kiro-harness-build.mjs");
  const { chromium } = await import("playwright");
  const data = collectData(process.argv.slice(2).map((a) => a.split(/=(.*)/s).slice(0, 2)));
  const browser = await chromium.launch({ args: ["--no-sandbox"], ...(process.env.ADP_CHROMIUM ? { executablePath: process.env.ADP_CHROMIUM } : {}) });
  const page = await browser.newPage();
  const res = await runAcceptance(page, data, makeRouter(data, resolveRequest, decodeB64Utf8));
  for (const c of res.checks) console.log(`${c.ok ? "PASS" : "FAIL"} ${c.name}${c.detail ? " :: " + c.detail : ""}`);
  console.log(JSON.stringify(res.summary));
  await browser.close();
  process.exit(res.summary.failed ? 1 : 0);
}
