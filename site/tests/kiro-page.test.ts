import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { FIXTURES, SITE_ROOT, build, htmlFiles, read, walk, type BuildResult } from "./helpers";
import { KIRO_NOT_COMPLETE_SENTENCE, kiroSyntheticProblems, kiroViewProblems, loadKiroView } from "../src/lib/product-view";

const BASE = "/agentic-dev-pulse/";
const DATA = path.join(FIXTURES, "many"); // AI-DLC fixture data; the Kiro view is supplied separately
const PREVIEW_DATA = path.join(SITE_ROOT, "preview-data", "synthetic-v1"); // a SYNTHETIC view is only accepted in a preview build
const VIEW_FILE = path.join(FIXTURES, "kiro-synthetic", "view.json");
const view = (): any => JSON.parse(fs.readFileSync(VIEW_FILE, "utf8"));
const PREVIEW = { ADP_PREVIEW_DEPLOY: "1" };

function writeView(name: string, edit: (v: any) => void): string {
  const v = view();
  edit(v);
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), `adp-kiro-${name}-`)), "view.json");
  fs.writeFileSync(file, JSON.stringify(v));
  return file;
}

describe("kiro view validation", () => {
  it("accepts the synthetic fixture", () => expect(kiroViewProblems(view())).toEqual([]));
  it("fails a page with items but no declared scope statement", () => {
    const v = view();
    v.scope = null;
    expect(kiroViewProblems(v)).toContain("KIRO_SCOPE_STATEMENT_MISSING");
  });
  it("fails when the not-complete sentence is missing or changed", () => {
    const v = view();
    v.scope.sentence = "";
    expect(kiroViewProblems(v)).toContain("KIRO_SCOPE_SENTENCE_MISSING");
    expect(view().scope.sentence).toBe(KIRO_NOT_COMPLETE_SENTENCE);
  });
  it("fails when the approved scope is empty or an item is outside it", () => {
    const a = view();
    a.scope.approved_scope = [];
    expect(kiroViewProblems(a)).toContain("KIRO_SCOPE_APPROVED_SCOPE_EMPTY");
    const b = view();
    b.items[0].division = "cli";
    expect(kiroViewProblems(b).some((p) => p.startsWith("KIRO_ITEM_OUTSIDE_APPROVED_SCOPE"))).toBe(true);
  });
  it("fails when a declared unsupported item is shown as covered", () => {
    const v = view();
    v.products.find((p: any) => p.id === "ide").status = "COVERED";
    expect(kiroViewProblems(v)).toContain("KIRO_DECLARED_UNSUPPORTED_SHOWN_COVERED:ide");
  });
  it("fails a SOURCE_FACT without an anchor, an unknown anchor, and a non-https source", () => {
    const v = view();
    const fact = v.items[0].statements.find((s: any) => s.type === "SOURCE_FACT");
    fact.anchor_ids = [];
    expect(kiroViewProblems(v).some((p) => p.startsWith("KIRO_SOURCE_FACT_WITHOUT_ANCHOR"))).toBe(true);
    const w = view();
    w.items[0].statements.find((s: any) => s.type === "SOURCE_FACT").anchor_ids = ["nope"];
    expect(kiroViewProblems(w).some((p) => p.startsWith("KIRO_STATEMENT_UNKNOWN_ANCHOR"))).toBe(true);
    const x = view();
    x.items[0].source.url = "javascript:alert(1)";
    expect(kiroViewProblems(x).some((p) => p.startsWith("KIRO_ITEM_SOURCE_ATTRIBUTION"))).toBe(true);
  });
  it("fails a missing Japanese text and whole_product_coverage true", () => {
    const v = view();
    v.items[0].title.ja = "";
    expect(kiroViewProblems(v).some((p) => p.startsWith("KIRO_ITEM_MALFORMED"))).toBe(true);
    const w = view();
    w.whole_product_coverage = true;
    expect(kiroViewProblems(w)).toContain("KIRO_VIEW_WHOLE_PRODUCT_COVERAGE_NOT_FALSE");
  });
  it("rejects malformed rendered fields", () => {
    const code = (edit: (v: any) => void, prefix: string) => { const v = view(); edit(v); expect(kiroViewProblems(v).some((p) => p.startsWith(prefix)), prefix).toBe(true); };
    code((v) => { delete v.items[0].availability; }, "KIRO_ITEM_AVAILABILITY");
    code((v) => { v.items[0].availability = "BETA"; }, "KIRO_ITEM_AVAILABILITY");
    code((v) => { delete v.items[0].published_date; }, "KIRO_ITEM_PUBLISHED_DATE");
    code((v) => { v.items[0].published_date = "yesterday"; }, "KIRO_ITEM_PUBLISHED_DATE");
    code((v) => { v.scope.approved_scope[0].window.from = "x"; }, "KIRO_SCOPE_APPROVED_SCOPE_MALFORMED");
    code((v) => { v.scope.declared_unsupported[0].review_date = ""; }, "KIRO_SCOPE_UNSUPPORTED_MALFORMED");
    code((v) => { v.scope.declared_at = "soon"; }, "KIRO_SCOPE_STATEMENT_MALFORMED");
    code((v) => { v.items[0].update_id = "a b#c"; }, "KIRO_ITEM_UPDATE_ID_CHARSET");
    code((v) => { v.items[0].anchors[1].anchor_id = v.items[0].anchors[0].anchor_id; }, "KIRO_ITEM_ANCHOR_DUPLICATE");
    code((v) => { delete v.items[0].statements[0].id; }, "KIRO_STATEMENT_MALFORMED");
    code((v) => { v.items[0].statements[1].id = v.items[0].statements[0].id; }, "KIRO_STATEMENT_DUPLICATE_ID");
  });
  it("positive evidence of synthetic origin: accepts the fixture, rejects real hosts and publication markers", () => {
    expect(kiroSyntheticProblems(view())).toEqual([]);
    const a = view();
    a.items[0].source.url = "https://kiro.dev/changelog/1";
    expect(kiroSyntheticProblems(a)).toContain("KIRO_SYNTHETIC_SOURCE_HOST_NOT_SYNTHETIC:syn-kiro-0001");
    const b = view();
    b.items[0].source.url = "https://example.invalid.evil.example/x";
    expect(kiroSyntheticProblems(b).length).toBeGreaterThan(0);
    const c = view();
    c.items[1].human_review = { reviewer: "x" };
    c.review_status = "PUBLISHED";
    expect(kiroSyntheticProblems(c)).toEqual(expect.arrayContaining(["KIRO_SYNTHETIC_PUBLICATION_MARKER:review_status", "KIRO_SYNTHETIC_PUBLICATION_MARKER:syn-kiro-0002:human_review"]));
  });
  it("publication markers are matched case-insensitively and at any depth (review v2 Minor)", () => {
    const a = view();
    a.Published = true;
    a.items[0].source.Review_Status = "OK";
    a.items[1].provenance = { deep: [{ Approved_By: "x" }] };
    expect(kiroSyntheticProblems(a)).toEqual(expect.arrayContaining([
      "KIRO_SYNTHETIC_PUBLICATION_MARKER:Published",
      "KIRO_SYNTHETIC_PUBLICATION_MARKER:syn-kiro-0001:source.Review_Status",
      "KIRO_SYNTHETIC_PUBLICATION_MARKER:syn-kiro-0002:provenance.deep[0].Approved_By",
    ]));
  });
  it("refuses a symlink that points into a forbidden directory (review v2 Minor)", () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "adp-kiro-link-"));
    const target = path.join(SITE_ROOT, "..", "data", "site-data");
    if (!fs.existsSync(target)) return;
    const link = path.join(dir, "view.json");
    fs.symlinkSync(path.join(target, "index.json"), link);
    expect(loadKiroView(link)).toEqual({ state: "error", problems: ["KIRO_VIEW_UNDER_PRODUCTION_DATA"] });
  });
  it("a real-content view mislabelled SYNTHETIC is refused even in a preview build", () => {
    const keep = process.env.ADP_PREVIEW_DEPLOY;
    process.env.ADP_PREVIEW_DEPLOY = "1";
    try {
      expect(loadKiroView(VIEW_FILE).state).toBe("ready");
      const f = writeView("mislabel", (v) => { v.items[0].source.url = "https://kiro.dev/changelog/real"; });
      const r = loadKiroView(f);
      expect(r.state).toBe("error");
      expect(r.state === "error" && r.problems).toContain("KIRO_SYNTHETIC_SOURCE_HOST_NOT_SYNTHETIC:syn-kiro-0001");
      const g = writeView("marker", (v) => { v.items[0].review_status = "APPROVED"; });
      expect(loadKiroView(g).state).toBe("error");
    } finally {
      if (keep === undefined) delete process.env.ADP_PREVIEW_DEPLOY; else process.env.ADP_PREVIEW_DEPLOY = keep;
    }
  });
  it("a synthetic view is refused in an official build (no allow flag exists)", () => {
    const keep = process.env.ADP_PREVIEW_DEPLOY;
    delete process.env.ADP_PREVIEW_DEPLOY;
    process.env.ADP_KIRO_ALLOW_SYNTHETIC = "1";
    try {
      expect(loadKiroView(VIEW_FILE)).toEqual({ state: "error", problems: ["KIRO_SYNTHETIC_VIEW_IN_OFFICIAL_BUILD"] });
    } finally {
      delete process.env.ADP_KIRO_ALLOW_SYNTHETIC;
      if (keep !== undefined) process.env.ADP_PREVIEW_DEPLOY = keep;
    }
  });
  it("refuses a view file under docs/evidence, data/updates or data/site-data", () => {
    for (const rel of ["data/site-data/v.json", "data/updates/v.json", "docs/evidence/phase-2/wp7/v.json"]) {
      expect(loadKiroView(path.resolve(FIXTURES, "../../../../", rel)), rel).toEqual({ state: "error", problems: ["KIRO_VIEW_UNDER_PRODUCTION_DATA"] });
    }
  });
  it("is absent without ADP_KIRO_VIEW and refuses a view under data/site-data", () => {
    expect(loadKiroView(undefined).state).toBe("absent");
    const r = loadKiroView(path.resolve(FIXTURES, "../../../../data/site-data/kiro-view.json"));
    expect(r).toEqual({ state: "error", problems: ["KIRO_VIEW_UNDER_PRODUCTION_DATA"] });
  });
});

let none: BuildResult; // AI-DLC data only
let nonePreview: BuildResult; // preview data, no Kiro view (reference for the preview-mode builds)
let ready: BuildResult;
let noScope: BuildResult;
let empty: BuildResult;
let official: BuildResult; // synthetic view in a non-preview build
let mislabelled: BuildResult; // real-looking content labelled SYNTHETIC, preview build

beforeAll(async () => {
  none = await build("kiro-none", { data: DATA, base: BASE });
  nonePreview = await build("kiro-none-preview", { data: PREVIEW_DATA, base: BASE, env: PREVIEW });
  ready = await build("kiro-ready", { data: PREVIEW_DATA, base: BASE, env: { ...PREVIEW, ADP_KIRO_VIEW: VIEW_FILE } });
  noScope = await build("kiro-noscope", { data: PREVIEW_DATA, base: BASE, env: { ...PREVIEW, ADP_KIRO_VIEW: writeView("noscope", (v) => { v.scope = null; }) } });
  empty = await build("kiro-empty", { data: PREVIEW_DATA, base: BASE, env: { ...PREVIEW, ADP_KIRO_VIEW: writeView("empty", (v) => { v.items = []; v.scope = null; }) } });
  official = await build("kiro-official", { data: DATA, base: BASE, env: { ADP_KIRO_VIEW: VIEW_FILE } });
  mislabelled = await build("kiro-mislabel", { data: PREVIEW_DATA, base: BASE, env: { ...PREVIEW, ADP_KIRO_VIEW: writeView("mislabel", (v) => { v.items[0].source.url = "https://kiro.dev/changelog/real"; }) } });
});

describe("kiro page build", () => {
  it("builds of publishable views succeed", () => {
    for (const r of [none, nonePreview, ready, empty]) expect(r.status, r.log).toBe(0);
  });
  it("an invalid, mislabelled or official-build synthetic view fails the build (non-zero) and publishes no Kiro page", () => {
    const cases: [BuildResult, string][] = [
      [noScope, "KIRO_SCOPE_STATEMENT_MISSING"],
      [official, "KIRO_SYNTHETIC_VIEW_IN_OFFICIAL_BUILD"],
      [mislabelled, "KIRO_SYNTHETIC_SOURCE_HOST_NOT_SYNTHETIC"],
    ];
    for (const [r, code] of cases) {
      expect(r.status, code).not.toBe(0);
      expect(r.log).toContain(code);
      expect(fs.existsSync(path.join(r.out, "kiro", "index.html")), code).toBe(false);
    }
  });
  it("is not built at all when no Kiro view exists (nothing published)", () => {
    expect(fs.existsSync(path.join(none.out, "kiro"))).toBe(false);
    expect(fs.existsSync(path.join(none.out, "ja", "kiro"))).toBe(false);
  });
  it("shows scope, coverage, unsupported products, attribution and the fact/insight split (English)", () => {
    const h = read(ready.out, "kiro/index.html");
    expect(h).toContain('<html lang="en"');
    expect(h).toContain('data-pv="scope"');
    expect(h).toContain(KIRO_NOT_COMPLETE_SENTENCE);
    expect(h).toContain('data-whole-product-coverage="false"');
    expect(h).toMatch(/data-product="ide" data-status="UNSUPPORTED_DECLARED"/);
    expect(h).toMatch(/data-product="crew" data-status="COVERED"/);
    expect(h).toContain('data-scope-unsupported="ide"');
    expect(h).toContain('data-pv="sample"');
    expect(h).toContain('href="https://example.invalid/kiro/syn-kiro-0001"');
    expect(h).toContain('data-pv="facts"');
    expect(h).toContain('data-pv="insight"');
    expect(h).toContain('data-type="SOURCE_FACT"');
    expect(h).toContain('data-type="ORIGINAL_INSIGHT"');
    expect(h).toContain('class="pv-filter"');
    expect(h).toContain("noindex");
    expect(h).not.toContain('data-pv="error"');
    // every insight sits in the insight section, never among the facts
    const facts = h.split('data-pv="facts"')[1].split("</section>")[0];
    expect(facts).not.toContain("ORIGINAL_INSIGHT");
  });
  it("renders Japanese with the same structure", () => {
    const h = read(ready.out, "ja/kiro/index.html");
    expect(h).toContain('<html lang="ja"');
    expect(h).toContain("この一覧は Kiro の変更の完全な記録ではありません。");
    expect(h).toContain("合成データ：Crew 更新その一");
    expect(h).toContain('data-pv="insight"');
    expect(h).not.toContain("Synthetic crew update one");
  });
  it("with nothing to publish says so and does not imply collection", () => {
    const h = read(empty.out, "kiro/index.html");
    expect(h).toContain('data-pv="empty"');
    expect(h).toContain("Nothing has been published for Kiro");
    expect(h).not.toMatch(/<article[^>]*data-pv-item/);
    expect(h).not.toContain('data-pv="coverage"');
    expect(h).not.toContain('data-status="COVERED"');
    expect(read(empty.out, "ja/kiro/index.html")).toContain("Kiro について公開された情報はありません");
  });
  it("leaves every AI-DLC page byte-identical (URLs, navigation, analytics)", () => {
    const rel = (o: string) => walk(o).map((f) => path.relative(o, f)).filter((f) => !/^(ja\/)?kiro[\\/]/.test(f)).sort();
    const base = rel(nonePreview.out);
    for (const r of [ready, empty]) {
      expect(rel(r.out)).toEqual(base);
      for (const f of base) expect(fs.readFileSync(path.join(r.out, f)).equals(fs.readFileSync(path.join(nonePreview.out, f))), f).toBe(true);
    }
    expect(htmlFiles(nonePreview.out).length).toBeGreaterThan(0);
  });
});
