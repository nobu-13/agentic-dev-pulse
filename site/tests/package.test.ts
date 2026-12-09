import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { FIXTURES, SITE_ROOT, build, htmlFiles, read, walk, type BuildResult } from "./helpers";

const AGENTIC = path.resolve(SITE_ROOT, "../docs/evidence/phase-1/functional/aidlc-agentic/site-data");
const BASE = "/agentic-dev-pulse/";

/** Text of every <section class="card ..."> must be non-empty. */
function emptyCards(html: string): string[] {
  const bad: string[] = [];
  for (const m of html.matchAll(/<section class="card[^"]*"[^>]*>([\s\S]*?)<\/section>/g)) {
    if (m[1].replace(/<[^>]*>/g, "").trim() === "") bad.push(m[0].slice(0, 80));
  }
  return bad;
}

let ag: BuildResult, zeta: BuildResult, many: BuildResult;
beforeAll(() => {
  ag = build("pkg-ag", { data: AGENTIC, base: "/" });
  many = build("pkg-many", { data: path.join(FIXTURES, "many"), base: BASE });
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "adp-zeta2-"));
  fs.cpSync(path.join(FIXTURES, "many"), dir, { recursive: true });
  const idx = JSON.parse(fs.readFileSync(path.join(dir, "index.json"), "utf8"));
  for (const t of idx.items.filter((i: any) => i.package === "kiro")) {
    t.package = "zeta";
    const f = path.join(dir, "updates", `${t.update_id}.json`);
    const d = JSON.parse(fs.readFileSync(f, "utf8"));
    d.record.package = "zeta";
    fs.writeFileSync(f, JSON.stringify(d));
  }
  fs.writeFileSync(path.join(dir, "index.json"), JSON.stringify(idx));
  zeta = build("pkg-zeta", { data: dir, base: BASE });
});

describe("package extensibility", () => {
  it("builds a Package Detail for a package without a definition, with no optional components and no empty card", () => {
    expect(zeta.status, zeta.log).toBe(0);
    for (const lang of ["", "ja/"]) {
      const html = read(zeta.out, `${lang}packages/zeta/index.html`);
      expect(html).toContain('data-package-page="zeta"');
      expect(html).not.toContain('data-section="lineup"');
      expect(html).not.toContain('data-section="completeness"');
      expect(html).not.toContain('data-section="sources"');
      expect(emptyCards(html)).toEqual([]);
    }
    expect(read(zeta.out, "index.html")).toContain('data-package="zeta"');
  });
  it("shows divisions and completeness for a package that defines them, and not for one that does not", () => {
    const kiro = read(ag.out, "packages/kiro/index.html");
    expect(kiro).toContain('data-section="lineup"');
    expect(kiro).toContain('data-verified="false"');
    expect(kiro).toContain('data-coverage="false"');
    expect(kiro).toContain("does not cover the whole product");
    expect(kiro).toContain("data-empty-package");
    const aidlc = read(ag.out, "packages/aidlc/index.html");
    expect(aidlc).not.toContain('data-section="lineup"');
    expect(aidlc).toContain('data-section="sources"');
    expect(aidlc).toContain('data-section="timeline"');
  });
  it("never has an empty card on any package page", () => {
    for (const b of [ag, many]) for (const f of htmlFiles(b.out).filter((f) => f.includes(`${path.sep}packages${path.sep}`))) expect(emptyCards(fs.readFileSync(f, "utf8")), f).toEqual([]);
  });
  it("labels sources from permission fields without claiming more", () => {
    const html = read(ag.out, "packages/aidlc/index.html");
    expect(html).toMatch(/data-source-state="ENABLED"/);
    expect(html).toContain("This does not mean data was collected.");
    expect(html).toMatch(/Not available/);
  });
});

describe("no package-name branching", () => {
  it("has no literal 'kiro' or 'aidlc' in site/src code (allowlist: community.ts, display-names.ts, the default data path)", () => {
    const src = path.join(SITE_ROOT, "src");
    const hits: string[] = [];
    for (const f of walk(src)) {
      if (!/\.(astro|ts|css)$/.test(f) || f.endsWith(path.join("config", "community.ts")) || f.endsWith(path.join("config", "display-names.ts"))) continue;
      fs.readFileSync(f, "utf8").split("\n").forEach((line, n) => {
        if (/\b(kiro|aidlc)\b|["'`](kiro|aidlc)/.test(line) && !line.includes("DEFAULT_SITE_DATA") && !/^\s*(\/\/|\*|\/\*)/.test(line)) hits.push(`${path.relative(src, f)}:${n + 1}`);
      });
    }
    expect(hits).toEqual([]);
  });
});
