import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { build, read, type BuildResult } from "./helpers";
import { readerSource } from "../src/lib/release";
import { loadSiteData } from "../src/lib/load";
import { t } from "../src/lib/i18n";

const T = "2030-01-15T00:00:00Z";
const SHA = "b".repeat(40);
const loc = (en: string, ja = en) => ({ en, ja });
const COMMIT = `https://github.com/example-org/example-repo/commit/${SHA}`;
const RS = { kind: "GIT_TAG_COMMIT", url: COMMIT, tag: "v9.9.9", commit_sha: SHA };

function make(id: string, reader: unknown) {
  const item: Record<string, unknown> = {
    update_id: id, package: "aidlc", title: loc("v9.9.9"), summary: loc("Tag only."), version: "v9.9.9", release_status: "unknown", published_date: null,
    source_url: "https://github.com/example-org/example-repo/releases/tag/v9.9.9", source_type: "github_tag", review_status: "REVIEW_REQUIRED",
    data_origin: "SYNTHETIC", analysis_origin: null, analysis_state: "NOT_ANALYZED", record_kind: "METADATA_ONLY", release_classification: "TAG_ONLY", last_verified_at: T,
  };
  if (reader !== undefined) item.reader_source = reader;
  const { update_id, package: pkg, title, summary, version, published_date, source_url, source_type, review_status } = item as Record<string, never>;
  const labels: Record<string, unknown> = { unofficial: true, data_origin: "SYNTHETIC", analysis_state: "NOT_ANALYZED", preview_not_published: true, record_kind: "METADATA_ONLY",
    release_classification: "TAG_ONLY", analysis: { origin: "NONE", ai_generated: false, accuracy: "NOT_APPLICABLE" } };
  if (reader !== undefined) labels.reader_source = reader;
  const detail = { schema_version: "adp-site-data/v1", record: { update_id, package: pkg, title, summary, version, published_date, source_url, source_type, review_status,
    primary_category: null, related_categories: [], retrieved_at: T, claims: [], evidence_references: [], usage_guidance: [], localized: {}, discussion: { key: update_id, discussion_id: null } }, labels };
  return { item, detail };
}

function write(dir: string, parts: ReturnType<typeof make>[]) {
  fs.mkdirSync(path.join(dir, "updates"), { recursive: true });
  fs.writeFileSync(path.join(dir, "index.json"), JSON.stringify({ schema_version: "adp-site-data/v1", generated_at: T, preview_not_published: true, published: false,
    data_origin: "SYNTHETIC", unofficial: true, whole_product_coverage: false, items: parts.map((p) => p.item), warnings: [] }));
  for (const p of parts) fs.writeFileSync(path.join(dir, "updates", (p.item.update_id as string) + ".json"), JSON.stringify(p.detail));
}

describe("readerSource", () => {
  it("accepts a https commit URL of a tag", () => expect(readerSource(RS)).toEqual({ url: COMMIT, tag: "v9.9.9" }));
  it.each([
    ["undefined", undefined],
    ["unknown kind", { ...RS, kind: "RELEASE" }],
    ["http", { ...RS, url: COMMIT.replace("https:", "http:") }],
    ["a releases URL", { ...RS, url: "https://github.com/example-org/example-repo/releases/tag/v9.9.9" }],
    ["a different commit", { ...RS, url: COMMIT.replace(SHA, "c".repeat(40)) }],
    ["a bad sha", { ...RS, commit_sha: "xyz" }],
    ["no tag", { ...RS, tag: "" }],
    ["javascript URL", { ...RS, url: "javascript:alert(1)" }],
  ])("rejects %s", (_n, v) => expect(readerSource(v)).toBeNull());
});

describe("wording", () => {
  it("EN and JA both name the tag commit and say that no GitHub Release exists", () => {
    const en = t("en").detail.tagSource, ja = t("ja").detail.tagSource;
    for (const s of [en, ja]) expect(s).toContain("{tag}");
    expect(en).toContain("no GitHub Release exists");
    expect(ja).toContain("GitHub Release はありません");
    expect(en).not.toMatch(/Release (page|notes)/i);
  });
});

describe("loader and pages", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "adp-tagsrc-"));
  const bad = fs.mkdtempSync(path.join(os.tmpdir(), "adp-tagsrc-bad-"));
  let out: BuildResult;
  beforeAll(async () => {
    write(dir, [make("aidlc-tag-v9-9-9", RS), make("aidlc-tag-v9-9-8", undefined)]);
    write(bad, [make("aidlc-tag-v9-9-7", { ...RS, url: "http://example.com/x" })]);
    out = await build("tag-only-source", { data: dir, base: "/" });
  }, 180000);

  it("builds", () => expect(out.status, out.log).toBe(0));
  it("rejects a malformed reader_source in the index", () => {
    const data = loadSiteData(bad, { strict: false, log: () => {} });
    expect(data.items).toHaveLength(0);
    expect(data.warnings.join("\n")).toContain("reader_source");
  });
  it("EN and JA detail pages link the tag commit, not the releases/tag identifier", () => {
    for (const [rel, label] of [["updates/aidlc-tag-v9-9-9/index.html", "Open the Git commit of tag v9.9.9 (no GitHub Release exists)"],
      ["ja/updates/aidlc-tag-v9-9-9/index.html", "タグ v9.9.9 の Git コミットを開く(GitHub Release はありません)"]]) {
      const html = read(out.out, rel);
      expect(html).toContain(`href="${COMMIT}"`);
      expect(html).toContain(label);
      expect(html).not.toContain("/releases/tag/");
    }
  });
  it("a record without reader_source keeps the plain source link and label", () => {
    const html = read(out.out, "updates/aidlc-tag-v9-9-8/index.html");
    expect(html).toContain('href="https://github.com/example-org/example-repo/releases/tag/v9.9.9"');
    expect(html).toContain("Open the official source");
  });
});
