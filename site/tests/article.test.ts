import { beforeAll, describe, expect, it } from "vitest";
import path from "node:path";
import { FIXTURES, SITE_ROOT, build, read, type BuildResult } from "./helpers";

const AGENTIC = path.resolve(SITE_ROOT, "../docs/evidence/phase-1/functional/aidlc-agentic/site-data");
const ID = "aidlc-release-v2.11.5";
let ag: BuildResult, tpl: BuildResult, many: BuildResult;
beforeAll(() => {
  ag = build("art-ag", { data: AGENTIC, base: "/" });
  tpl = build("art-tpl", { base: "/" });
  many = build("art-many", { data: path.join(FIXTURES, "many"), base: "/" });
});

describe("article structure", () => {
  it("orders the section cards and shows the breadcrumb", () => {
    const html = read(ag.out, `updates/${ID}/index.html`);
    expect(html).toMatch(/class="breadcrumb"[^]*Home[^]*Packages[^]*AI-DLC[^]*<span>AIDLC v2\.11\.5/);
    const order = ["id=\"ai-label\"", "id=\"technical\"", "id=\"impact\"", "id=\"compat\"", "id=\"evidence\"", "id=\"discussion\""].map((k) => html.indexOf(k));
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
