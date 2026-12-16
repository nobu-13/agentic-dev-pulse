import fs from "node:fs";
import path from "node:path";
import type { Detail, SiteData, ViewItem } from "./types";
import { analysisState, awsImpactStated } from "./analysis";
import { isPreviewDeploy, previewProblems } from "./preview";
import { compareVersions } from "./updates";
import { asDetail, validateDetail, validateIndexItem, validateIndex } from "./validate";

export const PUBLISHED_SITE_DATA = "../data/site-data";
export const DEFAULT_SITE_DATA = "../docs/evidence/phase-1/m3/aidlc-real-run/site-data";

export interface LoadOptions {
  strict?: boolean;
  log?: (msg: string) => void;
}

function readJson(file: string): unknown {
  return JSON.parse(fs.readFileSync(file, "utf8"));
}

export function sortItems<T extends { published_date: { value: string } | null; update_id: string; version?: string | null }>(items: T[]): T[] {
  return [...items].sort((a, b) => {
    const da = a.published_date?.value ?? "";
    const db = b.published_date?.value ?? "";
    if (da !== db) return da < db ? 1 : -1;
    // Undated items (Tag-only) are ordered by version, highest first, like the client side "newest" sort (JA-010); no date is invented for them.
    if (!da) {
      const byVersion = compareVersions(a.version, b.version, "newest");
      if (byVersion !== 0) return byVersion;
    }
    return a.update_id < b.update_id ? -1 : 1;
  });
}

/**
 * Reads an adp-site-data/v1 directory. A bad index is always fatal. Bad items are skipped with a warning,
 * or the load throws when strict is true (ADP_STRICT=1).
 */
export function loadSiteData(dir: string, opts: LoadOptions = {}): SiteData {
  const strict = opts.strict ?? false;
  const log = opts.log ?? (() => {});
  const warnings: string[] = [];
  const index = validateIndex(readJson(path.join(dir, "index.json")));
  const details = new Map<string, Detail>();
  const items: ViewItem[] = [];
  const seen = new Set<string>();

  index.items.forEach((indexItem, pos) => {
    let item = indexItem;
    const label = (item as { update_id?: string })?.update_id ?? `items[${pos}]`;
    const fail = (problems: string[]) => {
      for (const p of problems) {
        const msg = `skipped ${label}: ${p}`;
        warnings.push(msg);
        log(`[adp-site] WARNING ${msg}`);
      }
    };
    const itemErrs = validateIndexItem(item, pos);
    if (itemErrs.length) return fail(itemErrs);
    if (seen.has(item.update_id)) return fail([`duplicate update_id ${item.update_id}`]);
    const file = path.join(dir, "updates", `${item.update_id}.json`);
    if (!fs.existsSync(file)) return fail([`detail file updates/${item.update_id}.json is missing`]);
    let raw: unknown;
    try {
      raw = readJson(file);
    } catch (e) {
      return fail([`detail file is not valid JSON (${(e as Error).message})`]);
    }
    const errs = validateDetail(raw, item);
    if (errs.length) return fail(errs);
    const detail = asDetail(raw);
    seen.add(item.update_id);
    // The approved summary is rendered as stored. Metadata-only explanatory wording is a template-level note on the detail page (analysis.ts METADATA_ONLY), never a replacement of record fields.
    const state = analysisState(detail);
    details.set(item.update_id, detail);
    items.push({
      ...item,
      state,
      awsImpactStated: awsImpactStated(detail),
      primary_category: detail.record.primary_category,
      related_categories: detail.record.related_categories,
    });
  });

  if (strict && warnings.length) {
    throw new Error(`ADP_STRICT=1: ${warnings.length} data problem(s):\n` + warnings.join("\n"));
  }
  return { index, items: sortItems(items), details, warnings };
}

/** Positive evidence of a published state. Returns problems; empty means publishable. Absence of a preview flag is not enough. */
export function publishedProblems(dir: string, data: SiteData): string[] {
  const errs: string[] = [];
  const parts = path.resolve(dir).split(path.sep);
  if (parts.some((p, i) => p === "docs" && parts[i + 1] === "evidence")) errs.push("data directory is under docs/evidence");
  const idx = data.index as unknown as Record<string, unknown>;
  if (idx.published !== true) errs.push("index.published is not true");
  if (idx.preview_not_published !== false) errs.push("index.preview_not_published is not false");
  if (idx.data_origin !== "REAL") errs.push(`index.data_origin is ${JSON.stringify(idx.data_origin)}, not REAL`);
  if (data.index.items.length === 0) {
    // Zero items is publishable only as a reviewed withdrawal (positive evidence). publish-check re-verifies the digest binding.
    const w = idx.withdrawal as Record<string, unknown> | undefined;
    const m = w?.human_review as Record<string, unknown> | undefined;
    const prev = w?.previous_published_ids;
    if (idx.withdrawn_all !== true) errs.push("index has no items and is not a reviewed withdrawal; an empty site is never published");
    else if (!w || typeof w.reason !== "string" || !w.reason.trim() || !Array.isArray(prev) || prev.length === 0) errs.push("withdrawal lacks a reason or the previous published ids");
    else if (!m || m.decision !== "APPROVED" || !m.reviewed_by || !m.reviewed_at || !m.reviewed_index_sha256) errs.push("withdrawal has no human_review marker");
  } else if (idx.withdrawn_all || idx.withdrawal) errs.push("withdrawn_all is set but items are listed");
  if (data.warnings.length) errs.push(`${data.warnings.length} item(s) failed validation`);
  for (const it of data.index.items as unknown as Array<Record<string, unknown>>) {
    const hr = it.human_review as Record<string, unknown> | undefined;
    // Publishable states (publication contract v2): APPROVED (human approval, no deployment fact) or PUBLISHED (earlier contract).
    // publish-check verifies every digest; this secondary check only requires the positive evidence to be present.
    if (it.review_status !== "APPROVED" && it.review_status !== "PUBLISHED") errs.push(`${it.update_id}: review_status is not APPROVED or PUBLISHED`);
    if (it.review_status === "APPROVED" && (!hr || !hr.approved_review_digest || !hr.approval_ref)) errs.push(`${it.update_id}: APPROVED item marker lacks approved_review_digest or approval_ref`);
    if (it.data_origin !== "REAL") errs.push(`${it.update_id}: data_origin is not REAL`);
    if (!hr || hr.decision !== "APPROVED" || !hr.reviewed_by || !hr.reviewed_at) errs.push(`${it.update_id}: no human_review marker`);
  }
  for (const [id, d] of data.details) {
    if (d.labels.preview_not_published !== false) errs.push(`${id}: detail is marked preview`);
    const rec = d.record as unknown as Record<string, unknown>;
    if (rec.synthetic) errs.push(`${id}: synthetic record`);
    if (rec.removed) errs.push(`${id}: removed record`);
    const dhr = (d as unknown as Record<string, unknown>).human_review as Record<string, unknown> | undefined;
    if (!dhr || dhr.decision !== "APPROVED" || !dhr.reviewed_by || !dhr.reviewed_at) errs.push(`${id}: detail has no human_review marker`);
    if (rec.review_status !== "APPROVED" && rec.review_status !== "PUBLISHED") errs.push(`${id}: detail review_status is not APPROVED or PUBLISHED`);
    if (rec.review_status === "APPROVED" && "publication" in rec) errs.push(`${id}: APPROVED record carries publication facts`);
    if (rec.review_status === "APPROVED" && (!dhr || !dhr.approved_review_digest || !dhr.approval_ref)) errs.push(`${id}: APPROVED detail marker lacks approved_review_digest or approval_ref`);
    if (d.labels.data_origin !== "REAL") errs.push(`${id}: detail data_origin is not REAL`);
  }
  return errs;
}

let cached: SiteData | undefined;

/** Loads the directory named by ADP_SITE_DATA once per build. */
export function getSiteData(): SiteData {
  if (!cached && isPreviewDeploy()) {
    // Preview mode is additive and exclusive: it never runs together with the Publication Gate and reads only explicit synthetic data.
    if (process.env.ADP_REQUIRE_PUBLISHED === "1") {
      throw new Error("ADP_PREVIEW_DEPLOY=1 and ADP_REQUIRE_PUBLISHED=1 are mutually exclusive. Refusing to build the preview.");
    }
    if (!process.env.ADP_SITE_DATA) {
      throw new Error("ADP_PREVIEW_DEPLOY=1 needs ADP_SITE_DATA to name the synthetic data set explicitly. Refusing to build the preview.");
    }
    const dir = path.resolve(process.cwd(), process.env.ADP_SITE_DATA);
    const data = loadSiteData(dir, { strict: true, log: (m) => console.warn(m) });
    const problems = previewProblems(dir, data);
    if (problems.length) throw new Error(`ADP_PREVIEW_DEPLOY=1 but the data is not the synthetic preview data set. Refusing to build the preview:\n${problems.join("\n")}`);
    cached = data;
  }
  if (!cached) {
    const required = process.env.ADP_REQUIRE_PUBLISHED === "1";
    // A required-published build reads only the repository data/site-data directory unless a directory is named explicitly.
    const dir = path.resolve(process.cwd(), process.env.ADP_SITE_DATA || (required ? PUBLISHED_SITE_DATA : DEFAULT_SITE_DATA));
    if (required && !fs.existsSync(path.join(dir, "index.json"))) {
      throw new Error(`ADP_REQUIRE_PUBLISHED=1 but there is no published site data at ${dir} (preview_not_published data is never accepted). Refusing to build.`);
    }
    const data = loadSiteData(dir, { strict: required || process.env.ADP_STRICT === "1", log: (m) => console.warn(m) });
    if (required) {
      const problems = publishedProblems(dir, data);
      if (problems.length) {
        throw new Error(`ADP_REQUIRE_PUBLISHED=1 but the site data is not positively published (preview_not_published alone is not accepted). Refusing to build:\n${problems.join("\n")}`);
      }
    }
    cached = data;
  }
  return cached;
}
