// Display names for package ids and product divisions. Ids, URLs and the data contract never change;
// only what a reader sees. One place, so no page hard-codes a name.

import { DIVISION_NAMES, PACKAGE_NAMES } from "../config/display-names";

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
