import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { FIXTURES, SITE_ROOT, SITE_URL, build, htmlFiles, internalPath, read, refs, resolveFile, type BuildResult } from "./helpers";

const BASE = "/agentic-dev-pulse/";
const many = path.join(FIXTURES, "many");
const PAGES = ["", "updates/", "about/", "privacy/", "corrections/"];

let root: BuildResult; // real evidence data, base "/"
let sub: BuildResult; // many fixture, sub-path base
let empty: BuildResult;
let bad: BuildResult;
let strict: BuildResult;
let badIndex: BuildResult;

beforeAll(async () => {
  root = await build("default", { base: "/" });
  sub = await build("sub", { data: many, base: BASE });
  empty = await build("empty", { data: path.join(FIXTURES, "empty"), base: BASE });
  bad = await build("inconsistent", { data: path.join(FIXTURES, "inconsistent"), base: BASE });
  strict = await build("strict", { data: path.join(FIXTURES, "inconsistent"), base: BASE, strict: true });
  badIndex = await build("bad-index", { data: path.join(FIXTURES, "bad-index-schema"), base: BASE });
});

const ids = (dir: string) => fs.readdirSync(path.join(dir, "updates")).map((f) => f.replace(/\.json$/, ""));

describe("deploy guard", () => {
  // data/site-data now holds the approved registration, so the preview data and the missing directory are named explicitly.
  it("ADP_REQUIRE_PUBLISHED=1 refuses preview data", async () => {
    const r = await build("require-published", { base: BASE, requirePublished: true, data: path.resolve(SITE_ROOT, "../docs/evidence/phase-1/m3/aidlc-real-run/site-data") });
    expect(r.status).not.toBe(0);
    expect(r.log).toContain("preview_not_published");
  });
  it("ADP_REQUIRE_PUBLISHED=1 refuses a directory without published site data", async () => {
    const r = await build("require-published-missing", { base: BASE, requirePublished: true, data: fs.mkdtempSync(path.join(os.tmpdir(), "adp-none-")) });
    expect(r.status).not.toBe(0);
    expect(r.log).toContain("no published site data");
  });
});

function publishedVariant(name: string, edit: (idx: Record<string, any>, details: Record<string, any>) => void): string {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), `adp-pub-${name}-`));
  fs.cpSync(many, dir, { recursive: true });
  const idx = JSON.parse(fs.readFileSync(path.join(dir, "index.json"), "utf8"));
  idx.items = idx.items.filter((i: any) => i.review_status === "PUBLISHED");
  idx.published = true;
  idx.data_origin = "REAL";
  const details: Record<string, any> = {};
  const hr = { decision: "APPROVED", reviewed_by: "test-human", reviewed_at: "2030-01-01T00:00:00Z" };
  for (const i of idx.items) {
    i.data_origin = "REAL";
    i.human_review = hr;
    const f = path.join(dir, "updates", `${i.update_id}.json`);
    const d = JSON.parse(fs.readFileSync(f, "utf8"));
    d.record.synthetic = false;
    d.labels.data_origin = "REAL";
    d.human_review = hr;
    details[i.update_id] = d;
  }
  edit(idx, details);
  fs.writeFileSync(path.join(dir, "index.json"), JSON.stringify(idx));
  for (const [id, d] of Object.entries(details)) fs.writeFileSync(path.join(dir, "updates", `${id}.json`), JSON.stringify(d));
  return dir;
}

describe("publication boundary", () => {
  it("required-published refuses the evidence data directory", async () => {
    const evidence = path.resolve(SITE_ROOT, "../docs/evidence/phase-1/m3/aidlc-real-run/site-data");
    const r = await build("pub-evidence", { data: evidence, base: BASE, requirePublished: true });
    expect(r.status).not.toBe(0);
    expect(r.log).toContain("not positively published");
  });
  it("refuses data without the positive published marker even when preview_not_published is false", async () => {
    const dir = publishedVariant("nomarker", (idx) => { delete idx.published; });
    const r = await build("pub-nomarker", { data: dir, base: BASE, requirePublished: true });
    expect(r.status).not.toBe(0);
    expect(r.log).toContain("index.published is not true");
  });
  it("refuses items without a human review marker", async () => {
    const dir = publishedVariant("nohuman", (idx) => { delete idx.items[0].human_review; });
    const r = await build("pub-nohuman", { data: dir, base: BASE, requirePublished: true });
    expect(r.status).not.toBe(0);
    expect(r.log).toContain("no human_review marker");
  });
  it("refuses a detail without a human review marker", async () => {
    const dir = publishedVariant("nodetailhuman", (_idx, details) => { delete details[Object.keys(details)[0]].human_review; });
    const r = await build("pub-nodetailhuman", { data: dir, base: BASE, requirePublished: true });
    expect(r.status).not.toBe(0);
    expect(r.log).toContain("detail has no human_review marker");
  });
  it("refuses a detail without data_origin REAL", async () => {
    const dir = publishedVariant("nodetailorigin", (_idx, details) => { delete details[Object.keys(details)[0]].labels.data_origin; });
    const r = await build("pub-nodetailorigin", { data: dir, base: BASE, requirePublished: true });
    expect(r.status).not.toBe(0);
  });
  it("refuses an empty index", async () => {
    const dir = publishedVariant("empty", (idx) => { idx.items = []; });
    const r = await build("pub-empty", { data: dir, base: BASE, requirePublished: true });
    expect(r.status).not.toBe(0);
    expect(r.log).toContain("no items");
  });
  const withdrawal = (marker: Record<string, unknown> | null) => (idx: Record<string, any>, details: Record<string, any>) => {
    const prev = idx.items.map((i: any) => i.update_id);
    idx.items = [];
    for (const k of Object.keys(details)) delete details[k];
    idx.withdrawn_all = true;
    idx.withdrawal = { reason: "test withdrawal", withdrawn_at: "2030-01-02T00:00:00Z", previous_published_ids: prev,
      withdrawals: prev.map((u: string) => ({ update_id: u, reason: "test", withdrawn_at: "2030-01-02T00:00:00Z" })) };
    if (marker) idx.withdrawal.human_review = marker;
  };
  const marker = { decision: "APPROVED", reviewed_by: "test-human", reviewed_at: "2030-01-02T00:00:00Z", reviewed_index_sha256: "a".repeat(64) };
  it("accepts a reviewed withdrawal of every item and shows the withdrawn empty state", async () => {
    const dir = publishedVariant("withdrawn", withdrawal(marker));
    for (const f of fs.readdirSync(path.join(dir, "updates"))) fs.rmSync(path.join(dir, "updates", f));
    const r = await build("pub-withdrawn", { data: dir, base: BASE, requirePublished: true });
    expect(r.status, r.log).toBe(0);
    expect(read(r.out, "index.html")).toContain("data-empty");
    expect(read(r.out, "index.html")).toContain("withdrawn after review");
    expect(read(r.out, "ja/index.html")).toContain("取り下げました");
  });
  it("refuses a withdrawal without a human review marker", async () => {
    const dir = publishedVariant("withdrawn-nomarker", withdrawal(null));
    const r = await build("pub-withdrawn-nomarker", { data: dir, base: BASE, requirePublished: true });
    expect(r.status).not.toBe(0);
    expect(r.log).toContain("withdrawal has no human_review marker");
  });
  it("refuses REVIEW_REQUIRED items", async () => {
    const dir = publishedVariant("review", (idx) => { idx.items[0].review_status = "REVIEW_REQUIRED"; });
    const r = await build("pub-review", { data: dir, base: BASE, requirePublished: true });
    expect(r.status).not.toBe(0);
  });
  it("accepts a positively published fixture", async () => {
    const dir = publishedVariant("ok", () => {});
    const r = await build("pub-ok", { data: dir, base: BASE, requirePublished: true });
    expect(r.status, r.log).toBe(0);
  });
});

describe("builds", () => {
  it("default evidence data and the many fixture build", () => {
    expect(root.status, root.log).toBe(0);
    expect(sub.status, sub.log).toBe(0);
  });
});

describe("i18n routing", () => {
  for (const [name, get, data] of [["root", () => root, null], ["sub", () => sub, many]] as const) {
    it(`${name}: every page exists in en and ja`, () => {
      const b = get();
      const detailIds = data ? ids(data) : ["aidlc-release-v2.11.4", "aidlc-release-v2.11.5"];
      const pkgs = ["aidlc", "kiro"];
      const pages = [...PAGES, ...detailIds.map((i) => `updates/${i}/`), ...pkgs.map((p) => `packages/${p}/`)];
      for (const p of pages) {
        expect(fs.existsSync(path.join(b.out, p, "index.html")), "en " + p).toBe(true);
        expect(fs.existsSync(path.join(b.out, "ja", p, "index.html")), "ja " + p).toBe(true);
      }
    });
  }

  it("sets html lang, hreflang alternates and a switcher that keeps the page", () => {
    const base = BASE.replace(/\/$/, "");
    for (const p of [...PAGES, "updates/kiro-sample-12/"]) {
      const en = read(sub.out, path.join(p, "index.html"));
      const ja = read(sub.out, path.join("ja", p, "index.html"));
      expect(en).toContain('<html lang="en">');
      expect(ja).toContain('<html lang="ja">');
      for (const html of [en, ja]) {
        expect(html).toContain(`hreflang="en" href="${SITE_URL}${base}/${p}"`);
        expect(html).toContain(`hreflang="ja" href="${SITE_URL}${base}/ja/${p}"`);
        expect(html).toContain('hreflang="x-default"');
      }
      expect(en).toMatch(new RegExp(`<a class="lang-switch" href="${base}/ja/${p}"`));
      expect(ja).toMatch(new RegExp(`<a class="lang-switch" href="${base}/${p}"`));
    }
  });

  it("uses record text in the matching language", () => {
    expect(read(sub.out, "updates/kiro-sample-12/index.html")).toContain("Sample kiro update 12");
    expect(read(sub.out, "ja/updates/kiro-sample-12/index.html")).toContain("サンプル kiro 更新 12");
  });
});

describe("links", () => {
  for (const [name, get, base] of [["root", () => root, "/"], ["sub", () => sub, BASE], ["empty", () => empty, BASE]] as const) {
    it(`${name}: all internal links and assets resolve to files and carry the base`, () => {
      const b = get();
      expect(b.status, b.log).toBe(0);
      const files = htmlFiles(b.out);
      expect(files.length).toBeGreaterThanOrEqual(8);
      const problems: string[] = [];
      for (const f of files) {
        for (const r of refs(fs.readFileSync(f, "utf8"))) {
          const p = internalPath(r);
          if (p === null) continue;
          if (!p.startsWith(base)) problems.push(`${path.relative(b.out, f)}: ${r} lacks base ${base}`);
          else if (!resolveFile(b.out, base, p)) problems.push(`${path.relative(b.out, f)}: ${r} does not resolve`);
        }
      }
      expect(problems).toEqual([]);
    });
  }

  it("keeps external links external and opens none from the site's own assets", () => {
    const html = read(sub.out, "updates/aidlc-sample-01/index.html");
    expect(html).toContain('href="https://example.invalid/aidlc-sample-01"');
    for (const f of htmlFiles(sub.out)) {
      const h = fs.readFileSync(f, "utf8");
      expect(h).not.toMatch(/<script[^>]+src="https?:/);
      expect(h).not.toMatch(/<link[^>]+rel="stylesheet"[^>]+href="https?:/);
    }
  });

  it("links the correction request to the issue template URL", () => {
    expect(read(sub.out, "corrections/index.html")).toContain(
      'href="https://github.com/nobu-13/agentic-dev-pulse/issues/new?template=correction-request.yml"');
  });
});

describe("base path", () => {
  it("prefixes the list links with the base", () => {
    const html = read(sub.out, "updates/index.html");
    expect(html).toContain(`href="${BASE}updates/aidlc-sample-01/"`);
    expect(html).toContain(`href="${BASE}ja/updates/"`);
    expect(html).not.toMatch(/href="\/(?!agentic-dev-pulse\/)[^"]*"/);
  });
  it("uses plain root links with base /", () => {
    expect(read(root.out, "index.html")).toContain('href="/updates/aidlc-release-v2.11.5/"');
  });
});

describe("latest updates page", () => {
  it("lists latest first with filters data attributes and last verified", () => {
    const html = read(sub.out, "updates/index.html");
    const order = [...html.matchAll(/data-update-id="([^"]+)"/g)].map((m) => m[1]);
    expect(order).toHaveLength(12);
    expect(order[0]).toBe("kiro-sample-12");
    expect(html).toContain('data-package="aidlc"');
    expect(html).toContain('data-package="kiro"');
    expect(html).toMatch(/data-categories="[a-z]+(,[a-z]+)?"/);
    expect(html).toContain('id="f-package"');
    expect(html).toContain('id="f-category"');
  });
  it("renders the list without needing JS (all items present, filters hidden until script runs)", () => {
    const html = read(sub.out, "updates/index.html");
    expect(html).toMatch(/<form id="filters" hidden/);
  });
});

describe("banners and labels", () => {
  it("shows sample and review badges for synthetic data without the preview banner", () => {
    const html = read(sub.out, "index.html");
    expect(html).toContain('data-banner="sample"');
    expect(html).not.toContain('data-banner="preview"');
    expect(html).toContain('data-badge="review"');
    expect(read(sub.out, "ja/index.html")).toContain("サンプルデータ");
  });
  it("shows the preview banner and review badge, and no sample banner, for real preview data", () => {
    const html = read(root.out, "index.html");
    expect(html).toContain('data-banner="preview"');
    expect(html).toContain("Preview, not published, pending human review");
    expect(html).not.toContain('data-banner="sample"');
    expect(html).toContain("Pending human review");
  });
  it("shows the unofficial notice in every footer", () => {
    for (const f of htmlFiles(sub.out)) expect(fs.readFileSync(f, "utf8")).toContain("data-unofficial");
  });
});

describe("detail page content", () => {
  it("groups claims and shows evidence, no AI claim when ai_generated is false", () => {
    const html = read(root.out, "updates/aidlc-release-v2.11.5/index.html");
    for (const k of ["FACT", "INFERENCE", "UNKNOWN"]) expect(html).toContain(`data-claims="${k}"`);
    expect(html).toContain("Facts");
    expect(html).toContain("Inferences");
    expect(html).toContain("Unknown");
    expect(html).toContain("Compatibility: breaking for scripts");
    expect(html).toContain("CHANGELOG.md:compatibility-line");
    expect(html).toContain('data-ai-label="false"');
    expect(html).toContain("No AI model was called");
    expect(html).toContain("Not measured");
    expect(html).not.toMatch(/generated by an AI model/);
    expect(html).toContain("Last verified");
    expect(html).toContain("2026-11-25");
    expect(html).toContain("data-official-source");
  });
  it("says not analyzed when impact, guidance and constraints are absent", () => {
    const html = read(root.out, "updates/aidlc-release-v2.11.5/index.html");
    expect((html.match(/Not analyzed\./g) ?? []).length).toBe(3);
    expect(html).toContain("AWS Developer Impact");
  });
  it("shows impact, guidance and constraints when present, and an AI label when ai_generated is true", () => {
    const withExtra = read(sub.out, "updates/aidlc-sample-03/index.html");
    expect(withExtra).toContain("Synthetic AWS developer impact.");
    expect(withExtra).toContain("Synthetic usage guidance.");
    expect(withExtra).toContain("Synthetic constraint.");
    expect(withExtra).not.toContain("Not analyzed.");
    const ai = read(sub.out, "updates/kiro-sample-02/index.html");
    expect(ai).toContain('data-ai-label="true"');
    expect(ai).toContain("generated by an AI model");
    expect(ai).not.toContain("No AI model was called");
  });
  it("renders Japanese labels on the Japanese page", () => {
    const ja = read(root.out, "ja/updates/aidlc-release-v2.11.5/index.html");
    expect(ja).toContain("事実");
    expect(ja).toContain("AI モデルは呼び出していません");
    expect(ja).toContain("未分析");
  });
  it("shows the disabled discussion placeholder with the key and loads no script for it", () => {
    const html = read(root.out, "updates/aidlc-release-v2.11.5/index.html");
    expect(html).toContain('data-giscus="disabled"');
    expect(html).toContain("<code>aidlc-release-v2.11.5</code>");
    expect(html).not.toContain("giscus.app");
  });
});

describe("about page", () => {
  it("states limited coverage and unofficial status", () => {
    const html = read(root.out, "about/index.html");
    expect(html).toContain('data-coverage="false"');
    expect(html).toContain("does not cover all of Kiro");
    expect(html).toContain("not affiliated");
  });
});

describe("empty data", () => {
  it("builds and shows the empty state in both languages", () => {
    expect(empty.status, empty.log).toBe(0);
    expect(read(empty.out, "index.html")).toContain("data-empty");
    expect(read(empty.out, "ja/index.html")).toContain("まだ表示できる更新がありません");
    expect(read(empty.out, "updates/index.html")).toContain("data-empty");
    expect(fs.readdirSync(path.join(empty.out, "updates"))).toEqual(["index.html"]);
  });
});

describe("inconsistent data", () => {
  it("skips invalid items, warns in the build log and shows a notice", () => {
    expect(bad.status, bad.log).toBe(0);
    expect(bad.log).toContain("[adp-site] WARNING skipped aidlc-sample-02");
    expect(bad.log).toContain("[adp-site] WARNING skipped aidlc-sample-05");
    const pages = fs.readdirSync(path.join(bad.out, "updates"));
    expect(pages.sort()).toEqual(["aidlc-sample-01", "index.html"]);
    const html = read(bad.out, "index.html");
    expect(html).toContain('data-notice="data-warnings"');
    expect(html).toContain("aidlc-sample-03");
  });
  it("fails the build in strict mode", () => {
    expect(strict.status).not.toBe(0);
    expect(strict.log).toContain("ADP_STRICT=1");
  });
  it("fails the build on a bad index schema_version", () => {
    expect(badIndex.status).not.toBe(0);
    expect(badIndex.log).toContain("schema_version");
  });
});

describe("application shell", () => {
  it("renders the sidebar with dynamic package children, community link and unofficial pill on every page", () => {
    for (const f of htmlFiles(sub.out)) {
      const html = fs.readFileSync(f, "utf8");
      expect(html, f).toContain('id="sidebar"');
      expect(html, f).toContain('data-package="aidlc"');
      expect(html, f).toContain('data-package="kiro"');
      // Discussions is not enabled on the repository (404), so no link to it is shown until giscus is enabled.
      expect(html, f).not.toContain("/discussions");
      expect(html, f).toMatch(/rel="noopener noreferrer"/);
      expect(html, f).toMatch(/class="pill pill-primary"/);
    }
    expect(read(sub.out, "index.html")).toContain('aria-current="page" data-nav="overview"');
    expect(read(sub.out, "about/index.html")).toContain('aria-current="page" data-nav="about"');
  });
  it("shows the nav items of the design, with no Analysis item", () => {
    const html = read(sub.out, "index.html");
    const side = html.slice(html.indexOf('<aside'), html.indexOf("</aside>"));
    expect(side).not.toMatch(/data-nav="analysis"/);
    for (const n of ["overview", "updates", "packages", "github", "about", "privacy", "corrections"]) expect(side).toContain(`data-nav="${n}"`);
  });
  it("lists privacy and corrections in the footer", () => {
    const html = read(sub.out, "index.html");
    const foot = html.slice(html.indexOf("<footer"));
    expect(foot).toContain(`href="${BASE}privacy/"`);
    expect(foot).toContain(`href="${BASE}corrections/"`);
  });
  it("has a mobile menu button with aria-expanded and aria-controls, and the nav stays in the HTML without JS", () => {
    const html = read(sub.out, "index.html");
    expect(html).toMatch(/<button[^>]*id="menu-toggle"[^>]*aria-expanded="false"[^>]*aria-controls="sidebar"/);
    expect(html).toMatch(/id="menu-toggle"[^>]*\shidden/);
    expect(html).toContain('<aside class="sidebar" id="sidebar"');
  });
  it("marks the active language segment and keeps a link to the other one", () => {
    const en = read(sub.out, "about/index.html");
    expect(en).toContain('<span aria-current="true" lang="en">EN</span>');
    const ja = read(sub.out, "ja/about/index.html");
    expect(ja).toContain('<span aria-current="true" lang="ja">JA</span>');
  });
  it("adds a nav entry for a package that has items but no definition", async () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "adp-zeta-"));
    fs.cpSync(many, dir, { recursive: true });
    const idx = JSON.parse(fs.readFileSync(path.join(dir, "index.json"), "utf8"));
    for (const target of idx.items.filter((i: any) => i.package === "kiro")) {
      target.package = "zeta";
      const f = path.join(dir, "updates", `${target.update_id}.json`);
      const d = JSON.parse(fs.readFileSync(f, "utf8"));
      d.record.package = "zeta";
      fs.writeFileSync(f, JSON.stringify(d));
    }
    fs.writeFileSync(path.join(dir, "index.json"), JSON.stringify(idx));
    const r = await build("zeta", { data: dir, base: BASE });
    expect(r.status, r.log).toBe(0);
    const html = read(r.out, "index.html");
    expect(html).toContain('data-package="zeta"');
    expect(html).toContain('data-package="aidlc"');
    // kiro is defined in packages/, stays listed with no items, and reads "not available" instead of 0.
    expect(html).toMatch(/data-package="kiro"[\s\S]*?data-package-status="none">Not published yet</);
  });
});

describe("fonts and external origins", () => {
  it("bundles fonts under _astro and references no other origin from HTML or CSS", () => {
    const astroDir = path.join(sub.out, "_astro");
    const files = fs.readdirSync(astroDir);
    expect(files.some((f) => f.endsWith(".woff2"))).toBe(true);
    const css = files.filter((f) => f.endsWith(".css")).map((f) => fs.readFileSync(path.join(astroDir, f), "utf8")).join("\n");
    expect(css).toContain("@font-face");
    expect(css).not.toMatch(/url\(\s*["']?(?:https?:)?\/\//);
    expect(css).not.toMatch(/fonts\.(?:googleapis|gstatic)/);
    for (const f of htmlFiles(sub.out)) {
      const html = fs.readFileSync(f, "utf8");
      expect(html, f).not.toMatch(/fonts\.(?:googleapis|gstatic)/);
      for (const tag of html.match(/<(?:link|script|img|source)\b[^>]*>/g) ?? []) expect(tag, f).not.toMatch(/(?:href|src)="(?:https?:)?\/\/(?!example\.test)/);
    }
  });
});
