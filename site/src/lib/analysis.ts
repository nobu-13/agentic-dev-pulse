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

/**
 * Reader text of a metadata-only record, chosen by the recorded reason code. The stored summary is generic ("limited to its release metadata").
 * For NO_CHANGELOG_SECTION the data records exactly this: the CHANGELOG pinned at the version's tag has no section for the version.
 * Later CHANGELOGs may describe the version, but they were not analyzed. Other reason codes keep the stored text (undefined here).
 */
const METADATA_ONLY: Record<string, Record<Lang, { summary: string; detail: string }>> = {
  NO_CHANGELOG_SECTION: {
    en: {
      summary: "No analysis. The CHANGELOG pinned at this version's tag has no section for this version. A later CHANGELOG may describe it, but later CHANGELOGs were not analyzed. This page shows only the release metadata (version, date, link).",
      detail: "No analysis is recorded for this update. The analysis reads the official CHANGELOG pinned at the version's tag. That CHANGELOG has no section for this version, so there was no change description to analyze. A later CHANGELOG may describe this version, but later CHANGELOGs were not analyzed, and analyzing from a later commit needs a human policy decision. This page does not say the version has no changes.",
    },
    ja: {
      summary: "分析なし。このバージョンのタグに固定した CHANGELOG には、このバージョンの節がありません。後の CHANGELOG に記載がある可能性はありますが、後の CHANGELOG は分析していません。このページが示すのは、リリースのメタデータ(バージョン、日付、リンク)だけです。",
      detail: "この更新の分析は記録されていません。分析の対象は、そのバージョンのタグに固定した公式 CHANGELOG です。その CHANGELOG にはこのバージョンの節がなく、分析できる変更の説明がありませんでした。後の CHANGELOG に記載がある可能性はありますが、後の CHANGELOG は分析しておらず、後のコミットから分析するかどうかは人間による方針判断が必要です。このページは、このバージョンに変更がないと言っているわけではありません。",
    },
  },
};

export function metadataOnlyReason(detail: Pick<Detail, "metadata_only_record">): string | undefined {
  return detail.metadata_only_record?.reason_not_analyzable?.code;
}

export function metadataOnlyTexts(detail: Pick<Detail, "metadata_only_record">, lang: Lang): { summary: string; detail: string } | undefined {
  const code = metadataOnlyReason(detail);
  return code ? METADATA_ONLY[code]?.[lang] : undefined;
}
