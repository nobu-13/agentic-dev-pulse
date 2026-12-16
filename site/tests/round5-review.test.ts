import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { articleTerms, claimLabel } from "../src/lib/analysis";
import { splitClauses, splitIntoSentences } from "../src/lib/extract";
import { joinList, parseMetadataOnlyEvidence } from "../src/lib/metadata-evidence";
import { SITE_ROOT, build, read, type BuildResult } from "./helpers";

// Independent review round 5 (docs/design/phase-1.1/content-quality-hardening/independent-review-response-r5.md).

describe("round 5: glossary terms with an ordinary sense need the product context (EN C5)", () => {
  const glossary = ["Harness", "Scope", "Phase", "Unit"];
  it("does not attach Scope to the ordinary word", () => {
    expect(articleTerms("Scope and details cannot be determined from the CHANGELOG.", glossary).defined).toEqual([]);
    expect(articleTerms("The scope of this feature is not stated. Scope creep.", glossary).defined).toEqual([]);
    expect(articleTerms("A feature in scope for a later release.", glossary).defined).toEqual([]);
  });
  it("attaches Scope when a scope name, a flag or a scope file is named", () => {
    for (const t of ["The new express scope is a lightweight route.", "Run with `--scope express`.", "The implicit default scope is now `classic`.", "A composed plan writes no scope file.", "Teams pick the scope `enterprise` for audits.", "新しい express スコープは軽量な経路である。"])
      expect(articleTerms(t, glossary).defined, t).toEqual(["Scope"]);
  });
  it("attaches Phase only next to a phase name, and names stay case-insensitive", () => {
    expect(articleTerms("A phase of the work. Phase one.", glossary).defined).toEqual([]);
    expect(articleTerms("The Construction phase starts.", glossary).defined).toEqual(["Phase"]);
    expect(articleTerms("The harness and a Unit.", glossary).defined).toEqual(["Harness", "Unit"]);
  });
});

describe("round 5: long claims of several sentences show one sentence per line", () => {
  const four = "At a terminal, `aidlc uninstall` and `aidlc system versions prune` describe what they will remove. A plain `aidlc update` will not install an older release, e.g. one on a stable machine. Locks left by a stopped command clear even if the PID was reused (see the notes. Then more). Bolt worktrees work in repositories with submodules and beyond the Windows `MAX_PATH` limit, which is long enough to pass the length bar.";
  it("splits at sentence ends outside code, parentheses and abbreviations, and keeps the words", () => {
    const parts = splitIntoSentences(four);
    expect(parts.length).toBe(4);
    expect(parts[1]).toContain("e.g. one on a stable machine.");
    expect(parts[2]).toContain("(see the notes. Then more)");
    expect(parts.join(" ")).toBe(four);
  });
  it("leaves short text and texts with fewer than three sentences whole", () => {
    expect(splitIntoSentences("One. Two. Three.")).toEqual(["One. Two. Three."]);
    expect(splitIntoSentences("A long sentence. ".repeat(2) + "x".repeat(300))).toEqual(["A long sentence. ".repeat(2) + "x".repeat(300)]);
  });
  it("splits Japanese at the full stop", () => {
    const ja = "端末では確認なしに進む。".repeat(30);
    expect(splitIntoSentences(ja).length).toBe(30);
    expect(splitIntoSentences(ja).join("")).toBe(ja);
  });
  it("the semicolon split still comes first and the full-width semicolon splits Japanese lists", () => {
    const list = "次のようなスクリプトは影響を受ける。" + "A を開く；".repeat(3) + "x".repeat(300);
    expect(splitClauses(list).length).toBeGreaterThanOrEqual(3);
  });
});

describe("round 5: claim ids are not reader text", () => {
  const labels = { specific_changes: "Specific changes", applicability: "Who this applies to", security_considerations: "Security" };
  it("labels an id with its section name and number", () => {
    expect(claimLabel("specific-changes-10", labels)).toBe("Specific changes 10");
    expect(claimLabel("security-considerations-2", labels)).toBe("Security 2");
    expect(claimLabel("applicability-4", labels)).toBe("Who this applies to 4");
  });
  it("returns an unknown id unchanged", () => {
    expect(claimLabel("x-1", labels)).toBe("x-1");
    expect(claimLabel("weird", labels)).toBe("weird");
  });
});

describe("round 5: metadata-only evidence of where a CHANGELOG section is", () => {
  const good = {
    entries: {
      "u-1": {
        version: "v0.1.5", verified_on: "2026-12-12",
        later_section: { tag: "v0.1.6", commit: "4".repeat(40), path: "CHANGELOG.md", line: 4, heading: "## [0.1.5] - 2026-02-24", url: `https://github.com/o/r/blob/${"4".repeat(40)}/CHANGELOG.md#L4` },
        own_tag_commit: { commit: "c".repeat(40), first_heading: "## [0.1.4] - 2026-02-24" },
        absent_at: ["v0.1.7", "v0.1.8"],
      },
    },
  };
  it("reads a complete entry", () => {
    const m = parseMetadataOnlyEvidence(good).get("u-1")!;
    expect(m.laterTag).toBe("v0.1.6");
    expect(m.line).toBe(4);
    expect(m.absentAt).toEqual(["v0.1.7", "v0.1.8"]);
  });
  it("drops an entry with a bad commit, a bad line, a non-https url or a url for another commit", () => {
    const bad = (patch: object) => parseMetadataOnlyEvidence({ entries: { "u-1": { ...good.entries["u-1"], later_section: { ...good.entries["u-1"].later_section, ...patch } } } }).size;
    expect(bad({ commit: "abc" })).toBe(0);
    expect(bad({ line: 0 })).toBe(0);
    expect(bad({ url: "http://github.com/o/r" })).toBe(0);
    expect(bad({ url: `https://github.com/o/r/blob/${"5".repeat(40)}/CHANGELOG.md#L4` })).toBe(0);
  });
  it("handles garbage and joins lists", () => {
    expect(parseMetadataOnlyEvidence(null).size).toBe(0);
    expect(parseMetadataOnlyEvidence({ entries: [] }).size).toBe(0);
    expect(joinList(["v1", "v2", "v3"], "and")).toBe("v1, v2 and v3");
    expect(joinList(["v1"], "and")).toBe("v1");
  });
});

// The review build refuses an --out inside the repository, so use a fresh temp dir outside it.
// Fixed rendering fixture: the WP9 evidence candidates, not the registry canonical (final-release) set.
const WP9_CANDIDATES = path.resolve(SITE_ROOT, "..", "docs", "evidence", "phase-1.1", "content-quality-hardening", "candidates");
const CAND_DATA = fs.mkdtempSync(path.join(os.tmpdir(), "adp-r5-data-"));
afterAll(() => {
  fs.rmSync(CAND_DATA, { recursive: true, force: true });
});
let cand: BuildResult;
beforeAll(async () => {
  const py = spawnSync("python3", ["scripts/phase1_1_review_build.py", "--data-only", "--keep", "--out", CAND_DATA, "--candidates-dir", WP9_CANDIDATES], { cwd: path.resolve(SITE_ROOT, ".."), encoding: "utf8" });
  if (py.status !== 0) throw new Error(py.stdout + py.stderr);
  cand = await build("round5", { data: path.join(CAND_DATA, "site-data"), base: "/", env: { ADP_SITE_URL: "" } });
}, 900000);

const page = (rel: string) => read(cand.out, rel);
const text = (html: string) => html.replace(/<(script|style)[\s\S]*?<\/\1>/g, "").replace(/<[^>]+>/g, " ").replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/\s+/g, " ");
/** Whitespace and code backticks do not matter (inline code is rendered as an element). */
const has = (html: string, expected: string) => text(html).replace(/\s+/g, "").includes(expected.replace(/`/g, "").replace(/\s+/g, ""));
const ids = () => fs.readdirSync(path.join(cand.out, "updates")).filter((d) => d !== "index.html");
const claimHtml = (html: string, id: string) => {
  const i = html.indexOf(`<li id="claim-${id}"`);
  const j = html.indexOf('<li id="claim-', i + 10);
  return html.slice(i, j < 0 ? undefined : j);
};

describe("round 5: rendered candidate build", () => {
  it("builds", () => expect(cand.status).toBe(0));
  it("v0.1.5 names the commit where the later section is, with a link, and the other metadata-only pages do not (C1)", () => {
    const en = page("updates/aidlc-metadata-only-v0.1.5/index.html");
    expect(en).toContain("data-later-section");
    const t = text(en);
    expect(has(t, "the CHANGELOG at the tag commit of v0.1.6 (4e3f7a0) has \"## [0.1.5] - 2026-02-24\" on line 4")).toBe(true);
    expect(has(t, "starts at \"## [0.1.4] - 2026-02-24\"")).toBe(true);
    expect(t).toContain("have no section for this version");
    expect(en).toContain("https://github.com/awslabs/aidlc-workflows/blob/4e3f7a06930a9e1766d1530212c764d17372c576/CHANGELOG.md#L4");
    const ja = text(page("ja/updates/aidlc-metadata-only-v0.1.5/index.html"));
    expect(ja).toContain("v0.1.6 のタグのコミット(4e3f7a0)の CHANGELOG の 4 行目に「## [0.1.5] - 2026-02-24」があります");
    expect(page("updates/aidlc-metadata-only-v0.1.2/index.html")).not.toContain("data-later-section");
  });
  it("the v0.1.0 and v0.1.1 pages say that no CHANGELOG file exists at the tag (JA C-L4)", () => {
    for (const v of ["v0.1.0", "v0.1.1"]) {
      expect(text(page(`ja/updates/aidlc-metadata-only-${v}/index.html`))).toContain("このタグ時点のリポジトリには CHANGELOG のファイルがなく");
      expect(text(page(`updates/aidlc-metadata-only-${v}/index.html`))).toContain("The repository has no CHANGELOG file at this tag");
    }
  });
  it("shows no internal claim id or field name as reader text on any page, in both languages (C7, JA C-L5)", () => {
    const rx = /\b(specific|security)[-_](changes|considerations)(-\d+)?\b|\b(applicability|constraints|compatibility|unknowns|use-cases|how-to-use|aws-developer-impact)-\d+\b|\b(how_to_use|use_cases|aws_developer_impact)\b/;
    for (const id of ids()) for (const p of [`updates/${id}/index.html`, `ja/updates/${id}/index.html`]) expect(text(page(p)).match(rx)?.[0], p).toBeUndefined();
  });
  it("the Details links of a key point read as section names (JA C-L5)", () => {
    expect(text(page("updates/aidlc-release-v0.1.7/index.html"))).toMatch(/Details: Specific changes \d+/);
    expect(text(page("ja/updates/aidlc-release-v0.1.7/index.html"))).toMatch(/詳細: 具体的な変更 \d+/);
  });
  it("related updates use the same full title form (C11)", () => {
    const html = /data-section="related"[\s\S]*?<\/section>/.exec(page("updates/aidlc-metadata-only-v0.1.0/index.html"))![0];
    expect(text(html)).toContain("AI-DLC v0.1.1");
    expect(text(html)).not.toMatch(/\n\s*v0\.1\.1\s*\n/);
  });
  it("Scope is not attached to the ordinary word on v0.1.8 and is on the express scope page (EN C5)", () => {
    expect(page("updates/aidlc-release-v0.1.8/index.html")).not.toContain('data-article-term="Scope"');
    expect(page("updates/aidlc-tag-v2.6.18/index.html")).toContain('data-article-term="Scope"');
  });
  it("no page defines Construction, and the Phase entry quotes only the Phase definition (JA C-M3)", () => {
    for (const id of ids()) {
      const html = page(`updates/${id}/index.html`);
      expect(html, id).not.toContain('data-article-term="Construction"');
    }
    const phase = ids().map((id) => page(`updates/${id}/index.html`)).filter((h) => h.includes('data-article-term="Phase"'));
    for (const h of phase) expect(text(h)).toContain("One of the 5 major divisions of the lifecycle");
  });
  it("the terms box says that a number in a definition is a stage number, not a version (EN C8)", () => {
    expect(text(page("updates/aidlc-release-v2.7.0/index.html"))).toContain("a number such as 2.7 inside a definition is a lifecycle stage number, not a version of AI-DLC");
    expect(text(page("ja/updates/aidlc-release-v2.7.0/index.html"))).toContain("ライフサイクルのステージ番号で、AI-DLC のバージョンではありません");
  });
  it("the home note does not call listed updates published (JA C-L8)", () => {
    expect(text(page("index.html"))).toContain("Claims in all updates in the list, by impact classification.");
    expect(text(page("ja/index.html"))).not.toContain("掲載中の更新に含まれる主張");
  });
  it("v2.11.0 states the removed [y/N] confirmation and the Windows administrator change in the summary, a key point and Security (JA C-M1)", () => {
    const en = page("updates/aidlc-release-v2.11.0/index.html");
    expect(has(claimHtml(en, "security-considerations-5"), "proceed with no `[y/N]` question")).toBe(true);
    expect(has(claimHtml(en, "security-considerations-6"), "warns and asks instead of refusing")).toBe(true);
    expect(has(en, "no longer ask `[y/N]` before they remove anything")).toBe(true);
    expect(has(en, "Two confirmations changed.")).toBe(true);
    const ja = page("ja/updates/aidlc-release-v2.11.0/index.html");
    expect(has(claimHtml(ja, "security-considerations-5"), "`[y/N]` の質問なしに進む")).toBe(true);
    expect(has(ja, "確認の仕組みが 2 つ変わった")).toBe(true);
  });
  it("v2.12.0 tells the reader what to do with repos.json (JA C-M2)", () => {
    expect(has(page("updates/aidlc-release-v2.12.0/index.html"), "change scripts that read `./repos.json` to read `aidlc/repos.json`")).toBe(true);
    expect(has(page("ja/updates/aidlc-release-v2.12.0/index.html"), "url を追加し、`aidlc/repos.json` を読むこと。")).toBe(false);
    expect(has(page("ja/updates/aidlc-release-v2.12.0/index.html"), "自分のコピーだけなら `aidlc/repos.local.json`")).toBe(true);
  });
  it("v2.8.0 no longer says the provenance steps are absent from the CHANGELOG (EN C2)", () => {
    const t = text(page("updates/aidlc-release-v2.8.0/index.html"));
    expect(t).not.toContain("are not described in the CHANGELOG and cannot be determined here");
    expect(t).toContain("The 2.7.2 section of the same pinned CHANGELOG (lines 13 to 20)");
  });
  it("v2.6.18 says reviewers are disabled in express and does not label it no action (EN C3, JA C-L10)", () => {
    const html = page("updates/aidlc-tag-v2.6.18/index.html");
    expect(has(html, "The new `express` scope is a lightweight route. In it, reviewers, Unit DAGs, skeleton ceremony and swarm dispatch are disabled")).toBe(true);
    expect(has(html, "is a lightweight route with reviewers")).toBe(false);
  });
  it("v1.0.1 labels the absence reading as an inference (EN C4)", () => {
    const html = claimHtml(page("updates/aidlc-release-v1.0.1/index.html"), "applicability-2");
    expect(html).toContain('data-kind="INFERENCE"');
    expect(has(html, "not a statement that nothing breaks")).toBe(true);
  });
  it("v2.1.3 keeps the not-for-a-real-run warning and says both the cap and the one nudge (EN K1, C9)", () => {
    const t = text(page("updates/aidlc-tag-v2.1.3/index.html"));
    expect(t.match(/so they are not for a real run/g)!.length).toBeGreaterThanOrEqual(2);
    expect(has(t, "no-progress cap of 2, down from 8 (the CHANGELOG says a chatting or pausing human is released after one nudge)")).toBe(true);
    expect(t).not.toContain("allows at most 2 nudges");
  });
  it("Japanese pages say 決定論的, not 決定的 (JA C-M5), and explain the NEW starvation phrase (JA C-M6)", () => {
    for (const id of ids()) expect(text(page(`ja/updates/${id}/index.html`)), id).not.toContain("決定的");
    expect(text(page("ja/updates/aidlc-tag-v2.2.0/index.html"))).toContain("「NEW starvation」");
    expect(text(page("ja/updates/aidlc-tag-v2.2.0/index.html"))).not.toContain("NEW の入力不足");
  });
  it("v2.7.0 says what AIDLC_UNATTENDED does and where (JA C-L7), and v2.11.1 shows its UNKNOWN claim (R3 claim was not rendered)", () => {
    expect(text(page("updates/aidlc-release-v2.7.0/index.html"))).toContain("An older section of the same pinned CHANGELOG (lines 167 to 170)");
    expect(page("updates/aidlc-release-v2.11.1/index.html")).toContain('id="claim-aws-developer-impact-4"');
  });
  it("long claims render as lists: the v2.11.0 specific change and the Japanese v2.12.0 applicability item", () => {
    const en = claimHtml(page("updates/aidlc-release-v2.11.0/index.html"), "specific-changes-9");
    expect(en).toContain("data-claim-clauses");
    const ja = claimHtml(page("ja/updates/aidlc-release-v2.12.0/index.html"), "applicability-1");
    expect(ja).toContain("data-claim-clauses");
    expect((ja.match(/<li>/g) ?? []).length).toBeGreaterThanOrEqual(9);
  });
  it("no pipeline word or British spelling in candidate text (C10, O10)", () => {
    for (const id of ids()) {
      const t = text(page(`updates/${id}/index.html`));
      expect(t, id).not.toMatch(/\bfrom the bundle\b|\bin the bundle\b|\bbundle text\b|\bsupplement file\b|\bhonour\b|\bsummarise\b|\bbundles fixes\b/);
      expect(t, id).not.toMatch(/\b(?:the|this|a) changelog\b/);
    }
  });
});
