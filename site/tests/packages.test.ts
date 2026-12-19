import { describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { buildRegistry, dotIndex, loadRegistry, packageStatus, parseSources, sourceEnabled } from "../src/lib/packages";
import { SITE_ROOT } from "./helpers";

const src = (id: string, pkg: string, a: string, p: string) => ({
  source_id: id, package_id: pkg, role: "REQUIRED", method: "GIT", endpoints: ["https://example.test/" + id],
  automation_permission: { state: a }, publication_permission: { state: p },
});

describe("source enabled state", () => {
  it("is derived only from the permission fields", () => {
    expect(sourceEnabled(src("a", "x", "GRANTED", "GRANTED"))).toBe("ENABLED");
    expect(sourceEnabled(src("a", "x", "GRANTED", "NOT_GRANTED"))).toBe("DISABLED");
    expect(sourceEnabled(src("a", "x", "UNCONFIRMED", "GRANTED"))).toBe("UNCONFIRMED");
    expect(sourceEnabled({})).toBe("UNCONFIRMED");
  });
  it("groups sources by package and skips malformed entries", () => {
    const m = parseSources({ sources: [src("a", "x", "GRANTED", "GRANTED"), { nope: 1 }, src("b", "y", "NOT_GRANTED", "NOT_GRANTED")] });
    expect([...m.keys()]).toEqual(["x", "y"]);
    expect(m.get("x")![0]).toMatchObject({ id: "a", endpoint: "https://example.test/a", enabled: "ENABLED" });
  });
});

describe("source display label (collection-first)", () => {
  const view = (extra: Record<string, unknown>, a = "UNCONFIRMED", pub = "UNCONFIRMED") =>
    parseSources({ sources: [{ ...src("k", "x", a, pub), eligibility_status: "ELIGIBLE", ...extra }] }).get("x")![0];
  it("shows an enabled, eligible source with UNCONFIRMED permission as a collection target, never as granted", () => {
    const v = view({ enabled: true });
    expect(v.display).toBe("COLLECTION_TARGET");
    expect(v.enabled).toBe("UNCONFIRMED");
    expect(v.publication).toBe("UNCONFIRMED");
  });
  it("shows a disabled, out of scope or NOT_GRANTED source as excluded", () => {
    expect(view({ enabled: false }).display).toBe("EXCLUDED");
    expect(view({ enabled: true, classification: { scope: "OUT_OF_SCOPE" } }).display).toBe("EXCLUDED");
    expect(view({ enabled: true }, "UNCONFIRMED", "NOT_GRANTED").display).toBe("EXCLUDED");
  });
  it("keeps a GRANTED source as ENABLED and a source without an enabled flag as PENDING", () => {
    expect(view({ enabled: true }, "GRANTED", "GRANTED").display).toBe("ENABLED");
    expect(view({}).display).toBe("PENDING");
  });
});

describe("registry", () => {
  const pkg = { id: "p1", display_name: "P1", product: "Prod", repository: "o/r", repository_note: "n", source_ids: ["a"], whole_product_coverage: false };
  it("builds views from definitions and attaches sources", () => {
    const r = buildRegistry([pkg], { sources: [src("a", "p1", "GRANTED", "GRANTED")] }, []);
    expect(r).toHaveLength(1);
    expect(r[0]).toMatchObject({ id: "p1", displayName: "P1", defined: true, wholeProductCoverage: false });
    expect(r[0].sources[0].enabled).toBe("ENABLED");
    expect(r[0].divisions).toBeUndefined();
  });
  it("lists divisions only when the definition has them", () => {
    const r = buildRegistry([{ ...pkg, divisions: { ide: { verified_in_phase1: false, required_for_package: true, source_ids: [], note: "x" } } }], null, []);
    expect(r[0].divisions).toEqual([{ key: "ide", verifiedInPhase1: false, requiredForPackage: true, sourceIds: [], note: "x" }]);
  });
  it("adds a minimal view for a package that only has items", () => {
    const r = buildRegistry([pkg], null, ["zeta", "p1"]);
    expect(r.map((p) => [p.id, p.defined])).toEqual([["p1", true], ["zeta", false]]);
    expect(r[1]).toMatchObject({ displayName: "Zeta", repository: "", sources: [] });
  });
  it("reads the real packages directory read-only", () => {
    const root = path.resolve(SITE_ROOT, "..");
    const r = loadRegistry([], root);
    // Expected ids and divisions come from the package definition files themselves.
    const dirs = fs.readdirSync(path.join(root, "packages"), { withFileTypes: true }).filter((e) => e.isDirectory() && fs.existsSync(path.join(root, "packages", e.name, "package.json")));
    expect(r.map((p) => p.id).sort()).toEqual(dirs.map((e) => JSON.parse(fs.readFileSync(path.join(root, "packages", e.name, "package.json"), "utf8")).id).sort());
    for (const p of r) {
      const raw = JSON.parse(fs.readFileSync(path.join(root, "packages", p.id, "package.json"), "utf8"));
      expect(p.divisions?.map((x) => x.key) ?? []).toEqual(Object.keys(raw.divisions ?? {}));
    }
  });
  it("gives an empty registry without a root", () => expect(loadRegistry([], null)).toEqual([]));
});

describe("dot and status", () => {
  it("dot is deterministic and in range", () => {
    expect(dotIndex("kiro")).toBe(dotIndex("kiro"));
    for (const id of ["a", "kiro", "aidlc", "zeta"]) expect(dotIndex(id)).toBeGreaterThanOrEqual(0), expect(dotIndex(id)).toBeLessThan(6);
  });
  it("status comes from real items; no items is none, not zero", () => {
    expect(packageStatus([])).toEqual({ kind: "none", count: 0, analyzed: 0 });
    expect(packageStatus([{ review_status: "PUBLISHED", state: "ANALYZED" }]).kind).toBe("published");
    expect(packageStatus([{ review_status: "PUBLISHED", state: "TEMPLATE" }, { review_status: "REVIEW_REQUIRED", state: "TEMPLATE" }]).kind).toBe("pending");
    expect(packageStatus([{ review_status: "OTHER", state: "TEMPLATE" }]).kind).toBe("listed");
  });
});
