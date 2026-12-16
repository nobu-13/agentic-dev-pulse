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
 * `parts` holds only the components the value really has: [year], [year, month], [year, month, day] or
 * [year, month, day, seconds of day]. Nothing is filled in: an absent month, day or time is never given a value.
 * `precision` is 1 year, 2 month, 3 day, 4 day and time (equal to parts.length). Null for a value that is not a date.
 */
export function dateKey(value: string | null | undefined): { parts: number[]; precision: 1 | 2 | 3 | 4 } | null {
  if (!value || !parseDateValue(value)) return null;
  const m = /^(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?(?:[T ](\d{2}):(\d{2})(?::(\d{2}))?)?/.exec(value.trim())!;
  const parts = [Number(m[1])];
  if (m[2] !== undefined) parts.push(Number(m[2]));
  if (m[2] !== undefined && m[3] !== undefined) parts.push(Number(m[3]));
  if (parts.length === 3 && m[4] !== undefined) parts.push(Number(m[4]) * 3600 + Number(m[5]) * 60 + Number(m[6] ?? 0));
  return { parts, precision: parts.length as 1 | 2 | 3 | 4 };
}

/** Compares two dates only on the components both have. 0 means they overlap (one may contain the other) or are equal. */
function overlapOrder(ka: { parts: number[] }, kb: { parts: number[] }): number {
  const n = Math.min(ka.parts.length, kb.parts.length);
  for (let i = 0; i < n; i++) if (ka.parts[i] !== kb.parts[i]) return ka.parts[i] < kb.parts[i] ? -1 : 1;
  return 0;
}

/** True when both are dates and neither is clearly before the other (equal, or one is a less precise form of the other). */
export function datesOverlap(a: string | null | undefined, b: string | null | undefined): boolean {
  const ka = dateKey(a);
  const kb = dateKey(b);
  return !!ka && !!kb && overlapOrder(ka, kb) === 0;
}

/**
 * Comparator for lists that show the newest first (direction "newest") or the oldest first ("oldest").
 * No missing month, day or time is guessed. Rule, in order:
 * 1. a dated item comes before an undated one in both directions;
 * 2. dates are compared only on the components both values have, so 2026-05 and 2026-05-20 overlap and do not decide;
 * 3. overlapping dates: the more precise one comes first in both directions (2026-05-20 and 2026-05-01 before 2026-05);
 * 4. the caller's tie-breaker (update_id). Returns 0 only for equal precision and equal components.
 * This is a total order (a less precise date sorts after every more precise date it contains), so Array.sort gives the same
 * result for any input order.
 */
export function compareDates(a: string | null | undefined, b: string | null | undefined, dir: "newest" | "oldest" = "newest"): number {
  const ka = dateKey(a);
  const kb = dateKey(b);
  if (!ka || !kb) return ka ? -1 : kb ? 1 : 0;
  const o = overlapOrder(ka, kb);
  if (o !== 0) return o * (dir === "newest" ? -1 : 1);
  return kb.precision - ka.precision;
}

/**
 * Parses a release version such as "v2.11.0", "1.0.1" or "2.1.0-rc.1" into numeric parts and an optional pre-release text.
 * Returns null when the text has no leading numeric dotted version (for example a commit hash or free text).
 */
export function parseVersion(v: string | null | undefined): { parts: number[]; pre: string } | null {
  const m = /^v?(\d+(?:\.\d+)*)(?:-([0-9A-Za-z.-]+))?(?:\+.*)?$/.exec((v ?? "").trim());
  if (!m) return null;
  return { parts: m[1].split(".").map(Number), pre: m[2] ?? "" };
}

/**
 * Comparator by version only. It never looks at dates, so an item without a published date (Tag-only) is ordered by its tag
 * and no date is invented for it. A parseable version comes before an unparseable or missing one in both directions.
 * Numeric parts are compared left to right (missing parts count as 0); a pre-release is lower than the same release.
 * "newest" puts the highest version first.
 */
export function compareVersions(a: string | null | undefined, b: string | null | undefined, dir: "newest" | "oldest" = "newest"): number {
  const pa = parseVersion(a);
  const pb = parseVersion(b);
  if (!pa || !pb) return pa ? -1 : pb ? 1 : 0;
  let o = 0;
  for (let i = 0; i < Math.max(pa.parts.length, pb.parts.length) && o === 0; i++) o = Math.sign((pa.parts[i] ?? 0) - (pb.parts[i] ?? 0));
  if (o === 0 && pa.pre !== pb.pre) o = pa.pre === "" ? 1 : pb.pre === "" ? -1 : pa.pre < pb.pre ? -1 : 1;
  return o === 0 ? 0 : dir === "newest" ? -o : o;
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
  /** Claims of class PRODUCT_AWS_DEPENDENCY (TDC WP4). Not part of the three displayed counts. */
  dependency?: number;
}

/**
 * The impact bucket of a claim for counts and badges. A claim's `aws_impact_class` (taxonomy, Phase 1.1) wins over the legacy
 * `classification` when present. Upstream CI/CD, product dependency and "not stated" claims state no effect on the reader's AWS
 * environment, so they count in no bucket. Records without `aws_impact_class` behave exactly as before.
 */
export function impactBucket(c: Pick<Claim, "classification" | "aws_impact_class">): "direct" | "contextual" | "unknown" | null {
  if (c.aws_impact_class) {
    switch (c.aws_impact_class) {
      case "DIRECT_USER_AWS_IMPACT": return "direct";
      // PRODUCT_AWS_DEPENDENCY (the product uses an AWS service, no stated effect on the user's AWS resources) is counted separately by dependencyCount.
      case "AWS_DEVELOPER_CONTEXT": return "contextual";
      case "UNDETERMINED": return "unknown";
      default: return null;
    }
  }
  return c.classification === "DIRECT_IMPACT" ? "direct" : c.classification === "CONTEXTUAL_IMPACT" ? "contextual" : c.classification === "UNKNOWN" ? "unknown" : null;
}

/** Counts claims by impact bucket. Null when no claim carries a classification, so the UI omits the counts. */
export function changeCounts(detail: Pick<Detail, "record"> | undefined): ChangeCounts | null {
  if (!detail) return null;
  const claims: Claim[] = detail.record.claims;
  if (claims.every((c) => !c.classification)) return null;
  const n = (k: "direct" | "contextual" | "unknown") => claims.filter((c) => c.classification && impactBucket(c) === k).length;
  const dependency = claims.filter((c) => c.aws_impact_class === "PRODUCT_AWS_DEPENDENCY").length;
  return { direct: n("direct"), contextual: n("contextual"), unknown: n("unknown"), ...(dependency > 0 ? { dependency } : {}) };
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
 * Featured Update rule: the newest published_date wins. A date that is clearly older than another dated item is out
 * (compareDates compares only the components both dates have; no missing month or day is guessed). Among the items left,
 * whose dates are the newest or overlap the newest (for example 2026-05 and 2026-05-20), an ANALYZED item beats any
 * other state, then the more precise date wins, then the smaller update_id. Undated items rank below dated ones.
 * Deterministic for a given data set, independent of input order.
 */
export function pickFeatured<T extends { update_id: string; published_date: { value: string } | null; state: string }>(items: T[]): T | null {
  if (items.length === 0) return null;
  const date = (x: T) => x.published_date?.value;
  const open = items.filter((x) => !items.some((y) => y !== x && dateKey(date(y)) && (!dateKey(date(x)) || (!datesOverlap(date(x), date(y)) && compareDates(date(y), date(x), "newest") < 0))));
  return [...open].sort((a, b) => {
    const sa = a.state === "ANALYZED" ? 1 : 0;
    const sb = b.state === "ANALYZED" ? 1 : 0;
    if (sa !== sb) return sb - sa;
    const byDate = compareDates(date(a), date(b), "newest");
    if (byDate !== 0) return byDate;
    return a.update_id < b.update_id ? -1 : a.update_id > b.update_id ? 1 : 0;
  })[0];
}
