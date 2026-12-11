export const RELEASE_CLASSES = ["FORMAL_RELEASE", "TAG_ONLY", "PRERELEASE", "DRAFT", "UNKNOWN"];
export const RECORD_KINDS = ["METADATA_ONLY"];

interface Marked {
  record_kind?: string;
  release_classification?: string;
}

/** Markers shown next to the analysis state. Tag-only is never shown as a formal Release. Absent fields show nothing. */
export function releaseMarkers(x: Marked): { tagOnly: boolean; metadataOnly: boolean } {
  return { tagOnly: x.release_classification === "TAG_ONLY", metadataOnly: x.record_kind === "METADATA_ONLY" };
}

const READER_KINDS = ["GIT_TAG_COMMIT"];

/** The reader-facing reference of a record when its data carries a well-formed one: https, a known kind, a tag name and a 40-hex commit.
 * Anything else returns null and the caller keeps the plain source link. The classification is read from data, not from a product name. */
export function readerSource(x: unknown): { url: string; tag: string } | null {
  if (typeof x !== "object" || x === null) return null;
  const r = x as Record<string, unknown>;
  if (typeof r.kind !== "string" || !READER_KINDS.includes(r.kind) || typeof r.url !== "string" || typeof r.tag !== "string" || r.tag === "") return null;
  if (typeof r.commit_sha !== "string" || !/^[0-9a-f]{40}$/.test(r.commit_sha)) return null;
  try {
    const u = new URL(r.url);
    return u.protocol === "https:" && !u.pathname.includes("/releases/") && u.pathname.endsWith("/commit/" + r.commit_sha) ? { url: r.url, tag: r.tag } : null;
  } catch {
    return null;
  }
}
