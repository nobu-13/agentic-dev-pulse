import { describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { compareVersions, parseVersion } from "../src/lib/updates";
import { sortRows } from "../src/lib/view";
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
