import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { awsImpactKey, metadataOnlyTexts, relatedItems } from "../src/lib/analysis";
import { publishedBySource } from "../src/lib/packages";
import type { ViewItem } from "../src/lib/types";
import { SITE_ROOT, build, read, type BuildResult } from "./helpers";

// Independent review round 3 (docs/design/phase-1.1/content-quality-hardening/independent-review-response-r3.md).

const item = (id: string, pkg: string, version: string | null): ViewItem =>
  ({ update_id: id, package: pkg, version, primary_category: "x", related_categories: [] }) as unknown as ViewItem;

describe("round 3: related updates by package and version adjacency", () => {
  const items = [
    item("aidlc-release-v2.12.0", "aidlc", "v2.12.0"),
    item("aidlc-release-v2.11.5", "aidlc", "v2.11.5"),
    item("aidlc-release-v2.11.4", "aidlc", "v2.11.4"),
    item("aidlc-tag-v2.1.5", "aidlc", "v2.1.5"),
    item("aidlc-tag-v2.1.6", "aidlc", "v2.1.6"),
    item("aidlc-tag-v2.1.7", "aidlc", "v2.1.7"),
    item("aidlc-tag-v2.2.0", "aidlc", "v2.2.0"),
    item("aidlc-metadata-only-v0.1.2", "aidlc", "v0.1.2"),
    item("aidlc-metadata-only-v0.1.3", "aidlc", "v0.1.3"),
    item("kiro-x", "kiro", "v1.0.0"),
    item("aidlc-undated", "aidlc", null),
  ];
  const rel = (id: string, list = items) => relatedItems(list, id).map((i) => i.update_id);
  it("lists the neighbouring versions of the same package, not the newest updates", () => {
    expect(rel("aidlc-tag-v2.1.6")).toEqual(["aidlc-tag-v2.1.5", "aidlc-tag-v2.1.7", "aidlc-metadata-only-v0.1.3"]);
    expect(rel("aidlc-metadata-only-v0.1.3")).toEqual(["aidlc-metadata-only-v0.1.2", "aidlc-tag-v2.1.5", "aidlc-tag-v2.1.6"]);
  });
  it("compares versions numerically (2.11.5 is newer than 2.2.0)", () => {
    expect(rel("aidlc-release-v2.11.5")).toEqual(["aidlc-release-v2.11.4", "aidlc-release-v2.12.0", "aidlc-tag-v2.2.0"]);
  });
  it("never crosses packages, never includes the item, and ignores the input order", () => {
    expect(rel("kiro-x")).toEqual([]);
    expect(rel("aidlc-tag-v2.1.6")).not.toContain("aidlc-tag-v2.1.6");
    const reversed = [...items].reverse();
    for (const i of items) expect(rel(i.update_id, reversed)).toEqual(rel(i.update_id));
  });
  it("puts an item without a version last and returns an empty list for an unknown id", () => {
    expect(rel("aidlc-undated")).toEqual(["aidlc-metadata-only-v0.1.2", "aidlc-metadata-only-v0.1.3", "aidlc-tag-v2.1.5"]);
    expect(rel("aidlc-tag-v2.2.0")).toEqual(["aidlc-tag-v2.1.7", "aidlc-release-v2.11.4", "aidlc-tag-v2.1.6"]);
    expect(rel("missing")).toEqual([]);
  });
});

describe("round 3: AWS impact label never says none", () => {
  it("separates undetermined from not stated", () => {
    expect(awsImpactKey("ANALYZED", { direct: 0, contextual: 0, unknown: 2 }, true)).toBe("undetermined");
    expect(awsImpactKey("ANALYZED", { direct: 0, contextual: 0, unknown: 0 }, false)).toBe("notStated");
    expect(awsImpactKey("ANALYZED", { direct: 1, contextual: 0, unknown: 1 }, true)).toBe("direct");
    expect(awsImpactKey("ANALYZED", { direct: 0, contextual: 1, unknown: 1 }, true)).toBe("contextual");
    expect(awsImpactKey("NOT_ANALYZED", { direct: 0, contextual: 0, unknown: 0 }, false)).toBe("na");
  });
});

describe("round 3: metadata-only reason follows the recorded code", () => {
  const rec = (code: string) => ({ metadata_only_record: { reason_not_analyzable: { code } } });
  it("says there is no CHANGELOG file for NO_CHANGELOG_FILE and no section for NO_CHANGELOG_SECTION", () => {
    expect(metadataOnlyTexts(rec("NO_CHANGELOG_FILE"), "en")!.summary).toContain("no CHANGELOG file at this version's tag");
    expect(metadataOnlyTexts(rec("NO_CHANGELOG_FILE"), "en")!.summary).not.toContain("If that commit");
    expect(metadataOnlyTexts(rec("NO_CHANGELOG_SECTION"), "en")!.summary).toContain("has no section for this version");
    expect(metadataOnlyTexts(rec("NO_CHANGELOG_FILE"), "ja")!.summary).toContain("CHANGELOG のファイルがありません");
    expect(metadataOnlyTexts(rec("OTHER"), "en")).toBeUndefined();
  });
});

describe("round 3: collection status comes from published data", () => {
  it("counts a source only when a published record cites it or its source type names it", () => {
    const details = new Map([["a-1", { record: { source_references: [{ source_id: "aidlc-git-files" }, { source_id: "aidlc-release-meta" }] } }], ["a-2", { record: {} }]]);
    const m = publishedBySource("aidlc", [{ update_id: "a-1", source_type: "github_release" }, { update_id: "a-2", source_type: "github_tag" }], details);
    expect(Object.fromEntries(m)).toEqual({ "aidlc-git-files": 1, "aidlc-release-meta": 1, "aidlc-tags": 1 });
    expect(publishedBySource("kiro", [], new Map()).size).toBe(0);
  });
});

// The review build refuses an --out inside the repository, so use a fresh temp dir outside it.
// Fixed rendering fixture: the WP9 evidence candidates, not the registry canonical (final-release) set.
const WP9_CANDIDATES = path.resolve(SITE_ROOT, "..", "docs", "evidence", "phase-1.1", "content-quality-hardening", "candidates");
const CAND_DATA = fs.mkdtempSync(path.join(os.tmpdir(), "adp-r3-data-"));
afterAll(() => {
  fs.rmSync(CAND_DATA, { recursive: true, force: true });
});
let cand: BuildResult;
beforeAll(async () => {
  const py = spawnSync("python3", ["scripts/phase1_1_review_build.py", "--data-only", "--keep", "--out", CAND_DATA, "--candidates-dir", WP9_CANDIDATES], { cwd: path.resolve(SITE_ROOT, ".."), encoding: "utf8" });
  if (py.status !== 0) throw new Error(py.stdout + py.stderr);
  cand = await build("round3", { data: path.join(CAND_DATA, "site-data"), base: "/", env: { ADP_SITE_URL: "" } });
}, 900000);

const page = (rel: string) => read(cand.out, rel);
const text = (html: string) => html.replace(/<(script|style)[\s\S]*?<\/\1>/g, "").replace(/<[^>]+>/g, "\n").replace(/&#39;/g, "'").replace(/&quot;/g, '"');
const ids = () => fs.readdirSync(path.join(cand.out, "updates")).filter((d) => d !== "index.html");

describe("round 3: rendered candidate build", () => {
  it("builds", () => expect(cand.status).toBe(0));
  it("keeps the model ID and the variable name of v2.1.5 (S-H1)", () => {
    for (const lang of ["", "ja/"]) {
      const t = text(page(`${lang}updates/aidlc-tag-v2.1.5/index.html`));
      expect(t).toMatch(/claude-opus-4-8\[1m\]\s?\(?ANTHROPIC_DEFAULT_OPUS_MODEL/);
      expect(t).not.toContain("claude-opus-4-81m");
    }
  });
  it("never shows the AWS status as none or なし where the source cannot say (S-H2)", () => {
    for (const id of ids()) {
      const en = /data-status="aws">([^<]*)</.exec(page(`updates/${id}/index.html`))?.[1] ?? "";
      const ja = /data-status="aws">([^<]*)</.exec(page(`ja/updates/${id}/index.html`))?.[1] ?? "";
      expect(en, id).not.toMatch(/^(None shown|None)$/);
      expect(ja, id).not.toMatch(/^なし$/);
    }
    expect(/data-status="aws">([^<]*)</.exec(page("updates/aidlc-release-v1.0.0/index.html"))![1]).toBe("Cannot determine from the sources read"); // TDC A-008: scoped to the sources read, not "primary sources"
    expect(/data-status="aws">([^<]*)</.exec(page("ja/updates/aidlc-release-v1.0.0/index.html"))![1]).toBe("読んだ情報源からは判断できない");
  });
  it("says there is no CHANGELOG file for v0.1.0 and v0.1.1 and no section for v0.1.2", () => {
    for (const v of ["0.1.0", "0.1.1"]) {
      const t = text(page(`updates/aidlc-metadata-only-v${v}/index.html`));
      expect(t).toContain("The repository has no CHANGELOG file at this tag");
      expect(t).not.toContain("If that commit has no section");
    }
    expect(text(page("updates/aidlc-metadata-only-v0.1.2/index.html"))).toContain("That CHANGELOG has no section for this version");
  });
  it("shows one line, not three numbered groups, in the analysis section of a metadata-only page (S-L2)", () => {
    const html = page("ja/updates/aidlc-metadata-only-v0.1.2/index.html");
    expect(html).toContain("data-meta-only-analysis");
    expect(html).not.toContain('data-claims="FACT"');
  });
  it("lists neighbouring versions of the same package as related updates", () => {
    const sec = (rel: string) => /data-section="related"[\s\S]*?<\/section>/.exec(page(rel))![0];
    const links = (rel: string) => [...sec(rel).matchAll(/href="[^"]*updates\/([^/"]+)\//g)].map((m) => m[1]);
    expect(links("updates/aidlc-tag-v2.1.6/index.html")).toEqual(["aidlc-tag-v2.1.5", "aidlc-tag-v2.1.7", "aidlc-tag-v2.1.4"]);
    expect(links("updates/aidlc-metadata-only-v0.1.3/index.html")).not.toContain("aidlc-release-v2.12.0");
  });
  it("derives the source collection status of a package from published data and reconciles the Crew count", () => {
    const aidlc = page("packages/aidlc/index.html");
    // Round 6: in the candidate review build the counted updates are drafts pending review, so the status is "pending" or "mixed", never "published".
    expect(aidlc).toMatch(/data-collection="(pending|mixed)"/);
    expect(aidlc).not.toContain('data-collection="published"');
    expect(aidlc).not.toContain("Collection not confirmed");
    expect(aidlc).toMatch(/data-source="aidlc-release-meta"[\s\S]*?data-collection="(pending|mixed)"/);
    expect(aidlc).toMatch(/data-source="aidlc-pages"[\s\S]*?data-collection="none"/);
    const kiro = text(page("packages/kiro/index.html"));
    expect(kiro).toContain("4 sources, 3 permitted");
    expect(kiro).not.toContain("Data published");
  });
  it("words the privacy notice about the site's own events and the Google tag precisely", () => {
    const html = text(page("privacy/index.html"));
    expect(html).not.toContain("sends these items");
    expect(html).toContain("Analytics is not active");
    const ja = text(page("ja/privacy/index.html"));
    expect(ja).not.toContain("解析を有効にしていて");
  });
  it("shows no disabled Discussions button and no raw code words in the reader text", () => {
    const html = page("updates/aidlc-tag-v2.1.6/index.html");
    expect(html).not.toContain("button-disabled");
    expect(html).toContain("data-discussion-off");
    expect(text(html)).not.toContain("NOT_MEASURED");
    expect(text(page("ja/updates/aidlc-tag-v2.1.6/index.html"))).toContain("事実(FACT)");
  });
});
