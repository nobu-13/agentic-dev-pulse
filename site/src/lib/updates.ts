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
 * Featured Update rule: the newest published_date wins. A tie goes to an ANALYZED item over any other state,
 * then to the smaller update_id. Undated items rank below dated ones. Deterministic for a given data set.
 */
export function pickFeatured<T extends { update_id: string; published_date: { value: string } | null; state: string }>(items: T[]): T | null {
  if (items.length === 0) return null;
  const rank = (i: T) => [i.published_date?.value ?? "", i.state === "ANALYZED" ? 1 : 0] as const;
  return [...items].sort((a, b) => {
    const [da, sa] = rank(a);
    const [db, sb] = rank(b);
    if (da !== db) return da < db ? 1 : -1;
    if (sa !== sb) return sa < sb ? 1 : -1;
    return a.update_id < b.update_id ? -1 : a.update_id > b.update_id ? 1 : 0;
  })[0];
}
