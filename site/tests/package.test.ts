import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { FIXTURES, SITE_ROOT, build, htmlFiles, read, walk, type BuildResult } from "./helpers";
import { loadRegistry } from "../src/lib/packages";
import { loadSiteData } from "../src/lib/load";
import { lineupColumns, sourceDisplayName } from "../src/lib/display";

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
beforeAll(async () => {
  ag = await build("pkg-ag", { data: AGENTIC, base: "/" });
  many = await build("pkg-many", { data: path.join(FIXTURES, "many"), base: BASE });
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
  zeta = await build("pkg-zeta", { data: dir, base: BASE });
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
  it("shows divisions and coverage exactly as each package definition and the loaded data say", () => {
    const registry = loadRegistry([], path.resolve(SITE_ROOT, ".."));
    const loaded = loadSiteData(AGENTIC);
    expect(registry.length).toBeGreaterThan(0);
    for (const p of registry) {
      const html = read(ag.out, `packages/${p.id}/index.html`);
      const hasDivisions = (p.divisions?.length ?? 0) > 0;
      expect(html.includes('data-section="lineup"'), `${p.id} lineup`).toBe(hasDivisions);
      for (const x of p.divisions ?? []) expect(html).toContain(`data-division="${x.key}" data-verified="${x.verifiedInPhase1}"`);
      expect(html).toContain(`data-coverage="${p.wholeProductCoverage}"`);
      expect(html.includes("does not cover the whole product"), `${p.id} whole product note`).toBe(!p.wholeProductCoverage);
      const count = loaded.items.filter((i) => i.package === p.id).length;
      expect(html.includes("data-empty-package"), `${p.id} empty state`).toBe(count === 0);
      expect(html.includes('data-section="sources"'), `${p.id} sources`).toBe(p.sources.length > 0);
      const versions = loaded.items.filter((i) => i.package === p.id && i.version).length;
      expect(html.includes('data-section="timeline"'), `${p.id} timeline`).toBe(versions >= 2);
    }
  });
  it("never has an empty card on any package page", () => {
    for (const b of [ag, many]) for (const f of htmlFiles(b.out).filter((f) => f.includes(`${path.sep}packages${path.sep}`))) expect(emptyCards(fs.readFileSync(f, "utf8")), f).toEqual([]);
  });
  it("labels every source from its permission fields without claiming more", () => {
    const registry = loadRegistry([], path.resolve(SITE_ROOT, ".."));
    const html = registry.map((p) => read(ag.out, `packages/${p.id}/index.html`)).join("\n");
    const states = new Set(registry.flatMap((p) => p.sources.map((s) => s.enabled)));
    expect(states.size).toBeGreaterThan(0);
    for (const s of states) expect(html).toContain(`data-source-state="${s}"`);
    if (states.has("ENABLED")) expect(html).toContain("This does not mean data was collected.");
  });
});

describe("package detail structure (derived from the package definitions)", () => {
  const registry = loadRegistry([], path.resolve(SITE_ROOT, ".."));
  const withDivisions = registry.filter((p) => (p.divisions?.length ?? 0) > 0);
  const withoutDivisions = registry.filter((p) => (p.divisions?.length ?? 0) === 0 && p.sources.length > 0);

  it("renders a Product Lineup tile per defined division, in a grid sized from the count, only for packages that define divisions", () => {
    expect(withDivisions.length).toBeGreaterThan(0);
    for (const p of withDivisions) {
      const html = read(ag.out, `packages/${p.id}/index.html`);
      const tiles = [...html.matchAll(/data-division="([^"]+)"/g)].map((m) => m[1]);
      expect(tiles).toEqual(p.divisions!.map((x) => x.key));
      expect(html).toContain(`--lineup-cols: ${lineupColumns(p.divisions!.length)}`);
    }
    for (const p of registry.filter((x) => !x.divisions?.length)) expect(read(ag.out, `packages/${p.id}/index.html`)).not.toContain('data-section="lineup"');
  });
  it("lists every source of the package in a compact row with a human name and the raw id only inside the details", () => {
    for (const p of [...withDivisions, ...withoutDivisions]) {
      for (const lang of ["", "ja/"]) {
        const html = read(ag.out, `${lang}packages/${p.id}/index.html`);
        const rows = [...html.matchAll(/<li data-source="([^"]+)" data-source-state="([^"]+)"/g)].map((m) => [m[1], m[2]]);
        expect(rows).toEqual(p.sources.map((s) => [s.id, s.enabled]));
        for (const s of p.sources) {
          const summary = new RegExp(`data-source="${s.id}"[\\s\\S]*?</summary>`).exec(html)![0];
          expect(summary).toContain(sourceDisplayName(s.id, p.id, lang ? "ja" : "en"));
          expect(summary).not.toContain(`>${s.id}<`);
          expect(summary).not.toMatch(/mono/);
        }
      }
    }
  });
  it("never presents a granted permission as a collected source", () => {
    for (const p of [...withDivisions, ...withoutDivisions]) {
      const html = read(ag.out, `packages/${p.id}/index.html`);
      // Collection status comes from the published data, never from the permission (r3 EN 4).
      expect(html).toMatch(/data-collection="(published|none)"/);
      expect(html).not.toContain('data-collection="unconfirmed"');
      expect(html).not.toContain("Collection not confirmed");
      expect(html).toContain("This does not mean data was collected.");
      expect(html).not.toMatch(/Collected|Collection succeeded/);
    }
  });
  it("calls the section Source coverage in English and Japanese, keeping the section hook", () => {
    for (const p of registry) {
      expect(read(ag.out, `packages/${p.id}/index.html`)).toMatch(/<h2[^>]*>[^<]*<svg[\s\S]*?<\/svg>Source coverage<\/h2>/);
      expect(read(ag.out, `ja/packages/${p.id}/index.html`)).toContain("情報源の対象範囲");
    }
    expect(read(ag.out, "packages/kiro/index.html")).not.toMatch(/>Completeness</);
  });
  it("shows no development-stage text as the introduction", () => {
    for (const p of registry) {
      const html = read(ag.out, `packages/${p.id}/index.html`);
      const lead = /data-description>([^<]*)</.exec(html)![1];
      expect(lead).not.toMatch(/foundation|phase|only in this/i);
      expect(lead).not.toBe(p.product);
    }
  });
});

describe("real package definitions (pinned, so a regression in the shipped data shows even if the page logic changes)", () => {
  it("Kiro has a lineup with unverified divisions and states that it does not cover the whole product", () => {
    const kiro = read(ag.out, "packages/kiro/index.html");
    expect(kiro).toContain('data-section="lineup"');
    expect(kiro).toContain('data-verified="false"');
    expect(kiro).toContain('data-coverage="false"');
    expect(kiro).toContain("does not cover the whole product");
  });
  it("AIDLC has no lineup section", () => {
    expect(read(ag.out, "packages/aidlc/index.html")).not.toContain('data-section="lineup"');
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
