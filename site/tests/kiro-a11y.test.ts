import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { FIXTURES, SITE_ROOT, build, htmlFiles, read, walk, type BuildResult } from "./helpers";
import { KIRO_NOT_COMPLETE_SENTENCE, kiroSyntheticProblems, kiroViewProblems } from "../src/lib/product-view";
import { kiroDict } from "../src/lib/product-view-i18n";
import { LONG_DIVISION, LONG_TOKEN, LONG_URL, VARIANT_FILES, variants } from "./fixtures/kiro-synthetic/make-variants.mjs";

// WP7.1-F: accessibility and robustness of the scoped product view page, checked on built HTML (no browser).
// Layout-dependent checks (overflow, focus ring, keyboard, computed contrast) are in tests/browser/kiro-acceptance.playwright.mjs.
const BASE = "/agentic-dev-pulse/";
const KDIR = path.join(FIXTURES, "kiro-synthetic");
const PREVIEW_DATA = path.join(SITE_ROOT, "preview-data", "synthetic-v1");
const PREVIEW = { ADP_PREVIEW_DEPLOY: "1" };
const COMPONENT = fs.readFileSync(path.join(SITE_ROOT, "src/components/ProductViewPage.astro"), "utf8");
const STYLE = /<style>([\s\S]*?)<\/style>/.exec(COMPONENT)![1];
const tokens = fs.readFileSync(path.join(SITE_ROOT, "src/styles/tokens.css"), "utf8");
const globalCss = fs.readFileSync(path.join(SITE_ROOT, "src/styles/global.css"), "utf8");
const json = (f: string): any => JSON.parse(fs.readFileSync(path.join(KDIR, f), "utf8"));

// ---------- small HTML helpers (no DOM library: regex over Astro's predictable output) ----------
const clean = (h: string) => h.replace(/ data-astro-cid-[a-z0-9]+/g, "");
/** Content of <main> without scripts (the filter script sits at the end of main and names the data-pv selectors). */
const mainOf = (h: string) => /<main\b[^>]*>([\s\S]*)<\/main>/.exec(clean(h))![1].replace(/<script\b[\s\S]*?<\/script>/g, "");
const text = (h: string) => h.replace(/<[^>]*>/g, "").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/\s+/g, " ").trim();
const headings = (h: string) => [...clean(h).matchAll(/<h([1-6])\b/g)].map((m) => Number(m[1]));
const section = (h: string, pv: string) => { const m = new RegExp(`<section\\b[^>]*data-pv="${pv}"[^>]*>([\\s\\S]*?)</section>`).exec(clean(h)); return m ? m[1] : null; };
const ids = (h: string) => [...clean(h).matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]);

/** Accessible name problems of every native form control and button (text content, aria-label, aria-labelledby or label[for]). */
function unnamedControls(html: string): string[] {
  const h = clean(html);
  const idSet = new Set(ids(h));
  const labelled = new Set([...h.matchAll(/<label\b[^>]*\sfor="([^"]+)"/g)].map((m) => m[1]));
  const bad: string[] = [];
  const named = (attrs: string) => /\saria-label="[^"]+"/.test(attrs) || [...attrs.matchAll(/\saria-labelledby="([^"]+)"/g)].some((m) => m[1].split(/\s+/).every((x) => idSet.has(x)));
  for (const m of h.matchAll(/<button\b([^>]*)>([\s\S]*?)<\/button>/g)) if (!named(m[1]) && !text(m[2])) bad.push(`button${m[1]}`);
  for (const m of h.matchAll(/<(input|select|textarea)\b([^>]*)>/g)) {
    if (/\stype="(hidden|submit|button)"/.test(m[2])) continue;
    const id = /\sid="([^"]+)"/.exec(m[2])?.[1];
    if (!named(m[2]) && !(id && labelled.has(id))) bad.push(`${m[1]}${m[2]}`);
  }
  return bad;
}

// ---------- contrast (same WCAG formula as tests/contrast.test.ts; colours read from tokens.css, not copied) ----------
const token = (name: string): string => { const m = tokens.match(new RegExp(`--${name}:\\s*(#[0-9a-fA-F]{6})`)); if (!m) throw new Error(`token --${name}`); return m[1]; };
const rgb = (hex: string) => { const n = parseInt(hex.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; };
const lin = (c: number) => { const s = c / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; };
const lum = (c: number[]) => 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]);
const ratio = (a: number[], b: number[]) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
/** Resolves var(--x) or color-mix(in srgb, var(--a) N%, var(--b)) to sRGB. */
function colour(v: string): number[] {
  const mix = /color-mix\(in srgb,\s*var\(--([a-z-]+)\)\s*(\d+)%,\s*var\(--([a-z-]+)\)\)/.exec(v);
  if (mix) { const [a, p, b] = [rgb(token(mix[1])), Number(mix[2]) / 100, rgb(token(mix[3]))]; return a.map((x, i) => Math.round(x * p + b[i] * (1 - p))); }
  const t = /var\(--([a-z-]+)\)/.exec(v);
  if (!t) throw new Error(`not a token colour: ${v}`);
  return rgb(token(t[1]));
}
const decl = (css: string, selector: string, prop: string) => {
  const rule = new RegExp(`(?:^|[}\\s])${selector.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\s*\\{([^}]*)\\}`).exec(css);
  return rule ? new RegExp(`(?:^|;)\\s*${prop}:\\s*([^;]+)`).exec(rule[1])?.[1].trim() ?? null : null;
};

// ---------- builds ----------
let none: BuildResult; // the default build: production data path, no ADP_KIRO_VIEW
let ready: BuildResult;
let empty: BuildResult;
let degraded: BuildResult;
let long: BuildResult;
const kiroBuild = (name: string, file: string) => build(name, { data: PREVIEW_DATA, base: BASE, env: { ...PREVIEW, ADP_KIRO_VIEW: path.join(KDIR, file) } });

beforeAll(async () => {
  none = await build("kiro71-default", { base: BASE, env: { ADP_KIRO_VIEW: "" } });
  ready = await kiroBuild("kiro71-ready", "view.json");
  empty = await kiroBuild("kiro71-empty", VARIANT_FILES.empty);
  degraded = await kiroBuild("kiro71-degraded", VARIANT_FILES.degraded);
  long = await kiroBuild("kiro71-long", VARIANT_FILES.long);
});

const LANGS = [["en", "kiro/index.html", "ja/kiro/"], ["ja", "ja/kiro/index.html", "kiro/"]] as const;
const pages = (r: () => BuildResult) => LANGS.map(([lang, file, other]) => ({ lang, other, html: () => read(r().out, file) }));

describe("synthetic variants (new fixtures; view.json itself is pinned by a Python test and not touched)", () => {
  it("are current with make-variants.mjs and stay SYNTHETIC on example.invalid", () => {
    const made: Record<string, unknown> = variants(json("view.json"));
    for (const [name, file] of Object.entries(VARIANT_FILES) as [string, string][]) {
      const v = json(file);
      expect(v, file).toEqual(made[name]);
      expect(v.data_origin, file).toBe("SYNTHETIC");
      expect(kiroViewProblems(v), file).toEqual([]);
      expect(kiroSyntheticProblems(v), file).toEqual([]);
    }
  });
  it("cover the empty, degraded and long-text cases", () => {
    expect(json(VARIANT_FILES.empty).items).toEqual([]);
    expect(json(VARIANT_FILES.empty).products.some((p: any) => p.status === "COVERED")).toBe(false);
    expect(json(VARIANT_FILES.degraded).products.map((p: any) => p.status)).toEqual(expect.arrayContaining(["UNKNOWN", "NOT_COVERED", "COVERED"]));
    expect(JSON.stringify(json(VARIANT_FILES.long))).toContain(LONG_TOKEN);
  });
});

describe("default build (no ADP_KIRO_VIEW)", () => {
  it("succeeds and builds no /kiro/ or /ja/kiro/ route", () => {
    expect(none.status, none.log).toBe(0);
    expect(fs.existsSync(path.join(none.out, "kiro"))).toBe(false);
    expect(fs.existsSync(path.join(none.out, "ja", "kiro"))).toBe(false);
    expect(walk(none.out).filter((f) => /[\\/]kiro[\\/]index\.html$/.test(f) && !/packages[\\/]kiro/.test(f))).toEqual([]);
  });
  it("links nowhere to the route", () => {
    const re = new RegExp(`href="[^"]*${BASE.replace(/\//g, "\\/")}(ja\\/)?kiro\\/"`);
    const hits = htmlFiles(none.out).filter((f) => re.test(fs.readFileSync(f, "utf8")));
    expect(hits).toEqual([]);
  });
});

describe("all preview variants build and leave every AI-DLC file byte-identical", () => {
  it("build succeeds", () => {
    for (const r of [ready, empty, degraded, long]) expect(r.status, r.log).toBe(0);
  });
  it("non-Kiro output is identical across the variants", () => {
    const rel = (o: string) => walk(o).map((f) => path.relative(o, f)).filter((f) => !/^(ja[\\/])?kiro[\\/]/.test(f)).sort();
    const base = rel(ready.out);
    for (const r of [empty, degraded, long]) {
      expect(rel(r.out)).toEqual(base);
      for (const f of base) expect(fs.readFileSync(path.join(r.out, f)).equals(fs.readFileSync(path.join(ready.out, f))), f).toBe(true);
    }
  });
});

describe.each([
  ["ready", () => ready],
  ["empty", () => empty],
  ["degraded", () => degraded],
  ["long", () => long],
] as const)("document structure (%s)", (_name, r) => {
  for (const p of pages(r)) {
    it(`${p.lang}: lang, one h1, headings without skips, one main, unique ids, named controls, no table without scroll container`, () => {
      const h = p.html();
      expect(h).toMatch(new RegExp(`<html lang="${p.lang}"`));
      const hs = headings(h);
      expect(hs.filter((x) => x === 1)).toHaveLength(1);
      expect(hs[0]).toBe(1);
      hs.forEach((lv, i) => { if (i > 0) expect(lv, `heading ${i}: ${hs.join(",")}`).toBeLessThanOrEqual(hs[i - 1] + 1); });
      expect(clean(h).match(/<main\b/g)).toHaveLength(1);
      expect(clean(h)).toMatch(/<main id="main">/);
      expect(clean(h)).toMatch(/<a class="skip" href="#main">/);
      const all = ids(h);
      expect(all.length).toBe(new Set(all).size);
      expect(unnamedControls(h)).toEqual([]);
      for (const m of mainOf(h).matchAll(/<table\b/g)) expect(mainOf(h).slice(0, m.index).lastIndexOf('class="table-scroll"'), "a table must sit in a scroll container").toBeGreaterThan(-1);
      expect(h).toContain('<meta name="robots" content="noindex');
    });
    it(`${p.lang}: the language switch points to the counterpart page, which exists`, () => {
      const h = clean(p.html());
      const sw = /<a class="lang-switch" href="([^"]+)"[^>]*data-lang-switch/.exec(h);
      expect(sw?.[1]).toBe(`${BASE}${p.other}`);
      expect(fs.existsSync(path.join(r().out, p.other, "index.html"))).toBe(true);
      expect(h).toContain(`<link rel="alternate" hreflang="${p.lang === "en" ? "ja" : "en"}" href="https://example.test${BASE}${p.other}">`);
    });
    it(`${p.lang}: the script is inside <body> (not after </html>)`, () => {
      const h = p.html();
      expect(h.trimEnd().endsWith("</html>")).toBe(true);
    });
    it(`${p.lang}: never shows an error state and marks the sample`, () => {
      const h = p.html();
      expect(h).not.toContain('data-pv="error"');
      expect(h).toContain('data-pv="sample"');
      expect(h).toContain(kiroDict[p.lang].sample);
    });
  }
});

describe.each([
  ["ready", () => ready, "view.json"],
  ["degraded", () => degraded, VARIANT_FILES.degraded],
  ["long", () => long, VARIANT_FILES.long],
] as const)("published content (%s)", (_name, r, file) => {
  const v = json(file);
  for (const p of pages(r)) {
    const d = kiroDict[p.lang];
    it(`${p.lang}: declared scope, coverage note and the not-complete sentence are shown`, () => {
      const m = mainOf(p.html());
      const scope = section(m, "scope")!;
      expect(scope).toContain(d.scopeH);
      expect(text(scope)).toContain(d.notComplete);
      if (p.lang === "en") expect(d.notComplete).toBe(KIRO_NOT_COMPLETE_SENTENCE);
      for (const a of v.scope.approved_scope) expect(scope).toContain(`data-scope-division="${a.division}"`);
      const cov = section(m, "coverage")!;
      expect(cov).toContain('data-whole-product-coverage="false"');
      expect(text(cov)).toContain(d.coverageNote);
    });
    it(`${p.lang}: every product has an explicit status and every declared unsupported division is listed`, () => {
      const m = mainOf(p.html());
      for (const pr of v.products) {
        const li = new RegExp(`<li data-product="${pr.id}" data-status="${pr.status}">([\\s\\S]*?)</li>`).exec(m);
        expect(li, pr.id).not.toBeNull();
        expect(text(li![1])).toContain(d.status[pr.status as keyof typeof d.status]);
        if (pr.reason_code) expect(text(li![1])).toContain(d.reason[pr.reason_code] ?? pr.reason_code);
        if (pr.status !== "COVERED") expect(m).not.toMatch(new RegExp(`data-product="${pr.id}" data-status="COVERED"`));
      }
      for (const u of v.scope.declared_unsupported) expect(m).toContain(`data-scope-unsupported="${u.item}"`);
    });
    it(`${p.lang}: source attribution on every item, facts and AI insight in separate labelled sections`, () => {
      const m = mainOf(p.html());
      const articles = [...m.matchAll(/<article\b[^>]*data-pv-item[^>]*>([\s\S]*?)<\/article>/g)].map((x) => x[1]);
      expect(articles).toHaveLength(v.items.length);
      articles.forEach((a, i) => {
        const src = /<p data-pv="source">([\s\S]*?)<\/p>/.exec(a)!;
        expect(text(src[1]).startsWith(`${d.source}:`)).toBe(true);
        expect(src[1]).toContain(`href="${v.items[i].source.url.replace(/&/g, "&amp;")}"`);
        expect(src[1]).toContain('rel="noopener noreferrer"');
        const facts = section(a, "facts")!;
        expect(facts).not.toMatch(/data-type="(ORIGINAL_INSIGHT|TECHNICAL_INTERPRETATION)"/);
        expect(a).toContain(`aria-label="${d.factsH}"`);
        const insight = section(a, "insight");
        if (v.items[i].statements.some((s: any) => s.type === "ORIGINAL_INSIGHT" || s.type === "TECHNICAL_INTERPRETATION")) {
          expect(insight).not.toBeNull();
          expect(insight).not.toContain('data-type="SOURCE_FACT"');
          expect(text(insight!)).toContain(d.insightH);
          expect(insight).toContain('class="badge pv-type-ai"');
        }
        for (const ref of a.matchAll(/href="#([^"]+)" class="pv-anchor-ref"/g)) expect(a).toContain(`id="${ref[1]}"`);
      });
    });
    it(`${p.lang}: the filter works without JavaScript (hidden group, every item rendered) and uses native buttons`, () => {
      const m = mainOf(p.html());
      expect(m).toMatch(/<div class="pv-filter" data-pv-filter hidden role="group" aria-labelledby="pv-filter-h">/);
      expect(m).not.toMatch(/<article\b[^>]*\shidden/);
      const buttons = [...m.matchAll(/<button type="button" class="button button-quiet" data-division="([^"]+)" aria-pressed="(true|false)">([^<]+)<\/button>/g)];
      expect(buttons.map((b) => b[1])).toEqual(["all", ...v.products.map((x: any) => x.id)]);
      expect(buttons.filter((b) => b[2] === "true").map((b) => b[1])).toEqual(["all"]);
      expect(m).toMatch(/<p class="pv-filter-live" role="status" data-pv-filter-live><\/p>/);
      for (const pr of v.products) {
        const note = new RegExp(`<p data-pv-filter-note="${pr.id}" hidden>([^<]*)</p>`).exec(m);
        expect(note?.[1]).toBe(`${d.filterNone} ${d.status[pr.status as keyof typeof d.status]}.`);
      }
    });
    it(`${p.lang}: the text is in the page language (no English title on the Japanese page)`, () => {
      const m = mainOf(p.html());
      for (const it2 of v.items) expect(text(m)).toContain(text(it2.title[p.lang]));
      if (p.lang === "ja") expect(m).not.toContain(text(v.items[0].title.en) + "<");
    });
  }
});

describe("long text", () => {
  it("renders the unbreakable token, the long URL and the long division without truncation", () => {
    for (const p of pages(() => long)) {
      const m = mainOf(p.html());
      expect(text(m)).toContain(LONG_TOKEN);
      expect(m).toContain(`href="${LONG_URL}"`);
      expect(text(m)).toContain(LONG_URL);
      expect(m).toContain(`data-division="${LONG_DIVISION}"`);
    }
  });
});

describe("empty state", () => {
  for (const p of pages(() => empty)) {
    const d = kiroDict[p.lang];
    it(`${p.lang}: says nothing was published, does not imply collection, keeps the not-complete sentence`, () => {
      const m = mainOf(p.html());
      const s = /<section class="card" role="status" data-pv="empty" aria-labelledby="pv-empty-h">([\s\S]*?)<\/section>/.exec(m);
      expect(s).not.toBeNull();
      expect(text(s![1])).toContain(d.emptyH);
      expect(text(s![1])).toContain(d.emptyBody);
      expect(text(s![1])).toContain(d.notComplete);
      expect(m).not.toMatch(/data-pv-item|data-pv="coverage"|data-pv="scope"|data-status=|data-pv-filter/);
      expect(text(m)).not.toContain(d.status.COVERED);
    });
  }
});

describe("degraded divisions (collection unknown or not covered)", () => {
  it("are shown with their reason and never as covered", () => {
    for (const p of pages(() => degraded)) {
      const d = kiroDict[p.lang];
      const m = mainOf(p.html());
      expect(text(/data-product="cli" data-status="UNKNOWN">([\s\S]*?)<\/li>/.exec(m)![1])).toContain(`${d.status.UNKNOWN} (${d.reason.CLASS_UNKNOWN})`);
      expect(text(/data-product="web" data-status="NOT_COVERED">([\s\S]*?)<\/li>/.exec(m)![1])).toContain(`${d.status.NOT_COVERED} (${d.reason.TERMS_UNCONFIRMED})`);
      expect(m).not.toContain('data-scope-unsupported="cli"');
    }
  });
});

describe("Kiro CSS (component <style>)", () => {
  it("is mobile first: only min-width media queries", () => {
    const qs = [...STYLE.matchAll(/@media\s*([^{]+)\{/g)].map((m) => m[1]);
    expect(qs.length).toBeGreaterThan(0);
    expect(qs.every((q) => q.includes("min-width") && !q.includes("max-width"))).toBe(true);
  });
  it("has no fixed widths, no colour literals and no external URLs", () => {
    expect(STYLE).not.toMatch(/(?:^|[;{\s])(?:min-|max-)?width:\s*\d+(?:\.\d+)?(?:px|rem|em)/);
    expect(STYLE).not.toMatch(/#[0-9a-fA-F]{3,8}\b|\b(?:rgb|rgba|hsl|hsla)\(/);
    expect(STYLE).not.toMatch(/url\(|@import/);
  });
  it("wraps long words and lets flex children shrink", () => {
    expect(decl(STYLE, ".pv-problems code", "overflow-wrap")).toBe("anywhere");
    expect(STYLE).toMatch(/\[data-pv\][^{]*\{[^}]*overflow-wrap:\s*anywhere[^}]*min-width:\s*0/);
    expect(STYLE).toMatch(/\.pv-filter > \* \{[^}]*min-width:\s*0[^}]*max-width:\s*100%/);
    expect(globalCss).toMatch(/body \{[^}]*overflow-wrap: anywhere/);
  });
  it("has a visible :focus-visible style for the filter buttons", () => {
    const fv = /\.pv-filter button:focus-visible \{([^}]*)\}/.exec(STYLE);
    expect(fv?.[1]).toMatch(/outline:\s*2px solid var\(--accent\)/);
    expect(globalCss).toMatch(/:focus-visible \{ outline: 2px solid var\(--accent\)/);
    const built = read(ready.out, "kiro/index.html");
    expect(built).toMatch(/\.pv-filter\[data-astro-cid-[a-z0-9]+\] button\[data-astro-cid-[a-z0-9]+\]:focus-visible\{outline:2px solid var\(--accent\)/);
  });
  it("Kiro-specific text colours reach 4.5:1 on the backgrounds they sit on", () => {
    const surface = rgb(token("surface"));
    const canvas = rgb(token("canvas"));
    const pairs: [string, number[], number[]][] = [];
    // filter button pressed state: its own background
    pairs.push(["pressed filter", colour(decl(STYLE, '.pv-filter [aria-pressed="true"]', "color")!), colour(decl(STYLE, '.pv-filter [aria-pressed="true"]', "background")!)]);
    // badges and markers inside cards (surface) and, for safety, on the page canvas
    for (const sel of [".pv-type-fact", ".pv-type-ai"]) {
      const c = colour(decl(STYLE, sel, "color")!);
      pairs.push([`${sel} on surface`, c, surface], [`${sel} on canvas`, c, canvas]);
    }
    // shared classes the page relies on (sample badge, quiet buttons, links, body text)
    pairs.push(["badge-sample", colour(decl(globalCss, ".badge-sample", "color")!), colour(decl(globalCss, ".badge-sample", "background")!)]);
    for (const t of ["text", "accent"]) pairs.push([`${t} on surface`, rgb(token(t)), surface], [`${t} on canvas`, rgb(token(t)), canvas]);
    for (const [name, fg, bg] of pairs) {
      const r = ratio(fg, bg);
      console.log(`kiro contrast ${name}: ${r.toFixed(2)}`);
      expect(r, name).toBeGreaterThanOrEqual(4.5);
    }
  });
  it("fact and AI badges differ in more than colour (border style)", () => {
    expect(decl(STYLE, ".pv-type-fact", "border")).toMatch(/solid/);
    expect(decl(STYLE, ".pv-type-ai", "border")).toMatch(/dashed/);
  });
});
