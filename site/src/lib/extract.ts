/**
 * Short extracts of existing analysis text for compact cards.
 * Only whole sentences are returned, in their original order and wording. Nothing is cut inside a sentence,
 * so negations and conditions stay attached to the words they belong to. When the first sentence is too long,
 * the result is null and the caller leaves the text out and links to the full analysis instead.
 */

const END = /[.!?\u3002\uFF01\uFF1F]/;

/** Splits text into sentences. Terminators inside `code` spans or inside parentheses/quotes do not end a sentence. */
export function splitSentences(text: string): string[] {
  const out: string[] = [];
  let buf = "";
  let tick = false;
  let depth = 0;
  const chars = [...text.trim()];
  for (let i = 0; i < chars.length; i++) {
    const c = chars[i];
    buf += c;
    if (c === "`") tick = !tick;
    else if (!tick && (c === "(" || c === "\uFF08")) depth++;
    else if (!tick && (c === ")" || c === "\uFF09")) depth = Math.max(0, depth - 1);
    else if (!tick && depth === 0 && END.test(c)) {
      const next = chars[i + 1];
      const ascii = c === "." || c === "!" || c === "?";
      // ASCII terminators end a sentence only before whitespace or at the end. A dot in 2.11.5 or in a file name does not.
      if (next === undefined || /\s/.test(next) || !ascii) {
        // a closing quote or bracket belongs to the sentence
        while (chars[i + 1] !== undefined && /["'\u201D\u300D)\uFF09]/.test(chars[i + 1])) buf += chars[++i];
        out.push(buf.trim());
        buf = "";
      }
    }
  }
  if (buf.trim()) out.push(buf.trim());
  return out;
}

export interface ExtractOptions {
  maxSentences?: number;
  /** Upper bound for the joined result, in characters. */
  maxChars?: number;
}

/**
 * The first whole sentences of a text, up to maxSentences and maxChars. Null when the first sentence alone is longer
 * than maxChars. A later sentence that does not fit ends the extract (it is never shortened).
 */
export function leadSentences(text: string, { maxSentences = 2, maxChars = 220 }: ExtractOptions = {}): string | null {
  const parts = splitSentences(text);
  const picked: string[] = [];
  for (const s of parts) {
    if (picked.length >= maxSentences) break;
    const joined = [...picked, s].join(" ");
    if (joined.length > maxChars) break;
    picked.push(s);
  }
  return picked.length > 0 ? picked.join(" ") : null;
}

interface PointLike {
  kind: string;
  text: { en: string; ja: string };
  action_needed?: string;
}

/** Selection priority of a key point (round 6): an item the reader must act on comes before a recommended one, and that before the rest. */
const ACTION_RANK: Record<string, number> = { REQUIRED: 0, RECOMMENDED: 1 };
/** A REQUIRED item may have a first sentence this much longer than the limit: an action the reader must take is not left below the fold only for its length. */
const REQUIRED_EXTRA_CHARS = 100;

/**
 * Up to `limit` key points: the first whole sentence of each FACT item whose first sentence is short enough.
 * Items without such a sentence are skipped, never shortened.
 *
 * Language independent (round 6): WHICH items are shown is decided once, on the English text (the canonical ordering is the order of the
 * items, the length limit is applied to the English first sentence), and both languages then render the same items. A Japanese reader
 * therefore sees the same key points as an English reader. The Japanese sentence is the first whole sentence of the same item, never cut.
 * An item is skipped when it has no first sentence in either language.
 */
export function keyPoints(items: PointLike[], lang: "en" | "ja", limit = 3, maxChars = 160): string[] {
  return keyPointIndices(items, limit, maxChars).map((i) => leadSentences(items[i].text[lang], { maxSentences: 1, maxChars: Infinity }) as string);
}

/**
 * Indices of the items shown as key points, chosen on the English text only (see keyPoints). Items are ranked by the action the reader needs
 * (REQUIRED, then RECOMMENDED, then the rest), items of the same rank keep their order, and the chosen items are returned in their original order.
 * The ranking uses the item's own action label, which is the same in both languages.
 */
export function keyPointIndices(items: PointLike[], limit = 3, maxChars = 160): number[] {
  const eligible: number[] = [];
  for (let i = 0; i < items.length; i++) {
    if (items[i].kind !== "FACT") continue;
    const room = items[i].action_needed === "REQUIRED" ? maxChars + REQUIRED_EXTRA_CHARS : maxChars;
    if (!leadSentences(items[i].text.en, { maxSentences: 1, maxChars: room })) continue;
    if (!leadSentences(items[i].text.ja, { maxSentences: 1, maxChars: Infinity })) continue;
    eligible.push(i);
  }
  const rank = (i: number) => ACTION_RANK[items[i].action_needed ?? ""] ?? 2;
  return eligible.sort((a, b) => rank(a) - rank(b) || a - b).slice(0, limit).sort((a, b) => a - b);
}

/**
 * The lead (first whole sentences of the summary) and the key points of an article or card, language independent: the number of lead sentences,
 * whether there is a lead at all, and which key points are shown are all decided on the English text, so both languages show the same structure.
 * A key point that repeats the English lead is dropped in both languages.
 */
export function summaryExtract(
  summary: { en: string; ja: string },
  items: PointLike[],
  lang: "en" | "ja",
  o: { limit?: number; pointChars?: number; leadSentences?: number; leadChars?: number } = {},
): { lead: string | null; points: string[] } {
  const { limit = 3, pointChars = 160, leadSentences: nLead = 2, leadChars = 220 } = o;
  const leadEn = leadSentences(summary.en, { maxSentences: nLead, maxChars: leadChars });
  const n = leadEn ? splitSentences(leadEn).length : 0;
  const lead = leadEn ? splitSentences(summary[lang]).slice(0, n).join(" ") || null : null;
  const idx = keyPointIndices(items, limit, pointChars);
  const enPoints = idx.map((i) => leadSentences(items[i].text.en, { maxSentences: 1, maxChars: Infinity }) as string);
  const keep = new Set(withoutRepeats(leadEn, enPoints));
  const points = idx.filter((_, k) => keep.has(enPoints[k])).map((i) => leadSentences(items[i].text[lang], { maxSentences: 1, maxChars: Infinity }) as string);
  return { lead, points };
}

/**
 * Splits a long text at its semicolons, for display as a list. Semicolons inside `code` spans, parentheses or quotes do not split.
 * Returns the whole text as one part unless the text is long (minChars) and has at least two splits, so ordinary sentences stay as they are.
 * Wording is unchanged: the parts joined with a semicolon and a space are the original text.
 */
export function splitClauses(text: string, minChars = 300): string[] {
  const parts: string[] = [];
  let buf = "";
  let tick = false;
  let depth = 0;
  let quote = false;
  const chars = [...text];
  for (let i = 0; i < chars.length; i++) {
    const c = chars[i];
    if (c === "`") tick = !tick;
    else if (!tick && (c === "(" || c === "\uFF08")) depth++;
    else if (!tick && (c === ")" || c === "\uFF09")) depth = Math.max(0, depth - 1);
    else if (!tick && c === '"') quote = !quote;
    if (!tick && depth === 0 && !quote && (c === ";" || c === "\uFF1B") && (chars[i + 1] === " " || chars[i + 1] === undefined || c === "\uFF1B")) {
      parts.push(buf.trim());
      buf = "";
      if (chars[i + 1] === " ") i++;
      continue;
    }
    buf += c;
  }
  if (buf.trim()) parts.push(buf.trim());
  return text.length >= minChars && parts.length >= 3 ? parts : [text];
}

const ABBREVIATIONS = /(?:\be\.g|\bi\.e|\betc|\bvs|\bcf|\bno)\.$/i;

/**
 * Splits a long text of several sentences into its sentences, for display as a list when the text has no semicolon structure (round 5: a claim that
 * joins four or five statements is easier to read, and each statement easier to check, one per line). Boundaries are ". " "! " "? " before a capital letter,
 * a backtick, a quote or a parenthesis, and the Japanese full stop. Nothing inside `code`, "quotes" or (parentheses) splits, nor an abbreviation such as "e.g.".
 * Wording is unchanged: the parts joined by a space (or by nothing, for Japanese) are the original text. Short texts and texts with fewer than minParts sentences stay whole.
 */
export function splitIntoSentences(text: string, minChars = 300, minParts = 3): string[] {
  const parts: string[] = [];
  let buf = "";
  let tick = false;
  let depth = 0;
  let quote = false;
  const chars = [...text];
  for (let i = 0; i < chars.length; i++) {
    const c = chars[i];
    buf += c;
    if (c === "`") tick = !tick;
    else if (!tick && (c === "(" || c === "\uFF08")) depth++;
    else if (!tick && (c === ")" || c === "\uFF09")) depth = Math.max(0, depth - 1);
    else if (!tick && c === '"') quote = !quote;
    if (tick || depth > 0 || quote) continue;
    const next = chars[i + 1];
    const enFull = (c === "." || c === "!" || c === "?") && next === " " && /^[A-Z`"(*\[]$/.test(chars[i + 2] ?? "") && !ABBREVIATIONS.test(buf.trim());
    const jaFull = c === "\u3002" && next !== undefined && next !== " ";
    if (enFull) {
      parts.push(buf.trim());
      buf = "";
      i++;
    } else if (jaFull) {
      parts.push(buf.trim());
      buf = "";
    }
  }
  if (buf.trim()) parts.push(buf.trim());
  return text.length >= minChars && parts.length >= minParts ? parts : [text];
}

/**
 * Drops points that say nearly the same as the lead sentence (character bigram overlap), so a card does not repeat itself.
 * A point is also dropped when it is shorter than the lead and almost all of its bigrams occur in the lead (containment at least
 * `contained`): "This release is breaking for scripts." after "AI-DLC 2.12.0 is breaking for scripts. ..." adds nothing (JA-006).
 */
export function withoutRepeats(lead: string | null, points: string[], threshold = 0.6, contained = 0.75): string[] {
  if (!lead) return points;
  const grams = (t: string) => {
    const n = t.replace(/[\s\p{P}]/gu, "").toLowerCase();
    const out = new Set<string>();
    for (let i = 0; i < n.length - 1; i++) out.add(n.slice(i, i + 2));
    return out;
  };
  const a = grams(lead);
  return points.filter((p) => {
    const b = grams(p);
    if (a.size === 0 || b.size === 0) return true;
    let inter = 0;
    for (const g of b) if (a.has(g)) inter++;
    if (b.size < a.size && inter / b.size >= contained) return false;
    return (2 * inter) / (a.size + b.size) < threshold;
  });
}

/** True when the extract is the whole text (nothing was left out). */
export function isWhole(text: string, extract: string | null): boolean {
  return extract !== null && extract.replace(/\s+/g, " ") === text.trim().replace(/\s+/g, " ");
}

/**
 * Splits text into plain and `code` segments for display, so the backtick markers are not shown as characters.
 * Wording is unchanged. An unpaired backtick stays as plain text.
 */
export function inlineParts(text: string): { text: string; code: boolean; strong?: boolean }[] {
  const out: { text: string; code: boolean; strong?: boolean }[] = [];
  // A Markdown link keeps its label only; a relative target from the source repository would be a dead link here.
  // Only a target that looks like a link (URL, path, anchor or document file) counts, and code spans are left alone:
  // `model-id[1m](ANTHROPIC_DEFAULT_MODEL)` is a model suffix followed by a variable name, not a link.
  text = text.replace(/(`[^`\n]*`)|\[([^\]\n]+)\]\(((?:https?:\/\/|mailto:|\.{0,2}\/|#)[^)\s]*|[^)\s:]+\.(?:md|html?|json|ya?ml|txt)(?:#[^)\s]*)?)\)/gi, (_m, code, label) =>
    code !== undefined ? code : label,
  );
  // `code` and **strong** only; the Markdown marks are never shown as symbols.
  const re = /`([^`\n]+)`|\*\*([^*\n]+)\*\*/g;
  let last = 0;
  for (let m = re.exec(text); m; m = re.exec(text)) {
    if (m.index > last) out.push({ text: text.slice(last, m.index), code: false });
    out.push(m[1] !== undefined ? { text: m[1], code: true } : { text: m[2], code: false, strong: true });
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push({ text: text.slice(last), code: false });
  return out;
}
