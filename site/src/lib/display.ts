// Display names for package ids and product divisions. Ids, URLs and the data contract never change;
// only what a reader sees. One place, so no page hard-codes a name.

import { DIVISION_ICONS, DIVISION_NAMES, PACKAGE_DESCRIPTIONS, PACKAGE_NAMES, SOURCE_PHRASES } from "../config/display-names";
import type { Lang } from "./types";

/** "my-new_pkg" gives "My New Pkg". Used for ids with no known name, so a future package still reads well. */
export function prettifyId(id: string): string {
  return id
    .split(/[-_\s]+/)
    .filter(Boolean)
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

/**
 * Display name of a package. Order: the frontend metadata above, then a display name from the package
 * definition when it differs from the raw id, then the prettified id.
 */
export function packageDisplayName(id: string, definedName?: string): string {
  const known = PACKAGE_NAMES[id];
  if (known) return known;
  if (definedName && definedName.trim() !== "" && definedName.toLowerCase() !== id.toLowerCase()) return definedName;
  return prettifyId(id) || id;
}

/** Display name of a product division key (ide, cli, web, crew, powers, or a future key). */
export function divisionDisplayName(key: string): string {
  return DIVISION_NAMES[key] ?? (prettifyId(key) || key);
}

/** Icon name for a division key. Falls back to the generic package icon. */
export function divisionIcon(key: string): string {
  return DIVISION_ICONS[key] ?? "packages";
}

/** UI description of a package in one language, or null when none is defined (the page then uses a generic line). */
export function packageDescription(id: string, lang: Lang): string | null {
  return PACKAGE_DESCRIPTIONS[id]?.[lang] ?? null;
}

/**
 * Human-readable name of an information source. The package prefix of the id is removed, then the longest known word group
 * at the end is translated ("crew-git-tags" gives "Crew Git tags"). An id with no known words is prettified, never dropped.
 */
export function sourceDisplayName(sourceId: string, packageId: string, lang: Lang): string {
  const rest = sourceId.startsWith(`${packageId}-`) ? sourceId.slice(packageId.length + 1) : sourceId;
  const words = rest.split("-").filter(Boolean);
  for (let n = words.length; n >= 1; n--) {
    const key = words.slice(words.length - n).join("-");
    const phrase = SOURCE_PHRASES[key];
    if (phrase) {
      const lead = words.slice(0, words.length - n).join("-");
      return lead ? `${prettifyId(lead)} ${phrase[lang]}` : phrase[lang];
    }
  }
  return prettifyId(rest) || sourceId;
}

export type SourceKind = "github" | "feed" | "web" | "other";

/** Kind of a source from its method, for the icon. */
export function sourceKind(method: string): SourceKind {
  if (method === "GITHUB_API") return "github";
  if (method === "OFFICIAL_FEED") return "feed";
  if (method === "PERMITTED_WEB") return "web";
  return "other";
}

/**
 * Columns per row of the Product Lineup grid. Up to `max` products share one row. More products are split into rows of
 * equal length (7 gives 4 and 3, not 5 and 2), so the last row has no large empty gap. At least 1.
 */
export function lineupColumns(count: number, max = 5): number {
  if (count <= 1) return 1;
  return Math.ceil(count / Math.ceil(count / max));
}

/** Readable name of an update source type such as "github_release". Known values read as written by people. */
const TYPE_NAMES: Record<string, string> = { github_release: "GitHub release", git_tag: "Git tag", github_tag: "Git tag", changelog: "Changelog" };
export function typeDisplayName(type: string): string {
  return TYPE_NAMES[type] ?? (prettifyId(type.toLowerCase()) || type);
}
