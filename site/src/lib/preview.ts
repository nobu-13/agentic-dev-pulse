import path from "node:path";
import type { SiteData } from "./types";

/** True for the GitHub Pages preview build (synthetic data only). Never set for the official build. */
export function isPreviewDeploy(): boolean {
  return process.env.ADP_PREVIEW_DEPLOY === "1";
}

const hostOk = (url: unknown): boolean => {
  if (typeof url !== "string") return false;
  try {
    return new URL(url).hostname === "example.invalid";
  } catch {
    return false;
  }
};

/**
 * Positive evidence that a data directory is the SYNTHETIC preview data set. Returns problems; empty means the preview
 * build may proceed. It is independent of publishedProblems and never relaxes it.
 */
export function previewProblems(dir: string, data: SiteData): string[] {
  const errs: string[] = [];
  if (!process.env.ADP_SITE_DATA) errs.push("ADP_SITE_DATA is not set explicitly");
  const parts = path.resolve(dir).split(path.sep);
  if (parts.some((p, i) => p === "docs" && parts[i + 1] === "evidence")) errs.push("data directory is under docs/evidence");
  if (parts.some((p, i) => p === "data" && parts[i + 1] === "site-data")) errs.push("data directory is under data/site-data");
  const idx = data.index as unknown as Record<string, unknown>;
  if (idx.data_origin !== "SYNTHETIC") errs.push(`index.data_origin is ${JSON.stringify(idx.data_origin)}, not SYNTHETIC`);
  if (idx.preview_not_published !== true) errs.push("index.preview_not_published is not true");
  if (idx.published === true) errs.push("index.published is true");
  if (data.warnings.length) errs.push(`${data.warnings.length} item(s) failed validation`);
  for (const it of data.index.items as unknown as Array<Record<string, unknown>>) {
    const id = String(it.update_id);
    if (it.data_origin !== "SYNTHETIC") errs.push(`${id}: data_origin is not SYNTHETIC`);
    if (it.review_status === "PUBLISHED" || it.review_status === "APPROVED") errs.push(`${id}: review_status is ${it.review_status}`);
    if ("human_review" in it) errs.push(`${id}: has a human_review marker`);
    if (!hostOk(it.source_url)) errs.push(`${id}: source_url is not on example.invalid`);
  }
  for (const [id, d] of data.details) {
    const rec = d.record as unknown as Record<string, unknown>;
    if (d.labels.data_origin !== "SYNTHETIC") errs.push(`${id}: detail data_origin is not SYNTHETIC`);
    if (rec.synthetic !== true) errs.push(`${id}: record.synthetic is not true`);
    if (rec.review_status === "PUBLISHED" || rec.review_status === "APPROVED") errs.push(`${id}: detail review_status is ${rec.review_status}`);
    if ("human_review" in (d as unknown as Record<string, unknown>) || "human_review" in rec) errs.push(`${id}: detail has a human_review marker`);
    if (!hostOk(rec.source_url)) errs.push(`${id}: detail source_url is not on example.invalid`);
    for (const e of d.record.evidence_references) if (!hostOk(e.url)) errs.push(`${id}: evidence ${e.ref_id} url is not on example.invalid`);
  }
  return errs;
}
