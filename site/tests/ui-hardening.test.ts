import { describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { compareVersions, parseVersion } from "../src/lib/updates";
import { dateLabel, discussionsUrl, displayTitle, sortRows } from "../src/lib/view";
import { inlineParts } from "../src/lib/extract";
import { DEFAULT_LIST_STATE, parseQuery, serializeQuery } from "../src/lib/query";
import { giscus } from "../src/config/community";

const SITE = path.resolve(__dirname, "..");
const src = (...p: string[]) => fs.readFileSync(path.join(SITE, ...p), "utf8");

describe("version order", () => {
  it("parses release tags and rejects non-versions", () => {
    expect(parseVersion("v2.11.0")).toEqual({ parts: [2, 11, 0], pre: "" });
    expect(parseVersion("2.1.0-rc.1")).toEqual({ parts: [2, 1, 0], pre: "rc.1" });
    expect(parseVersion("abc123")).toBeNull();
    expect(parseVersion(null)).toBeNull();
  });
  it("compares numerically, not as text", () => {
    expect(compareVersions("v2.11.0", "v2.9.0", "newest")).toBeLessThan(0);
    expect(compareVersions("v2.11.0", "v2.9.0", "oldest")).toBeGreaterThan(0);
    expect(compareVersions("v1.0", "v1.0.0")).toBe(0);
  });
  it("ranks a pre-release below its release", () => expect(compareVersions("2.1.0-rc.1", "2.1.0", "newest")).toBeGreaterThan(0));
  it("puts a missing or unparseable version last in both directions", () => {
    expect(compareVersions(null, "v1.0.0", "newest")).toBeGreaterThan(0);
    expect(compareVersions(null, "v1.0.0", "oldest")).toBeGreaterThan(0);
  });
  it("sortRows uses version only and never invents a date for a Tag-only item", () => {
    const rows = [
      { id: "a", date: "2026-05-01", version: "v1.0.0" },
      { id: "b", date: null, version: "v2.1.5" },
      { id: "c", date: "2026-01-01", version: "v2.9.0" },
      { id: "d", date: "2026-09-01", version: null },
    ];
    expect(sortRows(rows, "version").map((r) => r.id)).toEqual(["c", "b", "a", "d"]);
    expect(sortRows(rows, "version-asc").map((r) => r.id)).toEqual(["a", "b", "c", "d"]);
    expect(sortRows(rows, "newest").map((r) => r.id)).toEqual(["d", "a", "c", "b"]);
    expect(rows[1].date).toBeNull();
  });
  it("keeps newest as the default sort and round-trips the version keys", () => {
    expect(DEFAULT_LIST_STATE.sort).toBe("newest");
    expect(parseQuery("?sort=version").sort).toBe("version");
    expect(parseQuery("?sort=version-asc").sort).toBe("version-asc");
    expect(parseQuery("?sort=bogus").sort).toBe("newest");
    expect(serializeQuery({ sort: "version" })).toBe("?sort=version");
    expect(serializeQuery({ sort: "newest" })).toBe("");
  });
});

describe("UI hardening", () => {
  it("sets the tap target to the 44px token on the language switch and breadcrumbs", () => {
    const css = src("src", "styles", "global.css");
    expect(css).toMatch(/\.seg-group > \*[^}]*min-height: var\(--tap\)/);
    expect(css).toMatch(/\.breadcrumb a[^}]*min-height: var\(--tap\)/);
    expect(src("src", "styles", "tokens.css")).toContain("--tap: 2.75rem");
  });
  it("serves one bilingual 404 (GitHub Pages serves only the root 404.html) with the Japanese text marked lang=ja", () => {
    const page = src("src", "pages", "404.astro");
    expect(page).toContain('<p lang="ja">');
    expect(page).toContain("ページが見つかりません");
    expect(page).toContain("noindex");
    expect(fs.existsSync(path.join(SITE, "src", "pages", "ja", "404.astro"))).toBe(false);
  });
  it("shows a Discussions link only from the record URL or an enabled giscus repo (no guessed 404 link)", () => {
    expect(giscus.enabled).toBe(false);
    const g = src("src", "components", "Giscus.astro");
    expect(g).toContain("httpsUrl(url) || (enabled ?");
    expect(g).toContain("data-discussion-off");
  });
  it("preview robots stays Disallow-all and the official build writes no robots.txt or sitemap", () => {
    const cfg = src("astro.config.mjs");
    expect(cfg).toContain("Disallow: /");
    expect(cfg).not.toMatch(/sitemap/i);
  });
});

describe("WP7 content quality (real-browser findings)", () => {
  it("never exposes Markdown marks: code, bold and links become structure or plain label text", () => {
    expect(inlineParts("Run `aidlc update` and **Upgrade** now.")).toEqual([
      { text: "Run ", code: false }, { text: "aidlc update", code: true }, { text: " and ", code: false },
      { text: "Upgrade", code: false, strong: true }, { text: " now.", code: false },
    ]);
    const parts = inlineParts("see [`runtime/kiro/` for Kiro](harnesses/kiro.md#x) done");
    expect(parts.map((p) => p.text).join("")).toBe("see runtime/kiro/ for Kiro done");
    expect(parts.some((p) => p.text.includes("]("))).toBe(false);
  });
  it("shows a full timestamp as its date and invents nothing", () => {
    expect(dateLabel("2026-01-22T10:06:47Z")).toBe("2026-01-22");
    expect(dateLabel("2026-12-09")).toBe("2026-12-09");
  });
  it("gives a version-only title the package name", () => {
    expect(displayTitle("v0.1.0", "v0.1.0", "AI-DLC")).toBe("AI-DLC v0.1.0");
    expect(displayTitle("AI-DLC v2.12.0: Main", "v2.12.0", "AI-DLC")).toBe("AI-DLC v2.12.0: Main");
    expect(displayTitle("Notes", null, "AI-DLC")).toBe("Notes");
  });
  it("links to Discussions only when it is enabled (the page 404s otherwise)", () => {
    expect(discussionsUrl("o/r", false)).toBe("");
    expect(discussionsUrl("o/r", true)).toBe("https://github.com/o/r/discussions");
    expect(giscus.enabled).toBe(false);
  });
  it("keeps the consent bar from covering the page end on narrow screens and closes the mobile TOC on pick", () => {
    expect(src("src/styles/global.css")).toMatch(/html\[data-consent-open\] body \{ padding-block-end: 14rem; \}\n@media \(min-width: 40.01rem\)/);
    expect(src("src/components/DetailPage.astro")).toContain('details.toc-mobile a');
  });
  it("gives a long article a way back to the top", () => {
    expect(src("src/components/DetailPage.astro")).toContain("data-back-to-top");
  });
  it("labels the per-update counts as claims and uses one wording for source states", () => {
    const i18n = src("src/lib/i18n.ts");
    expect(i18n).toContain('direct: "Direct impact claims"');
    expect(src("src/lib/i18n-ui.ts")).toContain('sourceCounts: "{enabled} permitted, {unconfirmed} pending, {off} not enabled"');
  });
});
