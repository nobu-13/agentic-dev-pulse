import fs from "node:fs";
import crypto from "node:crypto";
import path from "node:path";
import { isPreviewDeploy } from "./preview";
import { PRODUCT_VIEW_ROUTE, PRODUCT_VIEW_SCHEMA } from "../config/display-names";
import { repoRoot } from "./packages";

/** Display contract adp-kiro-view/v1 (schemas/kiro-view.schema.json). Additive: the AI-DLC site-data contract is not touched. */
export const KIRO_NOT_COMPLETE_SENTENCE = "This list is not a complete record of Kiro changes.";
export const STATEMENT_TYPES = ["SOURCE_FACT", "TECHNICAL_INTERPRETATION", "ORIGINAL_INSIGHT", "UNKNOWN"] as const;
export type StatementType = (typeof STATEMENT_TYPES)[number];
export const PRODUCT_STATUSES = ["COVERED", "NOT_COVERED", "UNSUPPORTED_DECLARED", "UNKNOWN"] as const;
export type ProductStatus = (typeof PRODUCT_STATUSES)[number];

export interface Bilingual { en: string; ja: string }
export interface KiroProduct { id: string; status: ProductStatus; reason_code?: string; review_date?: string }
export interface KiroScope {
  approved_scope: { division: string; source_id: string; window: { from: string; to: string; basis: string } }[];
  declared_unsupported: { item: string; reason_code: string; review_date: string }[];
  declared_at: string; valid_until: string; statement_ref: string; sentence: string;
}
export interface KiroStatement { id: string; axis: string; axis_label: Bilingual; type: StatementType; text: Bilingual; anchor_ids: string[] }
export interface KiroAnchor { anchor_id: string; source_id: string; quote: string }
export interface KiroItem {
  update_id: string; record_sha256?: string; division: string; published_date: string; title: Bilingual; source: { label: string; url: string };
  availability: "GA" | "PREVIEW" | "UNKNOWN"; statements: KiroStatement[]; anchors: KiroAnchor[];
}
export interface KiroView {
  schema_version: typeof PRODUCT_VIEW_SCHEMA; data_origin: "SYNTHETIC" | "REAL"; whole_product_coverage: false;
  products: KiroProduct[]; scope: KiroScope | null; items: KiroItem[];
}

type Json = Record<string, unknown>;
const isObj = (v: unknown): v is Json => typeof v === "object" && v !== null && !Array.isArray(v);
const nonEmpty = (v: unknown): v is string => typeof v === "string" && v.trim().length > 0;
const isDate = (v: unknown): v is string => typeof v === "string" && /^\d{4}-\d{2}-\d{2}$/.test(v) && !Number.isNaN(Date.parse(v));
const SAFE_ID = /^[A-Za-z0-9._-]+$/;
const bilingual = (v: unknown): boolean => isObj(v) && nonEmpty(v.en) && nonEmpty(v.ja);

/** Returns problems (stable codes first). An empty list means the view may be shown. Fails closed on any doubt. */
export function kiroViewProblems(raw: unknown): string[] {
  const p: string[] = [];
  if (!isObj(raw)) return ["KIRO_VIEW_NOT_AN_OBJECT"];
  if (raw.schema_version !== PRODUCT_VIEW_SCHEMA) p.push("KIRO_VIEW_SCHEMA_VERSION");
  if (raw.data_origin !== "SYNTHETIC" && raw.data_origin !== "REAL") p.push("KIRO_VIEW_DATA_ORIGIN");
  if (raw.whole_product_coverage !== false) p.push("KIRO_VIEW_WHOLE_PRODUCT_COVERAGE_NOT_FALSE");
  if (!Array.isArray(raw.products)) return [...p, "KIRO_VIEW_PRODUCTS"];
  if (!Array.isArray(raw.items)) return [...p, "KIRO_VIEW_ITEMS"];
  const products = raw.products as unknown[];
  const items = raw.items as unknown[];
  const declared = new Set<string>();
  const status = new Map<string, string>();
  for (const [i, pr] of products.entries()) {
    if (!isObj(pr) || !nonEmpty(pr.id) || !(PRODUCT_STATUSES as readonly unknown[]).includes(pr.status)) { p.push(`KIRO_VIEW_PRODUCT_${i}`); continue; }
    status.set(pr.id, String(pr.status));
    if (pr.status === "UNSUPPORTED_DECLARED") {
      declared.add(pr.id);
      if (!nonEmpty(pr.reason_code)) p.push(`KIRO_VIEW_UNSUPPORTED_WITHOUT_REASON:${pr.id}`);
    }
  }
  const scope = raw.scope;
  let approved = new Set<string>();
  if (scope === null || scope === undefined) {
    if (items.length > 0) p.push("KIRO_SCOPE_STATEMENT_MISSING");
  } else if (!isObj(scope) || !Array.isArray(scope.approved_scope) || !Array.isArray(scope.declared_unsupported)
    || !isDate(scope.declared_at) || !isDate(scope.valid_until) || !nonEmpty(scope.statement_ref)) {
    p.push("KIRO_SCOPE_STATEMENT_MALFORMED");
  } else {
    if (scope.sentence !== KIRO_NOT_COMPLETE_SENTENCE) p.push("KIRO_SCOPE_SENTENCE_MISSING");
    if (scope.approved_scope.length === 0) p.push("KIRO_SCOPE_APPROVED_SCOPE_EMPTY");
    for (const a of scope.approved_scope) {
      const w = isObj(a) ? a.window : null;
      if (!isObj(a) || !nonEmpty(a.division) || !nonEmpty(a.source_id) || !isObj(w) || !isDate(w.from) || !isDate(w.to) || !nonEmpty(w.basis)) p.push("KIRO_SCOPE_APPROVED_SCOPE_MALFORMED");
    }
    approved = new Set(scope.approved_scope.filter(isObj).map((a) => String(a.division)));
    for (const u of scope.declared_unsupported) {
      const id = isObj(u) ? String(u.item) : "";
      if (!id || !nonEmpty((u as Json).reason_code) || !isDate((u as Json).review_date)) p.push("KIRO_SCOPE_UNSUPPORTED_MALFORMED");
      else if (status.get(id) === "COVERED") p.push(`KIRO_DECLARED_UNSUPPORTED_SHOWN_COVERED:${id}`);
    }
  }
  const ids = new Set<string>();
  for (const [i, it] of items.entries()) {
    if (!isObj(it) || !nonEmpty(it.update_id) || !nonEmpty(it.division) || !bilingual(it.title) || !Array.isArray(it.statements) || !Array.isArray(it.anchors) || !isObj(it.source)) {
      p.push(`KIRO_ITEM_MALFORMED:${i}`);
      continue;
    }
    const id = it.update_id;
    if (!SAFE_ID.test(id)) { p.push(`KIRO_ITEM_UPDATE_ID_CHARSET:${i}`); continue; }
    if (ids.has(id)) p.push(`KIRO_ITEM_DUPLICATE:${id}`);
    ids.add(id);
    if (!isDate(it.published_date)) p.push(`KIRO_ITEM_PUBLISHED_DATE:${id}`);
    if (!(["GA", "PREVIEW", "UNKNOWN"] as unknown[]).includes(it.availability)) p.push(`KIRO_ITEM_AVAILABILITY:${id}`);
    if (scope && !approved.has(it.division)) p.push(`KIRO_ITEM_OUTSIDE_APPROVED_SCOPE:${id}`);
    if (declared.has(it.division)) p.push(`KIRO_ITEM_IN_DECLARED_UNSUPPORTED:${id}`);
    if (!nonEmpty(it.source.label) || typeof it.source.url !== "string" || !/^https:\/\//.test(it.source.url)) p.push(`KIRO_ITEM_SOURCE_ATTRIBUTION:${id}`);
    const anchorIds = new Set<string>();
    for (const a of it.anchors as unknown[]) {
      if (!isObj(a) || !nonEmpty(a.anchor_id) || !SAFE_ID.test(a.anchor_id) || !nonEmpty(a.quote)) { p.push(`KIRO_ITEM_ANCHOR_MALFORMED:${id}`); continue; }
      if (anchorIds.has(a.anchor_id)) p.push(`KIRO_ITEM_ANCHOR_DUPLICATE:${id}`);
      anchorIds.add(a.anchor_id);
    }
    const stmtIds = new Set<string>();
    for (const s of it.statements as unknown[]) {
      if (!isObj(s) || !nonEmpty(s.id) || !(STATEMENT_TYPES as readonly unknown[]).includes(s.type) || !bilingual(s.text) || !bilingual(s.axis_label) || !Array.isArray(s.anchor_ids)) { p.push(`KIRO_STATEMENT_MALFORMED:${id}`); continue; }
      if (stmtIds.has(s.id)) p.push(`KIRO_STATEMENT_DUPLICATE_ID:${id}`);
      stmtIds.add(s.id);
      const refs = s.anchor_ids as unknown[];
      if (s.type === "SOURCE_FACT" && refs.length === 0) p.push(`KIRO_SOURCE_FACT_WITHOUT_ANCHOR:${id}`);
      if (refs.some((r) => !anchorIds.has(String(r)))) p.push(`KIRO_STATEMENT_UNKNOWN_ANCHOR:${id}`);
    }
  }
  return p;
}

const syntheticHostOk = (url: unknown): boolean => {
  if (typeof url !== "string") return false;
  try {
    return new URL(url).hostname === "example.invalid";
  } catch {
    return false;
  }
};
const PUBLICATION_MARKERS = ["human_review", "review_status", "published", "approved", "approved_by", "publication_approved"];

/**
 * Positive evidence that a view labelled SYNTHETIC really is synthetic (mirrors previewProblems for AI-DLC data):
 * every source URL is on example.invalid and no publication or review marker is present. Never relaxes kiroViewProblems.
 */
/** Marker key paths at any depth, matched case-insensitively. Bounded so a hostile deep file cannot exhaust the stack. */
function markerPaths(v: unknown, prefix = "", depth = 0): string[] {
  if (depth > 12 || typeof v !== "object" || v === null) return [];
  const out: string[] = [];
  if (Array.isArray(v)) {
    v.forEach((x, i) => out.push(...markerPaths(x, `${prefix}[${i}]`, depth + 1)));
    return out;
  }
  for (const [k, x] of Object.entries(v)) {
    const here = prefix ? `${prefix}.${k}` : k;
    if (PUBLICATION_MARKERS.includes(k.toLowerCase())) out.push(here);
    out.push(...markerPaths(x, here, depth + 1));
  }
  return out;
}

export function kiroSyntheticProblems(raw: unknown): string[] {
  const p: string[] = [];
  if (!isObj(raw)) return p;
  const { items, ...top } = raw;
  for (const k of markerPaths(top)) p.push(`KIRO_SYNTHETIC_PUBLICATION_MARKER:${k}`);
  for (const it of Array.isArray(items) ? items : []) {
    if (!isObj(it)) continue;
    const id = String(it.update_id);
    for (const k of markerPaths(it)) p.push(`KIRO_SYNTHETIC_PUBLICATION_MARKER:${id}:${k}`);
    if (!isObj(it.source) || !syntheticHostOk(it.source.url)) p.push(`KIRO_SYNTHETIC_SOURCE_HOST_NOT_SYNTHETIC:${id}`);
  }
  return p;
}

/** A JSON number kept as its source text. Python writes 0.0 and 1e-05; a JS number would print 0 and 0.00001 and change the digest. */
class Lex { constructor(readonly s: string) {} }

/** JSON.parse that keeps number lexemes (Lex). Strings are decoded by JSON.parse. Throws on malformed input. Bounded depth. */
function parseLex(text: string): unknown {
  let i = 0;
  const ws = () => { while (i < text.length && " \t\n\r".includes(text[i])) i++; };
  const value = (depth: number): unknown => {
    if (depth > 64) throw new Error("depth");
    ws();
    const c = text[i];
    if (c === "{") {
      i++;
      const o: Json = {};
      ws();
      if (text[i] === "}") { i++; return o; }
      for (;;) {
        ws();
        const k = value(depth + 1);
        if (typeof k !== "string") throw new Error("key");
        ws();
        if (text[i++] !== ":") throw new Error(":");
        o[k] = value(depth + 1);
        ws();
        const d = text[i++];
        if (d === "}") return o;
        if (d !== ",") throw new Error(",");
      }
    }
    if (c === "[") {
      i++;
      const a: unknown[] = [];
      ws();
      if (text[i] === "]") { i++; return a; }
      for (;;) {
        a.push(value(depth + 1));
        ws();
        const d = text[i++];
        if (d === "]") return a;
        if (d !== ",") throw new Error(",");
      }
    }
    if (c === '"') {
      let j = i + 1;
      while (j < text.length && text[j] !== '"') j += text[j] === "\\" ? 2 : 1;
      const str = JSON.parse(text.slice(i, j + 1)) as string;
      i = j + 1;
      return str;
    }
    const m = /^(?:-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?|true|false|null)/.exec(text.slice(i, i + 64));
    if (!m) throw new Error("token");
    i += m[0].length;
    return m[0] === "true" ? true : m[0] === "false" ? false : m[0] === "null" ? null : new Lex(m[0]);
  };
  const v = value(0);
  ws();
  if (i !== text.length) throw new Error("trailing");
  return v;
}

/** Canonical JSON (sorted keys, no whitespace, number lexemes). Same bytes as adp.util.canonical_json for files written by Python json. */
function canonical(v: unknown): string {
  if (v instanceof Lex) return v.s;
  if (Array.isArray(v)) return `[${v.map(canonical).join(",")}]`;
  if (isObj(v)) return `{${Object.keys(v).sort().map((k) => `${JSON.stringify(k)}:${canonical(v[k])}`).join(",")}}`;
  return JSON.stringify(v) ?? "null";
}
const sha256 = (v: unknown): string => crypto.createHash("sha256").update(canonical(v)).digest("hex");

/** Where the published records of main live. The same files `adp publish-check` and `adp approval-check` read. */
export interface PublishedContext { dataDir: string; sourcesFile: string; approvalRegistry: string }
export function defaultPublishedContext(): PublishedContext | null {
  const root = repoRoot();
  return root ? { dataDir: path.join(root, "data"), sourcesFile: path.join(root, "sources.json"), approvalRegistry: path.join(root, "docs", "approvals", "registry.json") } : null;
}

/** Reads a JSON file (not a symlink) keeping number lexemes. null when missing, a link or malformed. */
const readJson = (file: string): unknown => {
  try {
    if (fs.lstatSync(file).isSymbolicLink()) return null;
    return parseLex(fs.readFileSync(file, "utf8"));
  } catch {
    return null;
  }
};
const markerOk = (m: unknown): m is Json => isObj(m) && m.decision === "APPROVED" && nonEmpty(m.reviewed_by) && nonEmpty(m.reviewed_at);
const PUBLISHABLE = ["APPROVED", "PUBLISHED"];
// Merge-gated approval (publish_check.MERGE_*): the approval is the merge of the reviewed PR into main; `adp publish-check --merge-context main` gates it.
const MERGE_MODE = "PR_MERGE";
const MERGE_ACTOR = "github-pr-merge";
const MERGE_REF = "pr-merge";

/** publish_check.approval_target: the record as the human reviewed it (no approval, no publication, REVIEW_REQUIRED). */
function approvalTarget(rec: Json): Json {
  const doc = { ...rec };
  delete doc.approval;
  delete doc.publication;
  doc.review_status = "REVIEW_REQUIRED";
  return doc;
}

/** The two digests the REAL view recomputes (publish_check.review_digest and approved_review_digest). Exported for the Python parity test. */
export function publishedRecordDigests(file: string): { record: string; target: string } | null {
  const d = readJson(file);
  if (!isObj(d) || !isObj(d.record)) return null;
  return { record: sha256(d.record), target: sha256(approvalTarget(d.record)) };
}

const FORBIDDEN_BASIS = new Set(["ROBOTS_TXT", "FEED_EXISTS", "NON_COMMERCIAL", "ACCESS_SUCCEEDED"]);
const PERMITTING_BASIS = new Set(["LICENSE", "SERVICE_TERMS", "WRITTEN_PERMISSION"]);
const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

/** An explicit time-limited grant whose validity period has lapsed: permitting basis, valid confirmed_at <= expires_at < today (registry.expired_time_limited_grant). */
function expiredTimeLimitedGrant(rec: Json, today: string): boolean {
  const c = String(rec.confirmed_at), e = String(rec.expires_at);
  return Array.isArray(rec.basis) && rec.basis.some((b) => PERMITTING_BASIS.has(String(b))) && ISO_DATE.test(c) && ISO_DATE.test(e) && e >= c && e < today;
}

/**
 * May an already published record of this source keep being displayed? Mirror of adp.permission_gate.display_allowed (PUBLISH) plus the
 * ELIGIBLE requirement of publish_check. The enabled flag and the re-evaluation date are not looked at (they stop NEW processing only).
 * GRANTED publication is accepted as before. Without GRANTED, the source needs a classification (collection-first entry): IN_SCOPE, prohibition
 * review RESOLVED, no known prohibition at PUBLISH, a state that is not NOT_GRANTED / NOT_APPLICABLE, satisfied conditions, no forbidden basis,
 * no revoked or malformed PUBLISH evidence. UNCONFIRMED is accepted and never rewritten to GRANTED.
 */
export function sourceDisplayable(s: Json, cls: Json | undefined, today = new Date().toISOString().slice(0, 10)): boolean {
  if (s.eligibility_status !== "ELIGIBLE") return false;
  const pub = isObj(s.publication_permission) ? s.publication_permission : {};
  // Evidence that is a known restriction stops the display whatever the state says (mirror of permission_gate: revoked, and an explicit
  // time-limited grant whose validity period has lapsed, EVIDENCE_EXPIRED).
  const pubEv = isObj(s.permission_evidence) && isObj(s.permission_evidence.PUBLISH) ? s.permission_evidence.PUBLISH : undefined;
  if (pubEv && (pubEv.revoked === true || pubEv.revoked_at || expiredTimeLimitedGrant(pubEv, today))) return false;
  if (pub.state === "GRANTED") return true;
  if (!cls) return false;
  if (cls.prohibition_review !== "RESOLVED" || cls.scope !== "IN_SCOPE") return false;
  for (const pro of Array.isArray(cls.known_prohibitions) ? cls.known_prohibitions : []) if (!isObj(pro) || !Array.isArray(pro.stages) || pro.stages.includes("PUBLISH")) return false;
  if (!["UNCONFIRMED", "CONDITIONAL"].includes(String(pub.state))) return false;
  if (Array.isArray(pub.basis) && pub.basis.some((b) => FORBIDDEN_BASIS.has(String(b)))) return false;
  const conds = Array.isArray(s.conditions) ? s.conditions : [];
  if (pub.state === "CONDITIONAL" && (!conds.length || !conds.every((c) => isObj(c) && c.satisfied === true))) return false;
  const ev = isObj(s.permission_evidence) ? s.permission_evidence : {};
  if ("PUBLISH" in ev) {
    const rec = ev.PUBLISH;
    if (!isObj(rec) || !Array.isArray(rec.basis) || !Array.isArray(rec.scope) || typeof rec.revoked !== "boolean") return false;
    if (rec.revoked || rec.revoked_at) return false;
    // A stale confirmation (no explicit time-limited grant) is only "no permission on record"; the conditions recorded on the source stay binding.
    const e = String(rec.expires_at);
    if (ISO_DATE.test(e) && e < today && !conds.every((x) => isObj(x) && x.satisfied === true)) return false;
  } else if (!Array.isArray(s.permission_evidence) && s.permission_evidence !== undefined && s.permission_evidence !== null && !isObj(s.permission_evidence)) return false;
  return true;
}

/** The published record of one view item, judged by the same rules as publish-check (item level) and approval-check (marker level). */
function publishedItemProblems(it: Json, ctx: PublishedContext, index: Json, sources: Map<string, Json>, approvalRefs: Set<string>, classifications: Map<string, Json>): string[] {
  const id = String(it.update_id);
  const p: string[] = [];
  const bad = (code: string) => p.push(`${code}:${id}`);
  const idx = (Array.isArray(index.items) ? index.items : []).find((x) => isObj(x) && x.update_id === id);
  if (!isObj(idx)) return [`KIRO_REAL_VIEW_RECORD_NOT_PUBLISHED:${id}`];
  const site = path.join(ctx.dataDir, "site-data");
  const detail = readJson(path.join(site, "updates", `${id}.json`));
  if (!isObj(detail) || !isObj(detail.record) || !isObj(detail.labels)) return [`KIRO_REAL_VIEW_RECORD_NOT_PUBLISHED:${id}`];
  const rec = detail.record;
  const marker = detail.human_review;
  if (!PUBLISHABLE.includes(String(idx.review_status)) || idx.data_origin !== "REAL" || idx.removed || idx.corrected) bad("KIRO_REAL_VIEW_RECORD_NOT_PUBLISHABLE");
  if ("metadata_only_record" in detail || idx.record_kind === "METADATA_ONLY" || rec.record_kind === "METADATA_ONLY") bad("KIRO_REAL_VIEW_RECORD_NOT_ANALYZED");
  if (!markerOk(marker) || !markerOk(idx.human_review) || canonical(marker) !== canonical(idx.human_review)) return [...p, `KIRO_REAL_VIEW_RECORD_NO_HUMAN_REVIEW:${id}`];
  if (rec.update_id !== id || rec.package !== PRODUCT_VIEW_ROUTE) bad("KIRO_REAL_VIEW_RECORD_NOT_KIRO");
  if (rec.synthetic || rec.removed || rec.corrected || rec.correction) bad("KIRO_REAL_VIEW_RECORD_SYNTHETIC_OR_WITHDRAWN");
  if (!PUBLISHABLE.includes(String(rec.review_status)) || (rec.review_status === "APPROVED" && "publication" in rec)) bad("KIRO_REAL_VIEW_RECORD_NOT_PUBLISHABLE");
  if (detail.labels.preview_not_published !== false || detail.labels.data_origin !== "REAL" || detail.labels.local_dry_run) bad("KIRO_REAL_VIEW_RECORD_PREVIEW");
  // Marker digests (publish_check._check_binding)
  if (marker.reviewed_content_sha256 !== rec.content_sha256) bad("KIRO_REAL_VIEW_STALE_REVIEW");
  if (marker.reviewed_record_sha256 !== sha256(rec)) bad("KIRO_REAL_VIEW_RECORD_CHANGED_AFTER_REVIEW");
  const approval = isObj(rec.approval) ? rec.approval : {};
  if (rec.review_status === "APPROVED" || marker.approved_review_digest !== undefined) {
    if (marker.approved_review_digest !== sha256(approvalTarget(rec))) bad("KIRO_REAL_VIEW_APPROVAL_TARGET_MISMATCH");
  }
  if (rec.review_status === "APPROVED" && (marker.reviewed_by !== approval.approved_by || marker.reviewed_at !== approval.approved_at || marker.approval_ref !== approval.approval_ref)) bad("KIRO_REAL_VIEW_APPROVAL_MARKER_MISMATCH");
  // Approval route (approval_check): merge-gated, ref-less new flow, or a registered approval_ref
  if (marker.approval_mode === MERGE_MODE) {
    if (marker.reviewed_by !== MERGE_ACTOR || marker.approval_ref !== MERGE_REF || rec.review_status !== "APPROVED" || approval.approved_by !== MERGE_ACTOR || approval.approval_ref !== MERGE_REF) bad("KIRO_REAL_VIEW_MERGE_MARKER_SHAPE");
  } else if (marker.approval_ref !== undefined && marker.approval_ref !== null && marker.approval_ref !== "" && !approvalRefs.has(String(marker.approval_ref))) bad("KIRO_REAL_VIEW_APPROVAL_NOT_REGISTERED");
  // Every source of the record is registered, ELIGIBLE and publication GRANTED (publish_check._check_item)
  const refs = Array.isArray(rec.source_references) ? rec.source_references : [];
  if (!refs.length) bad("KIRO_REAL_VIEW_RECORD_NO_SOURCES");
  for (const r of refs) {
    const s = isObj(r) ? sources.get(String(r.source_id)) : undefined;
    if (!s || !sourceDisplayable(s, classifications.get(String(s.source_id)))) bad("KIRO_REAL_VIEW_SOURCE_NOT_PUBLISHABLE");
  }
  // The stored revision, when present, equals the published record (publish_check._check_record_store)
  const store = path.join(ctx.dataDir, "updates", id, String(rec.content_sha256 ?? "").slice(0, 8), "data.json");
  if (fs.existsSync(store) && canonical(readJson(store)) !== canonical(rec)) bad("KIRO_REAL_VIEW_RECORD_STORE_MISMATCH");
  // The view item is that record: digest, title, source, quotes and statements
  const host = hostOf(isObj(it.source) ? it.source.url : "");
  if (!host || host === "example.invalid" || /\.invalid$/i.test(host)) bad("KIRO_REAL_VIEW_SYNTHETIC_HOST");
  if (it.record_sha256 !== rec.content_sha256 || it.record_sha256 !== marker.reviewed_content_sha256) bad("KIRO_REAL_VIEW_RECORD_DIGEST_NOT_BOUND");
  if (!isObj(it.source) || it.source.url !== rec.source_url || canonical(it.title) !== canonical(rec.title)) bad("KIRO_REAL_VIEW_NOT_THE_PUBLISHED_RECORD");
  const quotes = new Set((Array.isArray(rec.evidence_references) ? rec.evidence_references : []).filter((r): r is Json => isObj(r) && r.reference_type === "QUOTE").map((r) => `${String(r.source_id)}\u0000${String(r.excerpt)}`));
  if ((it.anchors as unknown[]).some((a) => !isObj(a) || !quotes.has(`${String(a.source_id)}\u0000${String(a.quote)}`))) bad("KIRO_REAL_VIEW_QUOTE_NOT_IN_PUBLISHED_RECORD");
  const texts = new Set((Array.isArray(rec.claims) ? rec.claims : []).filter(isObj).map((c) => canonical(c.text)));
  if ((it.statements as unknown[]).some((st) => isObj(st) && !String(st.id).startsWith("v-none-") && !texts.has(canonical(st.text)))) bad("KIRO_REAL_VIEW_STATEMENT_NOT_IN_PUBLISHED_RECORD");
  return p;
}

/**
 * Problems that keep a REAL view out of the site. The site invents no approval: a REAL view is shown only when every item is a record that
 * is already published under the publication contract of main (data/site-data index and detail, the human_review marker checks of
 * publish-check, the approval route of approval-check, registered ELIGIBLE and GRANTED sources) and the item is bound to that record by its
 * content digest (`record_sha256`). The view carries no marker and no registry entry exists for it. An item without a published record is refused.
 */
export function kiroRealProblems(raw: unknown, ctx: PublishedContext | null = defaultPublishedContext()): string[] {
  if (!isObj(raw)) return ["KIRO_REAL_VIEW_NOT_AN_OBJECT"];
  const items = (Array.isArray(raw.items) ? raw.items : []).filter(isObj);
  if (!ctx) return ["KIRO_REAL_VIEW_NO_PUBLISHED_DATA"];
  const index = readJson(path.join(ctx.dataDir, "site-data", "index.json"));
  if (!isObj(index) || index.schema_version !== "adp-site-data/v1" || index.published !== true || index.preview_not_published !== false || index.data_origin !== "REAL"
    || index.local_dry_run || (Array.isArray(index.registry_overrides) && index.registry_overrides.length)) return ["KIRO_REAL_VIEW_NOT_APPROVED_FOR_PUBLICATION"];
  const src = readJson(ctx.sourcesFile);
  const sources = new Map<string, Json>();
  for (const s of isObj(src) && Array.isArray(src.sources) ? src.sources : []) if (isObj(s) && nonEmpty(s.source_id)) sources.set(s.source_id, s);
  const classifications = new Map<string, Json>();
  for (const [k, v] of Object.entries(isObj(src) && isObj(src.classifications) ? src.classifications : {})) if (isObj(v)) classifications.set(k, v);
  const reg = readJson(ctx.approvalRegistry);
  const approvalRefs = new Set<string>((isObj(reg) && Array.isArray(reg.approvals) ? reg.approvals : []).filter(isObj).map((e) => String(e.approval_ref)));
  const p: string[] = [];
  for (const it of items) p.push(...publishedItemProblems(it, ctx, index, sources, approvalRefs, classifications));
  return p;
}

function hostOf(u: unknown): string {
  try {
    return new URL(String(u)).hostname;
  } catch {
    return "";
  }
}

const FORBIDDEN_DIRS: [string, string][] = [["data", "site-data"], ["data", "updates"], ["docs", "evidence"]];

export type KiroLoad =
  | { state: "absent" }
  | { state: "error"; problems: string[] }
  | { state: "empty"; view: KiroView }
  | { state: "ready"; view: KiroView };

/** Throws when a view was supplied but is not publishable, so the build exits non-zero instead of publishing an error page. */
export function requireKiroView(load: KiroLoad = loadKiroView()): KiroLoad {
  if (load.state === "error") throw new Error(`ADP_KIRO_VIEW is not publishable: ${load.problems.join(", ")}`);
  return load;
}

/** Production data never contains a Kiro view, so with no ADP_KIRO_VIEW the Kiro page is not built at all. */
export function loadKiroView(file = process.env.ADP_KIRO_VIEW, ctx: PublishedContext | null = defaultPublishedContext()): KiroLoad {
  if (!file) return { state: "absent" };
  let real = path.resolve(file);
  try {
    real = fs.realpathSync(real); // a symlink into a forbidden directory is judged by its target
  } catch {
    // unreadable or missing: the read below reports it; the lexical path is still checked
  }
  const parts = [...path.resolve(file).split(path.sep), ...real.split(path.sep)];
  if (parts.some((q, i) => FORBIDDEN_DIRS.some(([a, b]) => q === a && parts[i + 1] === b))) return { state: "error", problems: ["KIRO_VIEW_UNDER_PRODUCTION_DATA"] };
  let raw: unknown;
  try {
    raw = JSON.parse(fs.readFileSync(file, "utf8"));
  } catch {
    return { state: "error", problems: ["KIRO_VIEW_UNREADABLE"] };
  }
  const problems = kiroViewProblems(raw);
  const v = raw as KiroView;
  if (!problems.length && v.data_origin === "SYNTHETIC") {
    if (!isPreviewDeploy()) problems.push("KIRO_SYNTHETIC_VIEW_IN_OFFICIAL_BUILD");
    else problems.push(...kiroSyntheticProblems(raw));
  }
  if (!problems.length && v.data_origin === "REAL") problems.push(...kiroRealProblems(raw, ctx));
  if (problems.length) return { state: "error", problems };
  return { state: v.items.length === 0 ? "empty" : "ready", view: v };
}
