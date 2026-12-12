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
}

/**
 * Up to `limit` key points: the first whole sentence of each FACT item whose first sentence is short enough.
 * Items without such a sentence are skipped, never shortened.
 */
export function keyPoints(items: PointLike[], lang: "en" | "ja", limit = 3, maxChars = 160): string[] {
  const out: string[] = [];
  for (const it of items) {
    if (out.length >= limit) break;
    if (it.kind !== "FACT") continue;
    const s = leadSentences(it.text[lang], { maxSentences: 1, maxChars });
    if (s) out.push(s);
  }
  return out;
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

/** Drops points that say nearly the same as the lead sentence (character bigram overlap), so a card does not repeat itself. */
export function withoutRepeats(lead: string | null, points: string[], threshold = 0.6): string[] {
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
