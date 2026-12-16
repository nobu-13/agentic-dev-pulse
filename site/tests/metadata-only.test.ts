import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { build, read, type BuildResult } from "./helpers";
import { releaseMarkers } from "../src/lib/release";
import { loadSiteData } from "../src/lib/load";
import { t } from "../src/lib/i18n";

const T = "2030-01-15T00:00:00Z";
const loc = (en: string, ja = en) => ({ en, ja });
const FIXED = loc("No analysis. Official information for this version is limited to its release metadata.", "分析なし。このバージョンについて確認できる公式情報は、リリースのメタデータに限られます。");

function item(id: string, version: string, cls: string, date: string | null) {
  return {
    update_id: id, package: "aidlc", title: loc(version), summary: FIXED, version, release_status: cls === "FORMAL_RELEASE" ? "stable" : "unknown",
    published_date: date ? { value: date, precision: "day", source: "RELEASE_METADATA" } : null,
    source_url: "https://github.com/example-org/example-repo/commit/" + "a".repeat(40), source_type: cls === "FORMAL_RELEASE" ? "github_release" : "github_tag",
    review_status: "REVIEW_REQUIRED", data_origin: "SYNTHETIC", analysis_origin: null, analysis_state: "NOT_ANALYZED",
    record_kind: "METADATA_ONLY", release_classification: cls, last_verified_at: T,
  };
}
function detail(it: ReturnType<typeof item>) {
  const { update_id, package: pkg, title, summary, version, published_date, source_url, source_type, review_status } = it;
  return {
    schema_version: "adp-site-data/v1",
    record: { update_id, package: pkg, title, summary, version, published_date, source_url, source_type, review_status, primary_category: null,
      related_categories: [], retrieved_at: T, claims: [], evidence_references: [], usage_guidance: [], localized: {}, discussion: { key: update_id, discussion_id: null } },
    labels: { unofficial: true, data_origin: "SYNTHETIC", analysis_state: "NOT_ANALYZED", preview_not_published: true, record_kind: "METADATA_ONLY",
      release_classification: it.release_classification, analysis: { origin: "NONE", ai_generated: false, accuracy: "NOT_APPLICABLE" } },
  };
}

const items = [
  item("aidlc-metadata-only-v2-1-1", "v2.1.1", "TAG_ONLY", null),
  item("aidlc-metadata-only-v0-1-0", "v0.1.0", "FORMAL_RELEASE", "2030-01-02"),
  item("aidlc-metadata-only-v2-1-2", "v2.1.2", "TAG_ONLY", null),
];
let dir = "";
let out: BuildResult;

beforeAll(async () => {
  dir = fs.mkdtempSync(path.join(os.tmpdir(), "adp-metaonly-"));
  fs.mkdirSync(path.join(dir, "updates"));
  fs.writeFileSync(path.join(dir, "index.json"), JSON.stringify({ schema_version: "adp-site-data/v1", generated_at: T, preview_not_published: true, published: false,
    data_origin: "SYNTHETIC", unofficial: true, whole_product_coverage: false, items, warnings: [] }));
  for (const it of items) fs.writeFileSync(path.join(dir, "updates", it.update_id + ".json"), JSON.stringify(detail(it)));
  out = await build("metadata-only", { data: dir, base: "/" });
}, 180000);

describe("release markers", () => {
  it("marks tag-only and metadata-only, nothing else", () => {
    expect(releaseMarkers({ release_classification: "TAG_ONLY", record_kind: "METADATA_ONLY" })).toEqual({ tagOnly: true, metadataOnly: true });
    expect(releaseMarkers({ release_classification: "FORMAL_RELEASE" })).toEqual({ tagOnly: false, metadataOnly: false });
    expect(releaseMarkers({})).toEqual({ tagOnly: false, metadataOnly: false });
  });
  it("tag-only label says there is no GitHub Release, in both languages", () => {
    expect(t("en").badge.tagOnly).toContain("no GitHub Release");
    expect(t("ja").badge.tagOnly).toContain("GitHub Release なし");
  });
});

describe("loader", () => {
  it("accepts Metadata-only items with NOT_ANALYZED state", () => {
    const data = loadSiteData(dir, { strict: true, log: () => {} });
    expect(data.warnings).toEqual([]);
    expect(data.items.every((i) => i.state === "NOT_ANALYZED" && i.record_kind === "METADATA_ONLY")).toBe(true);
  });
  it("rejects an invalid release classification", () => {
    const bad = fs.mkdtempSync(path.join(os.tmpdir(), "adp-metaonly-bad-"));
    fs.mkdirSync(path.join(bad, "updates"));
    const it = { ...items[0], release_classification: "RELEASE" };
    fs.writeFileSync(path.join(bad, "index.json"), JSON.stringify({ schema_version: "adp-site-data/v1", generated_at: T, preview_not_published: true, data_origin: "SYNTHETIC",
      unofficial: true, whole_product_coverage: false, items: [it], warnings: [] }));
    fs.writeFileSync(path.join(bad, "updates", it.update_id + ".json"), JSON.stringify(detail(items[0])));
    const data = loadSiteData(bad, { strict: false, log: () => {} });
    expect(data.items).toHaveLength(0);
    expect(data.warnings.join("\n")).toContain("release_classification");
  });
});

describe("rendered pages", () => {
  it("builds", () => expect(out.status, out.log).toBe(0));
  it("package timeline shows tag-only and metadata-only markers and unknown dates", () => {
    const page = read(out.out, "packages/aidlc/index.html");
    const html = page.slice(page.indexOf('data-section="timeline"'), page.indexOf("</ol>", page.indexOf('data-section="timeline"')));
    expect(page).toContain(`data-section="timeline"`);
    expect((html.match(/data-badge="tag-only"/g) ?? []).length).toBe(2);
    expect(html).toContain('data-badge="metadata-only"');
    expect(html).toContain("data-date-unknown");
    expect(html).toContain("Tag-only (no GitHub Release)");
  });
  it("update card and detail page show the markers and the analysis state, never a Release label for tag-only", () => {
    const ja = read(out.out, "ja/updates/aidlc-metadata-only-v2-1-1/index.html");
    expect(ja).toContain('data-badge="tag-only"');
    expect(ja).toContain('data-state="NOT_ANALYZED"');
    expect(ja).toContain("不明");
    const en = read(out.out, "updates/aidlc-metadata-only-v2-1-1/index.html");
    expect(en).not.toContain('data-state="ANALYZED"');
    expect(en).toContain("Unknown");
    const formal = read(out.out, "updates/aidlc-metadata-only-v0-1-0/index.html");
    expect(formal).not.toContain('data-badge="tag-only"');
    expect(formal).toContain('data-badge="metadata-only"');
  });
});
