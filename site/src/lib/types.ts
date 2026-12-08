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
}

export interface Claim {
  claim_id: string;
  kind: "FACT" | "INFERENCE" | "UNKNOWN";
  text: Localized;
  evidence_refs: string[];
  basis?: string | null;
}

export interface Evidence {
  ref_id: string;
  url: string;
  locator: string;
  excerpt: string;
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
  discussion: { key: string; discussion_id: string | null; url?: string | null };
}

export interface AnalysisLabel {
  origin: string;
  ai_generated: boolean | null;
  accuracy: string;
  note?: string;
}

export interface DetailLabels {
  unofficial: boolean;
  data_origin: string;
  analysis: AnalysisLabel;
  preview_not_published: boolean;
}

export interface Detail {
  schema_version: string;
  record: DetailRecord;
  labels: DetailLabels;
}

/** A list entry joined with the category data that only the detail file carries. */
export interface ViewItem extends IndexItem {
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
