import type { AnalysisState, Claim, QuickSummaryItem, ContextualImpact, Detail, Lang, Localized, SourceMetadataLike, ViewItem } from "./types";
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

/**
 * Reader label of a claim id for a link: "Specific changes 10" instead of the internal id "specific-changes-10" (round 5: internal ids are not reader text).
 * An id that does not follow "<section>-<number>" is returned unchanged.
 */
export function claimLabel(claimId: string, sectionLabels: Record<string, string>): string {
  const m = /^([a-z][a-z-]*)-(\d+)$/.exec(claimId);
  const label = m ? sectionLabels[m[1].replace(/-/g, "_")] : undefined;
  return m && label ? `${label} ${m[2]}` : claimId;
}

export const claimText = (c: Claim, lang: Lang): string => (c.text as Localized)[lang];

export type AwsImpactKey = "na" | "direct" | "dependency" | "contextual" | "undetermined" | "notStated" | "stated" | "unknown";

/**
 * Which AWS developer impact label an update gets. Direct impact beats contextual (inference only). A classified record with
 * neither, but with a claim whose impact cannot be determined, says "undetermined". Only a classified record with no claim
 * at all in those buckets says "notStated" (the source states no effect). The label never says "none": a missing statement
 * is not a statement of absence. An older record without classification can only say whether an impact was stated at all.
 */
export function awsImpactKey(state: string, counts: { direct: number; contextual: number; unknown?: number; dependency?: number } | null, stated: boolean): AwsImpactKey {
  if (state !== "ANALYZED") return "na";
  // TDC WP4: a stated product dependency on an AWS service (PRODUCT_AWS_DEPENDENCY, a FACT) is not "not stated"; it ranks below a direct impact.
  if (counts) return counts.direct > 0 ? "direct" : (counts.dependency ?? 0) > 0 ? "dependency" : counts.contextual > 0 ? "contextual" : (counts.unknown ?? 0) > 0 ? "undetermined" : "notStated";
  return stated ? "stated" : "unknown";
}

/**
 * TEMPLATE-LEVEL note (not a record field; review r7). Only `detail` is rendered, in the analysis-method card of the detail page. `summary` is NOT rendered: the approved
 * stored summary is shown as stored everywhere, so approval-check keeps binding reader-visible fields to the approved record. This wording needs human approval as a template change.
 * Reader text of a metadata-only record, chosen by the recorded reason code. The stored summary is generic ("limited to its release metadata").
 * Each code is phrased as recorded: NO_CHANGELOG_SECTION (the CHANGELOG at the tag has no section for the version) and NO_CHANGELOG_FILE (no CHANGELOG file at the tag).
 * The recorded reason for both says a CHANGELOG at a later commit has a section. The page attributes that to the pipeline's record and does not assert it itself
 * (round 4: for v0.1.5 no CHANGELOG pinned at v0.1.7 or later has the section; the one at the v0.1.6 tag commit does). Other reason codes keep the stored text (undefined here).
 */
const METADATA_ONLY: Record<string, Record<Lang, { summary: string; detail: string }>> = {
  NO_CHANGELOG_SECTION: {
    en: {
      summary: "No analysis. The CHANGELOG at this version's tag has no section for this version. The analysis reads only the CHANGELOG at the commit the tag points to (one commit per version). The analysis pipeline recorded a reason for this update: a CHANGELOG at a later commit has a section for this version. That later CHANGELOG was not analyzed. This page shows only the release metadata (version, date, link).",
      detail: "No analysis is recorded for this update. The analysis reads only the official CHANGELOG at the commit the version's tag points to (one commit per version). That CHANGELOG has no section for this version, so there was no change description to analyze. The analysis pipeline recorded a reason for this update: a CHANGELOG at a later commit has a section for this version. That later CHANGELOG was not analyzed, and analyzing it would need a human policy decision. This page does not say the version has no changes.",
    },
    ja: {
      summary: "分析なし。このバージョンのタグ時点の CHANGELOG には、このバージョンの節がありません。分析が読むのは、タグが指すコミットの CHANGELOG だけです(1 バージョンにつき 1 コミット)。分析パイプラインがこの更新に記録した理由は、後のコミットの CHANGELOG にこのバージョンの節がある、というものです。その後の CHANGELOG は分析していません。このページが示すのは、リリースのメタデータ(バージョン、日付、リンク)だけです。",
      detail: "この更新の分析は記録されていません。分析が読むのは、そのバージョンのタグが指すコミットの公式 CHANGELOG だけです(1 バージョンにつき 1 コミット)。その CHANGELOG にはこのバージョンの節がなく、分析できる変更の説明がありませんでした。分析パイプラインがこの更新に記録した理由は、後のコミットの CHANGELOG にこのバージョンの節がある、というものです。その後の CHANGELOG は分析しておらず、分析するには人間による方針判断が必要です。このページは、このバージョンに変更がないと言っているわけではありません。",
    },
  },
  NO_CHANGELOG_FILE: {
    en: {
      summary: "No analysis. There is no CHANGELOG file at this version's tag. The analysis reads only the CHANGELOG at the commit the tag points to (one commit per version). The analysis pipeline recorded a reason for this update: a CHANGELOG at a later commit has a section for this version. That later CHANGELOG was not analyzed. This page shows only the release metadata (version, date, link).",
      detail: "No analysis is recorded for this update. The analysis reads only the official CHANGELOG at the commit the version's tag points to (one commit per version). The repository has no CHANGELOG file at this tag, so there was no change description to analyze. The analysis pipeline recorded a reason for this update: a CHANGELOG at a later commit has a section for this version. That later CHANGELOG was not analyzed, and analyzing it would need a human policy decision. This page does not say the version has no changes.",
    },
    ja: {
      summary: "分析なし。このバージョンのタグ時点には CHANGELOG のファイルがありません。分析が読むのは、タグが指すコミットの CHANGELOG だけです(1 バージョンにつき 1 コミット)。分析パイプラインがこの更新に記録した理由は、後のコミットの CHANGELOG にこのバージョンの節がある、というものです。その後の CHANGELOG は分析していません。このページが示すのは、リリースのメタデータ(バージョン、日付、リンク)だけです。",
      detail: "この更新の分析は記録されていません。分析が読むのは、そのバージョンのタグが指すコミットの公式 CHANGELOG だけです(1 バージョンにつき 1 コミット)。このタグ時点のリポジトリには CHANGELOG のファイルがなく、分析できる変更の説明がありませんでした。分析パイプラインがこの更新に記録した理由は、後のコミットの CHANGELOG にこのバージョンの節がある、というものです。その後の CHANGELOG は分析しておらず、分析するには人間による方針判断が必要です。このページは、このバージョンに変更がないと言っているわけではありません。",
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

/** The CHANGELOG range an analysis read, from the record's own source metadata. Null for records without it (metadata-only, template). */
export interface ChangelogCoverage { first: number; last: number; sFirst: number; sLast: number; commit: string; gap: boolean }

export function changelogCoverage(rec: { source_metadata?: SourceMetadataLike }): ChangelogCoverage | null {
  const m = rec.source_metadata;
  const cc = m?.changelog_coverage;
  const ar = cc?.analyzed_range;
  const sr = cc?.section_range;
  const commit = m?.provenance?.tag_commit_sha;
  const num = (v: unknown): v is number => typeof v === "number" && Number.isInteger(v) && v > 0;
  if (!ar || !sr || typeof commit !== "string" || !/^[0-9a-f]{7,40}$/.test(commit)) return null;
  if (!num(ar.first_line) || !num(ar.last_line) || !num(sr.first_line) || !num(sr.last_line)) return null;
  const gap = Array.isArray(cc?.unanalyzed_ranges) && cc!.unanalyzed_ranges!.length > 0;
  return { first: ar.first_line, last: ar.last_line, sFirst: sr.first_line, sLast: sr.last_line, commit: commit.slice(0, 7), gap };
}

/** Terms that the articles use and the AI-DLC glossary does not define. Matched in the article text; shown with a note, never with an invented definition. */
const UNDEFINED_TERMS: [string, RegExp][] = [
  ["pin", /\bpin(?:s|ned|ning)?\b/i], ["park", /\bpark(?:s|ed|ing)?\b/i], ["land", /\bland(?:s|ed|ing)?\b/i], ["publish", /\bpublish(?:es|ed|ing)?\b/i],
  ["wave", /\bwaves?\b|ウェーブ/i], ["swarm", /\bswarm\b/i], ["ledger", /\bledger\b|台帳/i], ["shard", /\bshards?\b|シャード/i],
  ["Stop hook", /\bStop hook\b|Stop フック/i], ["preToolUse", /\bpreToolUse\b/], ["unit-major", /\bunit-major\b/],
];

const COMMON_WORDS = new Set(["Unit", "Scope", "Gate", "Claim", "Space", "Board", "Intent", "Fence", "Phase", "Engine", "Directive", "Sensor", "Worktree"]);

/**
 * Words that are also ordinary English ("scope and details cannot be determined", "a phase of the project"). The glossary defines them as
 * product terms, so a box entry needs evidence of the product sense in the text itself: a scope or phase name next to the word, or the flag/command form.
 * Plain capitalization is not enough (round 5: the v0.1.8 sentence "Scope and details cannot be determined" attached the Scope definition).
 */
const SCOPE_NAMES = "enterprise|feature|mvp|poc|bugfix|refactor|infra|security-patch|classic|workshop|express";
const PHASE_NAMES = "Initialization|Ideation|Inception|Construction|Operation";
const TERM_CONTEXT: Record<string, RegExp> = {
  Scope: new RegExp(
    `\\b(?:${SCOPE_NAMES})[\`'"]*\\s+scopes?\\b|\\bscopes?\\s+(?:\\w+\\s+){0,2}[\`'"]+(?:${SCOPE_NAMES})\\b|--scope\\b|/[a-z]+-scope\\b|\\bscope (?:file|registr)|\\bdefault scope\\b|(?:${SCOPE_NAMES})[\`'"]*(?:の)?\\s*スコープ|スコープ[^。\\n]{0,12}[\`'"]*(?:${SCOPE_NAMES})\\b`,
    "i",
  ),
  Phase: new RegExp(`\\b(?:${PHASE_NAMES})\\s+phase\\b|\\bphases?\\b[^.\\n]{0,40}\\b(?:${PHASE_NAMES})\\b|(?:${PHASE_NAMES})\\s*フェーズ`, "i"),
};

export function articleTerms(text: string, glossaryTerms: string[]): { defined: string[]; undefinedTerms: string[] } {
  const esc = (t: string) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  // Names (Harness, Bolt, Conductor, Guard Policy ...) match in any case with an optional plural s. Common words (Unit, Gate ...) only as written.
  // Words with an ordinary sense (Scope, Phase) need the product context above, in any case.
  const defined = glossaryTerms.filter((t) =>
    t === "AI-DLC" ? false
      : TERM_CONTEXT[t] ? TERM_CONTEXT[t].test(text)
        : new RegExp(`(?<![A-Za-z0-9-])${esc(t)}${COMMON_WORDS.has(t) ? "" : "s?"}(?![A-Za-z0-9-])`, COMMON_WORDS.has(t) ? "" : "i").test(text));
  const undefinedTerms = UNDEFINED_TERMS.filter(([, rx]) => rx.test(text)).map(([t]) => t);
  return { defined, undefinedTerms };
}
