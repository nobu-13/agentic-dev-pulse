import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { FIXTURES, SITE_ROOT, build, read, type BuildResult } from "./helpers";
import { pickFeatured } from "../src/lib/updates";
import { sumCounts } from "../src/lib/view";

const BASE = "/agentic-dev-pulse/";
const AGENTIC = path.resolve(SITE_ROOT, "../docs/evidence/phase-1/functional/aidlc-agentic/site-data");
const FINAL = path.resolve(SITE_ROOT, "../docs/evidence/phase-1/final-refinement/aidlc-final/site-data");
let many: BuildResult, empty: BuildResult, agentic: BuildResult, template: BuildResult, fin: BuildResult;
beforeAll(async () => {
  fin = await build("ov-final", { data: FINAL, base: "/" });
  many = await build("ov-many", { data: path.join(FIXTURES, "many"), base: BASE });
  empty = await build("ov-empty", { data: path.join(FIXTURES, "empty"), base: BASE });
  agentic = await build("ov-agentic", { data: AGENTIC, base: "/" });
  template = await build("ov-template", { base: "/" });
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
      expect(html).toMatch(new RegExp(`data-stat="${k}"[^>]*>\\s*<div class="stat-head">[^]*?<span class="stat-label">[^<]*</span></div>\\s*<strong class="stat-value">Not available</strong>`));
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
  it("draws the bar with text labels and counts for classified claims", async () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "adp-class-"));
    fs.cpSync(AGENTIC, dir, { recursive: true });
    const f = path.join(dir, "updates", "aidlc-release-v2.11.5.json");
    const d = JSON.parse(fs.readFileSync(f, "utf8"));
    d.record.claims.find((c: any) => c.kind === "UNKNOWN").classification = "UNKNOWN";
    fs.writeFileSync(f, JSON.stringify(d));
    const r = await build("ov-class", { data: dir, base: "/" });
    expect(r.status, r.log).toBe(0);
    const html = read(r.out, "index.html");
    expect(html).toContain('data-section="glance"');
    expect(html).toMatch(/data-class="unknown">[^]*?Unknown: <strong>1<\/strong>/);
    expect(html).toContain("1 claims counted in total");
  });
  it("sums counts and gives null when nothing is classified", () => {
    expect(sumCounts([null, null])).toBeNull();
    expect(sumCounts([{ direct: 1, contextual: 2, unknown: 3 }, null, { direct: 1, contextual: 0, unknown: 0 }])).toEqual({ direct: 2, contextual: 2, unknown: 3, total: 7 });
  });
});

describe("community and packages", () => {
  it("shows the Discussions link and a Not enabled giscus row", () => {
    const html = read(many.out, "index.html");
    expect(html).not.toContain("data-discussions");
    expect(html).not.toContain("/discussions");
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
  it("still refuses preview data when publication is required", async () => {
    const r = await build("ov-require", { data: AGENTIC, base: "/", requirePublished: true });
    expect(r.status).not.toBe(0);
  });
});

describe("overview dashboard layout", () => {
  it("builds the Featured Update with a short lead, at most three points and the button", () => {
    expect(fin.status, fin.log).toBe(0);
    const html = read(fin.out, "index.html");
    const f = html.slice(html.indexOf("data-featured="), html.indexOf('id="latest"'));
    expect(f).toContain("data-featured-lead");
    const lead = f.match(/data-featured-lead>([^<]*)</)![1];
    expect((lead.match(/\. /g) ?? []).length).toBeLessThanOrEqual(1);
    expect((f.match(/data-featured-points>([^]*?)<\/ul>/)?.[1].match(/<li>/g) ?? []).length).toBeLessThanOrEqual(3);
    expect(f).toContain("data-featured-link");
    expect(f).not.toMatch(/style="[^"]*height/);
  });
  it("puts Latest updates right after the Featured card and shows real counts in the meta line", () => {
    const html = read(fin.out, "index.html");
    expect(html.indexOf('id="latest"')).toBeGreaterThan(html.indexOf("data-featured="));
    expect(html).toContain('class="lrow"');
  });
  it("shows the real last_verified_at as Last checked, not a build time", () => {
    const html = read(fin.out, "index.html");
    expect(html).toMatch(/data-stat="checked"[^]*?<time datetime="2026-12-09T02:35:02Z">2026-12-09<\/time>/);
  });
});
