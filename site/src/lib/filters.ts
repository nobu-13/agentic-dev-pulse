export interface Filterable {
  package: string;
  categories: string[];
  state?: string;
}

export interface FilterState {
  package: string;
  category: string;
  /** Optional analysis state filter. */
  state?: string;
}

/** "" means no filter for that field. */
export function matchesFilter(item: Filterable, f: FilterState): boolean {
  if (f.package && item.package !== f.package) return false;
  if (f.category && !item.categories.includes(f.category)) return false;
  if (f.state && item.state !== f.state) return false;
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
