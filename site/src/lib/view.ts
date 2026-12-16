import { giscus } from "../config/community";
import type { Claim, Detail, Evidence, ViewItem } from "./types";
import { changeCounts, compareDates, compareVersions, type ChangeCounts } from "./updates";

/** Replaces {name} placeholders. Used for strings that carry a count. */
export function fmt(s: string, v: Record<string, string | number>): string {
  return s.replace(/\{(\w+)\}/g, (_, k: string) => String(v[k] ?? ""));
}

export interface KindCounts {
  FACT: number;
  INFERENCE: number;
  UNKNOWN: number;
}

export function kindCounts(claims: Pick<Claim, "kind">[]): KindCounts {
  const n = (k: Claim["kind"]) => claims.filter((c) => c.kind === k).length;
  return { FACT: n("FACT"), INFERENCE: n("INFERENCE"), UNKNOWN: n("UNKNOWN") };
}

export interface TotalCounts extends ChangeCounts {
  total: number;
}

/** Sums classification counts of several records. Null when no record has a classified claim, so no bar is drawn. */
export function sumCounts(list: (ChangeCounts | null)[]): TotalCounts | null {
  const real = list.filter((c): c is ChangeCounts => c !== null);
  if (real.length === 0) return null;
  const direct = real.reduce((a, c) => a + c.direct, 0);
  const contextual = real.reduce((a, c) => a + c.contextual, 0);
  const unknown = real.reduce((a, c) => a + c.unknown, 0);
  return { direct, contextual, unknown, total: direct + contextual + unknown };
}

export function countsFor(items: ViewItem[], details: Map<string, Detail>): TotalCounts | null {
  return sumCounts(items.map((i) => changeCounts(details.get(i.update_id))));
}

/**
 * Latest last_verified_at of the items, or null when there are none. Compared as instants (Date.parse), not as text,
 * because timestamps may carry different offsets ("Z" or "+09:00"). A value that is not a timestamp is ignored.
 */
export function lastChecked(items: { last_verified_at: string }[]): string | null {
  let best: { value: string; ms: number } | null = null;
  for (const i of items) {
    const ms = Date.parse(i.last_verified_at);
    if (!i.last_verified_at || Number.isNaN(ms)) continue;
    if (!best || ms > best.ms) best = { value: i.last_verified_at, ms };
  }
  return best?.value ?? null;
}

/** The Discussions page 404s until a human enables Discussions on the repository. The link is shown only when giscus is enabled (the same switch). */
export function discussionsUrl(slug: string, enabled: boolean = communityEnabled()): string {
  return slug && enabled ? `https://github.com/${slug}/discussions` : "";
}

/** A repository value of the form owner/name is a GitHub repository. Anything else gives no link. */
export function githubRepoUrl(repo: string): string {
  return /^[\w.-]+\/[\w.-]+$/.test(repo) ? `https://github.com/${repo}` : "";
}

/** Evidence references without repeats (same url and locator), in first-seen order. */
export function dedupeEvidence(list: Evidence[]): Evidence[] {
  const seen = new Set<string>();
  return list.filter((e) => {
    const k = `${e.url}\u0000${e.locator}`;
    if (seen.has(k)) return false;
    seen.add(k);
    return true;
  });
}

/** [value, count] pairs sorted by value. */
export function countBy(values: string[]): [string, number][] {
  const m = new Map<string, number>();
  for (const v of values) if (v) m.set(v, (m.get(v) ?? 0) + 1);
  return [...m.entries()].sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
}

export type SortDir = "newest" | "oldest";
export type ListSort = SortDir | "version" | "version-asc";

/** Sort by version only (highest first for "version", lowest first for "version-asc"). Items without a parseable version come last. Ties keep the update_id order. */
export function sortByVersion<T extends { version: string | null; id: string }>(rows: T[], dir: "version" | "version-asc"): T[] {
  return [...rows].sort((a, b) => compareVersions(a.version, b.version, dir === "version" ? "newest" : "oldest") || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
}

/** Date order for "newest"/"oldest", version order for "version"/"version-asc". The two orders are never mixed. */
export function sortRows<T extends { date: string | null; version: string | null; id: string }>(rows: T[], sort: ListSort): T[] {
  return sort === "version" || sort === "version-asc" ? sortByVersion(rows, sort) : sortByDate(rows, sort);
}

/**
 * Sort by published date with the documented rule of compareDates. Undated items come last in both directions (no date is invented for them).
 * Among undated items the order follows their version in the same direction (newest: highest version first), so a Tag-only list reads v2.6.18 before
 * v2.1.1 instead of in id order (JA-010). Ties keep the update_id order.
 */
export function sortByDate<T extends { date: string | null; id: string; version?: string | null }>(rows: T[], dir: SortDir): T[] {
  return [...rows].sort((a, b) => {
    const byDate = compareDates(a.date, b.date, dir);
    if (byDate !== 0) return byDate;
    if (!a.date && !b.date) {
      const byVersion = compareVersions(a.version, b.version, dir);
      if (byVersion !== 0) return byVersion;
    }
    return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
  });
}

export const PAGE_SIZE = 10;

export interface Page<T> {
  rows: T[];
  page: number;
  pages: number;
}

/** 1-based page of a list. The page number is clamped into range. */
export function paginate<T>(list: T[], page: number, size = PAGE_SIZE): Page<T> {
  const pages = Math.max(1, Math.ceil(list.length / size));
  const p = Math.min(Math.max(1, Math.floor(page) || 1), pages);
  return { rows: list.slice((p - 1) * size, p * size), page: p, pages };
}

export type ReviewKind = "pending" | "approved" | "published" | "other";
export function reviewKind(status: string): ReviewKind {
  return status === "REVIEW_REQUIRED" ? "pending" : status === "APPROVED" ? "approved" : status === "PUBLISHED" ? "published" : "other";
}

/** Percent widths of the three classification segments. Segments with a zero count are left out. */
export function barSegments(c: ChangeCounts): { key: "direct" | "contextual" | "unknown"; count: number }[] {
  return (["direct", "contextual", "unknown"] as const).map((key) => ({ key, count: c[key] })).filter((s) => s.count > 0);
}

/** Line range of a source permalink as shown to people, "L12-L18" or "L12". Empty when the URL has no line anchor. */
export function lineRange(url: string): string {
  const m = /#(L\d+(?:-L\d+)?)$/.exec(url);
  return m ? m[1] : "";
}

/**
 * Name of an evidence location for readers. The stored locator can be a position inside the CHANGELOG section ("CHANGELOG.md:section-line-32"),
 * which does not match the file line the link opens. When the link carries a line anchor, readers get the file and that anchor ("CHANGELOG.md:L36").
 * Other locators are shown unchanged.
 */
export function readerLocator(e: { locator: string; url: string }): string {
  const range = lineRange(e.url);
  const m = /^(.*):section-line-\d+$/.exec(e.locator);
  return m && range ? `${m[1]}:${range}` : e.locator;
}

/** True for a version that exists only as a Git tag. Its date is not recorded because there is no GitHub Release. */
export function isTagOnly(x: { release_classification?: string; source_type?: string }): boolean {
  return x.release_classification === "TAG_ONLY" || x.source_type === "git_tag" || x.source_type === "github_tag";
}

/** The value when it is a well-formed https URL, otherwise "". Used before a record URL becomes a link. */
export function httpsUrl(value: string | null | undefined): string {
  if (!value) return "";
  try {
    return new URL(value).protocol === "https:" ? value : "";
  } catch {
    return "";
  }
}

/** Reader-facing date: a full timestamp is shown as its date (UTC). Nothing is added to a value that has no date. */
export function dateLabel(value: string): string {
  return /^\d{4}-\d{2}-\d{2}T/.test(value) ? value.slice(0, 10) : value;
}

/** A title that is only a version ("v0.1.0", metadata-only items) gets the package name in front so it reads on its own. */
export function displayTitle(title: string, version: string | null, pkgName: string): string {
  return version !== null && title.trim() === version ? `${pkgName} ${title.trim()}` : title;
}

export function communityEnabled(): boolean {
  return giscus.enabled && giscus.repo !== "" && giscus.repoId !== "";
}
