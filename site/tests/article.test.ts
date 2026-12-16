import { beforeAll, describe, expect, it } from "vitest";
import path from "node:path";
import { FIXTURES, SITE_ROOT, build, read, type BuildResult } from "./helpers";

const AGENTIC = path.resolve(SITE_ROOT, "../docs/evidence/phase-1/functional/aidlc-agentic/site-data");
const ID = "aidlc-release-v2.11.5";
const FINAL = path.resolve(SITE_ROOT, "../docs/evidence/phase-1/final-refinement/aidlc-final/site-data");
let ag: BuildResult, tpl: BuildResult, many: BuildResult, fin: BuildResult;
beforeAll(async () => {
  fin = await build("art-final", { data: FINAL, base: "/" });
  ag = await build("art-ag", { data: AGENTIC, base: "/" });
  tpl = await build("art-tpl", { base: "/" });
  many = await build("art-many", { data: path.join(FIXTURES, "many"), base: "/" });
});

describe("article structure", () => {
  it("orders the section cards and shows the breadcrumb", () => {
    const html = read(ag.out, `updates/${ID}/index.html`);
    expect(html).toMatch(/class="breadcrumb"[^]*Home[^]*Packages[^]*AI-DLC[^]*<span>AIDLC v2\.11\.5/);
    const order = ["id=\"technical\"", "id=\"impact\"", "id=\"compat\"", "id=\"evidence\"", "id=\"ai-label\"", "id=\"discussion\""].map((k) => html.indexOf(k));
    expect(order.every((n) => n > 0)).toBe(true);
    expect([...order].sort((a, b) => a - b)).toEqual(order);
  });
  it("renders numbered Technical Analysis groups that are open by default", () => {
    const html = read(ag.out, `updates/${ID}/index.html`);
    expect(html).toMatch(/<details class="group" open[^>]*data-section="specific_changes"/);
    expect(html).toContain('class="num"');
  });
  it("provides the status card, a table of contents and package information", () => {
    const html = read(ag.out, `updates/${ID}/index.html`);
    expect(html).toContain('data-section="analysis-status"');
    expect(html).toContain('data-status="review" data-review="pending">Pending<');
    expect(html).toContain('href="#technical"');
    expect(html).toContain('data-section="package-info"');
    expect(html).not.toMatch(/\bstar\b|\bshare\b/i);
  });
});

describe("article semantics", () => {
  it("shows kind badges, classification text, evidence links with locators and the human review state", () => {
    const html = read(ag.out, `updates/${ID}/index.html`);
    for (const k of ["FACT", "INFERENCE", "UNKNOWN"]) expect(html).toContain(`data-kind="${k}"`);
    expect(html).toContain("CHANGELOG.md:section-line-4");
    expect(html).toContain('class="locator"');
    expect(html).toContain('data-section="evidence"');
    expect(html).toContain("Pending");
  });
  it("keeps UNKNOWN items visible and open in Compatibility & Limitations", () => {
    const html = read(ag.out, `updates/${ID}/index.html`);
    const compat = html.slice(html.indexOf('id="compat"'), html.indexOf('id="evidence"'));
    expect(compat).toContain('data-kind="UNKNOWN"');
    expect(compat).toContain('data-section="unknowns"');
    expect(compat).toContain('data-section="constraints"');
    expect(html).toMatch(/data-keep-open[^>]*data-section="how_to_use"/);
  });
  it("keeps the discussion key and shows no discussion link while giscus is disabled", () => {
    const html = read(ag.out, `updates/${ID}/index.html`);
    expect(html).toContain('data-giscus="disabled"');
    expect(html).toContain(`<code>${ID}</code>`);
    expect(html).not.toContain("data-discussion-link");
  });
  it("keeps legacy groups and Not analyzed texts for template records", () => {
    const html = read(tpl.out, `updates/${ID}/index.html`);
    for (const k of ["FACT", "INFERENCE", "UNKNOWN"]) expect(html).toContain(`data-claims="${k}"`);
    expect((html.match(/Not analyzed\./g) ?? []).length).toBe(3);
    expect(html).not.toContain("data-preview-label-x");
  });
  it("has the same sections in Japanese", () => {
    const en = read(ag.out, `updates/${ID}/index.html`);
    const ja = read(ag.out, `ja/updates/${ID}/index.html`);
    for (const k of ['id="ai-label"', 'id="technical"', 'id="impact"', 'id="compat"', 'id="evidence"', 'id="discussion"', 'data-section="related"']) {
      expect(en).toContain(k);
      expect(ja).toContain(k);
    }
    expect(ja).toContain("互換性と制限事項");
    expect(ja).toContain("人間のレビュー");
  });
  it("marks the human review state of published-pending sample records", () => {
    const html = read(many.out, "updates/aidlc-sample-01/index.html");
    expect(html).toContain('data-status="review"');
    expect(html).toContain('data-status="direct">Not available');
  });
});

describe("article hierarchy (final preview data)", () => {
  const html = () => read(fin.out, `updates/${ID}/index.html`);
  it("orders Header, Quick Summary, Technical Analysis, Impact, Compatibility, Evidence, Methodology, Discussion", () => {
    expect(fin.status, fin.log).toBe(0);
    const h = html();
    const order = ['class="article-head"', 'id="quick-summary"', 'id="technical"', 'id="impact"', 'id="compat"', 'id="evidence"', 'id="ai-label"', 'id="discussion"'].map((k) => h.indexOf(k));
    expect(order.every((n) => n > 0)).toBe(true);
    expect([...order].sort((a, b) => a - b)).toEqual(order);
  });
  it("keeps the transparency items in the header, outside any collapsed block", () => {
    const h = html();
    const head = h.slice(h.indexOf('class="article-head"'), h.indexOf('class="article-layout"'));
    expect(head).toContain("data-transparency");
    expect(head).toContain("AI-generated analysis");
    expect(head).toContain("Human review: Pending");
    expect(head).toContain("not individually verified by a person");
    expect(head).toMatch(/data-transparency-unknown>\d+ unknown items/);
  });
  it("does not put the source id or an ISO timestamp in the header", () => {
    const h = html();
    const head = h.slice(h.indexOf('class="article-head"'), h.indexOf('class="article-layout"'));
    expect(head).not.toMatch(/github_release|\d{4}-\d\d-\d\dT\d\d:/);
    expect(head).toContain("data-official-source");
  });
  it("shows a short lead and up to three whole-sentence key points in the Quick Summary", () => {
    const h = html();
    const qs = h.slice(h.indexOf('id="quick-summary"'), h.indexOf('id="technical"'));
    expect(qs).toContain("data-qs-lead");
    const points = qs.match(/data-qs-points>([^]*?)<\/ul>/)![1].match(/<li /g) ?? [];
    expect(points.length).toBeGreaterThan(0);
    expect(points.length).toBeLessThanOrEqual(3);
  });
  it("opens the Specific changes group first and keeps the others as collapsible details", () => {
    const h = html();
    expect(h).toMatch(/<details class="group" open[^>]*data-section="specific_changes"/);
    const tech = h.slice(h.indexOf('id="technical"'), h.indexOf('id="impact"'));
    expect(tech.indexOf('data-section="specific_changes"')).toBeLessThan(tech.indexOf('data-section="applicability"'));
    expect(tech).toMatch(/<details class="group"(?![^>]*\bopen)[^>]*data-section="use_cases"/);
    expect(tech).toMatch(/<span class="num"[^>]*>1<\/span>\s*<h3[^>]*>Specific changes<\/h3>/);
  });
  it("labels kinds and impact classes with text", () => {
    const h = html();
    for (const k of ["FACT", "INFERENCE", "UNKNOWN"]) expect(h).toContain(`kind kind-${k.toLowerCase()}`);
    const impact = h.slice(h.indexOf('id="impact"'), h.indexOf('id="compat"'));
    for (const t of ["Direct impact", "Contextual impact (inference)", "Impact unknown"]) expect(impact).toContain(t);
    expect(h).not.toContain("AWS impact stated");
  });
  it("moves the methodology into a collapsed block at the end and links source lines", () => {
    const h = html();
    expect(h).toMatch(/<details class="methodology"[^>]*>\s*<summary>/);
    expect(h).not.toMatch(/<details class="methodology"[^>]*\bopen/);
    expect(h).toMatch(/class="src-link"[^>]*>L\d+/);
  });
});
