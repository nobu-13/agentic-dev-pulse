import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { FIXTURES, build, htmlFiles, read, walk, type BuildResult } from "./helpers";
import { KIRO_NOT_COMPLETE_SENTENCE, kiroViewProblems, loadKiroView } from "../src/lib/product-view";

const BASE = "/agentic-dev-pulse/";
const DATA = path.join(FIXTURES, "many"); // AI-DLC fixture data; the Kiro view is supplied separately
const VIEW_FILE = path.join(FIXTURES, "kiro-synthetic", "view.json");
const view = (): any => JSON.parse(fs.readFileSync(VIEW_FILE, "utf8"));
const ALLOW = { ADP_KIRO_ALLOW_SYNTHETIC: "1" };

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
  it("is absent without ADP_KIRO_VIEW and refuses a view under data/site-data", () => {
    expect(loadKiroView(undefined).state).toBe("absent");
    const r = loadKiroView(path.resolve(FIXTURES, "../../../../data/site-data/kiro-view.json"));
    expect(r).toEqual({ state: "error", problems: ["KIRO_VIEW_UNDER_PRODUCTION_DATA"] });
  });
});

let none: BuildResult; // AI-DLC data only
let ready: BuildResult;
let noScope: BuildResult;
let empty: BuildResult;
let official: BuildResult; // synthetic view without the allow flag

beforeAll(() => {
  none = build("kiro-none", { data: DATA, base: BASE });
  ready = build("kiro-ready", { data: DATA, base: BASE, env: { ...ALLOW, ADP_KIRO_VIEW: VIEW_FILE } });
  noScope = build("kiro-noscope", { data: DATA, base: BASE, env: { ...ALLOW, ADP_KIRO_VIEW: writeView("noscope", (v) => { v.scope = null; }) } });
  empty = build("kiro-empty", { data: DATA, base: BASE, env: { ...ALLOW, ADP_KIRO_VIEW: writeView("empty", (v) => { v.items = []; v.scope = null; }) } });
  official = build("kiro-official", { data: DATA, base: BASE, env: { ADP_KIRO_VIEW: VIEW_FILE } });
});

describe("kiro page build", () => {
  it("builds are successful", () => {
    for (const r of [none, ready, noScope, empty, official]) expect(r.status, r.log).toBe(0);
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
  it("without a declared-scope statement the page fails closed: error state, no items", () => {
    for (const rel of ["kiro/index.html", "ja/kiro/index.html"]) {
      const h = read(noScope.out, rel);
      expect(h).toContain('data-pv="error"');
      expect(h).toContain("KIRO_SCOPE_STATEMENT_MISSING");
      expect(h).not.toMatch(/<article[^>]*data-pv-item/);
      expect(h).not.toContain('class="pv-filter"');
    }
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
  it("a synthetic view in an official build is an error state", () => {
    const h = read(official.out, "kiro/index.html");
    expect(h).toContain("KIRO_SYNTHETIC_VIEW_IN_OFFICIAL_BUILD");
    expect(h).not.toMatch(/<article[^>]*data-pv-item/);
  });
  it("leaves every AI-DLC page byte-identical (URLs, navigation, analytics)", () => {
    const rel = (o: string) => walk(o).map((f) => path.relative(o, f)).filter((f) => !/^(ja\/)?kiro[\\/]/.test(f)).sort();
    const base = rel(none.out);
    for (const r of [ready, noScope, empty]) {
      expect(rel(r.out)).toEqual(base);
      for (const f of base) expect(fs.readFileSync(path.join(r.out, f)).equals(fs.readFileSync(path.join(none.out, f))), f).toBe(true);
    }
    expect(htmlFiles(none.out).length).toBeGreaterThan(0);
  });
});
