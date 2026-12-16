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

/**
 * Fixed sentences of the analysis note that the pipeline writes (src/adp/agentic.py and the content revision step). Exact match only.
 * The stored note keeps its internal names (input bundle, FEAT-003, source_metadata.content_revision) as evidence. Readers get plain sentences.
 */
const ANALYSIS_NOTE: Record<string, { en: string; ja: string }> = {
  "Written by the Kiro agent from the input bundle.": {
    en: "An AI agent that runs in Kiro, a tool this project uses, wrote the text. The record does not name the AI model. The project is not affiliated with Kiro or AWS.",
    ja: "本文を書いたのは、このプロジェクトが使うツール Kiro で動く AI エージェントです。記録には AI モデルの名前がありません。プロジェクトは Kiro や AWS と提携していません。",
  },
  "Python validated structure and quote grounding only.": {
    en: "Automated checks confirmed the structure and that each quoted excerpt appears in the source. They did not check whether the content is correct.",
    ja: "自動チェックで確認したのは、構造と、引用抜粋が情報源に実在することだけで、内容の正しさは確認していない。",
  },
};
const REVISION_PREFIX = "After that, the text was edited in a limited way";
const REVISION = {
  en: "The text was then edited in a limited way. The record does not say who made the edits. This is not a new analysis. It is an edited version of the AI output.",
  ja: "その後、本文に限定的な編集が加えられました。編集した主体は記録に残っていません。これは新しい分析ではなく、AI の出力を編集したものです。",
};

function sentences(note: string): string[] {
  return note.split(/(?<=[.!?])\s+/).map((s) => s.trim()).filter((s) => s !== "");
}

/**
 * Reader text of the analysis note. Known fixed sentences become plain sentences in the page language, and the sentences that only point at
 * internal records are dropped. Any other sentence is shown as written; on a Japanese page it stays English and is marked.
 */
export function analysisNoteLines(note: string, lang: Lang): LocalizedLine[] {
  const out: LocalizedLine[] = [];
  for (const s of sentences(note)) {
    const known = ANALYSIS_NOTE[s];
    if (known) out.push({ text: known[lang], lang, fallback: false });
    else if (s.startsWith(REVISION_PREFIX)) out.push({ text: REVISION[lang], lang, fallback: false });
    else if (/^this is an edited agent output/i.test(s) || /^See source_metadata\./.test(s)) continue;
    else out.push({ text: s, lang: "en", fallback: lang === "ja" });
  }
  return out;
}

/** Texts of the open source conditions in sources.json (English only there). Exact match; others fall back to marked English. */
const CONDITION_JA: Record<string, string> = {
  "Written permission or documented human decision for machine access (H-1)": "機械的なアクセスについて、書面による許可または記録された人間の判断が必要",
  "Written permission or documented human decision (H-1)": "書面による許可または記録された人間の判断が必要",
  "Same conditions as the changelog feed": "changelog フィードと同じ条件",
  "Confirm that the license covers Release Notes bodies": "ライセンスが Release Notes 本文を対象に含むことの確認が必要",
  "Site terms must be confirmed": "サイトの利用規約の確認が必要",
};
/** English display text: the internal rule label (H-1) is not shown to readers. */
const CONDITION_EN: Record<string, string> = {
  "Written permission or documented human decision for machine access (H-1)": "Written permission or a documented human decision for machine access",
  "Written permission or documented human decision (H-1)": "Written permission or a documented human decision",
};
export const conditionLine = (text: string, lang: Lang): LocalizedLine =>
  pickLocalized(lang === "en" ? CONDITION_EN[text] ?? text : text, lang === "ja" ? CONDITION_JA[text] : undefined, lang);

/** Division notes written by the package definition when it has no `note_ja`. */
const DIVISION_NOTE_JA: Record<string, string> = {
  "No source mapped. NOT_COVERED.": "対応する情報源がありません。対象外です。",
};
export const divisionNoteLine = (note: string, noteJa: string | undefined, lang: Lang): LocalizedLine => {
  const line = pickLocalized(note, noteJa ?? DIVISION_NOTE_JA[note], lang);
  // The raw status token NOT_COVERED is internal. Readers get plain words.
  return { ...line, text: line.text.replace("NOT_COVERED", "Not covered") };
};
