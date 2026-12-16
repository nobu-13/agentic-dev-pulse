import { beforeAll, describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { agenticSections, analysisState, awsImpactStated, modelName, relatedItems } from "../src/lib/analysis";
import { filterItems } from "../src/lib/filters";
import { loadSiteData } from "../src/lib/load";
import { validateDetail } from "../src/lib/validate";
import { SITE_ROOT, build, htmlFiles, read, type BuildResult } from "./helpers";

// FEAT-004 real agentic preview data (not published). The directory is read only.
const PREVIEW = path.resolve(SITE_ROOT, "../docs/evidence/phase-1/functional/aidlc-agentic/site-data");
const ID = "aidlc-release-v2.11.5";
const readJson = (p: string) => JSON.parse(fs.readFileSync(p, "utf8"));

let out: BuildResult;
beforeAll(async () => {
  out = await build("agentic", { data: PREVIEW, base: "/" });
});

describe("agentic reader", () => {
  const data = loadSiteData(PREVIEW, { strict: true });
  const detail = data.details.get(ID)!;
  it("loads the preview records without warnings", () => {
    expect(data.warnings).toEqual([]);
    expect(data.items).toHaveLength(2);
  });
  it("derives ANALYZED, model UNKNOWN and an unstated AWS impact", () => {
    expect(analysisState(detail)).toBe("ANALYZED");
    expect(modelName(detail)).toBe("UNKNOWN");
    expect(awsImpactStated(detail)).toBe(false);
    expect(data.items.every((i) => i.state === "ANALYZED")).toBe(true);
  });
  it("orders sections by schema and resolves claims", () => {
    const secs = agenticSections(detail);
    expect(secs.map((s) => s.field)[0]).toBe("specific_changes");
    expect(secs.find((s) => s.field === "aws_developer_impact")!.claims[0].kind).toBe("UNKNOWN");
  });
  it("relates items of the same package", () => {
    expect(relatedItems(data.items, ID).map((i) => i.update_id)).toEqual(["aidlc-release-v2.11.4"]);
    expect(relatedItems(data.items, "missing")).toEqual([]);
  });
  it("filters by analysis state", () => {
    const m = data.items.map((i) => ({ package: i.package, categories: [], state: i.state }));
    expect(filterItems(m, { package: "", category: "", state: "TEMPLATE" })).toHaveLength(0);
    expect(filterItems(m, { package: "", category: "", state: "ANALYZED" })).toHaveLength(2);
  });
  it("treats template data as TEMPLATE with no sections", () => {
    const tpl = loadSiteData(path.resolve(SITE_ROOT, "../docs/evidence/phase-1/m3/aidlc-real-run/site-data"));
    for (const d of tpl.details.values()) {
      expect(analysisState(d)).toBe("TEMPLATE");
      expect(agenticSections(d)).toEqual([]);
    }
  });
});

describe("agentic validation", () => {
  const item = readJson(path.join(PREVIEW, "index.json")).items.find((i: any) => i.update_id === ID);
  const raw = () => readJson(path.join(PREVIEW, "updates", ID + ".json"));
  it("accepts the real record", () => expect(validateDetail(raw(), item)).toEqual([]));
  it("rejects a section that names a missing claim", () => {
    const d = raw();
    d.labels.analysis.sections.use_cases.push("nope-9");
    expect(validateDetail(d, item).join()).toMatch(/unknown claim "nope-9"/);
  });
  it("rejects an unknown section field and a bad state", () => {
    const d = raw();
    d.labels.analysis.sections.bogus = [];
    d.labels.analysis_state = "MAYBE";
    const e = validateDetail(d, item).join();
    expect(e).toMatch(/bogus: unknown field/);
    expect(e).toMatch(/analysis_state: invalid/);
  });
  it("keeps older records without analysis_state valid", () => {
    const d = raw();
    delete d.labels.analysis_state;
    expect(validateDetail(d, item)).toEqual([]);
  });
});

describe("agentic pages", () => {
  it("builds 9 pages per language: overview, updates list, 3 static, 2 articles, 2 packages", () => {
    expect(out.status).toBe(0);
    expect(htmlFiles(out.out).length).toBe(19);
  });
  it("detail page separates FACT, INFERENCE and UNKNOWN by text label", () => {
    const html = read(out.out, `updates/${ID}/index.html`);
    for (const k of ["FACT", "INFERENCE", "UNKNOWN"]) {
      expect(html).toContain(`data-kind="${k}"`);
      expect(html).toContain(`kind kind-${k.toLowerCase()}`);
    }
    expect(html).toContain('data-section="aws_developer_impact"');
    expect(html).toContain("do not mention AWS");
  });
  it("shows the AI label, model UNKNOWN and not-human-verified notice", () => {
    const html = read(out.out, `updates/${ID}/index.html`);
    expect(html).toContain("AI generated analysis");
    expect(html).toContain("Not named in the record");
    expect(html).toContain("data-not-verified");
    // The preview record is REVIEW_REQUIRED: the page must not claim a person approved it (independent review round 1, C-02).
    expect(html).toContain("has not yet approved this revision");
    expect(html).not.toContain("That approval is not a check of each fact");
    expect(html).toContain('data-state="ANALYZED"');
    expect(html).toContain("data-official-source");
    expect(html).not.toMatch(/human[- ]approved|reviewed by/i);
  });
  it("renders Japanese labels and Japanese claim text", () => {
    const ja = read(out.out, `ja/updates/${ID}/index.html`);
    expect(ja).toContain("AI 分析済み");
    expect(ja).toContain("事実(FACT)");
    expect(ja).toContain("AWS 開発者への影響");
    expect(ja).toContain("人間による公開承認をまだ受けていません");
    expect(ja).not.toContain("公開を承認しましたが");
  });
  it("list page shows state badge, AWS unknown badge, state filter and related link", () => {
    const home = read(out.out, "updates/index.html");
    expect(home).toContain('data-badge="state"');
    expect(home).toContain("AWS impact: unknown");
    // The state filter appears only when the data has at least two analysis states.
    expect(home.includes('id="f-state"')).toBe(new Set(loadSiteData(PREVIEW).items.map((i) => i.state)).size >= 2);
    const detail = read(out.out, `updates/${ID}/index.html`);
    expect(detail).toContain('data-section="related"');
    expect(detail).toContain("/updates/aidlc-release-v2.11.4/");
  });
  it("template records keep the template label and are not labelled AI", async () => {
    const tpl = await build("agentic-template", { base: "/" });
    expect(tpl.status).toBe(0);
    const html = read(tpl.out, "updates/aidlc-release-v2.11.5/index.html");
    expect(html).toContain('data-state-detail="TEMPLATE"');
    expect(html).not.toContain("data-not-verified");
  });
});

describe("contextual AWS impact (CONTEXTUAL_IMPACT)", () => {
  // Synthetic variant of the preview record. The claim below is a test fixture, not an analysis result.
  const TMP = path.join(SITE_ROOT, "dist-test", "ctx-data");
  const loc = (en: string, ja: string) => ({ en, ja });
  const makeData = () => {
    fs.rmSync(TMP, { recursive: true, force: true });
    fs.cpSync(PREVIEW, TMP, { recursive: true });
    const f = path.join(TMP, "updates", ID + ".json");
    const d = readJson(f);
    const c = d.record.claims.find((x: any) => x.claim_id === "aws-developer-impact-1");
    Object.assign(c, {
      kind: "INFERENCE", classification: "CONTEXTUAL_IMPACT", perspectives: ["CI_CD"], evidence_refs: ["e4"], basis: "The line marks a breaking change for scripts.",
      text: loc("CI jobs that call the tool may need a check.", "ツールを呼ぶ CI ジョブは確認が必要になる可能性があります。"),
      contextual: {
        reasoning: loc("A breaking change for scripts can affect pipeline steps.", "スクリプト向けの破壊的変更はパイプラインに影響し得ます。"),
        assumed_aws_context: loc("A CI job for AWS IaC.", "AWS の IaC 向け CI ジョブ。"),
        applicability_conditions: [loc("The pipeline calls the tool from a script.", "パイプラインがスクリプトからツールを呼ぶ。")],
        unverified_items: [loc("Not verified in any AWS environment.", "AWS 環境では検証していません。")],
      },
    });
    fs.writeFileSync(f, JSON.stringify(d));
    return d;
  };
  it("validates and keeps the INFERENCE kind", () => {
    const d = makeData();
    const item = readJson(path.join(TMP, "index.json")).items.find((i: any) => i.update_id === ID);
    expect(validateDetail(d, item)).toEqual([]);
    const bad = JSON.parse(JSON.stringify(d));
    bad.record.claims.find((x: any) => x.claim_id === "aws-developer-impact-1").kind = "FACT";
    expect(validateDetail(bad, item).join()).toMatch(/CONTEXTUAL_IMPACT must be INFERENCE/);
    bad.record.claims.find((x: any) => x.claim_id === "aws-developer-impact-1").classification = "MAYBE";
    expect(validateDetail(bad, item).join()).toMatch(/classification: invalid/);
  });
  it("shows the classification with an INFERENCE notice in en and ja", async () => {
    makeData();
    const r = await build("agentic-ctx", { data: TMP, base: "/" });
    expect(r.status).toBe(0);
    const en = read(r.out, `updates/${ID}/index.html`);
    expect(en).toContain('data-impact="CONTEXTUAL_IMPACT"');
    expect(en).toContain("Contextual impact (inference)");
    expect(en).toContain("data-inference-notice");
    expect(en).toContain("not verified in any AWS environment");
    expect(en).toContain("Not verified in any AWS environment.");
    const ja = read(r.out, `ja/updates/${ID}/index.html`);
    expect(ja).toContain("文脈上の影響(推論)");
    expect(ja).toContain("AWS 環境では検証していません");
    expect(ja).toContain("想定する AWS 開発の文脈");
  });
  it("keeps UNKNOWN records free of contextual blocks", () => {
    const html = read(out.out, `updates/${ID}/index.html`);
    expect(html).not.toContain("data-contextual");
  });
});

describe("evidence pinned to a commit", () => {
  it("renders a reference link without a quotation and shows the short commit next to a pinned quote", async () => {
    const os = require("node:os") as typeof import("node:os");
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "adp-pinned-"));
    fs.cpSync(PREVIEW, dir, { recursive: true });
    const f = path.join(dir, "updates", ID + ".json");
    const d = readJson(f);
    const commit = "30d674ed196c7051222130ce344bf513c82eff2b";
    const refs = d.record.evidence_references;
    refs[0].source_commit_sha = commit;
    refs[0].url = `https://github.com/awslabs/aidlc-workflows/blob/${commit}/CHANGELOG.md#L${refs[0].file_line}`;
    refs[1].reference_type = "LINK";
    delete refs[1].excerpt;
    refs[1].source_commit_sha = commit;
    fs.writeFileSync(f, JSON.stringify(d));
    const r = await build("pinned-evidence", { data: dir, base: "/" });
    expect(r.status, r.log).toBe(0);
    const html = read(r.out, `updates/${ID}/index.html`);
    expect(html).toContain("@30d674e");
    expect(html).toContain(`blob/${commit}/CHANGELOG.md#L`);
    expect(html).toContain("Reference link (no quotation)");
  });
});

describe("Layer 1 quick summary and the scope marker (optional fields)", () => {
  const TMP = path.join(SITE_ROOT, "dist-test", "quick-data");
  const loc = (en: string, ja: string) => ({ en, ja });
  const makeData = () => {
    fs.rmSync(TMP, { recursive: true, force: true });
    fs.cpSync(PREVIEW, TMP, { recursive: true });
    const f = path.join(TMP, "updates", ID + ".json");
    const d = readJson(f);
    const first = d.labels.analysis.sections.specific_changes[0];
    d.labels.analysis.quick_summary = [
      { kind: "FACT", text: loc("Fixture point for the quick summary.", "クイックサマリーの試験用の要点。"), claim_ids: [first], action_needed: "RECOMMENDED" },
    ];
    d.record.claims.find((c: any) => c.claim_id === first).scope = "EXISTING_CONTEXT";
    fs.writeFileSync(f, JSON.stringify(d));
    return { d, first, item: readJson(path.join(TMP, "index.json")).items.find((i: any) => i.update_id === ID) };
  };
  it("validates, and rejects a dangling claim id or a bad action", () => {
    const { d, item } = makeData();
    expect(validateDetail(d, item)).toEqual([]);
    const bad = JSON.parse(JSON.stringify(d));
    bad.labels.analysis.quick_summary[0].claim_ids = ["nope-9"];
    expect(validateDetail(bad, item).join()).toMatch(/quick_summary\[0\]: unknown claim "nope-9"/);
    bad.labels.analysis.quick_summary[0] = { ...d.labels.analysis.quick_summary[0], action_needed: "MAYBE" };
    expect(validateDetail(bad, item).join()).toMatch(/action_needed: invalid/);
  });
  it("renders Layer 1 first with links to the items, in en and ja, and marks existing behavior", async () => {
    const { first } = makeData();
    const r = await build("agentic-quick", { data: TMP, base: "/" });
    expect(r.status, r.log).toBe(0);
    const en = read(r.out, `updates/${ID}/index.html`);
    expect(en).toContain('data-layer="quick-summary"');
    expect(en).toContain("Fixture point for the quick summary.");
    expect(en).toContain("Check recommended");
    expect(en).toContain(`href="#claim-${first}"`);
    expect(en).toContain(`id="claim-${first}"`);
    expect(en).toContain('data-scope="EXISTING_CONTEXT"');
    expect(en.indexOf('data-layer="quick-summary"')).toBeLessThan(en.indexOf('data-section="specific_changes"'));
    const ja = read(r.out, `ja/updates/${ID}/index.html`);
    expect(ja).toContain("クイックサマリー");
    expect(ja).toContain("クイックサマリーの試験用の要点。");
    expect(ja).toContain("確認を推奨");
  });
  it("leaves older records (no quick_summary, no scope) without a Layer 1 block", () => {
    const html = read(out.out, `updates/${ID}/index.html`);
    expect(html).not.toContain('data-layer="quick-summary"');
    expect(html).not.toContain("data-scope");
    expect(html).toContain("data-layer=\"detail-note\"");
  });
});

describe("extracts show code spans as code, not as backtick characters", () => {
  it("has no literal backtick inside the Quick Summary lead and key points of any article or featured block", () => {
    let checked = 0;
    for (const f of htmlFiles(out.out)) {
      const html = fs.readFileSync(f, "utf8");
      for (const m of html.matchAll(/<(p|ul)[^>]*data-(?:qs-lead|qs-points|featured-lead|featured-points)[^>]*>([\s\S]*?)<\/\1>/g)) {
        checked++;
        expect(m[2].replace(/<[^>]*>/g, ""), f).not.toContain("`");
      }
    }
    expect(checked).toBeGreaterThan(0);
  });
});
