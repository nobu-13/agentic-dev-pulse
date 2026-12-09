import type { AnalysisState, Claim, QuickSummaryItem, ContextualImpact, Detail, Lang, Localized, ViewItem } from "./types";
import { SECTION_FIELDS } from "./validate";

const STATES: AnalysisState[] = ["ANALYZED", "INSUFFICIENT_SOURCES", "TEMPLATE", "NOT_ANALYZED"];

/** analyzed (agent text), insufficient sources, deterministic template, or not analyzed. Never implies human review. */
export function analysisState(detail: Detail): AnalysisState {
  const given = (detail.labels as { analysis_state?: string }).analysis_state;
  if (given && (STATES as string[]).includes(given)) return given as AnalysisState;
  const a = detail.labels.analysis;
  if (a.origin === "AGENT_INFERENCE") return a.status === "INSUFFICIENT_SOURCES" ? "INSUFFICIENT_SOURCES" : "ANALYZED";
  if (a.origin === "DETERMINISTIC_TEMPLATE") return "TEMPLATE";
  return "NOT_ANALYZED";
}

export interface AgenticSection {
  field: string;
  claims: Claim[];
}

/** Sections in schema order. Empty for records without agentic sections (template, legacy). */
export function agenticSections(detail: Detail): AgenticSection[] {
  const sections = detail.labels.analysis.sections;
  if (!sections) return [];
  const byId = new Map(detail.record.claims.map((c) => [c.claim_id, c]));
  return SECTION_FIELDS.map((field) => ({
    field,
    claims: (sections[field] ?? []).map((id) => byId.get(id)).filter((c): c is Claim => !!c),
  }));
}

/** Layer 1 items of an analyzed record, or an empty list (older records, template records). */
export function quickSummary(detail: Detail): QuickSummaryItem[] {
  return detail.labels.analysis.sections ? detail.labels.analysis.quick_summary ?? [] : [];
}

export function awsImpactStated(detail: Detail): boolean {
  return agenticSections(detail).some((s) => s.field === "aws_developer_impact" && s.claims.some((c) => c.kind !== "UNKNOWN"));
}

/** A CONTEXTUAL_IMPACT claim is a reasoned inference, never shown as a stated fact or as checked in AWS. */
export function contextualOf(c: Claim): ContextualImpact | null {
  return c.classification === "CONTEXTUAL_IMPACT" && c.contextual ? c.contextual : null;
}

export function modelName(detail: Detail): string {
  return detail.labels.analysis.model?.name || "UNKNOWN";
}

/** Other items of the same package first, then items that share a category. Never includes the item itself. */
export function relatedItems(items: ViewItem[], id: string, limit = 3): ViewItem[] {
  const me = items.find((i) => i.update_id === id);
  if (!me) return [];
  const cats = new Set([me.primary_category, ...me.related_categories].filter(Boolean));
  const score = (i: ViewItem) =>
    (i.package === me.package ? 2 : 0) + ([i.primary_category, ...i.related_categories].some((c) => c && cats.has(c)) ? 1 : 0);
  return items
    .filter((i) => i.update_id !== id && score(i) > 0)
    .sort((a, b) => score(b) - score(a))
    .slice(0, limit);
}

export const claimText = (c: Claim, lang: Lang): string => (c.text as Localized)[lang];

export type AwsImpactKey = "na" | "direct" | "contextual" | "none" | "stated" | "unknown";

/**
 * Which AWS developer impact label an update gets. Direct impact beats contextual (inference only); a classified record
 * with neither shows "none". An older record without classification can only say whether an impact was stated at all.
 */
export function awsImpactKey(state: string, counts: { direct: number; contextual: number } | null, stated: boolean): AwsImpactKey {
  if (state !== "ANALYZED") return "na";
  if (counts) return counts.direct > 0 ? "direct" : counts.contextual > 0 ? "contextual" : "none";
  return stated ? "stated" : "unknown";
}
