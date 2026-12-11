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
