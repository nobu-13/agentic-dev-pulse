import fs from "node:fs";
import path from "node:path";
import { repoRoot } from "./packages";

/**
 * Verified facts about where the CHANGELOG section of a metadata-only version can be found (packages/<id>/metadata-only-evidence.json).
 * The recorded reason of such a record says "a CHANGELOG at a later commit has a section" and does not name the commit. An entry names it, with the line,
 * so a reader or auditor can check it. Shared page content, not an approved record. Round 5 (independent review EN C1).
 */
export interface MetadataOnlyEvidence {
  version: string;
  verifiedOn: string;
  laterTag: string;
  laterCommit: string;
  line: number;
  heading: string;
  ownCommit: string;
  ownFirstHeading: string;
  absentAt: string[];
  url: string;
}

type Json = Record<string, unknown>;
const isObj = (v: unknown): v is Json => typeof v === "object" && v !== null && !Array.isArray(v);
const str = (v: unknown): string => (typeof v === "string" ? v : "");
const SHA = /^[0-9a-f]{40}$/;

export function parseMetadataOnlyEvidence(raw: unknown): Map<string, MetadataOnlyEvidence> {
  const out = new Map<string, MetadataOnlyEvidence>();
  if (!isObj(raw) || !isObj(raw.entries)) return out;
  for (const [id, e] of Object.entries(raw.entries)) {
    if (!isObj(e) || !isObj(e.later_section) || !isObj(e.own_tag_commit)) continue;
    const ls = e.later_section;
    const own = e.own_tag_commit;
    const line = ls.line;
    if (!SHA.test(str(ls.commit)) || !SHA.test(str(own.commit)) || typeof line !== "number" || !Number.isInteger(line) || line < 1) continue;
    if (!str(ls.tag) || !str(ls.heading) || !str(own.first_heading) || str(ls.path) !== "CHANGELOG.md") continue;
    const absent = Array.isArray(e.absent_at) ? e.absent_at.filter((x): x is string => typeof x === "string" && /^v\d+(\.\d+)*$/.test(x)) : [];
    const url = str(ls.url);
    if (!url.startsWith("https://github.com/") || !url.includes(`/blob/${str(ls.commit)}/CHANGELOG.md#L${line}`)) continue;
    out.set(id, {
      version: str(e.version), verifiedOn: str(e.verified_on), laterTag: str(ls.tag), laterCommit: str(ls.commit), line, heading: str(ls.heading),
      ownCommit: str(own.commit), ownFirstHeading: str(own.first_heading), absentAt: absent,
      url,
    });
  }
  return out;
}

export function loadMetadataOnlyEvidence(packageId: string, root: string | null = repoRoot()): Map<string, MetadataOnlyEvidence> {
  if (!root || !/^[a-z0-9-]+$/.test(packageId)) return new Map();
  try {
    return parseMetadataOnlyEvidence(JSON.parse(fs.readFileSync(path.join(root, "packages", packageId, "metadata-only-evidence.json"), "utf8")));
  } catch {
    return new Map();
  }
}

/** "v0.1.7, v0.1.8 and v1.0.0" */
export function joinList(items: string[], and: string): string {
  return items.length <= 1 ? items.join("") : `${items.slice(0, -1).join(", ")} ${and} ${items[items.length - 1]}`;
}
