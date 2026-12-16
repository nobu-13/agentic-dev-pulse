import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { isTagOnly, readerLocator } from "../src/lib/view";
import { SITE_ROOT, build, read, type BuildResult } from "./helpers";

// Independent review round 2 (docs/design/phase-1.1/content-quality-hardening/independent-review-response-r2.md).
// Real builds: the candidate review build without a public site URL, and the same candidate with one.

// The review build refuses an --out inside the repository, so use a fresh temp dir outside it.
const CAND_DATA = fs.mkdtempSync(path.join(os.tmpdir(), "adp-r2-data-"));
afterAll(() => {
  fs.rmSync(CAND_DATA, { recursive: true, force: true });
});
let cand: BuildResult;
let withUrl: BuildResult;
beforeAll(async () => {
  const py = spawnSync("python3", ["scripts/phase1_1_review_build.py", "--data-only", "--keep", "--out", CAND_DATA], { cwd: path.resolve(SITE_ROOT, ".."), encoding: "utf8" });
  if (py.status !== 0) throw new Error(py.stdout + py.stderr);
  const data = path.join(CAND_DATA, "site-data");
  // No ADP_SITE_URL: the build helper always sets one, so the override clears it.
  cand = await build("round2-nourl", { data, base: "/", env: { ADP_SITE_URL: "" } });
  withUrl = await build("round2-url", { data, base: "/" });
}, 900000);

const page = (b: BuildResult, rel: string) => read(b.out, rel);
const ids = (b: BuildResult) => fs.readdirSync(path.join(b.out, "updates")).filter((d) => d !== "index.html");
const text = (html: string) => html.replace(/<(script|style)[\s\S]*?<\/\1>/g, "").replace(/<[^>]+>/g, "\n").replace(/&#39;/g, "'").replace(/&quot;/g, '"');
const INTERNAL = /input bundle|Python validated|FEAT-\d|source_metadata|integrated-content|入力バンドル|UNKNOWN \(not recorded\)/;

describe("round 2: reader pages", () => {
  it("builds", () => {
    expect(cand.status).toBe(0);
    expect(withUrl.status).toBe(0);
  });
  it("shows no internal pipeline name in the methodology box of any analyzed article, in either language", () => {
    let analyzed = 0;
    for (const id of ids(cand)) {
      for (const lang of ["", "ja/"]) {
        const html = page(cand, `${lang}updates/${id}/index.html`);
        const box = /id="ai-label"[\s\S]*?<\/details>/.exec(html)?.[0] ?? "";
        expect(box, `${lang}${id}`).not.toMatch(INTERNAL);
        if (/data-analysis-note/.test(box)) analyzed++;
      }
    }
    expect(analyzed).toBe(54);
  });
  it("says exactly why a metadata-only version has no analysis", () => {
    const en = text(page(cand, "updates/aidlc-metadata-only-v0.1.3/index.html"));
    expect(en).toContain("That CHANGELOG has no section for this version");
    // Round 4: the later-CHANGELOG statement is attributed to the pipeline's recorded reason, not asserted by the page.
    expect(en).toContain("The analysis pipeline recorded a reason for this update: a CHANGELOG at a later commit has a section for this version");
    expect(en).toContain("That later CHANGELOG was not analyzed");
    // Approval boundary (review r7): the approved summary is shown as stored; the wording above is a template-level note, not a record field.
    expect(en).toContain("limited to its release metadata");
    expect(en).not.toContain("None recorded");
    const ja = text(page(cand, "ja/updates/aidlc-metadata-only-v0.1.3/index.html"));
    expect(ja).toContain("その CHANGELOG にはこのバージョンの節がなく");
    expect(ja).toContain("分析パイプラインがこの更新に記録した理由は、後のコミットの CHANGELOG にこのバージョンの節がある、というものです");
    expect(ja).not.toContain("そのコミットにこのバージョンの節がなければ");
    // The list card uses the stored summary, not the template note.
    expect(text(page(cand, "updates/index.html"))).not.toContain("has no section for this version");
  });
  it("uses one status vocabulary on the Kiro package page and explains Kiro Crew", () => {
    const en = text(page(cand, "packages/kiro/index.html"));
    expect(en).toContain("Not published yet");
    expect(en).not.toContain("Not available");
    expect(en).not.toContain("Source mapped");
    expect(en).not.toMatch(/\d of \d verified/);
    expect(en).toContain("Collection tested: 1 of 5");
    expect(en).toContain("Kiro Crew is the GitHub repository kirodotdev/KiroCrew");
    expect(en).not.toContain("H-1");
    const ja = text(page(cand, "ja/packages/kiro/index.html"));
    expect(ja).toContain("未掲載");
    expect(ja).not.toContain("利用不可");
    expect(ja).not.toContain("H-1");
    expect(text(page(cand, "index.html"))).not.toContain("Not available\nKiro");
  });
  it("does not say 'only the divisions marked verified' on a package with no divisions", () => {
    const en = text(page(cand, "packages/aidlc/index.html"));
    expect(en).not.toContain("Only the divisions marked");
    expect(en).toContain("covers only the repository named below");
  });
  it("has a privacy first paragraph that does not contradict the analytics section", () => {
    const en = text(page(cand, "privacy/index.html"));
    expect(en).not.toContain("does not itself collect or store personal information");
    expect(en).toContain("keeps no visitor data itself");
    // Round 3 (JA S-L5): the intro no longer says Google collects data when the page below says analytics is off.
    expect(en).toContain("The Analytics section below says whether analytics is active");
    expect(text(page(cand, "ja/privacy/index.html"))).toContain("アクセス解析がこのバージョンのサイトで有効かどうか");
  });
  it("lists the Claim, Board, Fence and Lead's project terms with the official source", () => {
    const html = page(cand, "packages/aidlc/index.html");
    for (const t of ["Claim", "Board", "Fence", "Lead's project"]) expect(text(html), t).toContain(t === "Lead's project" ? "Lead's project" : t);
    expect(html).toContain("a278ff752ef08068e491adaebd191767e4e203d9/docs/guide/glossary.md#L16");
    expect(text(html)).toContain("compare-and-swap commit");
  });
  it("shows evidence locations that match the link and a date in the home format", () => {
    const html = page(cand, "updates/aidlc-release-v0.1.7/index.html");
    expect(html).not.toContain("section-line-");
    expect(text(html)).toMatch(/\d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC/);
  });
  it("gives a tag-only version a reason instead of a bare Unknown date", () => {
    const html = text(page(cand, "packages/aidlc/index.html"));
    expect(html).toContain("Not recorded (tag only, no release date)");
  });
  it("explains in the preview banner why metadata-only pages say approved", () => {
    expect(text(page(cand, "updates/aidlc-metadata-only-v0.1.3/index.html"))).toContain("A page marked Metadata only shows release metadata that was already approved");
  });
});

describe("round 2: crawlers and canonical links", () => {
  it("writes no canonical or hreflang link and a noindex meta when no public site URL is set", () => {
    for (const rel of ["index.html", "updates/aidlc-release-v2.11.4/index.html", "ja/index.html", "privacy/index.html"]) {
      const html = page(cand, rel);
      expect(html, rel).not.toContain("localhost");
      expect(html, rel).not.toContain('rel="canonical"');
      expect(html, rel).not.toContain('hreflang="x-default"');
      expect(html, rel).toMatch(/<meta name="robots" content="noindex"/);
    }
  });
  it("keeps the review (unpublished) data noindex even with a site URL, and writes canonical links to that URL", () => {
    const html = page(withUrl, "updates/aidlc-release-v2.11.4/index.html");
    expect(html).toContain('<link rel="canonical" href="https://example.test/updates/aidlc-release-v2.11.4/"');
    expect(html).toContain('hreflang="ja" href="https://example.test/ja/updates/aidlc-release-v2.11.4/"');
    expect(html).toMatch(/<meta name="robots" content="noindex"/);
  });
  it("the official deploy sets the site URL and the publication gate", () => {
    const wf = fs.readFileSync(path.resolve(SITE_ROOT, "..", ".github", "workflows", "deploy-pages.yml"), "utf8");
    expect(wf).toContain("ADP_SITE_URL: https://nobu-13.github.io");
    expect(wf).toContain('ADP_REQUIRE_PUBLISHED: "1"');
  });
});

describe("round 2: helpers", () => {
  it("readerLocator turns a section-relative locator into the file line anchor of the link", () => {
    expect(readerLocator({ locator: "CHANGELOG.md:section-line-32", url: "https://github.com/o/r/blob/abc/CHANGELOG.md#L36" })).toBe("CHANGELOG.md:L36");
    expect(readerLocator({ locator: "CHANGELOG.md:section-line-32", url: "https://github.com/o/r/blob/abc/CHANGELOG.md#L36-L40" })).toBe("CHANGELOG.md:L36-L40");
    expect(readerLocator({ locator: "CHANGELOG.md:L6-L8", url: "https://x/y#L6-L8" })).toBe("CHANGELOG.md:L6-L8");
    expect(readerLocator({ locator: "CHANGELOG.md:section-line-3", url: "https://x/y" })).toBe("CHANGELOG.md:section-line-3");
  });
  it("isTagOnly follows the classification or the source type", () => {
    expect(isTagOnly({ release_classification: "TAG_ONLY" })).toBe(true);
    expect(isTagOnly({ source_type: "git_tag" })).toBe(true);
    expect(isTagOnly({ source_type: "github_release", release_classification: "FORMAL_RELEASE" })).toBe(false);
  });
});
