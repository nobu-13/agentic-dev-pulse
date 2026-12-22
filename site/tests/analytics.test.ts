import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import {
  ALLOWED_PARAMS,
  ANALYTICS_SUSPENDED,
  CONSENT_VERSION,
  CONSENT_KEY,
  MEASUREMENT_ID_RE,
  EVENT,
  LOADER_REFERRER_POLICY,
  REFERRER_POLICY,
  suspensionTestOverride,
  cookieDomains,
  decideAnalytics,
  eventForLinkKind,
  gaCookieNames,
  hostOnly,
  linkEventParams,
  loaderUrl,
  pageTypeOf,
  pageViewParams,
  parseConsent,
  parseMeasurementId,
  sanitizeReferrer,
  sanitizeUrl,
  serializeConsent,
  type EnableInput,
} from "../src/lib/analytics";
import { dict } from "../src/lib/i18n";
import { FIXTURES, SITE_ROOT, build, htmlFiles, read, walk, type BuildResult } from "./helpers";

// A clearly fake ID. It exists only in this test file and in temporary test builds. It is never a default or a workflow value.
const FAKE_ID = "G-FAKETEST01";

const goodIndex = { published: true, preview_not_published: false, data_origin: "REAL", items: [{ review_status: "PUBLISHED", data_origin: "REAL" }] };
const official = (over: Partial<EnableInput> = {}): EnableInput => ({
  id: FAKE_ID, dev: false, previewDeploy: false, requirePublished: true, index: goodIndex, suspended: false, ...over,
});

// TDC WP1: GA4 is suspended until the privacy defects are fixed and a human decides to re-enable it.
describe("analytics suspension", () => {
  const suspensionFile = JSON.parse(fs.readFileSync(path.join(SITE_ROOT, "src/config/analytics-suspension.json"), "utf8"));
  it("is lifted in this tree (owner approval recorded, Phase 2.1 Round 5)", () => {
    expect(suspensionFile.suspended).toBe(false);
    expect(ANALYTICS_SUSPENDED).toBe(false);
    expect(suspensionFile.reenabled.approved_by).toBe("owner");
    expect(suspensionFile.reenable_requires.join(" ")).toMatch(/human decision/);
    expect(suspensionFile.reenable_requires.join(" ")).toMatch(/real-tag check/);
  });
  it("the suspension switch still turns analytics off when asked, and is off by default now", () => {
    const { suspended: _, ...noFlag } = official();
    expect(decideAnalytics(noFlag).enabled).toBe(true);
    expect(decideAnalytics(official({ suspended: true }))).toEqual({ enabled: false, id: null, reason: expect.stringContaining("suspended"), suspended: true });
  });
  it("astro.config.mjs reads the same file and requires suspended === false before writing the client bundle", () => {
    const cfg = fs.readFileSync(path.join(SITE_ROOT, "astro.config.mjs"), "utf8");
    expect(cfg).toContain('"./src/config/analytics-suspension.json"');
    expect(cfg).toContain("suspension.suspended === false ||");
  });
  it("consent version was raised to 4 in Phase 2.1 Round 5 (notice now says query parameters may be sent, q is redacted, one WebKit hit may follow withdrawal), so every earlier choice is asked again", () => {
    expect(CONSENT_VERSION).toBe(4);
    expect(parseConsent(JSON.stringify({ v: 1, state: "granted" }))).toBeNull();
    expect(parseConsent(JSON.stringify({ v: 2, state: "granted" }))).toBeNull();
    expect(parseConsent(JSON.stringify({ v: 3, state: "granted" }))).toBeNull();
    expect(parseConsent(JSON.stringify({ v: 4, state: "granted" }))).toBe("granted");
  });
  it("the test override is not wired in any workflow", () => {
    for (const n of ["build.yml", "deploy-pages.yml", "auto-deploy-pages.yml", "deploy-preview-pages.yml"]) {
      expect(fs.readFileSync(path.join(SITE_ROOT, "..", ".github/workflows", n), "utf8")).not.toContain("ADP_ANALYTICS_TEST_UNSUSPEND");
      expect(fs.readFileSync(path.join(SITE_ROOT, "..", ".github/workflows", n), "utf8")).not.toContain("ADP_ANALYTICS_TEST_BUILD");
    }
    expect(suspensionTestOverride()).toBe(false);
  });
});

describe("decideAnalytics enable matrix", () => {
  it("is on only for the official build with a valid ID", () => {
    const d = decideAnalytics(official());
    expect(d.enabled).toBe(true);
    expect(d.id).toBe(FAKE_ID);
  });
  it("is off without an ID", () => {
    expect(decideAnalytics(official({ id: undefined })).enabled).toBe(false);
    expect(decideAnalytics(official({ id: "" })).enabled).toBe(false);
  });
  it("is off for invalid IDs", () => {
    for (const id of ["UA-12345-1", "GTM-ABCDEF", "g-faketest01", "G-", "G-AB", "G-FAKETEST01; alert(1)", "G-FAKETEST01\n"]) {
      const d = decideAnalytics(official({ id }));
      // trim() accepts trailing whitespace only; everything else is rejected
      expect(d.enabled, id).toBe(id === "G-FAKETEST01\n");
    }
  });
  it("is off in dev, preview and non-publication builds", () => {
    expect(decideAnalytics(official({ dev: true })).enabled).toBe(false);
    expect(decideAnalytics(official({ previewDeploy: true })).enabled).toBe(false);
    expect(decideAnalytics(official({ requirePublished: false })).enabled).toBe(false);
  });
  it("is off for synthetic, mixed and unapproved data", () => {
    const idx = (o: object) => ({ ...goodIndex, ...o });
    expect(decideAnalytics(official({ index: idx({ data_origin: "SYNTHETIC" }) })).enabled).toBe(false);
    expect(decideAnalytics(official({ index: idx({ data_origin: "MIXED" }) })).enabled).toBe(false);
    expect(decideAnalytics(official({ index: idx({ published: false }) })).enabled).toBe(false);
    expect(decideAnalytics(official({ index: idx({ preview_not_published: true }) })).enabled).toBe(false);
    expect(decideAnalytics(official({ index: idx({ items: [{ review_status: "CANDIDATE", data_origin: "REAL" }] }) })).enabled).toBe(false);
    expect(decideAnalytics(official({ index: idx({ items: [{ review_status: "PUBLISHED", data_origin: "SYNTHETIC" }] }) })).enabled).toBe(false);
  });
  it("parseMeasurementId accepts only G- IDs", () => {
    expect(parseMeasurementId(FAKE_ID)).toBe(FAKE_ID);
    expect(parseMeasurementId(undefined)).toBeNull();
    expect(parseMeasurementId(42)).toBeNull();
  });
});

describe("URL sanitizing", () => {
  it("drops query, hash and credentials", () => {
    expect(sanitizeUrl("https://example.test/ja/updates/?q=secret+name#frag")).toBe("https://example.test/ja/updates/");
    expect(sanitizeUrl("https://user:pw@example.test/a/b/?x=1")).toBe("https://example.test/a/b/");
    expect(sanitizeUrl("javascript:alert(1)")).toBe("");
    expect(sanitizeUrl("mailto:a@b.c")).toBe("");
    expect(sanitizeUrl("not a url")).toBe("");
    expect(sanitizeUrl(undefined)).toBe("");
  });
  it("keeps unicode paths encoded and drops unicode query and hash (boundary)", () => {
    expect(sanitizeUrl("https://example.test/ja/updates/?q=%E5%90%88%E6%88%90&x=合成#断片")).toBe("https://example.test/ja/updates/");
    expect(sanitizeUrl("https://example.test/ja/更新/?q=1")).toBe("https://example.test/ja/%E6%9B%B4%E6%96%B0/");
    expect(sanitizeUrl("https://example.test?q=only-query")).toBe("https://example.test/");
    expect(sanitizeUrl("https://example.test/#only-hash")).toBe("https://example.test/");
    expect(sanitizeUrl("https://example.test/p?")).toBe("https://example.test/p");
    expect(sanitizeUrl("https://user:pw@example.test:8443/p?q=1#h")).toBe("https://example.test:8443/p");
    expect(sanitizeUrl("https://example.test/p;jsessionid=1?q=1")).not.toContain("q=1");
    expect(sanitizeUrl("")).toBe("");
    expect(sanitizeUrl(null)).toBe("");
  });
  it("referrer: same origin keeps the path, another site keeps the origin only, never query, hash or credentials", () => {
    const here = "https://example.test/ja/updates/?q=alice#h";
    expect(sanitizeReferrer("https://example.test/about/?ref=secret#frag", here)).toBe("https://example.test/about/");
    expect(sanitizeReferrer("https://search.example/results/path?q=%E5%90%88%E6%88%90&utm=1#x", here)).toBe("https://search.example/");
    expect(sanitizeReferrer("https://user:pw@other.example/a/b?token=1", here)).toBe("https://other.example/");
    expect(sanitizeReferrer("https://example.test:8443/p?q=1", here)).toBe("https://example.test:8443/");
    expect(sanitizeReferrer("", here)).toBe("");
    expect(sanitizeReferrer("javascript:alert(1)", here)).toBe("");
    expect(sanitizeReferrer("not a url", here)).toBe("");
    expect(sanitizeReferrer(undefined, here)).toBe("");
    expect(sanitizeReferrer("https://other.example/x?q=1", "")).toBe("https://other.example/");
  });
  it("referrer policy constants never send a Referer to other sites", () => {
    expect(REFERRER_POLICY).toBe("same-origin");
    expect(LOADER_REFERRER_POLICY).toBe("no-referrer");
  });
  it("hostOnly never returns a path or query", () => {
    expect(hostOnly("https://github.com/o/r/releases/tag/v1?token=abc#x")).toBe("github.com");
    expect(hostOnly("ftp://x.test/")).toBe("");
  });
});

describe("event payloads", () => {
  const ctx = { lang: "ja", pageType: "article", packageId: "aidlc", updateId: "aidlc-release-v2.11.5" };
  const allowed = new Set<string>(ALLOWED_PARAMS);
  it("page_view carries language, type, package, update_id and a clean location", () => {
    const p = pageViewParams(ctx, "https://example.test/ja/updates/x/?q=a@b.c#h", "https://example.test/ja/updates/?q=alice", "Title");
    expect(p).toEqual({
      adp_lang: "ja", adp_page_type: "article", adp_package: "aidlc", adp_update_id: "aidlc-release-v2.11.5",
      page_location: "https://example.test/ja/updates/x/", page_referrer: "https://example.test/ja/updates/", page_title: "Title",
    });
  });
  it("page_view payload never contains query, hash, unicode search terms or external referrer paths (regression EN-001)", () => {
    const p = pageViewParams(
      ctx,
      "https://example.test/updates/?q=%E5%90%88%E6%88%90SECRET&x=1#frag-SECRET",
      "https://search.example/r/SECRET?q=SECRET#SECRET",
      "Latest Updates",
    );
    const all = JSON.stringify(p);
    expect(all).not.toContain("SECRET");
    expect(all).not.toMatch(/[?#]/);
    expect(p.page_location).toBe("https://example.test/updates/");
    expect(p.page_referrer).toBe("https://search.example/");
  });
  it("page_location and page_referrer are omitted, not empty strings, when they sanitize to empty", () => {
    for (const bad of ["", "about:blank", "not a url", "javascript:alert(1)", undefined as unknown as string]) {
      const p = pageViewParams(ctx, bad, bad, "T");
      expect(p).not.toHaveProperty("page_location");
      expect(p).not.toHaveProperty("page_referrer");
    }
    const q = pageViewParams(ctx, "https://example.test/a/", "", "T");
    expect(q).not.toHaveProperty("page_referrer");
    expect(q.page_location).toBe("https://example.test/a/");
  });
  it("EN and JA of the same article aggregate under one update_id", () => {
    const en = pageViewParams({ ...ctx, lang: "en" }, "https://example.test/updates/x/", "", "T");
    const ja = pageViewParams(ctx, "https://example.test/ja/updates/x/", "", "T");
    expect(en.adp_update_id).toBe(ja.adp_update_id);
    expect(en.adp_lang).not.toBe(ja.adp_lang);
  });
  it("link events send the host only", () => {
    const s = linkEventParams(ctx, "https://github.com/o/r/releases/tag/v1?a=b#c");
    expect(s.adp_link_host).toBe("github.com");
    expect(JSON.stringify(s)).not.toContain("releases");
    expect(JSON.stringify(s)).not.toContain("a=b");
    expect(linkEventParams({ lang: "en" }, "https://github.com/o/r/discussions", "u-1").adp_update_id).toBe("u-1");
  });
  it("never contains a key outside the allow list and drops unsafe values", () => {
    const bad = { lang: "fr", pageType: "<script>", packageId: "A B", updateId: "x y?q=1" };
    const all = [pageViewParams(bad, "https://example.test/?email=a@b.c", "", ""), linkEventParams(bad, "https://a.test/?u=1")];
    for (const p of all) for (const k of Object.keys(p)) expect(allowed.has(k), k).toBe(true);
    expect(all[0]).toEqual({ page_location: "https://example.test/" });
    for (const forbidden of ["email", "user", "search", "q", "query", "token", "credential", "body", "name"]) {
      for (const k of ALLOWED_PARAMS) expect(k.toLowerCase().split("_")).not.toContain(forbidden);
    }
  });
  it("maps link kinds to events", () => {
    expect(eventForLinkKind("source")).toBe(EVENT.externalSource);
    expect(eventForLinkKind("discussions")).toBe(EVENT.discussions);
    expect(eventForLinkKind("other")).toBeNull();
  });
  it("derives the page type", () => {
    expect(pageTypeOf("")).toBe("overview");
    expect(pageTypeOf("updates/")).toBe("updates");
    expect(pageTypeOf("updates/abc/")).toBe("article");
    expect(pageTypeOf("packages/aidlc/")).toBe("package");
    expect(pageTypeOf("privacy/")).toBe("privacy");
    expect(pageTypeOf("zzz/")).toBe("other");
  });
});

describe("consent and cookie helpers", () => {
  it("round-trips a versioned consent value", () => {
    expect(parseConsent(serializeConsent("granted"))).toBe("granted");
    expect(parseConsent(serializeConsent("denied"))).toBe("denied");
  });
  it("treats unknown, old and malformed values as undecided", () => {
    for (const v of [null, "", "granted", "{", JSON.stringify({ v: 0, state: "granted" }), JSON.stringify({ v: 1, state: "maybe" })]) {
      expect(parseConsent(v), String(v)).toBeNull();
    }
  });
  it("names the GA4 cookies and the domains to clear", () => {
    expect(gaCookieNames(FAKE_ID)).toEqual(["_ga", "_ga_FAKETEST01"]);
    expect(cookieDomains("a.b.example.com")).toEqual(["", ".a.b.example.com", ".b.example.com", ".example.com"]);
    expect(cookieDomains("localhost")).toEqual([""]);
    expect(cookieDomains("127.0.0.1")).toEqual([""]);
  });
  it("encodes the ID in the loader URL", () => {
    expect(loaderUrl("G-AB&x=1")).toBe("https://www.googletagmanager.com/gtag/js?id=G-AB%26x%3D1");
  });
});

describe("astro.config.mjs asset condition", () => {
  const cfg = fs.readFileSync(path.join(SITE_ROOT, "astro.config.mjs"), "utf8");
  it("uses the same ID pattern and official-build conditions as decideAnalytics, so it cannot be looser", () => {
    expect(cfg).toContain(MEASUREMENT_ID_RE.toString());
    expect(cfg).toContain('process.env.ADP_REQUIRE_PUBLISHED === "1"');
    expect(cfg).toContain('process.env.ADP_PREVIEW_DEPLOY !== "1"');
  });
  it("decideAnalytics refuses every case the asset condition refuses", () => {
    const base = { id: "G-ABC123XYZ", dev: false, previewDeploy: false, requirePublished: true, suspended: false } as const;
    const ix = { published: true, preview_not_published: false, data_origin: "REAL", items: [] } as never;
    expect(decideAnalytics({ ...base, index: ix }).enabled).toBe(true);
    expect(decideAnalytics({ ...base, id: "G-bad", index: ix }).enabled).toBe(false);
    expect(decideAnalytics({ ...base, requirePublished: false, index: ix }).enabled).toBe(false);
    expect(decideAnalytics({ ...base, previewDeploy: true, index: ix }).enabled).toBe(false);
  });
});

describe("workflows", () => {
  const wf = (n: string) => fs.readFileSync(path.join(SITE_ROOT, "..", ".github/workflows", n), "utf8");
  it("only deploy-pages.yml and auto-deploy-pages.yml wire the measurement ID, on the official build step", () => {
    expect(wf("build.yml")).not.toContain("PUBLIC_GA_MEASUREMENT_ID");
    expect(wf("deploy-preview-pages.yml")).not.toContain("PUBLIC_GA_MEASUREMENT_ID");
    const d = wf("deploy-pages.yml");
    expect(d).toContain("PUBLIC_GA_MEASUREMENT_ID: ${{ vars.PUBLIC_GA_MEASUREMENT_ID }}");
    expect(d).not.toMatch(/G-[A-Z0-9]{6,}/);
    expect(d).toMatch(/- run: npm run build\n\s+env:\n\s+#[^\n]*\n\s+PUBLIC_GA_MEASUREMENT_ID/);
    const a = wf("auto-deploy-pages.yml");
    expect(a).toContain("PUBLIC_GA_MEASUREMENT_ID: ${{ vars.PUBLIC_GA_MEASUREMENT_ID }}");
    expect(a.match(/PUBLIC_GA_MEASUREMENT_ID: /g)).toHaveLength(1);
    expect(a).not.toMatch(/G-[A-Z0-9]{6,}/);
    expect(a).toMatch(/run: npm run build\n\s+env:\n\s+#[^\n]*\n\s+PUBLIC_GA_MEASUREMENT_ID/);
  });
  it("no workflow or source default contains a measurement ID literal", () => {
    const files = [
      ...walk(path.join(SITE_ROOT, "src")),
      ...walk(path.join(SITE_ROOT, "..", ".github")),
      path.join(SITE_ROOT, "astro.config.mjs"),
    ];
    for (const f of files) expect(fs.readFileSync(f, "utf8"), f).not.toMatch(/["'\s=:]G-[A-Z0-9]{8,12}["'\s]/);
  });
});

// ---- Builds ----
const BASE = "/agentic-dev-pulse/";
const many = path.join(FIXTURES, "many");
const PREVIEW_DATA = path.join(SITE_ROOT, "preview-data", "synthetic-v1");
const ENV = { PUBLIC_GA_MEASUREMENT_ID: FAKE_ID };

/** A temporary published-looking data set made from the test fixture. Never real data. */
function publishedDir(): string {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "adp-ga-"));
  fs.cpSync(many, dir, { recursive: true });
  const idx = JSON.parse(fs.readFileSync(path.join(dir, "index.json"), "utf8"));
  idx.items = idx.items.filter((i: any) => i.review_status === "PUBLISHED");
  idx.published = true;
  idx.data_origin = "REAL";
  const hr = { decision: "APPROVED", reviewed_by: "test-human", reviewed_at: "2030-01-01T00:00:00Z" };
  for (const i of idx.items) {
    i.data_origin = "REAL";
    i.human_review = hr;
    const f = path.join(dir, "updates", `${i.update_id}.json`);
    const d = JSON.parse(fs.readFileSync(f, "utf8"));
    d.record.synthetic = false;
    d.labels.data_origin = "REAL";
    d.human_review = hr;
    fs.writeFileSync(f, JSON.stringify(d));
  }
  fs.writeFileSync(path.join(dir, "index.json"), JSON.stringify(idx));
  return dir;
}

// "adp-analytics.js" (not "adp-analytics"): the suspended Privacy Notice names the stored key adp-analytics-consent in its text.
const MARKERS = ["googletagmanager", "google-analytics", "adp-analytics.js", "adp-consent", "data-adp-consent", "consent-bar", "gtag"];
const htmlOf = (b: BuildResult) => htmlFiles(b.out).map((f) => ({ f, html: fs.readFileSync(f, "utf8") }));
function expectNoAnalytics(b: BuildResult) {
  expect(b.status, b.log).toBe(0);
  for (const { f, html } of htmlOf(b)) for (const m of MARKERS) expect(html, `${m} in ${f}`).not.toContain(m);
  expect(fs.existsSync(path.join(b.out, "adp-analytics.js"))).toBe(false);
  expect(walk(b.out).some((f) => /analytics/i.test(path.basename(f)))).toBe(false);
  for (const { f, html } of htmlOf(b)) expect(html, f).not.toMatch(/<script[^>]*analytics/i);
}

let noId: BuildResult;
let idNotPublished: BuildResult;
let idPreview: BuildResult;
let idPublished: BuildResult;
let publishedNoId: BuildResult;
let dataDir: string;

beforeAll(async () => {
  dataDir = publishedDir();
  noId = await build("ga-no-id", { data: many, base: BASE });
  idNotPublished = await build("ga-id-dev-data", { data: many, base: BASE, env: ENV });
  idPreview = await build("ga-id-preview", { data: PREVIEW_DATA, base: BASE, env: { ...ENV, ADP_PREVIEW_DEPLOY: "1" } });
  publishedNoId = await build("ga-published-no-id", { data: dataDir, base: BASE, requirePublished: true });
  idPublished = await build("ga-published-id", { data: dataDir, base: BASE, requirePublished: true, env: ENV });
});

describe("Privacy Notice standard GA4 collection paragraph (runs while suspended)", () => {
  const flat = (lang: "en" | "ja") => JSON.stringify(dict[lang]);
  const URL_RE = /https:\/\/support\.google\.com\/analytics\/answer\/9234069/;
  it("EN and JA both carry the Google list URL and the same standard event names", () => {
    for (const lang of ["en", "ja"] as const) {
      const text = flat(lang);
      expect(text, lang).toMatch(URL_RE);
      for (const ev of ["first_visit", "session_start", "user_engagement"]) expect(text, `${lang} ${ev}`).toContain(ev);
      expect(text, lang).not.toContain("not part of the list above");
      expect(text, lang).not.toContain("上の一覧には含まれません");
    }
  });
  it("the 'no others' claim is limited to the data the site itself adds, in both languages", () => {
    expect(flat("en")).toContain("no others of the data the site itself adds");
    expect(flat("ja")).toContain("サイトが自ら付けるデータとして次の項目だけ");
  });
});

describe("built site, analytics disabled", () => {
  it("has nothing without an ID", () => expectNoAnalytics(noId));
  it("has nothing with an ID on non-publication data (local, CI, synthetic, candidates)", () => expectNoAnalytics(idNotPublished));
  it("has nothing in the synthetic preview deployment even with an ID", () => expectNoAnalytics(idPreview));
  it("has nothing in the official build when no ID is set", () => expectNoAnalytics(publishedNoId));
  it("the Privacy page says no analytics is active, in both languages", () => {
    const en = read(noId.out, "privacy/index.html");
    const ja = read(noId.out, "ja/privacy/index.html");
    expect(en).toContain("Analytics is not active");
    expect(ja).toContain("アクセス解析は有効ではありません");
    expect(en).not.toContain("data-adp-consent-settings");
  });
});

describe.skipIf(!ANALYTICS_SUSPENDED)("built site, official build with a test ID while analytics is suspended", () => {
  it("builds and has no analytics at all (no Google URL, no consent bar, no client bundle)", () => expectNoAnalytics(idPublished));
  it("the Privacy page says analytics is suspended and not active, in both languages, with no settings control", () => {
    const en = read(idPublished.out, "privacy/index.html");
    const ja = read(idPublished.out, "ja/privacy/index.html");
    for (const h of [en, ja]) {
      expect(h).toContain("data-adp-analytics-suspended");
      expect(h).not.toContain("data-adp-consent-settings");
      expect(h).not.toContain("data-adp-consent=");
      // the notice must not keep the claims the real-tag check disproved
      expect(h).not.toContain("without any query string or fragment");
      expect(h).not.toContain("クエリ文字列とフラグメントを除いた");
    }
    expect(en).toContain("Analytics is not active");
    expect(en).toContain("Google Analytics was suspended");
    expect(en).toContain("_ga cookies");
    expect(ja).toContain("アクセス解析は有効ではありません");
    expect(ja).toContain("Google Analytics は停止しています");
    expect(ja).toContain("_ga の Cookie");
  });
});

// These tests describe the enabled state. They run again automatically once the suspension is lifted.
describe.skipIf(ANALYTICS_SUSPENDED)("built site, official build with a test ID", () => {
  const pages = () => htmlOf(idPublished);
  it("builds", () => expect(idPublished.status, idPublished.log).toBe(0));
  it("static HTML has no Google URL and no inline analytics code before consent", () => {
    for (const { f, html } of pages()) {
      expect(html, f).not.toMatch(/googletagmanager|google-analytics|gtag\(|dataLayer/);
      expect(html, f).not.toMatch(/https:\/\/[a-z.]*google[a-z.]*\/(gtag|g\/collect)/);
    }
  });
  it("renders a hidden consent bar with two equal buttons and an own-origin deferred script", () => {
    for (const { f, html } of pages()) {
      if (f.endsWith("404.html")) continue;
      const bar = html.match(/<section id="adp-consent"[^>]*>/)?.[0] ?? "";
      expect(bar, f).toContain(" hidden");
      expect(bar).toContain(`data-ga-id="${FAKE_ID}"`);
      const m = [...html.matchAll(/<button[^>]*data-adp-consent="(denied|granted)"[^>]*>/g)];
      expect(m.length, f).toBeGreaterThanOrEqual(2);
      for (const b of m) expect(b[0]).toContain('class="button button-quiet"');
      expect(html).toContain(`<script defer src="${BASE}adp-analytics.js"></script>`);
      expect(html).not.toContain('type="checkbox"');
    }
  });
  it("writes the own-origin client bundle that loads gtag only from code", () => {
    const js = fs.readFileSync(path.join(idPublished.out, "adp-analytics.js"), "utf8");
    expect(js).toContain("https://www.googletagmanager.com/gtag/js");
    expect(js).toContain("allow_google_signals");
    expect(js).toContain("send_page_view");
    expect(js).not.toContain(FAKE_ID);
  });
  it("article pages carry the persistent update_id and package, the same in EN and JA", () => {
    const idx = JSON.parse(fs.readFileSync(path.join(dataDir, "index.json"), "utf8"));
    const first = idx.items[0];
    const attr = (html: string, n: string) => (html.match(/<section id="adp-consent"[^>]*>/)?.[0] ?? "").match(new RegExp(`data-${n}="([^"]*)"`))?.[1];
    const en = read(idPublished.out, `updates/${first.update_id}/index.html`);
    const ja = read(idPublished.out, `ja/updates/${first.update_id}/index.html`);
    expect(attr(en, "update-id")).toBe(first.update_id);
    expect(attr(ja, "update-id")).toBe(first.update_id);
    expect(attr(en, "page-type")).toBe("article");
    expect(attr(en, "package")).toBe(first.package);
    expect(attr(en, "lang")).toBe("en");
    expect(attr(ja, "lang")).toBe("ja");
    expect(en).toContain('data-adp-link-kind="source"');
    expect(en).not.toContain('data-adp-link-kind="discussions"');
  });
  it("every page declares referrer policy same-origin before any script, in analytics and non-analytics builds", () => {
    for (const b of [idPublished, noId]) {
      for (const { f, html } of htmlOf(b)) {
        if (/404\.html$/.test(f)) continue;
        const metas = html.match(/<meta name="referrer" content="([^"]*)"/g) ?? [];
        expect(metas, f).toEqual(['<meta name="referrer" content="same-origin"']);
        expect(html.indexOf('name="referrer"'), f).toBeLessThan(html.indexOf("<script"));
      }
    }
  });
  it("Privacy Notice EN and JA state exactly what the implementation sends (no query or fragment, referrer, Referer)", () => {
    const en = read(idPublished.out, "privacy/index.html");
    const ja = read(idPublished.out, "ja/privacy/index.html");
    expect(en).toContain("without any query string or fragment");
    expect(en).toContain("only as the site name (origin) when that page is on another site");
    expect(en).toContain("not to send a Referer header to other sites (referrer policy same-origin)");
    expect(en).toContain("words typed into the search box are not intentionally sent");
    expect(en).toContain("URL query parameters may still reach Google");
    expect(en).toContain("they appear as (redacted)");
    expect(en).toContain("some browsers (WebKit, including Safari) may still send one page view that was already queued");
    expect(en).not.toContain("never sends text typed");
    expect(en).toContain("first_visit, session_start and user_engagement");
    expect(en).toContain("no others of the data the site itself adds");
    expect(en).not.toContain("not part of the list above");
    expect(ja).toContain("クエリ文字列とフラグメントを除いた");
    expect(ja).toContain("別のサイトのときはサイト名(オリジン)のみを送信します");
    expect(ja).toContain("Referer ヘッダを送らないよう指示している");
    expect(ja).toContain("検索ボックスに入力した語を意図して送信することはありません");
    expect(ja).toContain("(redacted) と表示されます");
    expect(ja).toContain("一部のブラウザ(Safari を含む WebKit)では、撤回前にすでに待機していたページビューが 1 件送信されることがあります");
    expect(ja).toContain("first_visit、session_start、user_engagement");
    expect(ja).not.toContain("上の一覧には含まれません");
  });
  it("both Privacy pages offer the settings control and Google links", () => {
    for (const p of ["privacy/index.html", "ja/privacy/index.html"]) {
      const html = read(idPublished.out, p);
      expect(html).toContain("data-adp-consent-settings");
      expect(html).toContain("data-adp-consent-status");
      expect(html).toContain("https://policies.google.com/technologies/partner-sites");
      expect(html).not.toContain("Analytics is not active");
    }
  });
});

// ---- Client behaviour with a faked DOM. No network, no Google. ----
describe("client script behaviour", () => {
  type Listener = (e: any) => void;
  function setup(opts: { stored?: string | null; cookies?: string; host?: string; href?: string; origin?: string; referrer?: string } = {}) {
    const store = new Map<string, string>();
    if (opts.stored) store.set(CONSENT_KEY, opts.stored);
    const cookieWrites: string[] = [];
    const appended: any[] = [];
    const listeners: Listener[] = [];
    const root: any = {
      hidden: true,
      dataset: { gaId: FAKE_ID, lang: "ja", pageType: "article", package: "aidlc", updateId: "aidlc-release-v2.11.5" },
      contains: () => false,
    };
    const status: any = { dataset: { granted: "G", denied: "D", unset: "U" }, textContent: "" };
    const doc: any = {
      referrer: opts.referrer ?? "https://ref.test/p?q=1",
      title: "T",
      head: { appendChild: (el: any) => appended.push(el) },
      documentElement: { toggleAttribute: vi.fn() },
      getElementById: (id: string) => (id === "adp-consent" ? root : null),
      querySelectorAll: () => [status],
      createElement: () => ({}),
      addEventListener: (_t: string, fn: Listener) => listeners.push(fn),
      activeElement: null,
    };
    Object.defineProperty(doc, "cookie", { get: () => opts.cookies ?? "", set: (v: string) => cookieWrites.push(v) });
    const reload = vi.fn(() => { reloadOrder.push(store.get(CONSENT_KEY) ?? null); });
    const reloadOrder: (string | null)[] = [];
    const win: any = {};
    vi.stubGlobal("window", win);
    vi.stubGlobal("document", doc);
    vi.stubGlobal("location", { href: opts.href ?? "https://example.test/ja/updates/x/?q=alice#h", origin: opts.origin, hostname: opts.host ?? "a.example.test", reload });
    vi.stubGlobal("localStorage", { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => void store.set(k, v) });
    const click = (attrs: Record<string, string>, extra: Record<string, string> = {}) => {
      const el: any = { dataset: attrs, href: extra.href };
      const target = { closest: (sel: string) => (sel.includes(Object.keys(attrs)[0] === "adpConsent" ? "data-adp-consent]" : "data-adp-link-kind") ? el : null) };
      for (const l of listeners) l({ target });
    };
    const events = () => (win.dataLayer ?? []).map((a: any) => Array.from(a));
    return { win, root, status, store, reload, reloadOrder, cookieWrites, appended, click, events };
  }
  const load = async () => {
    vi.resetModules();
    await import("../src/scripts/analytics-client");
  };
  afterEach(() => vi.unstubAllGlobals());

  it("before any choice: shows the bar and sends or loads nothing", async () => {
    const c = setup();
    await load();
    expect(c.root.hidden).toBe(false);
    expect(c.appended).toHaveLength(0);
    expect(c.win.dataLayer).toBeUndefined();
    expect(c.win.gtag).toBeUndefined();
    expect(c.status.textContent).toBe("U");
  });

  it("accept stores the choice, loads gtag async once and sends one sanitized page_view", async () => {
    const c = setup();
    await load();
    c.click({ adpConsent: "granted" });
    expect(c.store.get(CONSENT_KEY)).toBe(serializeConsent("granted"));
    expect(c.root.hidden).toBe(true);
    expect(c.appended).toHaveLength(1);
    expect(c.appended[0].async).toBe(true);
    expect(c.appended[0].src).toBe(loaderUrl(FAKE_ID));
    expect(c.appended[0].referrerPolicy).toBe("no-referrer");
    expect(() => c.appended[0].onerror()).not.toThrow();
    const ev = c.events();
    expect(ev[0]).toEqual(["consent", "default", { ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied", analytics_storage: "granted" }]);
    const config = ev.find((e: any[]) => e[0] === "config");
    expect(config[1]).toBe(FAKE_ID);
    expect(config[2]).toMatchObject({ send_page_view: false, allow_google_signals: false, allow_ad_personalization_signals: false, page_location: "https://example.test/ja/updates/x/" });
    const pv = ev.filter((e: any[]) => e[0] === "event" && e[1] === "page_view");
    expect(pv).toHaveLength(1);
    expect(pv[0][2].page_location).toBe("https://example.test/ja/updates/x/");
    expect(pv[0][2].page_referrer).toBe("https://ref.test/");
    expect(pv[0][2].adp_update_id).toBe("aidlc-release-v2.11.5");
    expect(JSON.stringify(ev)).not.toContain("alice");
    expect(c.status.textContent).toBe("G");
  });

  it("falls back to '<origin>/' for page_location when the location sanitizes to empty, never an empty string or the raw href", async () => {
    const c = setup({ href: "about:blank?q=alice#h", origin: "https://example.test" });
    await load();
    c.click({ adpConsent: "granted" });
    const ev = c.events();
    const set = ev.find((e: any[]) => e[0] === "set");
    const config = ev.find((e: any[]) => e[0] === "config");
    expect(set[1].page_location).toBe("https://example.test/");
    expect(config[2].page_location).toBe("https://example.test/");
    expect(JSON.stringify(ev)).not.toContain("alice");
    const pv = ev.find((e: any[]) => e[0] === "event" && e[1] === "page_view");
    expect(pv[2]).not.toHaveProperty("page_location");
  });

  it("falls back to an empty page_location only when the origin is unusable (opaque or absent)", async () => {
    for (const origin of ["null", undefined]) {
      const c = setup({ href: "about:blank?q=alice", origin });
      await load();
      c.click({ adpConsent: "granted" });
      expect(c.events().find((e: any[]) => e[0] === "config")[2].page_location).toBe("");
      vi.unstubAllGlobals();
    }
  });

  it("an empty referrer is omitted from the page_view and sent as an empty string only in set/config", async () => {
    for (const referrer of ["", "not a url", "javascript:alert(1)"]) {
      const c = setup({ referrer });
      await load();
      c.click({ adpConsent: "granted" });
      const ev = c.events();
      const pv = ev.find((e: any[]) => e[0] === "event" && e[1] === "page_view");
      expect(pv[2]).not.toHaveProperty("page_referrer");
      expect(ev.find((e: any[]) => e[0] === "set")[1].page_referrer).toBe("");
      expect(ev.find((e: any[]) => e[0] === "config")[2].page_referrer).toBe("");
      vi.unstubAllGlobals();
    }
  });

  it("a stored acceptance loads on the next page without asking again", async () => {
    const c = setup({ stored: serializeConsent("granted") });
    await load();
    expect(c.root.hidden).toBe(true);
    expect(c.appended).toHaveLength(1);
  });

  it("sends link events only after consent, with the host only", async () => {
    const c = setup();
    await load();
    c.click({ adpLinkKind: "source" }, { href: "https://github.com/o/r/releases/tag/v1?x=1" });
    expect(c.events()).toHaveLength(0);
    c.click({ adpConsent: "granted" });
    c.click({ adpLinkKind: "source", adpUpdateId: "u-1" }, { href: "https://github.com/o/r/releases/tag/v1?x=1" });
    c.click({ adpLinkKind: "discussions" }, { href: "https://github.com/o/r/discussions" });
    const ev = c.events().filter((e: any[]) => e[0] === "event" && e[1] !== "page_view");
    expect(ev.map((e: any[]) => e[1])).toEqual([EVENT.externalSource, EVENT.discussions]);
    expect(ev[0][2]).toMatchObject({ adp_link_host: "github.com", adp_update_id: "u-1", adp_lang: "ja" });
    expect(JSON.stringify(ev)).not.toContain("releases");
  });

  it("reject stores a denied state, loads nothing and clears _ga cookies", async () => {
    const c = setup();
    await load();
    c.click({ adpConsent: "denied" });
    expect(c.store.get(CONSENT_KEY)).toBe(serializeConsent("denied"));
    expect(c.appended).toHaveLength(0);
    expect(c.win.dataLayer).toBeUndefined();
    expect(c.win[`ga-disable-${FAKE_ID}`]).toBe(true);
    expect(c.cookieWrites.some((w) => w.startsWith("_ga=; Max-Age=0") && w.includes("domain=.example.test"))).toBe(true);
    expect(c.cookieWrites.some((w) => w.startsWith("_ga_FAKETEST01=; Max-Age=0"))).toBe(true);
  });

  it("withdrawal after accept stops new measurement and clears cookies", async () => {
    const c = setup();
    await load();
    c.click({ adpConsent: "granted" });
    c.click({ adpConsent: "denied" });
    expect(c.win[`ga-disable-${FAKE_ID}`]).toBe(true);
    // a denied consent update would make the loaded tag act (cookieless ping), so none may be queued
    expect(c.events().some((e: any[]) => e[0] === "consent" && e[1] === "update")).toBe(false);
    expect(JSON.stringify(c.events())).not.toContain('"analytics_storage":"denied"');
    expect(c.events().map((e: any[]) => e[0])).toEqual(["consent", "js", "set", "config"]);
    const before = c.events().length;
    c.click({ adpLinkKind: "source" }, { href: "https://github.com/o/r" });
    expect(c.events().length).toBe(before);
    expect(c.cookieWrites.length).toBeGreaterThan(0);
    expect(c.status.textContent).toBe("D");
  });

  it("re-accepting after withdrawal does not load a second tag or double count page_view", async () => {
    const c = setup();
    await load();
    c.click({ adpConsent: "granted" });
    c.click({ adpConsent: "denied" });
    c.click({ adpConsent: "granted" });
    expect(c.appended).toHaveLength(1);
    expect(c.win[`ga-disable-${FAKE_ID}`]).toBe(false);
    expect(c.events().filter((e: any[]) => e[1] === "page_view")).toHaveLength(1);
  });

  it("fix A order: consent default, set, config (send_page_view false) all precede the script and the single page_view", async () => {
    const c = setup();
    const order: string[] = [];
    await load();
    (document as any).head.appendChild = (el: any) => { order.push("script:" + (c.events().length)); c.appended.push(el); };
    c.click({ adpConsent: "granted" });
    const ev = c.events();
    expect(ev.map((e: any[]) => e[0] + (e[1] === "page_view" ? ":pv" : ""))).toEqual(["consent", "js", "set", "config", "event:pv"]);
    // the script element is added when exactly the four setup commands are queued, before the page_view
    expect(order).toEqual(["script:4"]);
    expect(ev[2][1]).toEqual({ page_location: "https://example.test/ja/updates/x/", page_referrer: "https://ref.test/" });
    expect(JSON.stringify(ev)).not.toMatch(/alice|q=|#h|history|replaceState/);
  });

  it("withdrawal after the tag loaded stores denied first, then reloads exactly once", async () => {
    const c = setup();
    await load();
    c.click({ adpConsent: "granted" });
    expect(c.reload).not.toHaveBeenCalled();
    c.click({ adpConsent: "denied" });
    expect(c.reload).toHaveBeenCalledTimes(1);
    expect(c.reloadOrder).toEqual([serializeConsent("denied")]);
    expect(c.win[`ga-disable-${FAKE_ID}`]).toBe(true);
    c.click({ adpConsent: "denied" });
    expect(c.reload).toHaveBeenCalledTimes(1);
  });

  it("no reload when the tag never loaded on this page (first-time reject, bar or settings)", async () => {
    const c = setup();
    await load();
    c.click({ adpConsent: "denied" });
    expect(c.reload).not.toHaveBeenCalled();
    expect(c.store.get(CONSENT_KEY)).toBe(serializeConsent("denied"));
  });

  it("no reload loop: init with stored denied or granted never reloads, and stored denied loads no tag", async () => {
    const d = setup({ stored: serializeConsent("denied") });
    await load();
    expect(d.reload).not.toHaveBeenCalled();
    expect(d.appended).toHaveLength(0);
    expect(d.win.gtag).toBeUndefined();
    expect(d.status.textContent).toBe("D");
    const g = setup({ stored: serializeConsent("granted") });
    await load();
    expect(g.reload).not.toHaveBeenCalled();
  });

  it("withdrawal drops events that are still queued and later calls are no-ops", async () => {
    const c = setup();
    await load();
    c.click({ adpConsent: "granted" });
    expect(c.events().some((e: any[]) => e[1] === "page_view")).toBe(true);
    c.click({ adpConsent: "denied" });
    // the queued page_view (not yet read by a tag) is removed
    expect(c.events().some((e: any[]) => e[0] === "event")).toBe(false);
    expect(c.events().some((e: any[]) => e[0] === "consent" && e[1] === "update")).toBe(false);
    expect(c.win[`ga-disable-${FAKE_ID}`]).toBe(true);
    const n = c.events().length;
    c.win.gtag("event", "page_view", {});
    expect(c.events().length).toBe(n);
    // accepting again after a purged page_view sends one page_view and re-enables sending
    c.click({ adpConsent: "granted" });
    expect(c.events().filter((e: any[]) => e[1] === "page_view")).toHaveLength(1);
    expect(c.win[`ga-disable-${FAKE_ID}`]).toBe(false);
    expect(c.appended).toHaveLength(1);
  });

  it("never sends the query string, the hash or text typed in a search box", async () => {
    const c = setup();
    await load();
    c.click({ adpConsent: "granted" });
    // the page URL carries ?q=alice#h; typing and input events have no listener in the client at all
    const all = JSON.stringify(c.events());
    expect(all).not.toContain("alice");
    expect(all).not.toContain("q=");
    expect(all).not.toContain("#h");
    expect(c.events().filter((e: any[]) => e[0] === "event").map((e: any[]) => e[1])).toEqual(["page_view"]);
    expect(c.events().filter((e: any[]) => e[0] === "event")[0][2].page_location).toBe("https://example.test/ja/updates/x/");
  });

  it("a stored acceptance sends exactly one page_view per load", async () => {
    const c = setup({ stored: serializeConsent("granted") });
    await load();
    expect(c.events().filter((e: any[]) => e[1] === "page_view")).toHaveLength(1);
    expect(c.appended).toHaveLength(1);
  });

  it("a failed or blocked gtag.js load, or a throwing DOM insert, does not break the page", async () => {
    const c = setup();
    await load();
    c.click({ adpConsent: "granted" });
    const el = c.appended[0];
    expect(typeof el.onerror).toBe("function");
    expect(() => el.onerror(new Error("blocked"))).not.toThrow();
    expect(c.root.hidden).toBe(true);
    // the dataLayer queue still works and later choices still work
    expect(() => c.click({ adpConsent: "denied" })).not.toThrow();
    expect(c.status.textContent).toBe("D");

    const d = setup();
    d.root.hidden = true;
    (document as any).head.appendChild = () => { throw new Error("csp"); };
    await load();
    expect(() => d.click({ adpConsent: "granted" })).not.toThrow();
  });

  it("survives blocked storage", async () => {
    const c = setup();
    vi.stubGlobal("localStorage", { getItem: () => { throw new Error("blocked"); }, setItem: () => { throw new Error("blocked"); } });
    await load();
    expect(c.root.hidden).toBe(false);
    expect(() => c.click({ adpConsent: "denied" })).not.toThrow();
  });
});
