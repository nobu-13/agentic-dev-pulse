import fs from "node:fs";
import path from "node:path";
import type { Detail, SiteData, ViewItem } from "./types";
import { asDetail, validateDetail, validateIndexItem, validateIndex } from "./validate";

export const DEFAULT_SITE_DATA = "../docs/evidence/phase-1/m3/aidlc-real-run/site-data";

export interface LoadOptions {
  strict?: boolean;
  log?: (msg: string) => void;
}

function readJson(file: string): unknown {
  return JSON.parse(fs.readFileSync(file, "utf8"));
}

export function sortItems<T extends { published_date: { value: string } | null; update_id: string }>(items: T[]): T[] {
  return [...items].sort((a, b) => {
    const da = a.published_date?.value ?? "";
    const db = b.published_date?.value ?? "";
    if (da !== db) return da < db ? 1 : -1;
    return a.update_id < b.update_id ? -1 : 1;
  });
}

/**
 * Reads an adp-site-data/v1 directory. A bad index is always fatal. Bad items are skipped with a warning,
 * or the load throws when strict is true (ADP_STRICT=1).
 */
export function loadSiteData(dir: string, opts: LoadOptions = {}): SiteData {
  const strict = opts.strict ?? false;
  const log = opts.log ?? (() => {});
  const warnings: string[] = [];
  const index = validateIndex(readJson(path.join(dir, "index.json")));
  const details = new Map<string, Detail>();
  const items: ViewItem[] = [];
  const seen = new Set<string>();

  index.items.forEach((item, pos) => {
    const label = (item as { update_id?: string })?.update_id ?? `items[${pos}]`;
    const fail = (problems: string[]) => {
      for (const p of problems) {
        const msg = `skipped ${label}: ${p}`;
        warnings.push(msg);
        log(`[adp-site] WARNING ${msg}`);
      }
    };
    const itemErrs = validateIndexItem(item, pos);
    if (itemErrs.length) return fail(itemErrs);
    if (seen.has(item.update_id)) return fail([`duplicate update_id ${item.update_id}`]);
    const file = path.join(dir, "updates", `${item.update_id}.json`);
    if (!fs.existsSync(file)) return fail([`detail file updates/${item.update_id}.json is missing`]);
    let raw: unknown;
    try {
      raw = readJson(file);
    } catch (e) {
      return fail([`detail file is not valid JSON (${(e as Error).message})`]);
    }
    const errs = validateDetail(raw, item);
    if (errs.length) return fail(errs);
    const detail = asDetail(raw);
    seen.add(item.update_id);
    details.set(item.update_id, detail);
    items.push({
      ...item,
      primary_category: detail.record.primary_category,
      related_categories: detail.record.related_categories,
    });
  });

  if (strict && warnings.length) {
    throw new Error(`ADP_STRICT=1: ${warnings.length} data problem(s):\n` + warnings.join("\n"));
  }
  return { index, items: sortItems(items), details, warnings };
}

let cached: SiteData | undefined;

/** Loads the directory named by ADP_SITE_DATA once per build. */
export function getSiteData(): SiteData {
  if (!cached) {
    const dir = path.resolve(process.cwd(), process.env.ADP_SITE_DATA || DEFAULT_SITE_DATA);
    cached = loadSiteData(dir, { strict: process.env.ADP_STRICT === "1", log: (m) => console.warn(m) });
    // Deploy builds set ADP_REQUIRE_PUBLISHED=1 so preview (unreviewed) records can never be published by accident.
    if (process.env.ADP_REQUIRE_PUBLISHED === "1" && cached.index.preview_not_published) {
      cached = undefined;
      throw new Error("ADP_REQUIRE_PUBLISHED=1 but the site data is marked preview_not_published. Refusing to build.");
    }
  }
  return cached;
}
