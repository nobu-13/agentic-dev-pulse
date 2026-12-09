import { describe, expect, it } from "vitest";
import { compareDates, dateKey, pickFeatured } from "../src/lib/updates";
import { httpsUrl, lastChecked, sortByDate } from "../src/lib/view";

const row = (id: string, date: string | null) => ({ id, date });
const item = (id: string, date: string | null, state = "TEMPLATE") => ({ update_id: id, published_date: date ? { value: date } : null, state });

describe("date ordering with mixed precision", () => {
  it("reads precision and never invents a displayed value", () => {
    expect(dateKey("2026")).toMatchObject({ precision: 1 });
    expect(dateKey("2026-05")).toMatchObject({ precision: 2 });
    expect(dateKey("2026-05-03")).toMatchObject({ precision: 3 });
    expect(dateKey("2026-05-03T10:20:30Z")).toMatchObject({ precision: 4 });
    expect(dateKey("junk")).toBeNull();
    expect(dateKey(null)).toBeNull();
  });
  it("orders an incomplete date by its earliest possible moment", () => {
    expect(compareDates("2026-05", "2026-04-30")).toBeLessThan(0); // newest first: May is before April in the list
    expect(compareDates("2026", "2025-12-31")).toBeLessThan(0);
    expect(compareDates("2026-05-02", "2026-05")).toBeLessThan(0);
  });
  it("puts the more precise date first when the earliest moments are equal, in both directions", () => {
    for (const dir of ["newest", "oldest"] as const) expect(compareDates("2026-05-01", "2026-05", dir)).toBeLessThan(0);
    expect(compareDates("2026-05-01T09:00", "2026-05-01")).toBeLessThan(0);
  });
  it("compares times of one day", () => expect(compareDates("2026-05-01T10:00", "2026-05-01T09:00")).toBeLessThan(0));
  it("always puts undated items last", () => {
    for (const dir of ["newest", "oldest"] as const) {
      expect(compareDates(null, "2026", dir)).toBeGreaterThan(0);
      expect(compareDates("2026", null, dir)).toBeLessThan(0);
    }
    expect(compareDates(null, null)).toBe(0);
  });
  it("sorts a mixed list the same for any input order (a total order)", () => {
    const rows = [row("e", null), row("d", "2026-05"), row("c", "2026-05-01"), row("b", "2026"), row("a", "2026-05-20"), row("f", "2026-05-01T08:00:00Z")];
    const want = ["a", "f", "c", "d", "b", "e"];
    expect(sortByDate(rows, "newest").map((r) => r.id)).toEqual(want);
    expect(sortByDate([...rows].reverse(), "newest").map((r) => r.id)).toEqual(want);
    expect(sortByDate(rows, "oldest").map((r) => r.id)).toEqual(["b", "c", "d", "f", "a", "e"]);
  });
  it("breaks a full tie by update_id", () => expect(sortByDate([row("b", "2026-01-01"), row("a", "2026-01-01")], "newest").map((r) => r.id)).toEqual(["a", "b"]));
  it("is not the string order: 2026-5 style differences and a longer string do not win", () => {
    // As text "2026-05-01" > "2026-05" and "2026" < "2026-01"; the rule gives the same results by moment, not by length.
    expect(sortByDate([row("x", "2026-05"), row("y", "2026-04-30")], "newest").map((r) => r.id)).toEqual(["x", "y"]);
    expect(sortByDate([row("x", "2026"), row("y", "2025-12-31T23:59:59Z")], "newest").map((r) => r.id)).toEqual(["x", "y"]);
  });
});

describe("featured update with mixed precision and the ANALYZED tie-break", () => {
  it("a newer date beats an ANALYZED older item", () => expect(pickFeatured([item("a", "2026-02", "TEMPLATE"), item("b", "2026-01-31", "ANALYZED")])!.update_id).toBe("a"));
  it("on an equal date ANALYZED wins even with a larger update_id", () => {
    expect(pickFeatured([item("a", "2026-03-01", "TEMPLATE"), item("z", "2026-03-01", "ANALYZED")])!.update_id).toBe("z");
    expect(pickFeatured([item("a", "2026-03-01", "INSUFFICIENT_SOURCES"), item("m", "2026-03-01", "ANALYZED"), item("b", "2026-03-01", "NOT_ANALYZED")])!.update_id).toBe("m");
  });
  it("ANALYZED also wins when the dates are the same moment at different precision", () => {
    expect(pickFeatured([item("a", "2026-03-01", "TEMPLATE"), item("b", "2026-03", "ANALYZED")])!.update_id).toBe("b");
  });
  it("then the more precise date, then the smaller update_id", () => {
    expect(pickFeatured([item("a", "2026-03", "TEMPLATE"), item("b", "2026-03-01", "TEMPLATE")])!.update_id).toBe("b");
    expect(pickFeatured([item("q", "2026-03-01", "ANALYZED"), item("p", "2026-03-01", "ANALYZED")])!.update_id).toBe("p");
  });
  it("is independent of the input order", () => {
    const list = [item("a", "2026-03", "TEMPLATE"), item("b", "2026-03-01", "ANALYZED"), item("c", null, "ANALYZED"), item("d", "2026-02-28", "ANALYZED")];
    expect(pickFeatured(list)!.update_id).toBe(pickFeatured([...list].reverse())!.update_id);
  });
});

describe("last checked", () => {
  it("compares instants, not text", () => {
    // 10:00+09:00 is 01:00Z, which is earlier than 02:00Z although the text sorts later.
    expect(lastChecked([{ last_verified_at: "2026-05-01T10:00:00+09:00" }, { last_verified_at: "2026-05-01T02:00:00Z" }])).toBe("2026-05-01T02:00:00Z");
  });
  it("ignores values that are not timestamps and gives null for none", () => {
    expect(lastChecked([{ last_verified_at: "" }, { last_verified_at: "soon" }])).toBeNull();
    expect(lastChecked([])).toBeNull();
  });
});

describe("https only links", () => {
  it("accepts https and rejects everything else", () => {
    expect(httpsUrl("https://github.com/o/r/discussions/1")).toBe("https://github.com/o/r/discussions/1");
    for (const bad of ["http://github.com/x", "javascript:alert(1)", "data:text/html,x", "//example.com", "not a url", "https://", "", null, undefined]) expect(httpsUrl(bad as string)).toBe("");
  });
});
