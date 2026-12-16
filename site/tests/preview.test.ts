import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { FIXTURES, SITE_ROOT, build, htmlFiles, internalPath, read, refs, resolveFile, walk, type BuildResult } from "./helpers";

const BASE = "/agentic-dev-pulse/preview/";
const DATA = path.join(SITE_ROOT, "preview-data", "synthetic-v1");
const REAL = path.join(SITE_ROOT, "..", "docs/evidence/phase-1/final-refinement/aidlc-final/site-data");
const PREVIEW = { ADP_PREVIEW_DEPLOY: "1" };

let pv: BuildResult; // preview build
let official: BuildResult; // same data, no preview mode

beforeAll(async () => {
  pv = await build("preview", { data: DATA, base: BASE, env: PREVIEW });
  official = await build("preview-official", { data: DATA, base: BASE });
});

function tampered(name: string, edit: (dir: string) => void): string {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), `adp-prev-${name}-`));
  fs.cpSync(DATA, dir, { recursive: true });
  edit(dir);
  return dir;
}
const editJson = (file: string, fn: (o: any) => void) => {
  const o = JSON.parse(fs.readFileSync(file, "utf8"));
  fn(o);
  fs.writeFileSync(file, JSON.stringify(o, null, 2));
};
const firstDetail = (dir: string) => path.join(dir, "updates", fs.readdirSync(path.join(dir, "updates"))[0]);

describe("preview build output", () => {
  it("succeeds with the synthetic data set", () => {
    expect(pv.status, pv.log).toBe(0);
  });

  it("puts the banner, noindex and SYNTHETIC wording on every page, in EN and JA", () => {
    const files = htmlFiles(pv.out);
    expect(files.length).toBe(41); // 13 updates x 2 languages, 14 other pages, 404
    for (const f of files) {
      const html = fs.readFileSync(f, "utf8");
      expect(html, f).toContain('data-banner="pages-preview"');
      expect(html, f).toMatch(/<meta name="robots" content="noindex, nofollow, noarchive"/);
      expect(html, f).toContain("SYNTHETIC");
      if (f.includes(`${path.sep}ja${path.sep}`)) {
        expect(html, f).toContain("合成データ");
        expect(html, f).toContain("アクセス制御ではありません");
      } else if (!f.endsWith("404.html")) {
        expect(html, f).toContain("not official");
        expect(html, f).toContain("not access control");
      }
    }
  });

  it("keeps every internal link and asset inside the output under the base", () => {
    let checked = 0;
    for (const f of htmlFiles(pv.out)) {
      for (const r of refs(fs.readFileSync(f, "utf8"))) {
        const p = internalPath(r);
        if (p === null) continue;
        expect(p.startsWith(BASE), `${f}: ${r}`).toBe(true);
        expect(resolveFile(pv.out, BASE, p), `${f}: ${r}`).not.toBeNull();
        checked++;
      }
    }
    expect(checked).toBeGreaterThan(100);
  });

  it("references no root-absolute path in CSS or JS", () => {
    for (const f of walk(pv.out).filter((x) => /\.(css|js)$/.test(x))) {
      const text = fs.readFileSync(f, "utf8");
      for (const m of text.matchAll(/url\(\s*["']?(\/[^)"']*)/g)) expect(m[1].startsWith(BASE), `${f}: ${m[1]}`).toBe(true);
    }
  });

  it("writes a Disallow-all robots.txt and no sitemap", () => {
    const robots = read(pv.out, "robots.txt");
    expect(robots).toContain("User-agent: *");
    expect(robots).toContain("Disallow: /");
    expect(robots).toContain("not access control");
    expect(robots.toLowerCase()).not.toContain("sitemap");
    expect(walk(pv.out).filter((f) => /sitemap/i.test(path.basename(f)))).toEqual([]);
    for (const f of htmlFiles(pv.out)) expect(fs.readFileSync(f, "utf8").toLowerCase(), f).not.toContain("sitemap");
  });

  it("emits a 404 page with base-aware links", () => {
    const html = read(pv.out, "404.html");
    expect(html).toContain('data-page="not-found"');
    expect(html).toContain(`href="${BASE}"`);
    expect(html).toContain(`href="${BASE}ja/"`);
    expect(html).toContain(`href="${BASE}updates/"`);
  });

  it("keeps Giscus disabled", () => {
    for (const f of htmlFiles(pv.out)) expect(fs.readFileSync(f, "utf8"), f).not.toContain("giscus.app");
    const article = fs.readdirSync(path.join(pv.out, "updates")).find((n) => n !== "index.html")!;
    expect(read(pv.out, `updates/${article}/index.html`)).toContain('data-giscus="disabled"');
  });

  it("uses the base in the search form and the language switch", () => {
    const html = read(pv.out, "index.html");
    expect(html).toContain(`action="${BASE}updates/"`);
    expect(html).toMatch(new RegExp(`<a[^>]*href="${BASE}ja/"[^>]*data-lang-switch`));
    const ja = read(pv.out, "ja/index.html");
    expect(ja).toMatch(new RegExp(`<a[^>]*href="${BASE}"[^>]*data-lang-switch`));
  });

  it("renders the Latest Updates page with the whole synthetic list and both packages", () => {
    const html = read(pv.out, "updates/index.html");
    expect(html).toContain("aidlc-synthetic-0-3-2");
    expect(html).toContain("kiro-synthetic-0-1-0");
  });
});

describe("official build of the same data", () => {
  it("has no preview banner or robots.txt; data flagged as not published gets the plain noindex meta, never the preview-deploy one", () => {
    expect(official.status, official.log).toBe(0);
    expect(fs.existsSync(path.join(official.out, "robots.txt"))).toBe(false);
    for (const f of htmlFiles(official.out)) {
      const html = fs.readFileSync(f, "utf8");
      expect(html, f).not.toContain("pages-preview");
      if (f.endsWith("404.html")) expect(html).toContain('<meta name="robots" content="noindex"');
      else {
        // Independent review round 2: pages built from data that is not marked published ask crawlers not to index them (plain noindex).
        expect(html, f).toContain('<meta name="robots" content="noindex">');
        expect(html, f).not.toContain("noindex, nofollow");
      }
    }
  });
});

describe("preview refusals", () => {
  const refused = (r: BuildResult) => {
    expect(r.status).not.toBe(0);
    expect(r.log).toMatch(/Refusing to build/);
  };

  it("refuses with ADP_REQUIRE_PUBLISHED=1", async () => {
    refused(await build("preview-req", { data: DATA, base: BASE, requirePublished: true, env: PREVIEW }));
  });

  it("the Publication Gate still refuses the synthetic data without preview mode", async () => {
    const r = await build("preview-gate", { data: DATA, base: BASE, requirePublished: true });
    refused(r);
  });

  it("refuses real evidence data", async () => {
    refused(await build("preview-real", { data: REAL, base: BASE, env: PREVIEW }));
  });

  it("refuses when ADP_SITE_DATA is unset", async () => {
    refused(await build("preview-default", { base: BASE, env: PREVIEW }));
  });

  it("refuses a record that is no longer synthetic", async () => {
    const dir = tampered("syn", (d) => editJson(firstDetail(d), (o) => (o.record.synthetic = false)));
    refused(await build("preview-t1", { data: dir, base: BASE, env: PREVIEW }));
  });

  it("refuses a human_review marker on an item", async () => {
    const dir = tampered("hr", (d) =>
      editJson(path.join(d, "index.json"), (o) => (o.items[0].human_review = { decision: "APPROVED", reviewed_by: "x", reviewed_at: "2030-01-01" })));
    refused(await build("preview-t2", { data: dir, base: BASE, env: PREVIEW }));
  });

  it("refuses a PUBLISHED review_status", async () => {
    const dir = tampered("pub", (d) => editJson(path.join(d, "index.json"), (o) => (o.items[0].review_status = "PUBLISHED")));
    refused(await build("preview-t3", { data: dir, base: BASE, env: PREVIEW }));
  });

  it("refuses a real source host", async () => {
    const dir = tampered("host", (d) => editJson(path.join(d, "index.json"), (o) => (o.items[0].source_url = "https://github.com/example/real")));
    refused(await build("preview-t4", { data: dir, base: BASE, env: PREVIEW }));
  });

  it("refuses a REAL index origin", async () => {
    const dir = tampered("origin", (d) => editJson(path.join(d, "index.json"), (o) => (o.data_origin = "REAL")));
    refused(await build("preview-t5", { data: dir, base: BASE, env: PREVIEW }));
  });

  it("refuses the sample fixtures (not marked as the preview data set)", async () => {
    const r = await build("preview-fixture", { data: path.join(FIXTURES, "many"), base: BASE, env: PREVIEW });
    refused(r);
  });
});
