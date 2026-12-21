// Publication contract v2: APPROVED (human approval, no deployment fact) is publishable only with its approval marker.
// The repository data/site-data is read, never written; mutations run on temporary copies.
import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { ANALYTICS_SUSPENDED, decideAnalytics, type EnableInput } from "../src/lib/analytics";
import { loadSiteData, publishedProblems } from "../src/lib/load";
import { previewProblems } from "../src/lib/preview";
import { reviewKind } from "../src/lib/view";
import { aidlcIds, build, htmlFiles, SITE_ROOT, type BuildResult } from "./helpers";

const FAKE_ID = "G-FAKETEST01";
const REPO_DATA = path.resolve(SITE_ROOT, "..", "data", "site-data");
const hasData = fs.existsSync(path.join(REPO_DATA, "index.json"));

const marker = { decision: "APPROVED", reviewed_by: "t", reviewed_at: "t", approval_ref: "r", approved_review_digest: "d" };
const idx = (items: EnableInput["index"]["items"]) => ({ published: true, preview_not_published: false, data_origin: "REAL", items });
const official = (index: EnableInput["index"]): EnableInput => ({ id: FAKE_ID, dev: false, previewDeploy: false, requirePublished: true, index, suspended: false });

describe("analytics with APPROVED items", () => {
  it("is on for APPROVED items with an approval marker on the official build", () => {
    expect(decideAnalytics(official(idx([{ review_status: "APPROVED", data_origin: "REAL", human_review: marker }]))).enabled).toBe(true);
  });
  it("is off for APPROVED without a marker or without approved_review_digest", () => {
    expect(decideAnalytics(official(idx([{ review_status: "APPROVED", data_origin: "REAL" }]))).enabled).toBe(false);
    const { approved_review_digest: _, ...noDigest } = marker;
    expect(decideAnalytics(official(idx([{ review_status: "APPROVED", data_origin: "REAL", human_review: noDigest }]))).enabled).toBe(false);
  });
  it("stays off for REVIEW_REQUIRED, synthetic, dev, preview and non-publication builds", () => {
    const ok = idx([{ review_status: "APPROVED", data_origin: "REAL", human_review: marker }]);
    expect(decideAnalytics(official(idx([{ review_status: "REVIEW_REQUIRED", data_origin: "REAL", human_review: marker }]))).enabled).toBe(false);
    expect(decideAnalytics(official(idx([{ review_status: "APPROVED", data_origin: "SYNTHETIC", human_review: marker }]))).enabled).toBe(false);
    expect(decideAnalytics({ ...official(ok), dev: true }).enabled).toBe(false);
    expect(decideAnalytics({ ...official(ok), previewDeploy: true }).enabled).toBe(false);
    expect(decideAnalytics({ ...official(ok), requirePublished: false }).enabled).toBe(false);
  });
  it("shows APPROVED as human-approved, never as published", () => {
    expect(reviewKind("APPROVED")).toBe("approved");
    expect(reviewKind("PUBLISHED")).toBe("published");
  });
});

function copyData(): string {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "adp-approved-"));
  fs.cpSync(REPO_DATA, dir, { recursive: true });
  return dir;
}
const rw = (f: string, fn: (d: any) => void) => {
  const d = JSON.parse(fs.readFileSync(f, "utf8"));
  fn(d);
  fs.writeFileSync(f, JSON.stringify(d));
};

describe.skipIf(!hasData)("loader secondary gate on the registered data", () => {
  it("accepts the registered APPROVED data", () => {
    const data = loadSiteData(REPO_DATA, { strict: true });
    // the AI-DLC records are exactly the 34 registered ones; items of other packages are validated by publishedProblems like any other
    const aidlc = aidlcIds(REPO_DATA);
    expect(aidlc.length).toBe(34);
    expect(data.index.items.filter((i: any) => i.package === "aidlc").map((i: any) => i.update_id).sort()).toEqual(aidlc);
    expect(data.index.items.length).toBeGreaterThanOrEqual(34);
    expect(publishedProblems(REPO_DATA, data)).toEqual([]);
  });
  it("detects a removed AI-DLC detail, and does not count an added record of another package as AI-DLC", () => {
    const dir = copyData();
    const before = aidlcIds(dir);
    const extra = JSON.parse(fs.readFileSync(path.join(dir, "updates", `${before[0]}.json`), "utf8"));
    extra.record.package = "kiro";
    extra.record.update_id = "kiro-synthetic-extra";
    fs.writeFileSync(path.join(dir, "updates", "kiro-synthetic-extra.json"), JSON.stringify(extra));
    expect(aidlcIds(dir)).toEqual(before);
    fs.rmSync(path.join(dir, "updates", `${before[0]}.json`));
    expect(aidlcIds(dir).length).toBe(33);
    expect(() => loadSiteData(dir, { strict: true })).toThrow(); // the index still lists the removed AI-DLC item
  });
  it("refuses an APPROVED item whose marker lacks approved_review_digest", () => {
    const dir = copyData();
    rw(path.join(dir, "index.json"), (d) => delete d.items[0].human_review.approved_review_digest);
    expect(publishedProblems(dir, loadSiteData(dir, { strict: true })).join("\n")).toContain("approved_review_digest");
  });
  it("refuses an APPROVED detail record that carries publication facts", () => {
    const dir = copyData();
    const id = JSON.parse(fs.readFileSync(path.join(dir, "index.json"), "utf8")).items.find((i: any) => i.record_kind !== "METADATA_ONLY").update_id;
    rw(path.join(dir, "updates", `${id}.json`), (d) => (d.record.publication = { published_at: "x", deployment_ref: "y" }));
    expect(publishedProblems(dir, loadSiteData(dir, { strict: true })).join("\n")).toContain("publication facts");
  });
  it("refuses REVIEW_REQUIRED items", () => {
    const dir = copyData();
    rw(path.join(dir, "index.json"), (d) => (d.items[0].review_status = "REVIEW_REQUIRED"));
    expect(publishedProblems(dir, loadSiteData(dir, { strict: true })).join("\n")).toContain("not APPROVED or PUBLISHED");
  });
  it("the preview gate refuses APPROVED data", () => {
    expect(previewProblems(REPO_DATA, loadSiteData(REPO_DATA, { strict: true })).join("\n")).toContain("review_status is APPROVED");
  });
});

describe.skipIf(!hasData)("official build of the registered data with a fake ID", () => {
  let b: BuildResult;
  beforeAll(async () => {
    b = await build("approved-official", { base: "/agentic-dev-pulse/", requirePublished: true, env: { PUBLIC_GA_MEASUREMENT_ID: FAKE_ID } });
  });
  it("builds with ADP_REQUIRE_PUBLISHED=1; analytics is armed only when not suspended, and static HTML never has a Google URL", () => {
    expect(b.status, b.log).toBe(0);
    expect(fs.existsSync(path.join(b.out, "adp-analytics.js"))).toBe(!ANALYTICS_SUSPENDED);
    for (const f of htmlFiles(b.out)) {
      const html = fs.readFileSync(f, "utf8");
      expect(html, f).not.toContain("googletagmanager");
      expect(html, f).not.toContain("google-analytics.com");
    }
  });
});
