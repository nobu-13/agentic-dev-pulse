import { matchesSearch, withinPeriod, type Period } from "./updates";

export interface Filterable {
  package: string;
  categories: string[];
  state?: string;
  /** Optional fields used by the Latest Updates filters. */
  product?: string;
  type?: string;
  /** published_date value, for the period filter. */
  date?: string | null;
  /** Pre-built search text (see searchText in updates.ts). */
  searchText?: string;
}

export interface FilterState {
  package: string;
  category: string;
  /** Optional analysis state filter. */
  state?: string;
  product?: string;
  type?: string;
  period?: Period;
  search?: string;
  /** Reference date for the period filter. Defaults to the current time. */
  now?: Date;
}

/** "" or undefined means no filter for that field. */
export function matchesFilter(item: Filterable, f: FilterState): boolean {
  if (f.package && item.package !== f.package) return false;
  if (f.category && !item.categories.includes(f.category)) return false;
  if (f.state && item.state !== f.state) return false;
  if (f.product && item.product !== f.product) return false;
  if (f.type && item.type !== f.type) return false;
  if (f.period && f.period !== "all" && !withinPeriod(item.date, f.period, f.now ?? new Date())) return false;
  if (f.search && !matchesSearch(item.searchText ?? "", f.search)) return false;
  return true;
}

export function filterItems<T extends Filterable>(items: T[], f: FilterState): T[] {
  return items.filter((i) => matchesFilter(i, f));
}

export function uniqueSorted(values: string[]): string[] {
  return [...new Set(values.filter((v) => v !== ""))].sort();
}

export function itemCategories(i: { primary_category: string | null; related_categories: string[] }): string[] {
  return uniqueSorted([...(i.primary_category ? [i.primary_category] : []), ...i.related_categories]);
}
