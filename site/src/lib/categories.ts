import { itemCategories } from "./filters";
import { ID_CATEGORY_RULES } from "../config/display-names";
import { kt } from "./product-view-i18n";
import type { Lang } from "./types";

/** Kiro categories shown in the article list filter, in display order. Powers is not listed: it has no source, so no article can belong to it. */
export const KIRO_CATEGORIES = ["ide", "cli", "web", "crew", "models", "general", "extensions", "mobile", "blog"] as const;

/** Category key derived from an update id by the rules of its package, or null. */
export function idCategoryOf(updateId: string, pkg: string): string | null {
  return ID_CATEGORY_RULES[pkg]?.find(([prefix]) => updateId.startsWith(prefix))?.[1] ?? null;
}

/** Categories used by the list filter: the record's own categories plus the Kiro category derived from the id. */
export function filterCategories(item: { update_id: string; package: string; primary_category: string | null; related_categories: string[] }): string[] {
  const own = itemCategories(item);
  const k = idCategoryOf(item.update_id, item.package);
  return k && !own.includes(k) ? [...own, k].sort() : own;
}

/** Orders category keys: the known Kiro categories first (fixed order), then any other key alphabetically. */
export function sortCategories(keys: string[]): string[] {
  const rank = (k: string) => { const i = (KIRO_CATEGORIES as readonly string[]).indexOf(k); return i < 0 ? KIRO_CATEGORIES.length : i; };
  return [...keys].sort((a, b) => rank(a) - rank(b) || a.localeCompare(b));
}

/** Display label of a category key (en: IDE, CLI, ...; ja: ブログ, モデル, ...). Other keys are shown as they are. */
export function categoryLabel(key: string, lang: Lang): string {
  return (KIRO_CATEGORIES as readonly string[]).includes(key) ? kt(lang).division[key] ?? key : key;
}
