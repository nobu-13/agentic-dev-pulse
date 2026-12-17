import { describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import crypto from "node:crypto";
import { aggregateCollection, collectionStatus, packageCompleteness, parseSources, sourceScope } from "../src/lib/packages";
import { enUi, jaUi } from "../src/lib/i18n-ui";
import { FIXTURES, SITE_ROOT } from "./helpers";
import { kiroRealProblems, kiroViewDigest, loadKiroView } from "../src/lib/product-view";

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

describe("REAL Kiro view (publication contract)", () => {
  const view = (): any => JSON.parse(fs.readFileSync(path.join(FIXTURES, "kiro-synthetic", "view.json"), "utf8"));
  const real = (): any => {
    const v = view();
    v.data_origin = "REAL";
    for (const it of v.items) it.source.url = "https://github.com/kirodotdev/KiroCrew/releases/tag/v0";
    return v;
  };
  const approve = (v: any, ref = "https://example.test/approval/1") => {
    v.human_review = { decision: "APPROVED", reviewed_by: "reviewer", reviewed_at: "2026-01-02", approval_ref: ref, approved_review_digest: kiroViewDigest(v) };
    return v;
  };
  const registry = (ref: string, digests: string[]) => {
    const f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "adp-reg-")), "registry.json");
    fs.writeFileSync(f, JSON.stringify({ approvals: [{ approval_ref: ref, approved_kiro_view_digests: digests }] }));
    return f;
  };
  const write = (v: any) => {
    const f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "adp-realview-")), "view.json");
    fs.writeFileSync(f, JSON.stringify(v));
    return f;
  };
  it("accepts a REAL view with a matching marker and a registered approval", () => {
    const v = approve(real());
    const reg = registry("https://example.test/approval/1", [v.human_review.approved_review_digest]);
    expect(kiroRealProblems(v, reg)).toEqual([]);
    const load = loadKiroView(write(v), reg);
    expect(load.state).toBe("ready");
  });
  it("rejects an unapproved REAL view, a tampered view, an unregistered approval and a synthetic host", () => {
    expect(kiroRealProblems(real(), null)).toEqual(["KIRO_REAL_VIEW_NOT_APPROVED_FOR_PUBLICATION"]);
    const v = approve(real());
    const reg = registry("https://example.test/approval/1", [v.human_review.approved_review_digest]);
    const t = JSON.parse(JSON.stringify(v));
    t.items[0].title.en = "changed";
    expect(kiroRealProblems(t, reg)).toContain("KIRO_REAL_VIEW_DIGEST_MISMATCH");
    expect(kiroRealProblems(v, registry("https://example.test/other", [v.human_review.approved_review_digest]))).toContain("KIRO_REAL_VIEW_APPROVAL_NOT_REGISTERED");
    expect(kiroRealProblems(v, registry("https://example.test/approval/1", [crypto.randomBytes(32).toString("hex")]))).toContain("KIRO_REAL_VIEW_DIGEST_NOT_APPROVED");
    expect(kiroRealProblems(v, path.join(os.tmpdir(), "no-such-registry.json"))).toContain("KIRO_REAL_VIEW_APPROVAL_NOT_REGISTERED");
    const s = approve(view());
    s.data_origin = "REAL";
    s.human_review.approved_review_digest = kiroViewDigest(s);
    const sreg = registry("https://example.test/approval/1", [s.human_review.approved_review_digest]);
    expect(kiroRealProblems(s, sreg).some((x) => x.startsWith("KIRO_REAL_VIEW_SYNTHETIC_HOST"))).toBe(true);
    expect(loadKiroView(write(real()), registry("x", [])).state).toBe("error");
  });
  it("does not accept the shipped repository registry for any Kiro view (no real approval exists)", () => {
    const v = approve(real());
    expect(kiroRealProblems(v)).toContain("KIRO_REAL_VIEW_APPROVAL_NOT_REGISTERED");
  });
});
