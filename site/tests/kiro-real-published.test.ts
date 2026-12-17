import { describe, expect, it } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import crypto from "node:crypto";
import { kiroRealProblems, loadKiroView, sourceDisplayable, type PublishedContext } from "../src/lib/product-view";
import { FIXTURES } from "./helpers";

/**
 * A REAL Kiro view is shown only for records that are already published under the publication contract of main (data/site-data with a valid
 * human_review marker, approval-check route, ELIGIBLE and GRANTED sources). There is no approval field of the view and no registry field for it.
 * Everything below is built in a temp directory; nothing is added to docs/approvals or data/ of the repository.
 */
const canon = (v: unknown): string => (Array.isArray(v) ? `[${v.map(canon).join(",")}]` : v && typeof v === "object"
  ? `{${Object.keys(v as object).sort().map((k) => `${JSON.stringify(k)}:${canon((v as any)[k])}`).join(",")}}` : JSON.stringify(v) ?? "null");
// Python writes the float 0.0, which JSON.parse would turn into 0. The record carries one ("__F__" stands for it here) so that the digest must keep number lexemes.
const FLOAT = '"__F__"';
const sha = (v: unknown) => crypto.createHash("sha256").update(canon(v).split(FLOAT).join("0.0")).digest("hex");
const toFile = (j: unknown) => JSON.stringify(j).split(FLOAT).join("0.0");
const fromFile = (t: string) => JSON.parse(t.split('"overlap":0.0').join('"overlap":"__F__"'));
const clone = <T,>(v: T): T => JSON.parse(JSON.stringify(v));
const REAL_URL = (id: string) => `https://kiro.dev/changelog/${id}`;
const MERGE = { approval_mode: "PR_MERGE", reviewed_by: "github-pr-merge", approval_ref: "pr-merge" };

const synthView = (): any => JSON.parse(fs.readFileSync(path.join(FIXTURES, "kiro-synthetic", "view.json"), "utf8"));

/** The published record a view item quotes (claims and quotes are copied from the item, as the adapter copies them from the record). */
function recordOf(it: any, mode: "merge" | "registered", ref = "https://example.test/approval/1"): any {
  const rec: any = {
    update_id: it.update_id, package: "kiro", version: "v1", title: clone(it.title), source_url: REAL_URL(it.update_id), source_type: "web_page",
    content_sha256: crypto.createHash("sha256").update(it.update_id).digest("hex"),
    claims: it.statements.filter((s: any) => !s.id.startsWith("v-none-")).map((s: any) => ({ claim_id: s.id, text: clone(s.text) })),
    evidence_references: it.anchors.map((a: any) => ({ ref_id: a.anchor_id, reference_type: "QUOTE", source_id: a.source_id, excerpt: a.quote })),
    source_references: [{ source_id: "kiro-changelog-feed" }],
    review_status: "APPROVED", synthetic: false, metrics: { overlap: "__F__" },
    approval: mode === "merge" ? { approved_by: "github-pr-merge", approved_at: "2027-01-01T00:00:00Z", approval_ref: "pr-merge" }
      : { approved_by: "owner", approved_at: "2027-01-01T00:00:00Z", approval_ref: ref },
  };
  return rec;
}
function markerOf(rec: any): any {
  const target = clone(rec);
  delete target.approval;
  delete target.publication;
  target.review_status = "REVIEW_REQUIRED";
  const base = { decision: "APPROVED", reviewed_by: rec.approval.approved_by, reviewed_at: rec.approval.approved_at, approval_ref: rec.approval.approval_ref,
    approved_review_digest: sha(target), reviewed_content_sha256: rec.content_sha256, reviewed_record_sha256: sha(rec) };
  return rec.approval.approval_ref === "pr-merge" ? { ...base, ...MERGE } : base;
}

interface World { ctx: PublishedContext; view: any; dir: string; rec: (id: string) => any; write: (id: string, mut: (d: any, it: any) => void) => void; sources: (mut: (s: any) => void) => void; index: (mut: (i: any) => void) => void }

function world(mode: "merge" | "registered" = "merge"): World {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "adp-realpub-"));
  const data = path.join(dir, "data");
  const site = path.join(data, "site-data");
  fs.mkdirSync(path.join(site, "updates"), { recursive: true });
  fs.mkdirSync(path.join(dir, "docs", "approvals"), { recursive: true });
  const view = synthView();
  view.data_origin = "REAL";
  const items: any[] = [];
  for (const it of view.items) {
    it.source.url = REAL_URL(it.update_id);
    const rec = recordOf(it, mode);
    it.record_sha256 = rec.content_sha256;
    const m = markerOf(rec);
    items.push({ update_id: it.update_id, review_status: "APPROVED", data_origin: "REAL", human_review: m });
    fs.writeFileSync(path.join(site, "updates", `${it.update_id}.json`), toFile({ schema_version: "adp-site-data/v1", record: rec, labels: { preview_not_published: false, data_origin: "REAL", local_dry_run: false }, human_review: m }));
  }
  fs.writeFileSync(path.join(site, "index.json"), JSON.stringify({ schema_version: "adp-site-data/v1", published: true, preview_not_published: false, data_origin: "REAL", local_dry_run: false, registry_overrides: [], items }));
  const ctx: PublishedContext = { dataDir: data, sourcesFile: path.join(dir, "sources.json"), approvalRegistry: path.join(dir, "docs", "approvals", "registry.json") };
  fs.writeFileSync(ctx.sourcesFile, JSON.stringify({ sources: [{ source_id: "kiro-changelog-feed", eligibility_status: "ELIGIBLE", publication_permission: { state: "GRANTED" } }] }));
  fs.writeFileSync(ctx.approvalRegistry, JSON.stringify({ approvals: [{ approval_ref: "https://example.test/approval/1" }] }));
  const edit = (f: string, mut: (j: any) => void) => { const j = fromFile(fs.readFileSync(f, "utf8")); mut(j); fs.writeFileSync(f, toFile(j)); };
  return {
    ctx, view, dir,
    rec: (id) => fromFile(fs.readFileSync(path.join(site, "updates", `${id}.json`), "utf8")).record,
    write: (id, mut) => edit(path.join(site, "index.json"), (idx) => edit(path.join(site, "updates", `${id}.json`), (d) => mut(d, idx.items.find((x: any) => x.update_id === id)))),
    sources: (mut) => edit(ctx.sourcesFile, (j) => mut(j.sources[0])),
    index: (mut) => edit(path.join(site, "index.json"), mut),
  };
}
const ID = "syn-kiro-0001";
const problems = (w: World) => kiroRealProblems(w.view, w.ctx);
const has = (w: World, code: string) => expect(problems(w).some((x) => x.startsWith(code)), `${code} in ${problems(w).join(",")}`).toBe(true);

describe("REAL Kiro view = records already published under the publication contract", () => {
  it("accepts a view whose every item is a merge-gated published record and shows it", () => {
    const w = world("merge");
    expect(problems(w)).toEqual([]);
    const f = path.join(w.dir, "view.json");
    fs.writeFileSync(f, JSON.stringify(w.view));
    const load = loadKiroView(f, w.ctx);
    expect(load.state).toBe("ready");
  });
  it("accepts a record whose approval is a registered approval_ref", () => {
    expect(problems(world("registered"))).toEqual([]);
  });
  it("accepts a ref-less marker (new flow, approval is the merged PR) like approval-check", () => {
    const w = world("merge");
    for (const it of w.view.items) w.write(it.update_id, (d, ix) => { delete d.human_review.approval_ref; delete d.human_review.approval_mode; delete d.human_review.reviewed_by; d.human_review.reviewed_by = "owner"; delete d.record.approval; d.record.review_status = "PUBLISHED"; d.record.publication = { published_at: "x" }; d.human_review.reviewed_record_sha256 = sha(d.record); d.human_review.approved_review_digest = sha((() => { const t = clone(d.record); delete t.publication; t.review_status = "REVIEW_REQUIRED"; return t; })()); ix.human_review = clone(d.human_review); });
    expect(problems(w)).toEqual([]);
  });
  it("refuses an item that is not published", () => {
    const w = world();
    w.index((i) => { i.items = i.items.filter((x: any) => x.update_id !== ID); });
    has(w, "KIRO_REAL_VIEW_RECORD_NOT_PUBLISHED");
    const w2 = world();
    fs.rmSync(path.join(w2.ctx.dataDir, "site-data", "updates", `${ID}.json`));
    has(w2, "KIRO_REAL_VIEW_RECORD_NOT_PUBLISHED");
  });
  it("has nothing to judge against without published data", () => {
    expect(kiroRealProblems(world().view, null)).toEqual(["KIRO_REAL_VIEW_NO_PUBLISHED_DATA"]);
  });
  it("refuses an index that is not a published REAL index", () => {
    for (const mut of [(i: any) => { i.published = false; }, (i: any) => { i.preview_not_published = true; }, (i: any) => { i.data_origin = "SYNTHETIC"; }, (i: any) => { i.local_dry_run = true; }]) {
      const w = world();
      w.index(mut);
      expect(problems(w)).toEqual(["KIRO_REAL_VIEW_NOT_APPROVED_FOR_PUBLICATION"]);
    }
  });
  it("refuses a record without a valid human_review marker, or with differing index and detail markers", () => {
    const w = world();
    w.write(ID, (d) => { d.human_review.decision = "PENDING"; });
    has(w, "KIRO_REAL_VIEW_RECORD_NO_HUMAN_REVIEW");
    const w2 = world();
    w2.write(ID, (d) => { delete d.human_review; });
    has(w2, "KIRO_REAL_VIEW_RECORD_NO_HUMAN_REVIEW");
    const w3 = world();
    w3.write(ID, (d) => { d.human_review.reviewed_at = "2027-02-02T00:00:00Z"; });
    has(w3, "KIRO_REAL_VIEW_RECORD_NO_HUMAN_REVIEW");
  });
  it("refuses an unpublishable review_status, removed, corrected, synthetic, preview and metadata-only records", () => {
    const cases: [string, (d: any, ix: any) => void][] = [
      ["KIRO_REAL_VIEW_RECORD_NOT_PUBLISHABLE", (_d, ix) => { ix.review_status = "REVIEW_REQUIRED"; }],
      ["KIRO_REAL_VIEW_RECORD_NOT_PUBLISHABLE", (_d, ix) => { ix.removed = true; }],
      ["KIRO_REAL_VIEW_RECORD_NOT_PUBLISHABLE", (d) => { d.record.review_status = "REVIEW_REQUIRED"; }],
      ["KIRO_REAL_VIEW_RECORD_NOT_PUBLISHABLE", (d) => { d.record.publication = {}; }],
      ["KIRO_REAL_VIEW_RECORD_SYNTHETIC_OR_WITHDRAWN", (d) => { d.record.synthetic = true; }],
      ["KIRO_REAL_VIEW_RECORD_SYNTHETIC_OR_WITHDRAWN", (d) => { d.record.corrected = true; }],
      ["KIRO_REAL_VIEW_RECORD_PREVIEW", (d) => { d.labels.preview_not_published = true; }],
      ["KIRO_REAL_VIEW_RECORD_PREVIEW", (d) => { d.labels.data_origin = "SYNTHETIC"; }],
      ["KIRO_REAL_VIEW_RECORD_NOT_ANALYZED", (d) => { d.metadata_only_record = {}; }],
      ["KIRO_REAL_VIEW_RECORD_NOT_KIRO", (d) => { d.record.package = "aidlc"; }],
    ];
    for (const [code, mut] of cases) {
      const w = world();
      w.write(ID, (d, ix) => mut(d, ix));
      has(w, code);
    }
  });
  it("refuses a stale review, a record changed after review and a wrong reviewed form", () => {
    const w = world();
    w.write(ID, (d) => { d.record.content_sha256 = "a".repeat(64); });
    has(w, "KIRO_REAL_VIEW_STALE_REVIEW");
    const w2 = world();
    w2.write(ID, (d) => { d.record.version = "v2"; });
    has(w2, "KIRO_REAL_VIEW_RECORD_CHANGED_AFTER_REVIEW");
    const w3 = world();
    w3.write(ID, (d, ix) => { d.human_review.approved_review_digest = "b".repeat(64); ix.human_review = clone(d.human_review); });
    has(w3, "KIRO_REAL_VIEW_APPROVAL_TARGET_MISMATCH");
    const w4 = world();
    w4.write(ID, (d, ix) => { d.record.approval.approved_at = "2027-03-03T00:00:00Z"; d.human_review.reviewed_record_sha256 = sha(d.record); ix.human_review = clone(d.human_review); });
    has(w4, "KIRO_REAL_VIEW_APPROVAL_MARKER_MISMATCH");
  });
  it("refuses a malformed merge marker and an unregistered approval_ref", () => {
    const w = world("merge");
    w.write(ID, (d, ix) => { d.human_review.reviewed_by = "someone"; d.record.approval.approved_by = "someone"; d.human_review.reviewed_record_sha256 = sha(d.record); d.human_review.approved_review_digest = markerOf(d.record).approved_review_digest; ix.human_review = clone(d.human_review); });
    has(w, "KIRO_REAL_VIEW_MERGE_MARKER_SHAPE");
    const w2 = world("registered");
    fs.writeFileSync(w2.ctx.approvalRegistry, JSON.stringify({ approvals: [{ approval_ref: "https://example.test/other" }] }));
    has(w2, "KIRO_REAL_VIEW_APPROVAL_NOT_REGISTERED");
    const w3 = world("registered");
    fs.rmSync(w3.ctx.approvalRegistry);
    has(w3, "KIRO_REAL_VIEW_APPROVAL_NOT_REGISTERED");
  });
  it("refuses a record whose source is unknown, not ELIGIBLE or not publication GRANTED", () => {
    for (const mut of [(s: any) => { s.eligibility_status = "NOT_ELIGIBLE"; }, (s: any) => { s.publication_permission.state = "UNCONFIRMED"; }, (s: any) => { s.source_id = "other"; }]) {
      const w = world();
      w.sources(mut);
      has(w, "KIRO_REAL_VIEW_SOURCE_NOT_PUBLISHABLE");
    }
    const w = world();
    w.write(ID, (d, ix) => { d.record.source_references = []; d.human_review.reviewed_record_sha256 = sha(d.record); d.human_review.approved_review_digest = markerOf(d.record).approved_review_digest; ix.human_review = clone(d.human_review); });
    has(w, "KIRO_REAL_VIEW_RECORD_NO_SOURCES");
  });
  it("refuses a stored revision that differs from the published record", () => {
    const w = world();
    const rec = w.rec(ID);
    const dir = path.join(w.ctx.dataDir, "updates", ID, rec.content_sha256.slice(0, 8));
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, "data.json"), toFile({ ...rec, version: "other" }));
    has(w, "KIRO_REAL_VIEW_RECORD_STORE_MISMATCH");
    fs.writeFileSync(path.join(dir, "data.json"), toFile(rec));
    expect(problems(w)).toEqual([]);
  });
  it("refuses an item that is not bound to the published record (digest, title, source, quote, statement, synthetic host)", () => {
    const cases: [string, (it: any) => void][] = [
      ["KIRO_REAL_VIEW_RECORD_DIGEST_NOT_BOUND", (it) => { delete it.record_sha256; }],
      ["KIRO_REAL_VIEW_RECORD_DIGEST_NOT_BOUND", (it) => { it.record_sha256 = "c".repeat(64); }],
      ["KIRO_REAL_VIEW_NOT_THE_PUBLISHED_RECORD", (it) => { it.title.en = "Another title"; }],
      ["KIRO_REAL_VIEW_NOT_THE_PUBLISHED_RECORD", (it) => { it.source.url = "https://kiro.dev/changelog/other"; }],
      ["KIRO_REAL_VIEW_QUOTE_NOT_IN_PUBLISHED_RECORD", (it) => { it.anchors[0].quote = "A text the record does not carry."; }],
      ["KIRO_REAL_VIEW_STATEMENT_NOT_IN_PUBLISHED_RECORD", (it) => { it.statements[0].text.en = "An invented statement."; }],
    ];
    for (const [code, mut] of cases) {
      const w = world();
      mut(w.view.items.find((i: any) => i.update_id === ID));
      has(w, code);
    }
  });
  it("refuses a synthetic host even when the record claims it", () => {
    const w = world();
    const it = w.view.items.find((i: any) => i.update_id === ID);
    it.source.url = "https://example.invalid/kiro/x";
    w.write(ID, (d, ix) => { d.record.source_url = it.source.url; d.human_review.reviewed_record_sha256 = sha(d.record); d.human_review.approved_review_digest = markerOf(d.record).approved_review_digest; ix.human_review = clone(d.human_review); });
    has(w, "KIRO_REAL_VIEW_SYNTHETIC_HOST");
    expect(loadKiroView(path.join(w.dir, "none.json"), w.ctx).state).toBe("error");
  });
  it("refuses to load an error: a REAL view of an unpublished record fails the build helper", () => {
    const w = world();
    w.index((i) => { i.items = []; });
    const f = path.join(w.dir, "view.json");
    fs.writeFileSync(f, JSON.stringify(w.view));
    const load = loadKiroView(f, w.ctx);
    expect(load.state).toBe("error");
    expect(load.state === "error" && load.problems.some((x) => x.startsWith("KIRO_REAL_VIEW_RECORD_NOT_PUBLISHED"))).toBe(true);
  });
  it("on the repository as shipped no Kiro record is published, so every REAL view stays refused", () => {
    const w = world();
    expect(kiroRealProblems(w.view).length).toBeGreaterThan(0);
    expect(kiroRealProblems(w.view).every((x) => x.startsWith("KIRO_REAL_VIEW_RECORD_NOT_PUBLISHED"))).toBe(true);
  });
  it("keeps the repository free of the removed approval field and of any approval file of its own", () => {
    const root = path.resolve(__dirname, "..", "..");
    const reg = fs.readFileSync(path.join(root, "docs", "approvals", "registry.json"), "utf8");
    expect(reg.includes("approved_kiro_view_digests")).toBe(false);
    const src = fs.readFileSync(path.join(__dirname, "..", "src", "lib", "product-view.ts"), "utf8");
    expect(src.includes("approved_kiro_view_digests")).toBe(false);
  });
});

/** WP8b A1/A2/A3: the REAL view applies the collection-first rule to an already published record (mirror of adp.permission_gate.display_allowed). */
describe("REAL view with a COLLECTABLE_PERMISSION_UNCONFIRMED source", () => {
  const cls = (extra: any = {}) => ({ scope: "IN_SCOPE", prohibition_review: "RESOLVED", known_prohibitions: [], ...extra });
  const unconfirmed = (extra: any = {}) => ({ source_id: "kiro-changelog-feed", eligibility_status: "ELIGIBLE", enabled: false, publication_permission: { state: "UNCONFIRMED", basis: ["NONE"] }, conditions: [], ...extra });
  const setup = (src: any, c: any) => { const w = world(); fs.writeFileSync(w.ctx.sourcesFile, JSON.stringify({ sources: [src], classifications: c ? { [src.source_id]: c } : {} })); return w; };
  const TODAY = "2026-12-09";

  it("shows a published record of an UNCONFIRMED, since-disabled source and does not rewrite the state", () => {
    const w = setup(unconfirmed(), cls());
    expect(problems(w)).toEqual([]);
    expect(JSON.parse(fs.readFileSync(w.ctx.sourcesFile, "utf8")).sources[0].publication_permission.state).toBe("UNCONFIRMED");
  });
  it("still refuses without a classification, with an open or PUBLISH prohibition, out of scope, not ELIGIBLE or NOT_GRANTED", () => {
    for (const [src, c] of [
      [unconfirmed(), null],
      [unconfirmed(), cls({ prohibition_review: "OPEN" })],
      [unconfirmed(), cls({ known_prohibitions: [{ stages: ["PUBLISH"], text: "x" }] })],
      [unconfirmed(), cls({ scope: "OUT_OF_SCOPE" })],
      [unconfirmed({ eligibility_status: "PENDING" }), cls()],
      [unconfirmed({ publication_permission: { state: "NOT_GRANTED", basis: ["NONE"] } }), cls()],
      [unconfirmed({ publication_permission: { state: "UNCONFIRMED", basis: ["ROBOTS_TXT"] } }), cls()],
      [unconfirmed({ permission_evidence: { PUBLISH: { basis: ["LICENSE"], scope: ["PUBLISH"], revoked: true, revoked_at: "2026-12-01" } } }), cls()],
    ] as [any, any][]) has(setup(src, c), "KIRO_REAL_VIEW_SOURCE_NOT_PUBLISHABLE");
  });
  it("accepts a prohibition of another stage and ignores enabled", () => {
    expect(sourceDisplayable(unconfirmed({ enabled: false }), cls({ known_prohibitions: [{ stages: ["REDISTRIBUTE"], text: "x" }] }), TODAY)).toBe(true);
    expect(sourceDisplayable(unconfirmed({ enabled: true }), cls(), TODAY)).toBe(true);
  });
  it("an expired explicit time-limited grant is refused; a stale confirmation stays displayable but keeps its unmet conditions", () => {
    const base = { scope: ["PUBLISH"], confirmed_at: "2025-01-01", expires_at: "2026-01-01", revoked: false };
    const grant = { PUBLISH: { ...base, basis: ["LICENSE"] } };
    const stale = { PUBLISH: { ...base, basis: ["HUMAN_DECISION"] } };
    const ok = [{ text: "c", satisfied: true }], unmet = [{ text: "c", satisfied: false }];
    for (const conditions of [[], ok, unmet]) expect(sourceDisplayable(unconfirmed({ permission_evidence: grant, conditions }), cls(), TODAY)).toBe(false);
    expect(sourceDisplayable(unconfirmed({ permission_evidence: stale }), cls(), TODAY)).toBe(true);
    expect(sourceDisplayable(unconfirmed({ permission_evidence: stale, conditions: ok }), cls(), TODAY)).toBe(true);
    expect(sourceDisplayable(unconfirmed({ permission_evidence: stale, conditions: unmet }), cls(), TODAY)).toBe(false);
  });
  it("GRANTED keeps working and CONDITIONAL needs satisfied conditions", () => {
    expect(sourceDisplayable({ eligibility_status: "ELIGIBLE", publication_permission: { state: "GRANTED" } }, undefined, TODAY)).toBe(true);
    expect(sourceDisplayable(unconfirmed({ publication_permission: { state: "CONDITIONAL", basis: ["NONE"] } }), cls(), TODAY)).toBe(false);
    expect(sourceDisplayable(unconfirmed({ publication_permission: { state: "CONDITIONAL", basis: ["NONE"] }, conditions: [{ text: "c", satisfied: true }] }), cls(), TODAY)).toBe(true);
  });
});
