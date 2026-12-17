import { describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { aggregateCollection, collectionStatus, packageCompleteness, parseSources, sourceScope } from "../src/lib/packages";
import { enUi, jaUi } from "../src/lib/i18n-ui";
import { SITE_ROOT } from "./helpers";

const BANNED = ["許可待ち", "許可済み", "利用許諾確認中", "Permission Pending", "Permission Granted"];
const walkSrc = (d: string): string[] => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walkSrc(path.join(d, e.name)) : [path.join(d, e.name)]));

describe("scope labels", () => {
  it("uses the required labels and none of the removed permission labels in site/src", () => {
    expect(jaUi.pkg.scopeIn).toBe("対象");
    expect(jaUi.pkg.scopeOut).toBe("対象外");
    expect(enUi.pkg.scopeIn).toBe("In Scope");
    expect(enUi.pkg.scopeOut).toBe("Out of Scope");
    for (const f of walkSrc(path.join(SITE_ROOT, "src"))) {
      const text = fs.readFileSync(f, "utf8").toLowerCase();
      for (const b of BANNED) expect(text.includes(b.toLowerCase()), `${f} contains ${b}`).toBe(false);
    }
  });
  it("keeps the coverage labels in EN and JA the same fact and never reuses the scope labels (review 2026-12-17-064542, issue 4)", () => {
    // JA 取得を検証済み / 未検証 = EN Collection tested / Not verified. In Scope / Out of Scope (対象 / 対象外) mean only the classification.
    expect([enUi.pkg.inScope, enUi.pkg.outOfScope, enUi.pkg.verified, enUi.pkg.notCovered, enUi.pkg.covered, enUi.pkg.notCoveredShort]).toEqual(
      ["Collection tested", "Not verified", "Collection tested", "Not verified", "Collection tested", "Not verified"]);
    expect([jaUi.pkg.inScope, jaUi.pkg.outOfScope, jaUi.pkg.verified, jaUi.pkg.notCovered, jaUi.pkg.covered, jaUi.pkg.notCoveredShort]).toEqual(
      ["取得を検証済み", "未検証", "取得を検証済み", "未検証", "取得を検証済み", "未検証"]);
    for (const ui of [enUi, jaUi]) {
      const cov = [ui.pkg.inScope, ui.pkg.outOfScope, ui.pkg.verified, ui.pkg.notCovered, ui.pkg.covered, ui.pkg.notCoveredShort].map((x) => x.toLowerCase());
      for (const scope of [ui.pkg.scopeIn, ui.pkg.scopeOut]) expect(cov).not.toContain(scope.toLowerCase());
    }
  });
  it("reads the scope from the top-level classification map, inline classification, then derives it", () => {
    const base = (id: string, extra: object = {}) => ({ source_id: id, package_id: "p", ...extra });
    expect(sourceScope(base("a"), { a: { scope: "OUT_OF_SCOPE" } })).toBe("OUT_OF_SCOPE");
    expect(sourceScope(base("a", { classification: { scope: "IN_SCOPE" } }), { a: { scope: "OUT_OF_SCOPE" } })).toBe("IN_SCOPE");
    expect(sourceScope(base("a", { eligibility_status: "EXCLUDED" }))).toBe("OUT_OF_SCOPE");
    expect(sourceScope(base("a"))).toBe("IN_SCOPE");
    const m = parseSources({ sources: [base("a"), base("b")], classifications: { b: { scope: "OUT_OF_SCOPE", collection_status: "failed" } } });
    expect(m.get("p")!.map((s) => [s.scope, s.collectionOverride])).toEqual([["IN_SCOPE", undefined], ["OUT_OF_SCOPE", "failed"]]);
  });
  it("keeps the shipped Kiro out-of-scope sources out of scope and AI-DLC github atom out of scope", () => {
    const raw = JSON.parse(fs.readFileSync(path.join(SITE_ROOT, "..", "sources.json"), "utf8"));
    const all = [...parseSources(raw).values()].flat();
    for (const id of ["kiro-docs", "kiro-github-issues", "kiro-github-other", "aidlc-github-atom", "aidlc-third-party"]) expect(all.find((s) => s.id === id)?.scope, id).toBe("OUT_OF_SCOPE");
    expect(all.find((s) => s.id === "kiro-changelog-feed")?.scope).toBe("IN_SCOPE");
  });
});

describe("collection status and completeness", () => {
  it("never derives complete or failed from published data or permission", () => {
    expect(collectionStatus(0)).toBe("uncollected");
    expect(collectionStatus(3)).toBe("partial");
    expect(collectionStatus(0, "failed")).toBe("failed");
    expect(aggregateCollection([])).toBe("uncollected");
    expect(aggregateCollection(["uncollected", "failed"])).toBe("failed");
    expect(aggregateCollection(["complete", "uncollected"])).toBe("partial");
    expect(aggregateCollection(["complete", "complete"])).toBe("complete");
  });
  it("keeps overall package completeness apart from per-division completeness", () => {
    const sv = (id: string, scope: "IN_SCOPE" | "OUT_OF_SCOPE" = "IN_SCOPE", o?: "complete") => ({ id, scope, collectionOverride: o }) as never;
    const div = (key: string, ids: string[]) => ({ key, sourceIds: ids, verifiedInPhase1: true, requiredForPackage: true, note: "" });
    const pkg = { wholeProductCoverage: false, sources: [sv("a", "IN_SCOPE", "complete"), sv("b"), sv("c", "OUT_OF_SCOPE")], divisions: [div("ide", ["a"]), div("cli", ["b", "c"]), div("web", [])] };
    const c = packageCompleteness(pkg, new Map());
    expect(c.divisions).toEqual([{ key: "ide", status: "complete" }, { key: "cli", status: "uncollected" }, { key: "web", status: "uncollected" }]);
    expect(c.overall).toBe("partial");
    const whole = packageCompleteness({ ...pkg, wholeProductCoverage: true, divisions: [div("ide", ["a"])] }, new Map());
    expect(whole.overall).toBe("complete");
    expect(packageCompleteness({ ...pkg, divisions: [div("ide", ["a"])] }, new Map()).overall).toBe("partial");
  });
});
