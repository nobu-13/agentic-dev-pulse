import fs from "node:fs";
import path from "node:path";
import { repoRoot } from "./packages";
import type { Lang } from "./types";

export interface GlossaryTerm {
  term: string;
  officialTerm: string;
  definitionEn: string;
  definitionJa: string | null;
  jaReviewed: boolean;
  /** Katakana reading of the English term (reader aid, not a definition, not an official translation). Null when absent. */
  readingJa: string | null;
  sourceUrl: string;
  observedInVersion: string;
  /** Commit the official quote was read at (40 hex), or "" (TDC A-015: shown with the term, so the reader sees which version it is from). */
  sourceCommit: string;
  /** ENTRY: the quote is the whole official entry. OPENING: only its opening sentence(s); the official entry continues (round 6). */
  quoteScope: "ENTRY" | "OPENING";
}

type Json = Record<string, unknown>;
const isObj = (v: unknown): v is Json => typeof v === "object" && v !== null && !Array.isArray(v);
const str = (v: unknown): string => (typeof v === "string" ? v : "");

/** Verified entries only. An entry with status other than VERIFIED_OFFICIAL, no definition or no https source is never shown (python: adp.glossary). */
export function parseGlossary(raw: unknown): GlossaryTerm[] {
  if (!isObj(raw) || !Array.isArray(raw.entries)) return [];
  const out: GlossaryTerm[] = [];
  for (const e of raw.entries) {
    if (!isObj(e) || e.status !== "VERIFIED_OFFICIAL") continue;
    const src = isObj(e.source) ? e.source : {};
    const def = str(e.definition_en);
    const url = str(src.url);
    if (!def || !url.startsWith("https://")) continue;
    const app = isObj(e.applicability) ? e.applicability : {};
    out.push({
      term: str(e.term), officialTerm: str(e.official_term) || str(e.term), definitionEn: def,
      definitionJa: str(e.definition_ja) || null, jaReviewed: e.definition_ja_status === "REVIEWED",
      readingJa: str(e.reading_ja) || null,
      sourceUrl: url, observedInVersion: str(app.observed_in_version), sourceCommit: /^[0-9a-f]{40}$/.test(str(src.commit)) ? str(src.commit) : "",
      quoteScope: e.quote_scope === "ENTRY" ? "ENTRY" : "OPENING",
    });
  }
  return out;
}

export function loadGlossary(packageId: string, root: string | null = repoRoot()): GlossaryTerm[] {
  if (!root || !/^[a-z0-9-]+$/.test(packageId)) return [];
  try {
    return parseGlossary(JSON.parse(fs.readFileSync(path.join(root, "packages", packageId, "glossary.json"), "utf8")));
  } catch {
    return [];
  }
}

/** The text shown on a page. On a Japanese page a term without Japanese text shows the English quote, marked by the caller. */
export function glossaryText(t: GlossaryTerm, lang: Lang): { text: string; lang: Lang; fallback: boolean } {
  if (lang === "ja" && t.definitionJa) return { text: t.definitionJa, lang: "ja", fallback: false };
  return { text: t.definitionEn, lang: "en", fallback: lang === "ja" };
}

/** True when the quote is only the opening of the official entry. The page then shows an ellipsis mark, so a cut is never read as the whole entry. */
export const isPartialQuote = (t: GlossaryTerm): boolean => t.quoteScope !== "ENTRY";

/** The heading of an entry: the official term name. The shorter name that this site's articles use is returned separately when it differs. */
export function termHeading(t: GlossaryTerm): { official: string; articleName: string | null } {
  return { official: t.officialTerm, articleName: t.officialTerm !== t.term ? t.term : null };
}

/** The reading shown beside the English heading on a Japanese page, e.g. "ユニット". English pages and terms without a reading return null. */
export const termReading = (t: GlossaryTerm, lang: Lang): string | null => (lang === "ja" ? t.readingJa : null);
