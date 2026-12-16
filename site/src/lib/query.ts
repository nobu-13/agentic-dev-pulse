// URL query state of the Latest Updates page. Pure functions, so the page script and the tests share one definition.
// Parameters: q, package, product, category, type, state, period, sort, page. A value equal to its default is left out
// of the URL, so a clean page has a clean address and the same state always gives the same address.

import { isPeriod, type Period } from "./updates";

export type SortKey = "newest" | "oldest" | "version" | "version-asc";
const SORT_KEYS: readonly string[] = ["newest", "oldest", "version", "version-asc"];
export const isSortKey = (v: string): v is SortKey => SORT_KEYS.includes(v);

export interface ListState {
  q: string;
  package: string;
  product: string;
  category: string;
  type: string;
  state: string;
  period: Period;
  sort: SortKey;
  /** 1-based. The page clamps it to the real number of pages. */
  page: number;
}

export const DEFAULT_LIST_STATE: ListState = {
  q: "", package: "", product: "", category: "", type: "", state: "", period: "all", sort: "newest", page: 1,
};

const TEXT_KEYS = ["q", "package", "product", "category", "type", "state"] as const;
/** A parameter value longer than this is cut, so a hand-made address cannot create a huge string. */
const MAX_VALUE = 200;

/** Reads a query string ("?a=b" or "a=b"). Unknown parameters and invalid values fall back to the defaults. */
export function parseQuery(search: string): ListState {
  const p = new URLSearchParams(search);
  const out: ListState = { ...DEFAULT_LIST_STATE };
  for (const k of TEXT_KEYS) out[k] = (p.get(k) ?? "").slice(0, MAX_VALUE);
  const period = p.get("period") ?? "";
  out.period = isPeriod(period) ? period : "all";
  const sort = p.get("sort") ?? "";
  out.sort = isSortKey(sort) ? sort : "newest";
  const page = Number(p.get("page"));
  out.page = Number.isInteger(page) && page >= 1 ? page : 1;
  return out;
}

/** "?q=x&package=y" in a fixed key order, or "" when every value is its default. */
export function serializeQuery(state: Partial<ListState>, opts: { omitSearchText?: boolean } = {}): string {
  const s = { ...DEFAULT_LIST_STATE, ...state };
  const p = new URLSearchParams();
  // omitSearchText: the free-text search term is kept out of the address (analytics builds, so no tag feature can read it from the URL).
  for (const k of TEXT_KEYS) if (s[k].trim() !== "" && !(opts.omitSearchText && k === "q")) p.set(k, s[k]);
  if (s.period !== "all") p.set("period", s.period);
  if (s.sort !== "newest") p.set("sort", s.sort);
  if (s.page > 1) p.set("page", String(s.page));
  const text = p.toString();
  return text ? `?${text}` : "";
}

/** Adds the current query string to a link, for the EN/JA switch. Any query already on the link is replaced. */
export function withQuery(url: string, search: string): string {
  const base = url.split("#")[0].split("?")[0];
  const hash = url.includes("#") ? url.slice(url.indexOf("#")) : "";
  const q = search.startsWith("?") ? search : search ? `?${search}` : "";
  return `${base}${q === "?" ? "" : q}${hash}`;
}
