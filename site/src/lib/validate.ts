import type { Detail, IndexItem, SiteIndex } from "./types";
import { RECORD_KINDS, RELEASE_CLASSES, readerSource } from "./release";

export const SCHEMA_VERSION = "adp-site-data/v1";
const ORIGINS = ["REAL", "SYNTHETIC", "MIXED", "NONE"];
export const SECTION_FIELDS = ["specific_changes", "aws_developer_impact", "use_cases", "how_to_use", "applicability",
  "constraints", "compatibility", "security_considerations", "unknowns"];
const STATES = ["ANALYZED", "INSUFFICIENT_SOURCES", "TEMPLATE", "NOT_ANALYZED"];
const CLAIM_KINDS = ["FACT", "INFERENCE", "UNKNOWN"];
const IMPACT_CLASSES = ["DIRECT_IMPACT", "CONTEXTUAL_IMPACT", "UNKNOWN"];
export const AWS_IMPACT_CLASSES = ["DIRECT_USER_AWS_IMPACT", "PRODUCT_AWS_DEPENDENCY", "UPSTREAM_REPO_CI_CD", "AWS_DEVELOPER_CONTEXT", "NOT_STATED", "UNDETERMINED"];

type Obj = Record<string, unknown>;
const isObj = (v: unknown): v is Obj => typeof v === "object" && v !== null && !Array.isArray(v);
const isStr = (v: unknown): v is string => typeof v === "string" && v.trim() !== "";

function localizedErrors(v: unknown, path: string): string[] {
  if (!isObj(v)) return [`${path}: must be an object with en and ja`];
  const errs: string[] = [];
  for (const k of ["en", "ja"]) if (!isStr(v[k])) errs.push(`${path}.${k}: missing or empty text`);
  return errs;
}

/**
 * Type contract of claims[].contextual (same rules as adp.quality.contextual_type_findings). The page renders reasoning and
 * assumed_aws_context as text and maps the two lists, so a list, number, boolean, null or nested object is refused here instead of
 * being stringified. Omitting `contextual` is allowed; `contextual: null` is not.
 */
export function contextualErrors(c: Obj, path: string): string[] {
  if (!("contextual" in c)) return [];
  const ctx = c.contextual;
  if (!isObj(ctx)) return [`${path}.contextual: must be an object`];
  const errs: string[] = [];
  for (const k of ["reasoning", "assumed_aws_context"]) {
    if (!(k in ctx)) errs.push(`${path}.contextual.${k}: missing`);
    else errs.push(...localizedErrors(ctx[k], `${path}.contextual.${k}`));
  }
  for (const k of ["applicability_conditions", "unverified_items"]) {
    const v = ctx[k];
    if (!(k in ctx)) errs.push(`${path}.contextual.${k}: missing`);
    else if (!Array.isArray(v)) errs.push(`${path}.contextual.${k}: must be a list`);
    else v.forEach((x, i) => errs.push(...localizedErrors(x, `${path}.contextual.${k}[${i}]`)));
  }
  return errs;
}

function dateErrors(v: unknown, path: string): string[] {
  if (v === null) return [];
  if (!isObj(v) || !isStr(v.value)) return [`${path}: must be null or an object with value`];
  return [];
}

export function validateIndexItem(item: unknown, pos: number): string[] {
  const p = `items[${pos}]`;
  if (!isObj(item)) return [`${p}: not an object`];
  const errs: string[] = [];
  for (const k of ["update_id", "package", "source_url", "source_type", "review_status", "last_verified_at"]) {
    if (!isStr(item[k])) errs.push(`${p}.${k}: missing or empty`);
  }
  errs.push(...localizedErrors(item.title, `${p}.title`));
  errs.push(...localizedErrors(item.summary, `${p}.summary`));
  errs.push(...dateErrors(item.published_date ?? null, `${p}.published_date`));
  if (item.record_kind !== undefined && !RECORD_KINDS.includes(item.record_kind as string)) errs.push(`${p}.record_kind: invalid`);
  if (item.release_classification !== undefined && !RELEASE_CLASSES.includes(item.release_classification as string)) errs.push(`${p}.release_classification: invalid`);
  if (item.reader_source !== undefined && readerSource(item.reader_source) === null) errs.push(`${p}.reader_source: invalid`);
  if (isStr(item.update_id) && !/^[a-z0-9][a-z0-9._-]*$/.test(item.update_id)) {
    errs.push(`${p}.update_id: unsafe characters`);
  }
  return errs;
}

/** Throws on an unusable index (wrong schema or shape). Item level problems are reported per item later. */
export function validateIndex(raw: unknown): SiteIndex {
  if (!isObj(raw)) throw new Error("index.json: not an object");
  if (raw.schema_version !== SCHEMA_VERSION) {
    throw new Error(`index.json: schema_version ${JSON.stringify(raw.schema_version)} is not ${SCHEMA_VERSION}`);
  }
  const errs: string[] = [];
  if (!isStr(raw.generated_at)) errs.push("generated_at: missing");
  if (typeof raw.preview_not_published !== "boolean") errs.push("preview_not_published: must be boolean");
  if (typeof raw.unofficial !== "boolean") errs.push("unofficial: must be boolean");
  if (typeof raw.whole_product_coverage !== "boolean") errs.push("whole_product_coverage: must be boolean");
  if (typeof raw.data_origin !== "string" || !ORIGINS.includes(raw.data_origin)) errs.push("data_origin: invalid");
  if (!Array.isArray(raw.items)) errs.push("items: must be an array");
  if (!Array.isArray(raw.warnings)) errs.push("warnings: must be an array");
  if (errs.length) throw new Error("index.json: " + errs.join("; "));
  return raw as unknown as SiteIndex;
}

/** Optional agentic sections. Every id must name an existing claim, so a page never renders a dangling reference. */
function sectionErrors(sections: unknown, claims: unknown, id: string): string[] {
  if (sections === undefined) return [];
  if (!isObj(sections)) return [`${id}.labels.analysis.sections: must be an object`];
  const known = new Set(Array.isArray(claims) ? claims.map((c) => (isObj(c) ? c.claim_id : undefined)) : []);
  const errs: string[] = [];
  for (const [field, ids] of Object.entries(sections)) {
    if (!SECTION_FIELDS.includes(field)) errs.push(`${id}.labels.analysis.sections.${field}: unknown field`);
    else if (!Array.isArray(ids)) errs.push(`${id}.labels.analysis.sections.${field}: must be an array`);
    else for (const c of ids) if (!known.has(c)) errs.push(`${id}.labels.analysis.sections.${field}: unknown claim ${JSON.stringify(c)}`);
  }
  return errs;
}

/** Optional Layer 1. Every claim id must name an existing claim and every item needs ja and en text. */
function quickSummaryErrors(qs: unknown, claims: unknown, id: string): string[] {
  if (qs === undefined) return [];
  if (!Array.isArray(qs)) return [`${id}.labels.analysis.quick_summary: must be an array`];
  const known = new Set(Array.isArray(claims) ? claims.map((c) => (isObj(c) ? c.claim_id : undefined)) : []);
  const errs: string[] = [];
  qs.forEach((q, i) => {
    const w = `${id}.labels.analysis.quick_summary[${i}]`;
    if (!isObj(q) || !isObj(q.text) || !isStr(q.text.en) || !isStr(q.text.ja)) errs.push(`${w}: needs text.en and text.ja`);
    else if (!["FACT", "INFERENCE", "UNKNOWN"].includes(q.kind as string)) errs.push(`${w}.kind: invalid`);
    else if (!Array.isArray(q.claim_ids) || q.claim_ids.length === 0) errs.push(`${w}.claim_ids: must be a non-empty array`);
    else for (const c of q.claim_ids) if (!known.has(c)) errs.push(`${w}: unknown claim ${JSON.stringify(c)}`);
    if (isObj(q) && q.action_needed !== undefined && !["REQUIRED", "RECOMMENDED", "NONE"].includes(q.action_needed as string)) errs.push(`${w}.action_needed: invalid`);
  });
  return errs;
}

/** Returns problems for a detail file. Empty means usable for the given index item. */
export function validateDetail(raw: unknown, item: IndexItem): string[] {
  const id = item.update_id;
  if (!isObj(raw)) return [`${id}: detail is not an object`];
  if (raw.schema_version !== SCHEMA_VERSION) {
    return [`${id}: detail schema_version ${JSON.stringify(raw.schema_version)} is not ${SCHEMA_VERSION}`];
  }
  const errs: string[] = [];
  const rec = raw.record;
  if (!isObj(rec)) return [`${id}: detail.record missing`];
  if (rec.update_id !== id) errs.push(`${id}: detail update_id ${JSON.stringify(rec.update_id)} does not match the index`);
  if (rec.package !== item.package) errs.push(`${id}: detail package does not match the index`);
  errs.push(...localizedErrors(rec.title, `${id}.record.title`));
  errs.push(...localizedErrors(rec.summary, `${id}.record.summary`));
  if (!isStr(rec.source_url)) errs.push(`${id}.record.source_url: missing`);
  if (!isStr(rec.retrieved_at)) errs.push(`${id}.record.retrieved_at: missing`);
  if (!Array.isArray(rec.claims)) errs.push(`${id}.record.claims: must be an array`);
  else {
    rec.claims.forEach((c, i) => {
      if (!isObj(c) || !CLAIM_KINDS.includes(c.kind as string)) errs.push(`${id}.record.claims[${i}]: bad kind`);
      else {
        errs.push(...localizedErrors(c.text, `${id}.record.claims[${i}].text`));
        errs.push(...contextualErrors(c, `${id}.record.claims[${i}]`));
        if (c.classification !== undefined && !IMPACT_CLASSES.includes(c.classification as string))
          errs.push(`${id}.record.claims[${i}].classification: invalid`);
        if (c.aws_impact_class !== undefined && !AWS_IMPACT_CLASSES.includes(c.aws_impact_class as string))
          errs.push(`${id}.record.claims[${i}].aws_impact_class: invalid`);
        if (c.classification === "CONTEXTUAL_IMPACT" && c.kind !== "INFERENCE")
          errs.push(`${id}.record.claims[${i}]: CONTEXTUAL_IMPACT must be INFERENCE`);
        if (c.classification === "DIRECT_IMPACT" && c.kind !== "FACT") errs.push(`${id}.record.claims[${i}]: DIRECT_IMPACT must be FACT`);
      }
    });
  }
  if (!Array.isArray(rec.evidence_references)) errs.push(`${id}.record.evidence_references: must be an array`);
  if (!isObj(rec.discussion) || !isStr(rec.discussion.key)) errs.push(`${id}.record.discussion.key: missing`);
  const labels = raw.labels;
  if (!isObj(labels)) errs.push(`${id}.labels: missing`);
  else {
    if (typeof labels.unofficial !== "boolean") errs.push(`${id}.labels.unofficial: must be boolean`);
    if (typeof labels.preview_not_published !== "boolean") errs.push(`${id}.labels.preview_not_published: must be boolean`);
    if (!isStr(labels.data_origin)) errs.push(`${id}.labels.data_origin: missing`);
    if (!isObj(labels.analysis) || !isStr(labels.analysis.origin) || !isStr(labels.analysis.accuracy)) {
      errs.push(`${id}.labels.analysis: needs origin and accuracy`);
    } else {
      errs.push(...sectionErrors(labels.analysis.sections, rec.claims, id));
      errs.push(...quickSummaryErrors(labels.analysis.quick_summary, rec.claims, id));
    }
    if (labels.analysis_state !== undefined && !STATES.includes(labels.analysis_state as string)) {
      errs.push(`${id}.labels.analysis_state: invalid`);
    }
  }
  return errs;
}

export function asDetail(raw: unknown): Detail {
  const d = raw as Detail;
  d.record.related_categories ??= [];
  d.record.primary_category ??= null;
  d.record.usage_guidance ??= [];
  d.record.localized ??= {};
  return d;
}
