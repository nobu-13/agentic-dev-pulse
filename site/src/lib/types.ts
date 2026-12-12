export type Lang = "en" | "ja";
export const LANGS: Lang[] = ["en", "ja"];

export interface Localized {
  en: string;
  ja: string;
}

export type DataOrigin = "REAL" | "SYNTHETIC" | "MIXED" | "NONE";

export interface DateInfo {
  value: string;
  precision: string;
  source: string;
}

/** A fixed git commit of an official tag, shown to readers instead of an identifier URL that looks like a GitHub Release page. */
export interface ReaderSource {
  kind: string;
  url: string;
  tag: string;
  commit_sha: string;
}

export interface IndexItem {
  update_id: string;
  package: string;
  title: Localized;
  summary: Localized;
  version: string | null;
  release_status: string | null;
  published_date: DateInfo | null;
  source_url: string;
  source_type: string;
  review_status: string;
  data_origin: string;
  analysis_origin: string | null;
  /** ANALYZED, INSUFFICIENT_SOURCES, TEMPLATE or NOT_ANALYZED. Older data omits it; the reader derives it. */
  analysis_state?: string;
  /** METADATA_ONLY: a facts-only entry with no analysis content. Absent for analyzed records. */
  record_kind?: string;
  /** FORMAL_RELEASE, TAG_ONLY, PRERELEASE, DRAFT or UNKNOWN. Absent for older data. */
  release_classification?: string;
  /** Reader-facing official reference of a Tag-only record (display only; source_url stays the internal identifier). */
  reader_source?: ReaderSource;
  last_verified_at: string;
}

export interface IndexWarning {
  code: string;
  update_id?: string;
  [k: string]: unknown;
}

export interface SiteIndex {
  schema_version: string;
  generated_at: string;
  preview_not_published: boolean;
  /** Positive published marker. Only a human-reviewed change to the repository data/ directory sets it to true. */
  published?: boolean;
  data_origin: DataOrigin;
  unofficial: boolean;
  whole_product_coverage: boolean;
  items: IndexItem[];
  warnings: IndexWarning[];
  /** True only for a reviewed withdrawal of every published item (publish-check checks the review marker and digest). */
  withdrawn_all?: boolean;
}

export interface Claim {
  claim_id: string;
  kind: "FACT" | "INFERENCE" | "UNKNOWN";
  text: Localized;
  evidence_refs: string[];
  basis?: string | null;
  /** Optional Japanese and English pair for `basis` (schema: basis_i18n). Older records only have the English `basis`. */
  basis_i18n?: Localized | null;
  classification?: ImpactClass;
  aws_impact_class?: AwsImpactClass;
  perspectives?: string[];
  contextual?: ContextualImpact;
  /** Optional. EXISTING_CONTEXT marks pre-existing behavior given as context, not a change in this version. */
  scope?: ClaimScope;
}

export type ClaimScope = "CHANGED_IN_VERSION" | "EXISTING_CONTEXT";
export type ActionNeeded = "REQUIRED" | "RECOMMENDED" | "NONE";

/** Layer 1 item: a short statement that points at claims of the technical sections. Optional; old records have none. */
export interface QuickSummaryItem {
  kind: "FACT" | "INFERENCE" | "UNKNOWN";
  text: Localized;
  claim_ids: string[];
  action_needed?: ActionNeeded;
}

export type ImpactClass = "DIRECT_IMPACT" | "CONTEXTUAL_IMPACT" | "UNKNOWN";
/** Phase 1.1 taxonomy (schemas/aws-impact-taxonomy.schema.json). Optional on a claim. */
export type AwsImpactClass =
  | "DIRECT_USER_AWS_IMPACT" | "PRODUCT_AWS_DEPENDENCY" | "UPSTREAM_REPO_CI_CD" | "AWS_DEVELOPER_CONTEXT" | "NOT_STATED" | "UNDETERMINED";

export interface ContextualImpact {
  reasoning: Localized;
  assumed_aws_context: Localized;
  applicability_conditions: Localized[];
  unverified_items: Localized[];
}

export interface Evidence {
  ref_id: string;
  url: string;
  locator: string;
  /** Absent for a reference link (reference_type LINK): the page then links to the pinned lines without quoting them. */
  excerpt?: string;
  reference_type?: "QUOTE" | "LINK";
  /** Commit the line numbers and the url (permalink) are relative to. Git-hosted sources only. */
  source_commit_sha?: string;
}

export interface UsageGuidance {
  id: string;
  text: Localized;
  constraints: Localized;
  evidence_refs: string[];
}

export interface DetailRecord {
  update_id: string;
  package: string;
  product?: string;
  title: Localized;
  summary: Localized;
  primary_category: string | null;
  related_categories: string[];
  version: string | null;
  published_date: DateInfo | null;
  retrieved_at: string;
  source_url: string;
  source_type: string;
  review_status: string;
  claims: Claim[];
  evidence_references: Evidence[];
  usage_guidance: UsageGuidance[];
  localized: Record<string, unknown>;
  /** Sources the record was built from (analyzed records). Metadata-only records carry none. */
  source_references?: { source_id?: string }[];
  discussion: { key: string; discussion_id: string | null; url?: string | null };
  /** Pipeline metadata of analyzed records (CHANGELOG range that was read, pinned commit). Absent for metadata-only records. */
  source_metadata?: SourceMetadataLike;
}

export interface SourceMetadataLike {
  changelog_coverage?: {
    analyzed_range?: { first_line?: number; last_line?: number };
    section_range?: { first_line?: number; last_line?: number };
    unanalyzed_ranges?: unknown[];
  };
  provenance?: { tag_commit_sha?: string };
}

export interface AnalysisLabel {
  origin: string;
  ai_generated: boolean | null;
  accuracy: string;
  note?: string;
  fact_accuracy?: string;
  status?: string;
  model?: { name?: string; produced_by?: string };
  prompt_version?: string;
  /** Field name to claim ids, written by the agentic merge. Absent for template records. */
  sections?: Record<string, string[]>;
  /** Layer 1, written by the agentic merge when the analysis has one. Absent for older records. */
  quick_summary?: QuickSummaryItem[];
}

export type AnalysisState = "ANALYZED" | "INSUFFICIENT_SOURCES" | "TEMPLATE" | "NOT_ANALYZED";

export interface DetailLabels {
  unofficial: boolean;
  data_origin: string;
  analysis: AnalysisLabel;
  preview_not_published: boolean;
  record_kind?: string;
  release_classification?: string;
  reader_source?: ReaderSource;
}

export interface Detail {
  schema_version: string;
  record: DetailRecord;
  labels: DetailLabels;
  /** Metadata-only records carry the recorded reason a version was not analyzed (adp.metadata_only.reason_for). */
  metadata_only_record?: { reason_not_analyzable?: { code?: string } };
}

/** A list entry joined with the category data that only the detail file carries. */
export interface ViewItem extends IndexItem {
  state: AnalysisState;
  /** True when the record states an AWS developer impact as FACT or INFERENCE. */
  awsImpactStated: boolean;
  primary_category: string | null;
  related_categories: string[];
}

export interface SiteData {
  index: SiteIndex;
  items: ViewItem[];
  details: Map<string, Detail>;
  /** Human-readable problems. Non-empty means something was skipped. */
  warnings: string[];
}
