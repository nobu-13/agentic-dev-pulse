import fs from "node:fs";
import crypto from "node:crypto";
import path from "node:path";
import { isPreviewDeploy } from "./preview";
import { PRODUCT_VIEW_SCHEMA } from "../config/display-names";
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
  update_id: string; division: string; published_date: string; title: Bilingual; source: { label: string; url: string };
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

/** Canonical JSON (sorted keys) so the digest does not depend on key order or whitespace. */
function canonical(v: unknown): string {
  if (Array.isArray(v)) return `[${v.map(canonical).join(",")}]`;
  if (isObj(v)) return `{${Object.keys(v).sort().map((k) => `${JSON.stringify(k)}:${canonical(v[k])}`).join(",")}}`;
  return JSON.stringify(v) ?? "null";
}
/** sha256 (hex) of the view without its own `human_review` marker. The marker binds a human approval to exactly this content. */
export function kiroViewDigest(raw: Record<string, unknown>): string {
  const { human_review: _marker, ...rest } = raw;
  return crypto.createHash("sha256").update(canonical(rest)).digest("hex");
}

export function defaultApprovalRegistry(): string | null {
  const root = repoRoot();
  return root ? path.join(root, "docs", "approvals", "registry.json") : null;
}

const DIGEST = /^[0-9a-f]{64}$/;

/**
 * Problems that keep a REAL view out of the site. A REAL view is shown only when it already satisfies the publication
 * contract: a human_review marker (decision APPROVED, reviewed_by, reviewed_at, approval_ref, approved_review_digest equal to the
 * digest of this content), an approval registry entry (docs/approvals/registry.json, the file `adp approval-check` reads) with the
 * same approval_ref that lists the digest in `approved_kiro_view_digests`, and no synthetic host. Without all of that it stays refused.
 */
export function kiroRealProblems(raw: unknown, registryFile: string | null = defaultApprovalRegistry()): string[] {
  if (!isObj(raw)) return ["KIRO_REAL_VIEW_NOT_AN_OBJECT"];
  const p: string[] = [];
  const hr = raw.human_review;
  if (!isObj(hr) || hr.decision !== "APPROVED" || !nonEmpty(hr.reviewed_by) || !isDate(typeof hr.reviewed_at === "string" ? hr.reviewed_at.slice(0, 10) : "")
    || !nonEmpty(hr.approval_ref) || typeof hr.approved_review_digest !== "string" || !DIGEST.test(hr.approved_review_digest)) {
    return ["KIRO_REAL_VIEW_NOT_APPROVED_FOR_PUBLICATION"];
  }
  if (hr.approved_review_digest !== kiroViewDigest(raw)) p.push("KIRO_REAL_VIEW_DIGEST_MISMATCH");
  for (const it of Array.isArray(raw.items) ? raw.items : []) {
    if (isObj(it) && isObj(it.source) && (syntheticHostOk(it.source.url) || /\.invalid$/i.test(hostOf(it.source.url)))) p.push(`KIRO_REAL_VIEW_SYNTHETIC_HOST:${String(it.update_id)}`);
  }
  let registry: unknown = null;
  try {
    registry = registryFile ? JSON.parse(fs.readFileSync(registryFile, "utf8")) : null;
  } catch {
    registry = null;
  }
  const entries = isObj(registry) && Array.isArray(registry.approvals) ? registry.approvals.filter(isObj) : [];
  const entry = entries.find((e) => e.approval_ref === hr.approval_ref);
  if (!entry) p.push("KIRO_REAL_VIEW_APPROVAL_NOT_REGISTERED");
  else if (!Array.isArray(entry.approved_kiro_view_digests) || !entry.approved_kiro_view_digests.includes(hr.approved_review_digest)) p.push("KIRO_REAL_VIEW_DIGEST_NOT_APPROVED");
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
export function loadKiroView(file = process.env.ADP_KIRO_VIEW, registryFile = defaultApprovalRegistry()): KiroLoad {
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
  if (!problems.length && v.data_origin === "REAL") problems.push(...kiroRealProblems(raw, registryFile));
  if (problems.length) return { state: "error", problems };
  return { state: v.items.length === 0 ? "empty" : "ready", view: v };
}
