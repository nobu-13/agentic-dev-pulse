import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { FIXTURES, SITE_ROOT, build, type BuildResult } from "./helpers";
import { decodeB64Utf8, makeRouter, resolveRequest, runAcceptance } from "./browser/kiro-acceptance.playwright.mjs";
import { HARNESS_HOST, collectData, expectations, harnessSource, main, parseArgs } from "./browser/kiro-harness-build.mjs";

// WP7.1-F: the remote-browser harness generator. The real browser run happens outside Vitest (remote Playwright);
// here the routing, decoding, generated source and the control flow (against a scripted fake page) are checked.
const BASE = "/agentic-dev-pulse/";
const KDIR = path.join(FIXTURES, "kiro-synthetic");
const PREVIEW_DATA = path.join(SITE_ROOT, "preview-data", "synthetic-v1");
const OUT = path.join(SITE_ROOT, "dist-test", "kiro71-harness");

let ready: BuildResult;
let empty: BuildResult;
let none: BuildResult;
let data: any;
beforeAll(async () => {
  const env = (f: string) => ({ ADP_PREVIEW_DEPLOY: "1", ADP_KIRO_VIEW: path.join(KDIR, f) });
  ready = await build("kiro71h-ready", { data: PREVIEW_DATA, base: BASE, env: env("view.json") });
  empty = await build("kiro71h-empty", { data: PREVIEW_DATA, base: BASE, env: env("view-empty.json") });
  none = await build("kiro71h-none", { data: PREVIEW_DATA, base: BASE, env: { ADP_PREVIEW_DEPLOY: "1", ADP_KIRO_VIEW: "" } });
  expect(ready.status, ready.log).toBe(0);
  expect(empty.status, empty.log).toBe(0);
  data = collectData([["ready", ready.out], ["empty", empty.out]], { base: BASE });
  fs.rmSync(OUT, { recursive: true, force: true });
});

const url = (site: string, p: string) => `https://${site}.${HARNESS_HOST}${p}`;

describe("resolveRequest (URL to embedded file)", () => {
  it("maps directory URLs to index.html under the base path", () => {
    expect(resolveRequest(url("ready", `${BASE}kiro/`), data)).toMatchObject({ kind: "file", site: "ready", path: "kiro/index.html" });
    expect(resolveRequest(url("ready", `${BASE}ja/kiro/`), data)).toMatchObject({ kind: "file", path: "ja/kiro/index.html" });
    expect(resolveRequest(url("empty", `${BASE}kiro/index.html?x=1#y`), data)).toMatchObject({ kind: "file", site: "empty", path: "kiro/index.html", nojs: false });
    expect(resolveRequest(url("ready", `${BASE}kiro/?adp-nojs=1`), data)).toMatchObject({ kind: "file", nojs: true });
  });
  it("serves the stylesheet the page links and skips fonts", () => {
    const html = decodeB64Utf8(data.blobs[data.sites[0].files["kiro/index.html"].blob]);
    const css = /href="\/agentic-dev-pulse\/(_astro\/[^"]+\.css)"/.exec(html)![1];
    expect(resolveRequest(url("ready", BASE + css), data)).toMatchObject({ kind: "file", path: css });
    expect(data.sites[0].files[css].type).toBe("text/css; charset=utf-8");
    const font = data.sites[0].skipped.find((f: string) => f.endsWith(".woff2"));
    expect(font).toBeTruthy();
    expect(resolveRequest(url("ready", BASE + font), data).kind).toBe("skipped");
    expect(Object.keys(data.sites[0].files).some((f) => f.endsWith(".woff2"))).toBe(false);
  });
  it("treats other pages of the harness origin as missing (same origin, not external)", () => {
    expect(resolveRequest(url("ready", `${BASE}updates/`), data)).toMatchObject({ kind: "missing", path: "updates/index.html" });
    expect(resolveRequest(url("ready", "/elsewhere/"), data).kind).toBe("missing");
    expect(resolveRequest(url("ready", `${BASE}kiro/../../etc/passwd`), data).kind).toBe("missing");
  });
  it("treats everything else as external", () => {
    for (const u of [
      "https://example.test/agentic-dev-pulse/kiro/", "https://example.invalid/kiro/syn-kiro-0001", `http://ready.${HARNESS_HOST}${BASE}kiro/`,
      `https://unknown.${HARNESS_HOST}${BASE}kiro/`, `https://${HARNESS_HOST}${BASE}kiro/`, `https://ready.${HARNESS_HOST}.evil.example${BASE}kiro/`,
      "https://www.googletagmanager.com/gtag/js", "data:text/plain,x", "not a url",
      `https://user@ready.${HARNESS_HOST}${BASE}kiro/`, `https://ready.${HARNESS_HOST}:8443${BASE}kiro/`,
    ]) expect(resolveRequest(u, data).kind, u).toBe("external");
  });
  it("does not depend on the URL global (the remote runner has none)", () => {
    const saved = (globalThis as any).URL;
    try {
      (globalThis as any).URL = undefined;
      expect(resolveRequest(url("ready", `${BASE}kiro/`), data)).toMatchObject({ kind: "file", path: "kiro/index.html" });
      expect(resolveRequest(url("ready", `${BASE}kiro/?adp-nojs=1`), data)).toMatchObject({ kind: "file", nojs: true });
      expect(resolveRequest(url("READY", `${BASE}kiro/`).replace("https", "HTTPS"), data)).toMatchObject({ kind: "file" });
      expect(resolveRequest(url("ready", `${BASE}kiro/./index.html`), data).kind).toBe("missing");
    } finally {
      (globalThis as any).URL = saved;
    }
  });
});

describe("decodeB64Utf8", () => {
  it("decodes UTF-8 (Japanese, emoji) with and without Buffer", () => {
    const s = "Kiro の更新（非公式） ✓ 🚀 <a href=\"x\">";
    const b64 = Buffer.from(s, "utf8").toString("base64");
    expect(decodeB64Utf8(b64)).toBe(s);
    const keep = (globalThis as any).Buffer;
    (globalThis as any).Buffer = undefined;
    try {
      expect(decodeB64Utf8(b64)).toBe(s);
    } finally {
      (globalThis as any).Buffer = keep;
    }
  });
});

describe("makeRouter", () => {
  const fakeRoute = (u: string) => {
    const calls: any = {};
    return { calls, route: { request: () => ({ url: () => u }), fulfill: async (x: any) => { calls.fulfill = x; }, abort: async (r: string) => { calls.abort = r; } } };
  };
  it("fulfils embedded files, 404s same-origin misses, aborts and records external requests", async () => {
    const r = makeRouter(data, resolveRequest, decodeB64Utf8);
    const a = fakeRoute(url("ready", `${BASE}kiro/`));
    await r.handler(a.route);
    expect(a.calls.fulfill.status).toBe(200);
    expect(a.calls.fulfill.contentType).toMatch(/^text\/html/);
    expect(a.calls.fulfill.body).toContain('<html lang="en"');
    const b = fakeRoute(url("ready", `${BASE}updates/`));
    await r.handler(b.route);
    expect(b.calls.fulfill.status).toBe(404);
    const c = fakeRoute("https://example.invalid/kiro/syn-kiro-0001");
    await r.handler(c.route);
    expect(c.calls.abort).toBeTruthy();
    expect(c.calls.fulfill).toBeUndefined();
    expect(r.state.attempted_external).toEqual(["https://example.invalid/kiro/syn-kiro-0001"]);
    expect(r.state.missing).toEqual(["ready:updates/index.html"]);
  });
  it("strips every script for ?adp-nojs (no-JavaScript fallback)", async () => {
    const r = makeRouter(data, resolveRequest, decodeB64Utf8);
    const a = fakeRoute(url("ready", `${BASE}kiro/?adp-nojs=1`));
    await r.handler(a.route);
    expect(a.calls.fulfill.body).not.toMatch(/<script/i);
    expect(a.calls.fulfill.body).toContain("data-pv-filter hidden");
  });
});

describe("collectData", () => {
  it("records per-page expectations from the built HTML", () => {
    const [en, ja] = data.sites[0].pages;
    expect(en).toMatchObject({ path: "kiro/", lang: "en", counterpart: "ja/kiro/", state: "ready", items: 2, withItems: "crew", h1: "Kiro updates (unofficial)" });
    expect(ja).toMatchObject({ path: "ja/kiro/", lang: "ja", counterpart: "kiro/", counterpartLang: "en", state: "ready" });
    expect(en.withoutItems).toBeTruthy();
    expect(en.noteFor[en.withoutItems]).toMatch(/^No published update for this division\. /);
    expect(data.sites[1].pages[0]).toMatchObject({ state: "empty", items: 0, emptyH: "Nothing has been published for Kiro" });
  });
  it("does not count the inline filter script or tag-joined text as long text (WP7.1-F real-browser finding)", () => {
    for (const s of data.sites) for (const p of s.pages) expect(p.long, `${s.name} ${p.path}`).toBe(false);
    const page = '<html><body><main><p>short</p><script>const x=[...document.querySelectorAll("button[data-division]")].map((b)=>b.dataset.division);</script>'
      + '<span>' + "a".repeat(50) + '</span><span>' + "b".repeat(50) + "</span></main></body></html>";
    expect(expectations(page, ["kiro/", "en", "ja/kiro/", "ja"]).long).toBe(false);
    expect(expectations(`<main><p>${"x".repeat(81)}</p></main>`, ["kiro/", "en", "ja/kiro/", "ja"]).long).toBe(true);
  });
  it("deduplicates identical files across dists", () => {
    const css = (s: any) => Object.entries(s.files).filter(([k]) => k.endsWith(".css")).map(([, v]: any) => v.blob);
    expect(css(data.sites[0])).toEqual(css(data.sites[1]));
  });
  it("refuses a dist without the page, bad names and duplicates", () => {
    expect(() => collectData([["none", none.out]])).toThrow(/has no kiro\/index.html/);
    expect(() => collectData([["Bad_Name", ready.out]])).toThrow(/site name/);
    expect(() => collectData([["a", ready.out], ["a", ready.out]])).toThrow(/duplicate/);
    expect(() => collectData([["a", "/does/not/exist"]])).toThrow(/not found/);
  });
});

describe("generated harness", () => {
  it("acceptance mode: one async (page) => {...} expression, under 2 MB, no require/import, no fonts", () => {
    const out = path.join(OUT, "acceptance.js");
    const r = main(["acceptance", "--out", out, `ready=${ready.out}`, `empty=${empty.out}`]);
    const src = fs.readFileSync(out, "utf8");
    expect(r.bytes).toBe(Buffer.byteLength(src));
    expect(r.bytes).toBeLessThan(2_000_000);
    expect(src.startsWith("async (page) => {")).toBe(true);
    const f = new Function(`return (${src});`)();
    expect(f.constructor.name).toBe("AsyncFunction");
    expect(f.length).toBe(1);
    expect(src).not.toMatch(/\brequire\(|^\s*import\s|\bimport\(/m);
    expect(src).not.toMatch(/woff2;base64|font\/woff2/);
  });
  it("navigate mode: routes and opens one page at one viewport", async () => {
    const out = path.join(OUT, "nav.js");
    main(["navigate", "--out", out, "--page", "ja/kiro/", "--width", "375", `ready=${ready.out}`]);
    const src = fs.readFileSync(out, "utf8");
    const f = new Function(`return (${src});`)();
    const calls: string[] = [];
    let handler: any;
    const page = {
      unrouteAll: async () => { calls.push("unrouteAll"); },
      route: async (pattern: string, h: any) => { calls.push(`route ${pattern}`); handler = h; },
      setViewportSize: async (v: any) => { calls.push(`viewport ${v.width}x${v.height}`); },
      goto: async (u: string) => {
        calls.push(`goto ${u}`);
        let status = 0;
        await handler({ request: () => ({ url: () => u }), fulfill: async (x: any) => { status = x.status; }, abort: async () => {} });
        return { status: () => status };
      },
      evaluate: async () => undefined,
    };
    const res = await f(page);
    expect(calls).toEqual(["unrouteAll", "route **/*", "viewport 375x812", `goto https://ready.${HARNESS_HOST}${BASE}ja/kiro/`]);
    expect(res).toMatchObject({ status: 200, attempted_external: [] });
  });
  it("rejects bad arguments", () => {
    expect(() => parseArgs(["navigate", "--out", "x", "--page", "updates/", "a=b"])).toThrow(/--page/);
    expect(() => parseArgs(["acceptance", "a=b"])).toThrow(/--out/);
    expect(() => parseArgs(["other", "--out", "x", "a=b"])).toThrow(/mode/);
    expect(() => main(["acceptance", "--out", path.join(OUT, "big.js"), "--max-bytes", "1000", `ready=${ready.out}`])).toThrow(/above --max-bytes/);
  });
  it("source embeds the same runtime functions as the module (toString)", () => {
    const src = harnessSource(data, "acceptance");
    expect(src).toContain(resolveRequest.toString());
    expect(src).toContain(runAcceptance.toString());
  });
});

describe("runAcceptance control flow against a scripted fake page", () => {
  // The fake page answers page.evaluate by which collector is passed, so the Node-side flow, keyboard sequence and
  // result shape are exercised. It cannot judge layout; the remote browser run does that.
  function fakePage(siteData: any, opts: { overflow?: boolean } = {}) {
    let handler: any;
    let current = "";
    let focusIdx = -1; // -1 before the filter
    let pressed = "all";
    const keys: string[] = [];
    const pageOf = () => { const u = new URL(current); const site = siteData.sites.find((s: any) => u.hostname.startsWith(s.name + ".")); return { site, pg: site.pages.find((p: any) => BASE + p.path === u.pathname), nojs: u.searchParams.has("adp-nojs") }; };
    const order = () => ["all", ...pageOf().pg.divisions];
    const page: any = {
      on: () => {}, off: () => {},
      unrouteAll: async () => {},
      route: async (_p: string, h: any) => { handler = h; },
      setViewportSize: async () => {},
      waitForURL: async () => {},
      click: async () => { const { pg } = pageOf(); current = current.replace(/\/agentic-dev-pulse\/.*$/, BASE + pg.counterpart); },
      goto: async (u: string) => {
        current = u; focusIdx = -1; pressed = "all";
        let status = 0;
        await handler({ request: () => ({ url: () => u }), fulfill: async (x: any) => { status = x.status; }, abort: async () => {} });
        return { status: () => status };
      },
      keyboard: {
        press: async (k: string) => {
          keys.push(k);
          const o = order();
          if (k === "Tab") focusIdx = Math.min(focusIdx + 1, o.length - 1);
          else if (k === "Shift+Tab") focusIdx = Math.max(focusIdx - 1, 0);
          else if (focusIdx >= 0) pressed = o[focusIdx];
        },
      },
      evaluate: async (fn: any) => {
        const s = String(fn);
        const { pg, nojs } = pageOf();
        const e = pg;
        const visibleDivisions = () => (pressed === "all" ? Object.entries(e.itemsIn).flatMap(([d, n]: any) => Array(n).fill(d)) : Array(e.itemsIn[pressed] ?? 0).fill(pressed));
        if (s.includes("focusVisible")) return focusIdx < 0 ? null : { division: order()[focusIdx], inFilter: true, focusVisible: true, outline: "solid 2px x", shadow: "" };
        if (s.includes("visibleDivisions")) return { visibleDivisions: visibleDivisions(), pressed: [pressed], live: visibleDivisions().length ? "" : e.noteFor[pressed] };
        if (s.includes("contrast")) {
          return {
            lang: e.lang, h1: 1, h1Text: e.h1, headings: [1, 2, 3], main: 1, scrollWidth: opts.overflow ? 2000 : 375, innerWidth: 375, offenders: [], clipped: [], longEls: e.long ? [{ inside: true }] : [],
            contrast: [{ sel: "h1", ratio: 12 }], empty: e.state === "empty", emptyH: e.emptyH, emptyBody: e.emptyBodyStart + "...", error: false,
            scope: e.state === "ready", coverage: e.state === "ready", notComplete: e.notComplete, notCompleteVisible: true, wholeFalse: e.state === "ready",
            unsupported: e.unsupported, covered: e.state === "ready" ? 1 : 0, items: e.items, itemsVisible: e.items, itemsWithSource: e.items, factInInsight: 0, insightInFacts: 0,
            factStyle: "solid/a", aiStyle: "dashed/b", filterVisible: e.state === "ready" && !nojs, langSwitch: BASE + e.counterpart,
          };
        }
        return undefined;
      },
    };
    return { page, keys };
  }
  it("all checks pass for consistent pages, and the result has the documented shape", async () => {
    const d = collectData([["ready", ready.out], ["empty", empty.out]], { base: BASE });
    const { page, keys } = fakePage(d);
    const res = await runAcceptance(page, d, makeRouter(d, resolveRequest, decodeB64Utf8));
    expect(Object.keys(res)).toEqual(["summary", "checks", "attempted_external", "missing_same_origin", "skipped_assets"]);
    expect(res.checks.filter((c: any) => !c.ok)).toEqual([]);
    expect(res.summary.total).toBeGreaterThan(100);
    expect(res.checks.some((c: any) => c.name.startsWith("filter by keyboard (Enter)"))).toBe(true);
    expect(res.checks.some((c: any) => c.name.startsWith("filter by keyboard (Space)"))).toBe(true);
    expect(res.checks.some((c: any) => c.name.startsWith("empty state explicit"))).toBe(true);
    expect(keys).toContain("Enter");
    expect(keys).toContain("Space");
    expect(res.attempted_external).toEqual([]);
  });
  it("reports overflow as a failed check instead of throwing", async () => {
    const d = collectData([["ready", ready.out]], { base: BASE });
    const { page } = fakePage(d, { overflow: true });
    const res = await runAcceptance(page, d, makeRouter(d, resolveRequest, decodeB64Utf8));
    expect(res.checks.filter((c: any) => !c.ok).every((c: any) => c.name.startsWith("no horizontal overflow"))).toBe(true);
    expect(res.summary.failed).toBe(6);
  });
});
