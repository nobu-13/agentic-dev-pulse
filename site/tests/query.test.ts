import { describe, expect, it } from "vitest";
import { DEFAULT_LIST_STATE, parseQuery, serializeQuery, withQuery } from "../src/lib/query";
import { aggregate, donutArcs } from "../src/lib/aggregate";

describe("Latest Updates URL state", () => {
  it("parses a full address", () => {
    expect(parseQuery("?q=foo+bar&package=aidlc&product=p&category=c&type=github_release&state=ANALYZED&period=30d&sort=oldest&page=2")).toEqual({
      q: "foo bar", package: "aidlc", product: "p", category: "c", type: "github_release", state: "ANALYZED", period: "30d", sort: "oldest", page: 2,
    });
  });
  it("gives the defaults for an empty or unknown query", () => {
    expect(parseQuery("")).toEqual(DEFAULT_LIST_STATE);
    expect(parseQuery("?utm_source=x")).toEqual(DEFAULT_LIST_STATE);
  });
  it("falls back for invalid values instead of throwing", () => {
    const s = parseQuery("?period=forever&sort=sideways&page=-3");
    expect(s.period).toBe("all");
    expect(s.sort).toBe("newest");
    expect(s.page).toBe(1);
    expect(parseQuery("?page=abc").page).toBe(1);
    expect(parseQuery("?page=2.5").page).toBe(1);
  });
  it("cuts an absurdly long value", () => expect(parseQuery(`?q=${"a".repeat(1000)}`).q).toHaveLength(200));
  it("omits defaults and keeps a fixed key order", () => {
    expect(serializeQuery({})).toBe("");
    expect(serializeQuery({ page: 1, sort: "newest", period: "all" })).toBe("");
    expect(serializeQuery({ page: 3, q: "x", package: "kiro", period: "7d", sort: "oldest" })).toBe("?q=x&package=kiro&period=7d&sort=oldest&page=3");
  });
  it("omits the search text on request and keeps the other filters", () => {
    expect(serializeQuery({ q: "secret term", package: "kiro", page: 2 }, { omitSearchText: true })).toBe("?package=kiro&page=2");
    expect(serializeQuery({ q: "x" }, { omitSearchText: true })).toBe("");
  });
  it("round-trips, including characters that need escaping", () => {
    const state = { ...DEFAULT_LIST_STATE, q: "a&b=c d/日本語", package: "x y", page: 4 };
    expect(parseQuery(serializeQuery(state))).toEqual(state);
  });
  it("ignores a blank search term", () => expect(serializeQuery({ q: "   " })).toBe(""));
  it("adds the query to the other language link and replaces an old one", () => {
    expect(withQuery("/ja/updates/", "?q=foo&page=2")).toBe("/ja/updates/?q=foo&page=2");
    expect(withQuery("/ja/updates/?q=old", "?q=new")).toBe("/ja/updates/?q=new");
    expect(withQuery("/ja/updates/", "")).toBe("/ja/updates/");
    expect(withQuery("/ja/updates/#top", "?q=a")).toBe("/ja/updates/?q=a#top");
    expect(withQuery("/ja/updates/", "q=a")).toBe("/ja/updates/?q=a");
  });
});

describe("Latest Updates aggregates", () => {
  const rows = [
    { package: "a", state: "ANALYZED", review: "REVIEW_REQUIRED" },
    { package: "a", state: "TEMPLATE", review: "PUBLISHED" },
    { package: "b", state: "ANALYZED", review: "REVIEW_REQUIRED" },
  ];
  it("counts totals, states, pending review and packages", () => {
    expect(aggregate(rows, ["a", "b", "c"])).toEqual({ total: 3, analyzed: 2, notAnalyzed: 1, pending: 2, byPackage: [["a", 2], ["b", 1], ["c", 0]] });
  });
  it("gives zeros for no rows", () => expect(aggregate([], ["a"])).toEqual({ total: 0, analyzed: 0, notAnalyzed: 0, pending: 0, byPackage: [["a", 0]] }));
  it("splits a donut by value, each arc starting where the last ended", () => {
    const arcs = donutArcs([1, 3], 100);
    expect(arcs[0]).toEqual({ length: 25, offset: -0 });
    expect(arcs[1]).toEqual({ length: 75, offset: -25 });
    expect(donutArcs([0, 0], 100).every((a) => a.length === 0)).toBe(true);
  });
});

describe("search term kept out of the address in analytics builds", () => {
  it("UpdatesPage passes omitSearchText when the consent bar carries a GA id, and rewrites an incoming address", async () => {
    const { readFileSync } = await import("node:fs");
    const src = readFileSync(new URL("../src/components/UpdatesPage.astro", import.meta.url), "utf8");
    expect(src).toContain("[data-ga-id]:not([data-ga-id=''])");
    expect(src).toContain("serializeQuery({ ...st, page }, { omitSearchText: noSearchInUrl })");
    expect(src).toContain('(mode !== "none" || noSearchInUrl) && qs !== location.search');
    // Back/Forward restores the term from the in-memory history state, never from the address. Behavior is checked in a real browser:
    // site/tests/browser/search-history.playwright.mjs.
    expect(src).toContain("const entryState = noSearchInUrl ? { q: st.q } : null;");
    expect(src).toContain('if (noSearchInUrl && typeof kept === "string") s.q = kept;');
  });
});
