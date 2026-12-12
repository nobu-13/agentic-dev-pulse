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

/** Numeric parts of a dotted version ("2.11.5" -> [2, 11, 5]); null when the version is missing or not numeric. */
function versionParts(v: string | null): number[] | null {
  const m = v?.match(/^v?(\d+(?:\.\d+)*)/);
  return m ? m[1].split(".").map(Number) : null;
}

function compareVersions(a: number[], b: number[]): number {
  for (let i = 0; i < Math.max(a.length, b.length); i++) {
    const d = (a[i] ?? 0) - (b[i] ?? 0);
    if (d !== 0) return d;
  }
  return 0;
}

/**
 * Related updates: items of the same package only, nearest version first. Adjacency is the distance between the two
 * positions in the package's version order (oldest to newest), so the previous and next releases come first. At equal
 * distance the older release comes first, then the smaller update_id. Items without a numeric version come last,
 * ordered by update_id. Never includes the item itself and never depends on the input order. Other packages and
 * shared categories are not a relation (they made every page list the same newest items).
 */
export function relatedItems(items: ViewItem[], id: string, limit = 3): ViewItem[] {
  const me = items.find((i) => i.update_id === id);
  if (!me) return [];
  const same = items.filter((i) => i.package === me.package);
  const ordered = same
    .filter((i) => versionParts(i.version))
    .sort((a, b) => compareVersions(versionParts(a.version)!, versionParts(b.version)!) || (a.update_id < b.update_id ? -1 : a.update_id > b.update_id ? 1 : 0));
  const unversioned = same.filter((i) => !versionParts(i.version)).sort((a, b) => (a.update_id < b.update_id ? -1 : a.update_id > b.update_id ? 1 : 0));
  const myPos = ordered.findIndex((i) => i.update_id === id);
  const others = myPos < 0
    ? [...ordered, ...unversioned].filter((i) => i.update_id !== id)
    : [
        ...ordered
          .map((i, pos) => ({ i, d: Math.abs(pos - myPos), pos }))
          .filter((x) => x.pos !== myPos)
          .sort((a, b) => a.d - b.d || a.pos - b.pos)
          .map((x) => x.i),
        ...unversioned,
      ];
  return others.slice(0, limit);
}

export const claimText = (c: Claim, lang: Lang): string => (c.text as Localized)[lang];

export type AwsImpactKey = "na" | "direct" | "contextual" | "undetermined" | "notStated" | "stated" | "unknown";

/**
 * Which AWS developer impact label an update gets. Direct impact beats contextual (inference only). A classified record with
 * neither, but with a claim whose impact cannot be determined, says "undetermined". Only a classified record with no claim
 * at all in those buckets says "notStated" (the source states no effect). The label never says "none": a missing statement
 * is not a statement of absence. An older record without classification can only say whether an impact was stated at all.
 */
export function awsImpactKey(state: string, counts: { direct: number; contextual: number; unknown?: number } | null, stated: boolean): AwsImpactKey {
  if (state !== "ANALYZED") return "na";
  if (counts) return counts.direct > 0 ? "direct" : counts.contextual > 0 ? "contextual" : (counts.unknown ?? 0) > 0 ? "undetermined" : "notStated";
  return stated ? "stated" : "unknown";
}

/**
 * Reader text of a metadata-only record, chosen by the recorded reason code. The stored summary is generic ("limited to its release metadata").
 * Each code is phrased as recorded: NO_CHANGELOG_SECTION (the CHANGELOG at the tag has no section for the version) and NO_CHANGELOG_FILE (no CHANGELOG file at the tag).
 * The recorded reason for both says a later CHANGELOG has a section, which is not analyzed (one commit per version). Other reason codes keep the stored text (undefined here).
 */
const METADATA_ONLY: Record<string, Record<Lang, { summary: string; detail: string }>> = {
  NO_CHANGELOG_SECTION: {
    en: {
      summary: "No analysis. The CHANGELOG pinned at this version's tag has no section for this version. The recorded reason says a later CHANGELOG has a section for it, but the analysis uses one commit per version and later CHANGELOGs were not analyzed. This page shows only the release metadata (version, date, link).",
      detail: "No analysis is recorded for this update. The analysis reads the official CHANGELOG pinned at the version's tag. That CHANGELOG has no section for this version, so there was no change description to analyze. The recorded reason says a later CHANGELOG has a section for this version, but the analysis uses one commit per version, so it was not analyzed, and analyzing from a later commit needs a human policy decision. This page does not say the version has no changes.",
    },
    ja: {
      summary: "分析なし。このバージョンのタグに固定した CHANGELOG には、このバージョンの節がありません。記録された理由によれば、後の CHANGELOG にはこのバージョンの節がありますが、分析は 1 バージョンにつき 1 コミットで行うため、後の CHANGELOG は分析していません。このページが示すのは、リリースのメタデータ(バージョン、日付、リンク)だけです。",
      detail: "この更新の分析は記録されていません。分析の対象は、そのバージョンのタグに固定した公式 CHANGELOG です。その CHANGELOG にはこのバージョンの節がなく、分析できる変更の説明がありませんでした。記録された理由によれば、後の CHANGELOG にはこのバージョンの節がありますが、分析は 1 バージョンにつき 1 コミットで行うため分析しておらず、後のコミットから分析するかどうかは人間による方針判断が必要です。このページは、このバージョンに変更がないと言っているわけではありません。",
    },
  },
  NO_CHANGELOG_FILE: {
    en: {
      summary: "No analysis. There is no CHANGELOG file at this version's tag. The recorded reason says a later CHANGELOG has a section for this version, but the analysis uses one commit per version and later CHANGELOGs were not analyzed. This page shows only the release metadata (version, date, link).",
      detail: "No analysis is recorded for this update. The analysis reads the official CHANGELOG pinned at the version's tag. The repository has no CHANGELOG file at this tag, so there was no change description to analyze. The recorded reason says a later CHANGELOG has a section for this version, but the analysis uses one commit per version, so it was not analyzed, and analyzing from a later commit needs a human policy decision. This page does not say the version has no changes.",
    },
    ja: {
      summary: "分析なし。このバージョンのタグ時点には CHANGELOG のファイルがありません。記録された理由によれば、後の CHANGELOG にはこのバージョンの節がありますが、分析は 1 バージョンにつき 1 コミットで行うため、後の CHANGELOG は分析していません。このページが示すのは、リリースのメタデータ(バージョン、日付、リンク)だけです。",
      detail: "この更新の分析は記録されていません。分析の対象は、そのバージョンのタグに固定した公式 CHANGELOG です。このタグ時点のリポジトリには CHANGELOG のファイルがなく、分析できる変更の説明がありませんでした。記録された理由によれば、後の CHANGELOG にはこのバージョンの節がありますが、分析は 1 バージョンにつき 1 コミットで行うため分析しておらず、後のコミットから分析するかどうかは人間による方針判断が必要です。このページは、このバージョンに変更がないと言っているわけではありません。",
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
