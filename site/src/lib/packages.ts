import fs from "node:fs";
import path from "node:path";
import { packageDisplayName } from "./display";

export type SourceEnabled = "ENABLED" | "DISABLED" | "UNCONFIRMED";
/** Scope is a classification of the source (sources.json `classifications`), separate from permission and from collection. */
export type SourceScope = "IN_SCOPE" | "OUT_OF_SCOPE";
/** Collection status is separate from scope. `failed` and `complete` appear only when the source record says so. */
export type CollectionStatus = "uncollected" | "failed" | "partial" | "complete";
export const COLLECTION_STATUSES: readonly CollectionStatus[] = ["uncollected", "failed", "partial", "complete"];

/**
 * How the Sources list names a source. ENABLED: automation and publication are GRANTED. COLLECTION_TARGET: an enabled, in scope, eligible source whose permission is
 * UNCONFIRMED (collection-first: no explicit prohibition found; never recorded or shown as granted). EXCLUDED: not collected (out of scope, disabled, or a permission is NOT_GRANTED).
 * PENDING: anything else (a source that is neither enabled nor excluded by the registry).
 */
export type SourceDisplay = "ENABLED" | "COLLECTION_TARGET" | "EXCLUDED" | "PENDING";

export interface SourceView {
  id: string;
  role: string;
  method: string;
  /** First endpoint URL, or null when the source has none. */
  endpoint: string | null;
  /** ENABLED only when automation and publication are both GRANTED. NOT_GRANTED in either gives DISABLED. Otherwise UNCONFIRMED. */
  enabled: SourceEnabled;
  /** Label of the Sources list (see SourceDisplay). Display only: it grants nothing. */
  display: SourceDisplay;
  /** Details for the expandable part of the Information Sources list. Display only; none of them changes the state above. */
  provider: string;
  /** Every endpoint of the source, as written in sources.json. */
  endpoints: string[];
  termsUrl: string | null;
  /** Permission states as written in sources.json (GRANTED, NOT_GRANTED, UNCONFIRMED, or empty). */
  automation: string;
  publication: string;
  eligibility: string;
  /** IN_SCOPE or OUT_OF_SCOPE, from the classification (inline or top-level map). Derived like adp.registry.source_scope when absent. */
  scope: SourceScope;
  /** Optional explicit collection status recorded for the source. Absent means it is derived from published data. */
  collectionOverride?: CollectionStatus;
  /** Texts of the conditions that are not yet satisfied. */
  openConditions: string[];
}

export interface DivisionView {
  key: string;
  verifiedInPhase1: boolean;
  requiredForPackage: boolean;
  sourceIds: string[];
  note: string;
  /** Optional Japanese note (package.json `note_ja`). */
  noteJa?: string;
}

export interface PackageView {
  id: string;
  displayName: string;
  product: string;
  repository: string;
  repositoryNote: string;
  /** Optional Japanese text (package.json `repository_note_ja`). */
  repositoryNoteJa?: string;
  sourceIds: string[];
  wholeProductCoverage: boolean;
  /** Present only when the package definition lists divisions. */
  divisions?: DivisionView[];
  sources: SourceView[];
  /** False for a package seen only in the loaded items. It then has minimal fields. */
  defined: boolean;
}

type Json = Record<string, unknown>;
const isObj = (v: unknown): v is Json => typeof v === "object" && v !== null && !Array.isArray(v);
const str = (v: unknown, d = ""): string => (typeof v === "string" ? v : d);
const strs = (v: unknown): string[] => (Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : []);

export function sourceEnabled(src: Json): SourceEnabled {
  const state = (k: string) => (isObj(src[k]) ? str((src[k] as Json).state) : "");
  const a = state("automation_permission");
  const p = state("publication_permission");
  if (a === "GRANTED" && p === "GRANTED") return "ENABLED";
  if (a === "NOT_GRANTED" || p === "NOT_GRANTED") return "DISABLED";
  return "UNCONFIRMED";
}

export function sourceDisplay(src: Json, enabled: SourceEnabled, scope: SourceScope): SourceDisplay {
  if (enabled === "ENABLED") return "ENABLED";
  if (enabled === "DISABLED" || scope === "OUT_OF_SCOPE" || str(src.eligibility_status) === "EXCLUDED") return "EXCLUDED";
  if (src.enabled === true && str(src.eligibility_status) === "ELIGIBLE") return "COLLECTION_TARGET";
  return src.enabled === false ? "EXCLUDED" : "PENDING";
}

function permissionState(src: Json, key: string): string {
  return isObj(src[key]) ? str((src[key] as Json).state) : "";
}

/** First https terms URL of the source, or null. A non-https value is never returned, so it can never become a link. */
function termsUrl(src: Json): string | null {
  const list = Array.isArray(src.terms_urls) ? src.terms_urls : [];
  for (const t of list) if (isObj(t) && /^https:\/\//.test(str(t.url))) return str(t.url);
  return null;
}

/** Mirrors adp.registry.source_scope: the explicit classification wins, else EXCLUDED or mvp_adoption OUT_OF_SCOPE is out of scope. */
export function sourceScope(src: Json, classifications: Json = {}): SourceScope {
  const inline = isObj(src.classification) ? src.classification : null;
  const mapped = isObj(classifications[str(src.source_id)]) ? (classifications[str(src.source_id)] as Json) : null;
  for (const c of [inline, mapped]) if (c && (c.scope === "IN_SCOPE" || c.scope === "OUT_OF_SCOPE")) return c.scope;
  return str(src.eligibility_status) === "EXCLUDED" || str(src.mvp_adoption) === "OUT_OF_SCOPE" ? "OUT_OF_SCOPE" : "IN_SCOPE";
}

function collectionOverride(src: Json, classifications: Json): CollectionStatus | undefined {
  const c = isObj(src.classification) ? src.classification : isObj(classifications[str(src.source_id)]) ? (classifications[str(src.source_id)] as Json) : null;
  const v = c ? c.collection_status : undefined;
  return (COLLECTION_STATUSES as readonly unknown[]).includes(v) ? (v as CollectionStatus) : undefined;
}

/**
 * Collection status of one source. An explicit record wins. Otherwise published data means `partial` (a published sample is
 * never taken as a complete record) and no published data means `uncollected`. Permission and scope never imply collection.
 */
export function collectionStatus(published: number, override?: CollectionStatus): CollectionStatus {
  if (override) return override;
  return published > 0 ? "partial" : "uncollected";
}

/** Aggregate of several statuses: all equal keeps it, any failure with no data is failed, otherwise anything collected is partial. */
export function aggregateCollection(list: CollectionStatus[]): CollectionStatus {
  if (list.length === 0 || list.every((x) => x === "uncollected")) return "uncollected";
  if (list.every((x) => x === "complete")) return "complete";
  if (list.every((x) => x === "uncollected" || x === "failed")) return "failed";
  return "partial";
}

export interface Completeness {
  /** Whole-package status. `complete` only when the package declares whole product coverage and every division is complete. */
  overall: CollectionStatus;
  divisions: { key: string; status: CollectionStatus }[];
}

/** Overall package completeness and per-division completeness, kept apart so one division never stands for the product. */
export function packageCompleteness(
  pkg: { wholeProductCoverage: boolean; divisions?: DivisionView[]; sources: SourceView[] },
  published: Map<string, number>,
): Completeness {
  const byId = new Map(pkg.sources.map((s) => [s.id, s]));
  const of = (ids: string[]): CollectionStatus =>
    aggregateCollection(ids.filter((i) => byId.get(i)?.scope !== "OUT_OF_SCOPE").map((i) => collectionStatus(published.get(i) ?? 0, byId.get(i)?.collectionOverride)));
  const divisions = (pkg.divisions ?? []).map((d) => ({ key: d.key, status: of(d.sourceIds) }));
  let overall = aggregateCollection(divisions.map((d) => d.status));
  if (overall === "complete" && !pkg.wholeProductCoverage) overall = "partial";
  if (divisions.length === 0) overall = aggregateCollection(pkg.sources.filter((s) => s.scope !== "OUT_OF_SCOPE").map((s) => collectionStatus(published.get(s.id) ?? 0, s.collectionOverride)));
  if (overall === "complete" && !pkg.wholeProductCoverage) overall = "partial";
  return { overall, divisions };
}

export function parseSources(raw: unknown): Map<string, SourceView[]> {
  const out = new Map<string, SourceView[]>();
  const list = isObj(raw) && Array.isArray(raw.sources) ? raw.sources : [];
  const classifications: Json = isObj(raw) && isObj(raw.classifications) ? raw.classifications : {};
  for (const s of list) {
    if (!isObj(s) || !str(s.source_id) || !str(s.package_id)) continue;
    const endpoints = strs(s.endpoints);
    const enabled = sourceEnabled(s);
    const scope = sourceScope(s, classifications);
    const view: SourceView = {
      id: str(s.source_id),
      role: str(s.role),
      method: str(s.method),
      endpoint: endpoints[0] ?? null,
      enabled,
      display: sourceDisplay(s, enabled, scope),
      provider: str(s.provider),
      endpoints,
      termsUrl: termsUrl(s),
      automation: permissionState(s, "automation_permission"),
      publication: permissionState(s, "publication_permission"),
      eligibility: str(s.eligibility_status),
      scope,
      ...(collectionOverride(s, classifications) ? { collectionOverride: collectionOverride(s, classifications) } : {}),
      openConditions: Array.isArray(s.conditions)
        ? s.conditions.filter((c): c is Json => isObj(c) && c.satisfied !== true && str(c.text) !== "").map((c) => str(c.text))
        : [],
    };
    const arr = out.get(str(s.package_id)) ?? [];
    arr.push(view);
    out.set(str(s.package_id), arr);
  }
  return out;
}

export function parsePackage(raw: unknown, sources: Map<string, SourceView[]>): PackageView | null {
  if (!isObj(raw) || !str(raw.id)) return null;
  const id = str(raw.id);
  let divisions: DivisionView[] | undefined;
  if (isObj(raw.divisions)) {
    divisions = Object.entries(raw.divisions)
      .filter(([, v]) => isObj(v))
      .map(([key, v]) => {
        const d = v as Json;
        return {
          key,
          verifiedInPhase1: d.verified_in_phase1 === true,
          requiredForPackage: d.required_for_package === true,
          sourceIds: strs(d.source_ids),
          note: str(d.note),
          ...(str(d.note_ja) ? { noteJa: str(d.note_ja) } : {}),
        };
      });
  }
  const view: PackageView = {
    id,
    displayName: packageDisplayName(id, str(raw.display_name)),
    product: str(raw.product, id),
    repository: str(raw.repository),
    repositoryNote: str(raw.repository_note),
    ...(str(raw.repository_note_ja) ? { repositoryNoteJa: str(raw.repository_note_ja) } : {}),
    sourceIds: strs(raw.source_ids),
    wholeProductCoverage: raw.whole_product_coverage === true,
    sources: sources.get(id) ?? [],
    defined: true,
  };
  if (divisions) view.divisions = divisions;
  return view;
}

/** Minimal view for a package that has items but no definition file. Nothing is invented. */
export function minimalPackage(id: string, sources: Map<string, SourceView[]> = new Map()): PackageView {
  return {
    id, displayName: packageDisplayName(id), product: id, repository: "", repositoryNote: "", sourceIds: [],
    wholeProductCoverage: false, sources: sources.get(id) ?? [], defined: false,
  };
}

/** Defined packages first (sorted by id), then undefined packages that appear in the items (sorted by id). */
export function buildRegistry(packageJsons: unknown[], sourcesJson: unknown, itemPackageIds: string[]): PackageView[] {
  const sources = parseSources(sourcesJson);
  const byId = new Map<string, PackageView>();
  for (const raw of packageJsons) {
    const p = parsePackage(raw, sources);
    if (p && !byId.has(p.id)) byId.set(p.id, p);
  }
  for (const id of itemPackageIds) if (id && !byId.has(id)) byId.set(id, minimalPackage(id, sources));
  return [...byId.values()].sort((a, b) => (a.defined !== b.defined ? (a.defined ? -1 : 1) : a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
}

function readJson(file: string): unknown {
  try {
    return JSON.parse(fs.readFileSync(file, "utf8"));
  } catch {
    return null;
  }
}

/** The repository root: the parent of the site directory (the build runs with site/ as the working directory). */
export function repoRoot(cwd = process.cwd()): string | null {
  for (const c of [path.resolve(cwd, ".."), cwd]) if (fs.existsSync(path.join(c, "packages"))) return c;
  return null;
}

/** Reads packages/<id>/package.json and sources.json read-only. Missing files give an empty registry part, never an error. */
export function loadRegistry(itemPackageIds: string[], root: string | null = repoRoot()): PackageView[] {
  const pkgs: unknown[] = [];
  let sourcesJson: unknown = null;
  if (root) {
    const dir = path.join(root, "packages");
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      if (!e.isDirectory()) continue;
      const raw = readJson(path.join(dir, e.name, "package.json"));
      if (raw) pkgs.push(raw);
    }
    sourcesJson = readJson(path.join(root, "sources.json"));
  }
  return buildRegistry(pkgs, sourcesJson, itemPackageIds);
}

/** Deterministic dot colour slot (0 to 5) from the package id. FNV-1a hash. */
export const DOT_SLOTS = 6;
export function dotIndex(id: string): number {
  let h = 0x811c9dc5;
  for (let i = 0; i < id.length; i++) {
    h ^= id.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h % DOT_SLOTS;
}

export type PackageStatusKind = "none" | "published" | "pending" | "listed";
export interface PackageStatus {
  kind: PackageStatusKind;
  count: number;
  analyzed: number;
}

/** Status from real items only. No items means "none" (shown as not available), never a zero or a guess. */
export function packageStatus(items: { review_status: string; state: string }[]): PackageStatus {
  const count = items.length;
  const analyzed = items.filter((i) => i.state === "ANALYZED").length;
  if (count === 0) return { kind: "none", count, analyzed };
  if (items.every((i) => i.review_status === "PUBLISHED")) return { kind: "published", count, analyzed };
  if (items.some((i) => i.review_status === "REVIEW_REQUIRED")) return { kind: "pending", count, analyzed };
  return { kind: "listed", count, analyzed };
}

/** Sources of a release item by its `source_type`, for records (metadata-only) that carry no `source_references`. */
const SOURCE_BY_TYPE: Record<string, string> = { github_release: "release-meta", github_tag: "tags" };

/**
 * Published updates per source id, from the published data itself: the sources an analyzed record cites in
 * `source_references`, and for a record without references the source its `source_type` names. A source absent from the
 * result has no published data. Permission alone never counts as collection.
 */
export function publishedBySource(
  packageId: string,
  items: { update_id: string; source_type: string }[],
  details: { get(id: string): { record: { source_references?: { source_id?: string }[] } } | undefined },
): Map<string, number> {
  const out = new Map<string, number>();
  for (const item of items) {
    const refs = (details.get(item.update_id)?.record.source_references ?? []).map((r) => r.source_id).filter((x): x is string => !!x);
    const ids = new Set(refs);
    const typed = SOURCE_BY_TYPE[item.source_type];
    if (ids.size === 0 && typed) ids.add(`${packageId}-${typed}`);
    for (const id of ids) out.set(id, (out.get(id) ?? 0) + 1);
  }
  return out;
}

let nameCache: Map<string, string> | null = null;
/** Display name for any package id (cards, chips, filters). Memoized registry lookup with the same fallback rules. */
export function packageName(id: string): string {
  if (!nameCache) nameCache = new Map(loadRegistry([]).map((p) => [p.id, p.displayName]));
  return nameCache.get(id) ?? packageDisplayName(id);
}
