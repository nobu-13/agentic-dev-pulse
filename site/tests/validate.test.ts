import { describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { loadSiteData, sortItems } from "../src/lib/load";
import { validateIndex, validateIndexItem } from "../src/lib/validate";
import { FIXTURES } from "./helpers";

const fx = (n: string) => path.join(FIXTURES, n);
const readJson = (p: string) => JSON.parse(fs.readFileSync(p, "utf8"));

describe("validateIndex", () => {
  it("accepts the empty fixture", () => {
    expect(validateIndex(readJson(fx("empty/index.json"))).items).toEqual([]);
  });
  it("rejects a wrong schema_version", () => {
    expect(() => validateIndex(readJson(fx("bad-index-schema/index.json")))).toThrow(/schema_version/);
  });
  it("rejects non-objects and missing required fields", () => {
    expect(() => validateIndex(null)).toThrow();
    expect(() => validateIndex({ schema_version: "adp-site-data/v1" })).toThrow(/generated_at/);
  });
  it("rejects an unknown data_origin", () => {
    const idx = readJson(fx("empty/index.json"));
    idx.data_origin = "MAYBE";
    expect(() => validateIndex(idx)).toThrow(/data_origin/);
  });
});

describe("validateIndexItem", () => {
  const good = readJson(fx("many/index.json")).items[0];
  it("accepts a good item", () => expect(validateIndexItem(good, 0)).toEqual([]));
  it("reports missing ja text", () => {
    const bad = { ...good, title: { en: "x", ja: "" } };
    expect(validateIndexItem(bad, 0).join()).toMatch(/title\.ja/);
  });
  it("rejects unsafe ids", () => {
    expect(validateIndexItem({ ...good, update_id: "../x" }, 0).join()).toMatch(/unsafe/);
  });
});

describe("loadSiteData", () => {
  it("loads many items across packages and categories", () => {
    const d = loadSiteData(fx("many"));
    expect(d.items).toHaveLength(12);
    expect(d.warnings).toEqual([]);
    expect(new Set(d.items.map((i) => i.package))).toEqual(new Set(["aidlc", "kiro"]));
    expect(new Set(d.items.map((i) => i.primary_category)).size).toBeGreaterThan(2);
  });
  it("sorts latest first", () => {
    const d = loadSiteData(fx("many"));
    const dates = d.items.map((i) => i.published_date!.value);
    expect([...dates].sort().reverse()).toEqual(dates);
    expect(sortItems([{ published_date: null, update_id: "b" }, { published_date: { value: "2030-01-02" }, update_id: "a" }])[0].update_id).toBe("a");
  });
  it("loads empty data", () => {
    const d = loadSiteData(fx("empty"));
    expect(d.items).toEqual([]);
    expect(d.index.data_origin).toBe("NONE");
  });
  it("skips each kind of inconsistent item and logs a warning", () => {
    const logs: string[] = [];
    const d = loadSiteData(fx("inconsistent"), { log: (m) => logs.push(m) });
    expect(d.items.map((i) => i.update_id)).toEqual(["aidlc-sample-01"]);
    const all = d.warnings.join("\n");
    expect(all).toMatch(/aidlc-sample-02.*missing/);
    expect(all).toMatch(/aidlc-sample-03.*does not match/);
    expect(all).toMatch(/aidlc-sample-04.*schema_version/);
    expect(all).toMatch(/aidlc-sample-05.*ja/);
    expect(all).toMatch(/\.\.\/escape.*unsafe/);
    expect(logs.length).toBe(d.warnings.length);
    expect(logs.every((l) => l.includes("WARNING"))).toBe(true);
  });
  it("throws in strict mode", () => {
    expect(() => loadSiteData(fx("inconsistent"), { strict: true })).toThrow(/ADP_STRICT=1/);
  });
  it("does not throw in strict mode when data is clean", () => {
    expect(() => loadSiteData(fx("many"), { strict: true })).not.toThrow();
  });
  it("throws for a bad index and for a missing index", () => {
    expect(() => loadSiteData(fx("bad-index-schema"))).toThrow(/schema_version/);
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "adp-"));
    expect(() => loadSiteData(tmp)).toThrow();
  });
  it("reads the real Phase 1 evidence export", () => {
    const d = loadSiteData(path.resolve(__dirname, "../../docs/evidence/phase-1/m3/aidlc-real-run/site-data"));
    expect(d.warnings).toEqual([]);
    expect(d.items.length).toBeGreaterThan(0);
  });
});
