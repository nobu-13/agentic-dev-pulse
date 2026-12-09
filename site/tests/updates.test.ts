import { describe, expect, it } from "vitest";
import { changeCounts, matchesSearch, parseDateValue, pickFeatured, searchMatch, withinPeriod } from "../src/lib/updates";
import { filterItems } from "../src/lib/filters";

const it1 = (id: string, date: string | null, state: string) => ({ update_id: id, published_date: date ? { value: date } : null, state });
const now = new Date(Date.UTC(2026, 11, 10));

describe("featured update", () => {
  it("picks the newest date", () => expect(pickFeatured([it1("a", "2026-01-01", "ANALYZED"), it1("b", "2026-02-01", "TEMPLATE")])!.update_id).toBe("b"));
  it("breaks a tie by ANALYZED, then update_id", () => {
    expect(pickFeatured([it1("a", "2026-01-01", "TEMPLATE"), it1("b", "2026-01-01", "ANALYZED")])!.update_id).toBe("b");
    expect(pickFeatured([it1("z", "2026-01-01", "TEMPLATE"), it1("c", "2026-01-01", "TEMPLATE")])!.update_id).toBe("c");
  });
  it("ranks undated last and handles empty", () => {
    expect(pickFeatured([it1("a", null, "ANALYZED"), it1("b", "2020-01-01", "TEMPLATE")])!.update_id).toBe("b");
    expect(pickFeatured([])).toBeNull();
  });
});

describe("periods", () => {
  it("parses partial dates", () => {
    expect(parseDateValue("2026-05")!.toISOString()).toBe("2026-05-01T00:00:00.000Z");
    expect(parseDateValue("2026")!.getUTCMonth()).toBe(0);
    expect(parseDateValue("junk")).toBeNull();
  });
  it("buckets by age", () => {
    expect(withinPeriod("2026-12-05", "7d", now)).toBe(true);
    expect(withinPeriod("2026-11-20", "7d", now)).toBe(false);
    expect(withinPeriod("2026-11-20", "30d", now)).toBe(true);
    expect(withinPeriod("2026-01-01", "90d", now)).toBe(false);
    expect(withinPeriod("2027-01-01", "7d", now)).toBe(true);
    expect(withinPeriod(null, "30d", now)).toBe(false);
    expect(withinPeriod(null, "all", now)).toBe(true);
  });
});

describe("search", () => {
  const item = { title: { en: "Release v2.1", ja: "リリース v2.1" }, summary: { en: "Fixes", ja: "修正" }, package: "aidlc", version: "2.1.0" };
  it("matches title, summary, package and version in the current language", () => {
    expect(searchMatch(item, "RELEASE", "en")).toBe(true);
    expect(searchMatch(item, "aidlc 2.1.0", "en")).toBe(true);
    expect(searchMatch(item, "リリース", "en")).toBe(false);
    expect(searchMatch(item, "リリース", "ja")).toBe(true);
    expect(searchMatch(item, "ＡＩＤＬＣ", "en")).toBe(true);
    expect(searchMatch(item, "missing", "en")).toBe(false);
  });
  it("empty query matches", () => expect(matchesSearch("x", "  ")).toBe(true));
});

describe("change counts", () => {
  const rec = (cls: (string | undefined)[]) => ({ record: { claims: cls.map((c, i) => ({ claim_id: String(i), classification: c })) } }) as never;
  it("is null without classified claims", () => {
    expect(changeCounts(rec([undefined]))).toBeNull();
    expect(changeCounts(undefined)).toBeNull();
  });
  it("counts classified claims", () => expect(changeCounts(rec(["DIRECT_IMPACT", "UNKNOWN", "DIRECT_IMPACT", undefined]))).toEqual({ direct: 2, contextual: 0, unknown: 1 }));
});

describe("extended filters", () => {
  const items = [
    { package: "a", categories: [], product: "p1", type: "RELEASE", date: "2026-12-08", searchText: "alpha one" },
    { package: "a", categories: [], product: "p2", type: "TAG", date: "2026-01-01", searchText: "beta" },
  ];
  it("applies product, type, period and search", () => {
    expect(filterItems(items, { package: "", category: "", product: "p2" })).toEqual([items[1]]);
    expect(filterItems(items, { package: "", category: "", type: "RELEASE" })).toEqual([items[0]]);
    expect(filterItems(items, { package: "", category: "", period: "30d", now })).toEqual([items[0]]);
    expect(filterItems(items, { package: "", category: "", search: "BETA" })).toEqual([items[1]]);
  });
});
