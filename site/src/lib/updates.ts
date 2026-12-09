import type { Claim, Detail, Lang, Localized } from "./types";

/** Period buckets for the Latest Updates filter. "all" means no date limit. */
export const PERIODS = ["all", "7d", "30d", "90d"] as const;
export type Period = (typeof PERIODS)[number];
const PERIOD_DAYS: Record<Exclude<Period, "all">, number> = { "7d": 7, "30d": 30, "90d": 90 };
const DAY_MS = 86_400_000;

/**
 * Build date as YYYY-MM-DD. Fixed once per build (module load) so every page of one build agrees.
 * ADP_BUILD_DATE overrides it for reproducible output. The client re-evaluates periods against the visitor's date.
 */
let buildDateValue: string | null = null;
export const buildDate = (): string => {
  if (!buildDateValue) {
    const env = process.env.ADP_BUILD_DATE;
    buildDateValue = env && /^\d{4}-\d{2}-\d{2}$/.test(env) ? env : new Date().toISOString().slice(0, 10);
  }
  return buildDateValue;
};

/** Parses YYYY, YYYY-MM or YYYY-MM-DD (optionally followed by a time) to the start of that period in UTC. */
export function parseDateValue(value: string | null | undefined): Date | null {
  if (!value) return null;
  const m = /^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?/.exec(value.trim());
  if (!m) return null;
  const d = new Date(Date.UTC(Number(m[1]), m[2] ? Number(m[2]) - 1 : 0, m[3] ? Number(m[3]) : 1));
  return Number.isNaN(d.getTime()) ? null : d;
}

/**
 * Ordering key of a date value that may be YYYY, YYYY-MM, YYYY-MM-DD, or a day followed by a time (THH:MM[:SS], read as UTC).
 * `ms` is the first moment the value can mean: an absent month or day counts as the lowest value for ORDERING ONLY.
 * Nothing is filled in for display, and no month, day or time is ever guessed into a date that people read.
 * `precision` is 1 year, 2 month, 3 day, 4 day and time. Null for a value that is not a date.
 */
export function dateKey(value: string | null | undefined): { ms: number; precision: 1 | 2 | 3 | 4 } | null {
  const base = parseDateValue(value);
  if (!value || !base) return null;
  const m = /^\d{4}(?:-(\d{2}))?(?:-(\d{2}))?(?:[T ](\d{2}):(\d{2})(?::(\d{2}))?)?/.exec(value.trim())!;
  const precision = m[3] !== undefined ? 4 : m[2] !== undefined ? 3 : m[1] !== undefined ? 2 : 1;
  const time = m[3] !== undefined ? (Number(m[3]) * 3600 + Number(m[4]) * 60 + Number(m[5] ?? 0)) * 1000 : 0;
  return { ms: base.getTime() + (precision === 4 ? time : 0), precision: precision as 1 | 2 | 3 | 4 };
}

/**
 * Comparator for lists that show the newest first (direction "newest") or the oldest first ("oldest").
 * Rule, in order: a dated item comes before an undated one in both directions; then the earliest possible moment
 * (see dateKey) decides, so 2026-05 sorts as 2026-05-01; if that is equal, the more precise date comes first in both
 * directions (2026-05-01 before 2026-05); then the caller's tie-breaker. Returns 0 only for a full tie.
 * This is a total order (transitive), so Array.sort gives the same result for any input order.
 */
export function compareDates(a: string | null | undefined, b: string | null | undefined, dir: "newest" | "oldest" = "newest"): number {
  const ka = dateKey(a);
  const kb = dateKey(b);
  if (!ka || !kb) return ka ? -1 : kb ? 1 : 0;
  if (ka.ms !== kb.ms) return (ka.ms < kb.ms ? -1 : 1) * (dir === "newest" ? -1 : 1);
  return kb.precision - ka.precision;
}

/** True when the date is not older than the period before `now`. Future dates count as inside. Undated items match only "all". */
export function withinPeriod(date: string | null | undefined, period: Period, now: Date): boolean {
  if (period === "all") return true;
  const d = parseDateValue(date);
  if (!d) return false;
  const nowDay = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
  return d.getTime() >= nowDay - PERIOD_DAYS[period] * DAY_MS;
}

export function isPeriod(v: string): v is Period {
  return (PERIODS as readonly string[]).includes(v);
}

/** Lowercase, NFKC-normalized text so full-width and half-width forms match. */
export function normalizeText(s: string): string {
  return s.normalize("NFKC").toLowerCase();
}

/** Every whitespace-separated term of the query must occur in the haystack. An empty query matches everything. */
export function matchesSearch(haystack: string, query: string): boolean {
  const terms = normalizeText(query).split(/\s+/).filter(Boolean);
  if (terms.length === 0) return true;
  const h = normalizeText(haystack);
  return terms.every((term) => h.includes(term));
}

export interface SearchableItem {
  title: Localized;
  summary: Localized;
  package: string;
  version: string | null;
}

/** Search text of an item in one language: title, summary, package and version. */
export function searchText(item: SearchableItem, lang: Lang): string {
  return [item.title[lang], item.summary[lang], item.package, item.version ?? ""].join("\n");
}

export function searchMatch(item: SearchableItem, query: string, lang: Lang): boolean {
  return matchesSearch(searchText(item, lang), query);
}

export interface ChangeCounts {
  direct: number;
  contextual: number;
  unknown: number;
}

/** Counts claims by impact classification. Null when no claim carries a classification, so the UI omits the counts. */
export function changeCounts(detail: Pick<Detail, "record"> | undefined): ChangeCounts | null {
  if (!detail) return null;
  const claims: Claim[] = detail.record.claims;
  const classified = claims.filter((c) => c.classification);
  if (classified.length === 0) return null;
  const n = (k: string) => classified.filter((c) => c.classification === k).length;
  return { direct: n("DIRECT_IMPACT"), contextual: n("CONTEXTUAL_IMPACT"), unknown: n("UNKNOWN") };
}

export interface UpdateRow {
  id: string;
  package: string;
  title: string;
  summary: string;
  version: string | null;
  date: string | null;
  state: string;
  counts: ChangeCounts | null;
}

export function toRow(
  item: { update_id: string; package: string; title: Localized; summary: Localized; version: string | null; published_date: { value: string } | null; state: string },
  detail: Pick<Detail, "record"> | undefined,
  lang: Lang,
): UpdateRow {
  return {
    id: item.update_id,
    package: item.package,
    title: item.title[lang],
    summary: item.summary[lang],
    version: item.version,
    date: item.published_date?.value ?? null,
    state: item.state,
    counts: changeCounts(detail),
  };
}

/**
 * Featured Update rule: the newest published_date wins (compareDates, so mixed precision is handled by one documented rule).
 * Dates that mean the same earliest moment tie: an ANALYZED item beats any other state, then the more precise date wins,
 * then the smaller update_id. Undated items rank below dated ones. Deterministic for a given data set.
 */
export function pickFeatured<T extends { update_id: string; published_date: { value: string } | null; state: string }>(items: T[]): T | null {
  if (items.length === 0) return null;
  return [...items].sort((a, b) => {
    const byDate = compareDates(a.published_date?.value, b.published_date?.value, "newest");
    if (byDate !== 0 && dateKey(a.published_date?.value)?.ms !== dateKey(b.published_date?.value)?.ms) return byDate;
    const sa = a.state === "ANALYZED" ? 1 : 0;
    const sb = b.state === "ANALYZED" ? 1 : 0;
    if (sa !== sb) return sb - sa;
    if (byDate !== 0) return byDate;
    return a.update_id < b.update_id ? -1 : a.update_id > b.update_id ? 1 : 0;
  })[0];
}
