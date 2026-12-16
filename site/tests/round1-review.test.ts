import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { awsImpactKey } from "../src/lib/analysis";
import { changeCounts, impactBucket } from "../src/lib/updates";
import { SITE_ROOT, build, read, type BuildResult } from "./helpers";

// Independent review round 1: the page badge and the counts follow aws_impact_class, a candidate page never says a person approved it,
// and the Japanese page shows no English basis once the candidate adds a Japanese draft. The candidate is built for real.

const claim = (classification: string | undefined, aws?: string) => ({ classification, aws_impact_class: aws }) as never;
const detail = (...cl: unknown[]) => ({ record: { claims: cl } }) as never;

describe("impact bucket and counts", () => {
  it("keeps the legacy behaviour when aws_impact_class is absent", () => {
    expect(impactBucket(claim("DIRECT_IMPACT"))).toBe("direct");
    expect(impactBucket(claim("CONTEXTUAL_IMPACT"))).toBe("contextual");
    expect(impactBucket(claim("UNKNOWN"))).toBe("unknown");
    expect(changeCounts(detail(claim("DIRECT_IMPACT"), claim("UNKNOWN")))).toEqual({ direct: 1, contextual: 0, unknown: 1 });
    expect(changeCounts(detail(claim(undefined)))).toBeNull();
  });
  it("lets aws_impact_class win over a DIRECT_IMPACT classification", () => {
    expect(impactBucket(claim("DIRECT_IMPACT", "UPSTREAM_REPO_CI_CD"))).toBeNull();
    expect(impactBucket(claim("DIRECT_IMPACT", "PRODUCT_AWS_DEPENDENCY"))).toBeNull();
    expect(impactBucket(claim("DIRECT_IMPACT", "NOT_STATED"))).toBeNull();
    expect(impactBucket(claim("DIRECT_IMPACT", "DIRECT_USER_AWS_IMPACT"))).toBe("direct");
    expect(impactBucket(claim("DIRECT_IMPACT", "AWS_DEVELOPER_CONTEXT"))).toBe("contextual");
    const c = changeCounts(detail(claim("DIRECT_IMPACT", "UPSTREAM_REPO_CI_CD")))!;
    expect(c).toEqual({ direct: 0, contextual: 0, unknown: 0 });
    expect(awsImpactKey("ANALYZED", c, false)).toBe("notStated");
  });
});

// The review build refuses an --out inside the repository, so use a fresh temp dir outside it.
// Fixed rendering fixture: the WP9 evidence candidates, not the registry canonical (final-release) set.
const WP9_CANDIDATES = path.resolve(SITE_ROOT, "..", "docs", "evidence", "phase-1.1", "content-quality-hardening", "candidates");
const CAND_DATA = fs.mkdtempSync(path.join(os.tmpdir(), "adp-r1-data-"));
afterAll(() => {
  fs.rmSync(CAND_DATA, { recursive: true, force: true });
});
let out: BuildResult;
beforeAll(async () => {
  const py = spawnSync("python3", ["scripts/phase1_1_review_build.py", "--data-only", "--keep", "--out", CAND_DATA, "--candidates-dir", WP9_CANDIDATES], { cwd: path.resolve(SITE_ROOT, ".."), encoding: "utf8" });
  if (py.status !== 0) throw new Error(py.stdout + py.stderr);
  out = await build("round1", { data: path.join(CAND_DATA, "site-data"), base: "/" });
}, 600000);

const page = (id: string, ja = false) => read(out.out, `${ja ? "ja/" : ""}updates/${id}/index.html`);
const status = (html: string, key: string) => new RegExp(`data-status="${key}"[^>]*>([^<]*)<`).exec(html)?.[1];

describe("candidate review build (rendered)", () => {
  it("builds", () => expect(out.status).toBe(0));
  it("page badge and counts follow aws_impact_class for upstream CI/CD and product dependency", () => {
    for (const id of ["aidlc-release-v0.1.7", "aidlc-release-v0.1.8", "aidlc-release-v2.9.0", "aidlc-release-v2.10.0", "aidlc-release-v2.11.4"]) {
      const html = page(id);
      expect(status(html, "aws"), id).not.toBe("Direct impact stated");
      expect(status(html, "direct"), id).toBe("0");
    }
    expect(page("aidlc-release-v0.1.7")).toContain('data-aws-impact-class="UPSTREAM_REPO_CI_CD"');
  });
  it("keeps the badge Direct where the claim states a requirement on the reader's AWS account (v2.1.5)", () => {
    expect(status(page("aidlc-tag-v2.1.5"), "aws")).toBe("Direct impact stated");
  });
  it("does not say a person approved a REVIEW_REQUIRED candidate", () => {
    const en = page("aidlc-release-v2.11.4");
    const ja = page("aidlc-release-v2.11.4", true);
    expect(en).toContain("has not yet approved this revision");
    expect(en).not.toContain("A person approved this entry for publication");
    expect(en).not.toContain("The approval is for publication.");
    expect(ja).toContain("人間による公開承認をまだ受けていません");
    expect(ja).not.toContain("公開を承認しました");
  });
  it("renders the Japanese basis drafts: no English fallback marker on a Japanese analyzed page", () => {
    for (const id of ["aidlc-release-v0.1.7", "aidlc-release-v2.11.0", "aidlc-tag-v2.2.0"]) {
      const ja = page(id, true);
      expect(ja, id).toContain("data-basis");
      expect(ja, id).not.toMatch(/data-basis[^]*?data-lang-fallback/);
    }
  });
  it("shows the unknown impact count and the all-sections unknown count under different labels", () => {
    const html = page("aidlc-release-v2.11.4");
    expect(html).toContain("Unknown impact claims");
    expect(html).toContain("Unknown items (all sections)");
    expect(status(html, "unknown-items")).toMatch(/^\d+$/);
  });
  it("gives every analyzed article its own title, with the main change", () => {
    const titles = new Map<string, string>();
    for (const id of fs.readdirSync(path.join(out.out, "updates")).filter((d) => d !== "index.html")) {
      const t = /<h1[^>]*>([^<]*)<\/h1>/.exec(page(id))?.[1] ?? "";
      expect(t, id).not.toContain("Main technical changes");
      expect(titles.has(t), `${id} duplicates ${titles.get(t)}`).toBe(false);
      titles.set(t, id);
    }
    expect(titles.size).toBe(34);
    expect(page("aidlc-release-v2.11.4")).toContain("Kiro merged into one harness");
  });
  it("links an analyzed article to the package glossary", () => {
    expect(page("aidlc-release-v2.11.4")).toContain("data-glossary-hint");
  });
  it("labels metadata-only pages as not assessed, with no raw enum", () => {
    const html = page("aidlc-metadata-only-v0.1.0");
    expect(status(html, "aws")).toBe("Not assessed");
    expect(html).toContain("Approved for publication (release metadata only)");
    expect(html).not.toContain("NOT_APPLICABLE");
    expect(html).not.toContain("Unknown items are always shown");
  });
  it("shows a readable source type, not the raw identifier", () => {
    const html = page("aidlc-tag-v2.1.1");
    expect(html).toContain("Git tag");
    expect(html).not.toContain("<dd>github_tag</dd>");
    expect(html).not.toContain("<dd>git_tag</dd>");
  });
  it("states the FACT legend without promising a quote", () => {
    const html = page("aidlc-release-v2.11.4");
    expect(html).not.toContain("Stated in the source, with a quoted excerpt");
    expect(html).toContain("pinned source lines");
  });
});
