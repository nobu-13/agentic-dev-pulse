import type { Lang } from "./types";

/**
 * One text for one language. `fallback` is true when the Japanese page has to show the English original because no Japanese text exists.
 * The English text is then marked (lang="en" and a visible label) so it is never mistaken for a translation.
 */
export interface LocalizedLine {
  text: string;
  lang: Lang;
  fallback: boolean;
}

export function pickLocalized(en: string, ja: string | null | undefined, lang: Lang): LocalizedLine {
  if (lang === "en") return { text: en, lang: "en", fallback: false };
  if (typeof ja === "string" && ja.trim() !== "") return { text: ja, lang: "ja", fallback: false };
  return { text: en, lang: "en", fallback: en.trim() !== "" };
}

/** Fixed sentences of the analysis note that the pipeline writes (src/adp/agentic.py and the content revision step). Exact match only. */
const ANALYSIS_NOTE_JA: Record<string, string> = {
  "Written by the Kiro agent from the input bundle.": "入力バンドルをもとに Kiro エージェントが作成した。",
  "Python validated structure and quote grounding only.": "Python が検証したのは構造と引用の一致のみで、内容の正しさは検証していない。",
};
const REVISION_PREFIX = "After that, the text was edited in a limited way";
const REVISION_JA = "その後、本文に限定的な編集を加えた。これは新しい分析ではなく、エージェント出力の編集版である。";

function sentences(note: string): string[] {
  return note.split(/(?<=[.!?])\s+/).map((s) => s.trim()).filter((s) => s !== "");
}

/** Japanese rendering of the analysis note. Known fixed sentences are translated. Any other sentence stays English and is marked. */
export function analysisNoteLines(note: string, lang: Lang): LocalizedLine[] {
  if (lang === "en") return note.trim() === "" ? [] : [{ text: note, lang: "en", fallback: false }];
  const out: LocalizedLine[] = [];
  for (const s of sentences(note)) {
    if (ANALYSIS_NOTE_JA[s]) out.push({ text: ANALYSIS_NOTE_JA[s], lang: "ja", fallback: false });
    else if (s.startsWith(REVISION_PREFIX)) out.push({ text: REVISION_JA, lang: "ja", fallback: false });
    else if (/^this is an edited agent output/i.test(s) || /^See source_metadata\./.test(s)) continue;
    else out.push({ text: s, lang: "en", fallback: true });
  }
  return out;
}

/** Texts of the open source conditions in sources.json (English only there). Exact match; others fall back to marked English. */
const CONDITION_JA: Record<string, string> = {
  "Written permission or documented human decision for machine access (H-1)": "機械的なアクセスについて、書面による許可または記録された人間の判断 (H-1) が必要",
  "Written permission or documented human decision (H-1)": "書面による許可または記録された人間の判断 (H-1) が必要",
  "Same conditions as the changelog feed": "changelog フィードと同じ条件",
  "Confirm that the license covers Release Notes bodies": "ライセンスが Release Notes 本文を対象に含むことの確認が必要",
  "Site terms must be confirmed": "サイトの利用規約の確認が必要",
};
export const conditionLine = (text: string, lang: Lang): LocalizedLine =>
  pickLocalized(text, lang === "ja" ? CONDITION_JA[text] : undefined, lang);

/** Division notes written by the package definition when it has no `note_ja`. */
const DIVISION_NOTE_JA: Record<string, string> = {
  "No source mapped. NOT_COVERED.": "対応する情報源がありません。対象外です。",
};
export const divisionNoteLine = (note: string, noteJa: string | undefined, lang: Lang): LocalizedLine => {
  const line = pickLocalized(note, noteJa ?? DIVISION_NOTE_JA[note], lang);
  // The raw status token NOT_COVERED is internal. Readers get plain words.
  return { ...line, text: line.text.replace("NOT_COVERED", "Not covered") };
};
