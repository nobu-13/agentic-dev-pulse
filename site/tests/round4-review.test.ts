import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { articleTerms, changelogCoverage, metadataOnlyTexts } from "../src/lib/analysis";
import { splitClauses, withoutRepeats } from "../src/lib/extract";
import { SITE_ROOT, build, read, type BuildResult } from "./helpers";

// Independent review round 4 (docs/design/phase-1.1/content-quality-hardening/independent-review-response-r4.md).

describe("round 4: metadata-only reason is attributed to the recorded reason", () => {
  const rec = (code: string) => ({ metadata_only_record: { reason_not_analyzable: { code } } });
  it("does not assert that a later CHANGELOG has the section; it says what the pipeline recorded", () => {
    for (const code of ["NO_CHANGELOG_SECTION", "NO_CHANGELOG_FILE"]) {
      for (const lang of ["en", "ja"] as const) {
        const t = metadataOnlyTexts(rec(code), lang)!;
        expect(t.summary).not.toContain("later CHANGELOGs were not analyzed");
        expect(t.detail).not.toContain("one commit per version, so it was not analyzed");
      }
      expect(metadataOnlyTexts(rec(code), "en")!.detail).toContain("The analysis pipeline recorded a reason for this update");
      expect(metadataOnlyTexts(rec(code), "en")!.detail).toContain("one commit per version");
      expect(metadataOnlyTexts(rec(code), "ja")!.detail).toContain("分析パイプラインがこの更新に記録した理由");
    }
  });
});

describe("round 4: CHANGELOG coverage line comes from the record's source metadata", () => {
  const meta = (extra: object = {}) => ({
    source_metadata: {
      changelog_coverage: { analyzed_range: { first_line: 4, last_line: 14 }, section_range: { first_line: 4, last_line: 15 }, unanalyzed_ranges: [], ...extra },
      provenance: { tag_commit_sha: "215afe1a61cb06e43002f5ace9ede10dfad80ed4" },
    },
  });
  it("reads the analyzed and section ranges and the commit", () => {
    expect(changelogCoverage(meta())).toEqual({ first: 4, last: 14, sFirst: 4, sLast: 15, commit: "215afe1", gap: false });
    expect(changelogCoverage(meta({ unanalyzed_ranges: [{ first_line: 9, last_line: 10 }] }))!.gap).toBe(true);
  });
  it("returns null when anything is missing or malformed", () => {
    expect(changelogCoverage({})).toBeNull();
    expect(changelogCoverage({ source_metadata: { changelog_coverage: {}, provenance: { tag_commit_sha: "215afe1" } } })).toBeNull();
    expect(changelogCoverage({ source_metadata: { ...meta().source_metadata, provenance: { tag_commit_sha: "not a sha" } } })).toBeNull();
    expect(changelogCoverage({ source_metadata: { ...meta().source_metadata, changelog_coverage: { analyzed_range: { first_line: 0, last_line: 3 }, section_range: { first_line: 1, last_line: 3 } } } })).toBeNull();
  });
});

describe("round 4: terms used in an article", () => {
  const glossary = ["AI-DLC", "Harness", "Bolt", "Conductor", "Guard Policy", "Unit", "Scope"];
  it("lists glossary terms that the text uses (any case for names, exact case for common words) and the undefined terms", () => {
    const r = articleTerms("The conductor asks about Bolts. A harness has a Guard Policy. unit start is refused. scope creep. A wave and a ledger.", glossary);
    expect(r.defined).toEqual(["Harness", "Bolt", "Conductor", "Guard Policy"]);
    expect(r.undefinedTerms).toEqual(["wave", "ledger"]);
  });
  it("matches whole words only", () => {
    expect(articleTerms("Conductorship. Harnessing the landscape. Pinecone.", glossary)).toEqual({ defined: [], undefinedTerms: [] });
    expect(articleTerms("pin the Unit, then publish and land it; the shard was parked", glossary).undefinedTerms).toEqual(["pin", "park", "land", "publish", "shard"]);
  });
});

describe("round 4: long items are split at semicolons for display", () => {
  const long = "Scripts are affected if they open 2.12 team work from a computer still on 2.11; run `aidlc unit claim; or share`, or look for `claim/` branches, in new team work; assume a project's files change only when `aidlc config` runs; read the root `repos.json` (a; b); or work out the folder name for work with accented letters. " + "x".repeat(60);
  it("splits outside code spans and parentheses and keeps the words", () => {
    const parts = splitClauses(long);
    expect(parts.length).toBe(5);
    expect(parts[1]).toContain("`aidlc unit claim; or share`");
    expect(parts[3]).toContain("(a; b)");
    expect(parts.join("; ").replace(/\s+/g, " ")).toBe(long.trim().replace(/\s+/g, " "));
  });
  it("leaves short text and text with fewer than three parts alone", () => {
    expect(splitClauses("One; two; three.")).toEqual(["One; two; three."]);
    expect(splitClauses("a; b ".repeat(10) + "x".repeat(300).slice(0, 5), 20).length).toBeGreaterThan(1);
    expect(splitClauses("A long sentence. ".repeat(30))).toEqual(["A long sentence. ".repeat(30)]);
  });
});

describe("round 4: a card does not repeat its lead", () => {
  it("drops a point that says nearly the same as the lead", () => {
    expect(withoutRepeats("AI-DLC 2.12.0 はスクリプトに対して破壊的である。", ["このリリースはスクリプトに対して破壊的である。", "チームは1つの計画の Unit を複数のリポジトリにまたがって構築できる。"]))
      .toEqual(["チームは1つの計画の Unit を複数のリポジトリにまたがって構築できる。"]);
    expect(withoutRepeats(null, ["a", "b"])).toEqual(["a", "b"]);
    expect(withoutRepeats("Lead.", ["Something else entirely."])).toEqual(["Something else entirely."]);
  });
});

// The review build refuses an --out inside the repository, so use a fresh temp dir outside it.
// Fixed rendering fixture: the WP9 evidence candidates, not the registry canonical (final-release) set.
const WP9_CANDIDATES = path.resolve(SITE_ROOT, "..", "docs", "evidence", "phase-1.1", "content-quality-hardening", "candidates");
const CAND_DATA = fs.mkdtempSync(path.join(os.tmpdir(), "adp-r4-data-"));
afterAll(() => {
  fs.rmSync(CAND_DATA, { recursive: true, force: true });
});
let cand: BuildResult;
beforeAll(async () => {
  const py = spawnSync("python3", ["scripts/phase1_1_review_build.py", "--data-only", "--keep", "--out", CAND_DATA, "--candidates-dir", WP9_CANDIDATES], { cwd: path.resolve(SITE_ROOT, ".."), encoding: "utf8" });
  if (py.status !== 0) throw new Error(py.stdout + py.stderr);
  cand = await build("round4", { data: path.join(CAND_DATA, "site-data"), base: "/", env: { ADP_SITE_URL: "" } });
}, 900000);

const page = (rel: string) => read(cand.out, rel);
const text = (html: string) => html.replace(/<(script|style)[\s\S]*?<\/\1>/g, "").replace(/<[^>]+>/g, "\n").replace(/&#39;/g, "'").replace(/&quot;/g, '"');
const ids = () => fs.readdirSync(path.join(cand.out, "updates")).filter((d) => d !== "index.html");

describe("round 4: rendered candidate build", () => {
  it("builds", () => expect(cand.status).toBe(0));
  it("states the analyzed CHANGELOG range on every analyzed article in both languages (S-5)", () => {
    for (const id of ["aidlc-release-v2.8.1", "aidlc-release-v2.8.2", "aidlc-release-v2.10.0", "aidlc-release-v2.8.0"]) {
      expect(text(page(`updates/${id}/index.html`)), id).toMatch(/Source coverage: this analysis read lines 4 to \d+ of the CHANGELOG pinned at commit [0-9a-f]{7} \(the section for v2\.\d+\.\d is lines 4 to \d+\)\. The rest of the file was not analyzed\./);
      expect(text(page(`ja/updates/${id}/index.html`)), id).toMatch(/情報源の範囲: この分析が読んだのは、コミット [0-9a-f]{7} に固定した CHANGELOG の 4 行目から \d+ 行目です/);
    }
    for (const id of ids()) {
      const has = page(`updates/${id}/index.html`).includes("data-source-coverage");
      expect(has, id).toBe(!id.startsWith("aidlc-metadata-only"));
    }
  });
  it("never claims that every later CHANGELOG has the v0.1.5 section (C1)", () => {
    const t = text(page("updates/aidlc-metadata-only-v0.1.5/index.html"));
    expect(t).toContain("The analysis pipeline recorded a reason for this update");
    expect(t).not.toContain("says a later CHANGELOG has a section");
  });
  it("labels the home card count as AWS impact claims (S-6)", () => {
    const en = text(page("index.html"));
    expect(en).toMatch(/\d+ AWS impact claims \(\d+ Direct \/ \d+ Contextual \/ \d+ Unknown\)/);
    expect(en).not.toMatch(/\d+ changes \(\d+ Direct/);
    expect(text(page("ja/index.html"))).toMatch(/AWS 影響の主張 \d+ 件\(直接 \d+ \/ 文脈 \d+ \/ 不明 \d+\)/);
  });
  it("does not say Not published yet twice for Kiro on the home page and uses synthetic data in one word (S-12)", () => {
    const home = text(page("index.html"));
    const rows = /data-pkg-row="kiro"[\s\S]*?<\/a>/.exec(page("index.html"))![0];
    expect((text(rows).match(/Not published yet/g) ?? []).length).toBe(1);
    expect(home).toContain("No updates listed");
    const kiro = text(page("packages/kiro/index.html"));
    expect(kiro).not.toContain("sample data");
    expect(kiro).toContain("synthetic data");
    expect(kiro).toContain("Terms of use at");
    expect(kiro).toContain("This site is an unofficial tracker.");
    expect(kiro).not.toContain("Unofficial tracker.");
    expect(text(page("ja/packages/kiro/index.html"))).not.toContain("サンプルデータ");
  });
  it("shows the glossary terms an article uses, with the official definition, and the undefined ones with a note (S-10, C4)", () => {
    const en = page("updates/aidlc-release-v2.12.0/index.html");
    expect(en).toContain("data-article-terms");
    expect(en).toMatch(/data-article-term="Harness"/);
    expect(text(en)).toContain("Not defined in the AI-DLC glossary. This article uses them as the CHANGELOG does:");
    const ja = page("ja/updates/aidlc-release-v2.12.0/index.html");
    expect(text(ja)).toContain("AI-DLC の用語集に定義がない用語です");
    expect(page("updates/aidlc-metadata-only-v0.1.2/index.html")).not.toContain("data-article-terms");
  });
  it("splits the long applicability item of v2.12.0 into a list without changing its words (S-8)", () => {
    const html = page("updates/aidlc-release-v2.12.0/index.html");
    expect(html).toContain("data-claim-clauses");
    expect(text(html)).toContain("or work out the folder name for work with accented letters");
  });
  it("keeps the methodology note clear about what produced the text (S-13)", () => {
    const t = text(page("updates/aidlc-release-v2.8.1/index.html"));
    expect(t).toContain("An AI agent that runs in Kiro, a tool this project uses, wrote the text. The record does not name the AI model.");
    expect(t).not.toContain("The writing agent is the Kiro agent");
  });
  it("candidate text follows the round 4 fixes", () => {
    const v27 = text(page("updates/aidlc-release-v2.7.0/index.html"));
    expect(v27).not.toMatch(/both agents|Integration agent/);
    expect(/data-section="security_considerations"[\s\S]*?<\/details>/.exec(page("updates/aidlc-release-v2.7.0/index.html"))![0]).toContain("In autonomous mode the remaining stage gates are skipped");
    expect(text(page("updates/aidlc-release-v2.8.2/index.html"))).toContain("over a body that already contained the newly excluded divider");
    expect(text(page("updates/aidlc-release-v2.10.0/index.html"))).not.toContain("updating alone does not move a project to Bedrock");
    expect(text(page("ja/updates/aidlc-release-v2.11.5/index.html"))).toContain("このコンピューターより新しい AI-DLC で設定されたプロジェクト");
    expect(text(page("ja/updates/aidlc-tag-v2.1.3/index.html"))).toContain("応答された場合は、そのターンは一度も促されずに終われる");
    for (const id of ids()) expect(text(page(`updates/${id}/index.html`)), id).not.toMatch(/\b(catalogue|labelled|recognised)\b/);
  });
});
