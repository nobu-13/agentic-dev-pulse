import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { ALL_FILTER_IDS, FIXTURES, build, expectedFilterIds, read, type BuildResult } from "./helpers";
import { loadSiteData } from "../src/lib/load";
import { fmt, paginate, sortByDate, PAGE_SIZE } from "../src/lib/view";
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

describe("list model helpers", () => {
  const rows = [{ id: "b", date: "2030-01-02" }, { id: "a", date: "2030-01-02" }, { id: "c", date: null }, { id: "d", date: "2030-02-01" }];
  it("sorts by date both ways, undated last, ties by id", () => {
    expect(sortByDate(rows, "newest").map((r) => r.id)).toEqual(["d", "a", "b", "c"]);
    expect(sortByDate(rows, "oldest").map((r) => r.id)).toEqual(["a", "b", "d", "c"]);
  });
  it("paginates with clamping", () => {
    const list = Array.from({ length: 23 }, (_, i) => i);
    expect(PAGE_SIZE).toBe(10);
    expect(paginate(list, 1).rows).toHaveLength(10);
    expect(paginate(list, 3).rows).toHaveLength(3);
    expect(paginate(list, 99).page).toBe(3);
    expect(paginate([], 1)).toEqual({ rows: [], page: 1, pages: 1 });
  });
  it("fills placeholders", () => expect(fmt("{n} of {m}", { n: 1, m: 2 })).toBe("1 of 2"));
});

describe("Latest Updates type filter with two source types", () => {
  it("renders the type filter with exactly the types present, and the package filter too", async () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "adp-types-"));
    fs.cpSync(path.join(FIXTURES, "many"), dir, { recursive: true });
    const idx = JSON.parse(fs.readFileSync(path.join(dir, "index.json"), "utf8"));
    idx.items.forEach((t: any, n: number) => {
      if (n % 2 !== 0) return;
      t.source_type = "changelog";
      const f = path.join(dir, "updates", `${t.update_id}.json`);
      const d = JSON.parse(fs.readFileSync(f, "utf8"));
      d.record.source_type = "changelog";
      fs.writeFileSync(f, JSON.stringify(d));
    });
    fs.writeFileSync(path.join(dir, "index.json"), JSON.stringify(idx));
    const r = await build("upd-two-types", { data: dir, base: "/" });
    expect(r.status, r.log).toBe(0);
    const html = read(r.out, "updates/index.html");
    const sel = new RegExp('<select[^>]*id="f-type"[^>]*>([\\s\\S]*?)</select>').exec(html);
    expect(sel, "type filter").not.toBeNull();
    const values = [...sel![1].matchAll(/<option value="([^"]*)"/g)].map((m) => m[1]).filter((v) => v !== "");
    expect(values.sort()).toEqual(["changelog", "github_release"]);
  });
});

describe("Latest Updates page output", async () => {
  let out: BuildResult;
  beforeAll(async () => { out = await build("upd-many", { data: path.join(FIXTURES, "many"), base: "/" }); });
  it("renders every row with its filter data attributes, newest first", () => {
    const html = read(out.out, "updates/index.html");
    const ids = [...html.matchAll(/<li class="update[^"]*" data-update-id="([^"]+)"/g)].map((m) => m[1]);
    expect(ids).toHaveLength(12);
    expect(ids[0]).toBe("kiro-sample-12");
    for (const a of ["data-package=", "data-categories=", "data-state=", "data-type=", "data-date=", "data-search="]) expect(html).toContain(a);
  });
  it("offers filters built from real values only, and leaves out a filter with fewer than two options", () => {
    const html = read(out.out, "updates/index.html");
    const data = loadSiteData(path.join(FIXTURES, "many"));
    const want = expectedFilterIds(data.items, data.items.map((i) => data.details.get(i.update_id)?.record.product ?? ""));
    for (const id of ["f-search", "f-sort"]) expect(html).toContain(`id="${id}"`);
    for (const id of ALL_FILTER_IDS) expect(html.includes(`id="${id}"`), id).toBe(want.includes(id));
    // This data set has one source type, so the type filter must be absent while the package filter is present.
    expect(want).toContain("f-package");
    expect(html).not.toContain('id="f-type"');
    expect(html).toContain('aria-live="polite"');
    expect(html).toContain('id="no-match" hidden');
  });
  it("renders the mobile filter button, a pager for more than 10 items and no breaking pills", () => {
    const html = read(out.out, "updates/index.html");
    expect(html).toContain('id="filter-toggle"');
    expect(html).toContain('aria-expanded="false" aria-controls="filter-panel"');
    expect(html).toContain('id="pager"');
    expect(html).not.toMatch(/breaking/i);
  });
  it("keeps the list in Japanese on the ja page", () => {
    expect(read(out.out, "ja/updates/index.html")).toContain("サンプル kiro 更新 12");
  });
});
