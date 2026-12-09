// Frontend display metadata. Ids, URLs and the data contract never change; only what a reader sees.
// A package or division that is not listed here still gets a readable name (see lib/display.ts).

/** Names for package ids whose package definition has no usable display name. */
export const PACKAGE_NAMES: Record<string, string> = { aidlc: "AI-DLC", kiro: "Kiro" };

/** Names for product divisions (the keys of a package definition "divisions" object). */
export const DIVISION_NAMES: Record<string, string> = { ide: "IDE", cli: "CLI", web: "Web", crew: "Crew", powers: "Powers" };
