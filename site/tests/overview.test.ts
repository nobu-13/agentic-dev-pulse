import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { FIXTURES, SITE_ROOT, build, read, type BuildResult } from "./helpers";
import { pickFeatured } from "../src/lib/updates";
import { sumCounts } from "../src/lib/view";

const BASE = "/agentic-dev-pulse/";
const AGENTIC = path.resolve(SITE_ROOT, "../docs/evidence/phase-1/functional/aidlc-agentic/site-data");
let many: BuildResult, empty: BuildResult, agentic: BuildResult, template: BuildResult;
beforeAll(() => {
  many = build("ov-many", { data: path.join(FIXTURES, "many"), base: BASE });
  empty = build("ov-empty", { data: path.join(FIXTURES, "empty"), base: BASE });
  agentic = build("ov-agentic", { data: AGENTIC, base: "/" });
  template = build("ov-template", { base: "/" });
});

const it1 = (id: string, date: string, state: string) => ({ update_id: id, published_date: { value: date }, state });

describe("featured update", () => {
  it("is deterministic: the same input in any order gives the same item", () => {
    const list = [it1("b", "2030-01-01", "TEMPLATE"), it1("a", "2030-01-01", "TEMPLATE"), it1("c", "2029-01-01", "ANALYZED")];
    const a = pickFeatured(list)!.update_id;
    expect(pickFeatured([...list].reverse())!.update_id).toBe(a);
    expect(a).toBe("a");
  });
  it("shows the rule text and the selected update on the page, in both languages", () => {
    const html = read(many.out, "index.html");
    expect(html).toContain('data-featured="kiro-sample-12"');
    expect(html).toContain("data-featured-rule");
    expect(html).toContain("newest published date");
    expect(read(many.out, "ja/index.html")).toContain("公開日が最も新しい更新");
  });
  it("links the primary button to the article", () => {
    expect(read(many.out, "index.html")).toContain(`href="${BASE}updates/kiro-sample-12/" data-featured-link`);
  });
});

describe("no invented numbers", () => {
  it("shows Not available instead of 0 when there is no data", () => {
    expect(empty.status, empty.log).toBe(0);
    const html = read(empty.out, "index.html");
    expect(html).toContain("data-empty");
    for (const k of ["updates", "analyzed", "checked"]) {
      expect(html).toMatch(new RegExp(`data-stat="${k}"[^>]*>\\s*<span class="stat-label">[^<]*</span>\\s*<strong class="stat-value">Not available</strong>`));
    }
    expect(html).not.toContain('data-section="glance"');
  });
  it("draws no classification bar for template data and no counts", () => {
    expect(template.status).toBe(0);
    const html = read(template.out, "index.html");
    expect(html).not.toContain('data-section="glance"');
    expect(html).not.toContain("data-counts");
  });
  it("draws no bar when the real records carry no classification", () => {
    expect(agentic.status, agentic.log).toBe(0);
    expect(read(agentic.out, "index.html")).not.toContain('data-section="glance"');
  });
  it("draws the bar with text labels and counts for classified claims", () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "adp-class-"));
    fs.cpSync(AGENTIC, dir, { recursive: true });
    const f = path.join(dir, "updates", "aidlc-release-v2.11.5.json");
    const d = JSON.parse(fs.readFileSync(f, "utf8"));
    d.record.claims.find((c: any) => c.kind === "UNKNOWN").classification = "UNKNOWN";
    fs.writeFileSync(f, JSON.stringify(d));
    const r = build("ov-class", { data: dir, base: "/" });
    expect(r.status, r.log).toBe(0);
    const html = read(r.out, "index.html");
    expect(html).toContain('data-section="glance"');
    expect(html).toMatch(/data-class="unknown">[^]*?Unknown: <strong>1<\/strong>/);
    expect(html).toContain("1 classified claims in total");
  });
  it("sums counts and gives null when nothing is classified", () => {
    expect(sumCounts([null, null])).toBeNull();
    expect(sumCounts([{ direct: 1, contextual: 2, unknown: 3 }, null, { direct: 1, contextual: 0, unknown: 0 }])).toEqual({ direct: 2, contextual: 2, unknown: 3, total: 7 });
  });
});

describe("community and packages", () => {
  it("shows the Discussions link and a Not enabled giscus row", () => {
    const html = read(many.out, "index.html");
    expect(html).toContain('href="https://github.com/nobu-13/agentic-dev-pulse/discussions" rel="noopener noreferrer" target="_blank" data-discussions');
    expect(html).toContain('data-giscus-row="disabled"');
    expect(html).toContain("Not enabled");
  });
  it("links each package row to its Package Detail", () => {
    const html = read(many.out, "index.html");
    expect(html).toContain(`href="${BASE}packages/aidlc/" data-pkg-row="aidlc"`);
  });
});

describe("preview boundary", () => {
  it("shows the preview banner and the Preview label for preview data, in both languages", () => {
    const html = read(agentic.out, "index.html");
    expect(html).toContain('data-banner="preview"');
    const art = read(agentic.out, "updates/aidlc-release-v2.11.5/index.html");
    expect(art).toContain("data-preview-label");
    expect(art).toContain("Technical analysis (Preview)");
    expect(read(agentic.out, "ja/updates/aidlc-release-v2.11.5/index.html")).toContain("技術分析(プレビュー)");
  });
  it("still refuses preview data when publication is required", () => {
    const r = build("ov-require", { data: AGENTIC, base: "/", requirePublished: true });
    expect(r.status).not.toBe(0);
  });
});
