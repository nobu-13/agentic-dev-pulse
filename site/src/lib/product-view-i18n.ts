import type { Lang } from "./types";
import type { ProductStatus, StatementType } from "./product-view";

export interface KiroDict {
  title: string; lead: string; unofficial: string; sample: string; approved: string;
  emptyH: string; emptyBody: string; errorH: string; errorBody: string;
  scopeH: string; scopeApproved: string; scopeWindow: string; scopeUnsupported: string; scopeDeclaredAt: string; scopeValidUntil: string; scopeReason: string; scopeReviewed: string;
  notComplete: string;
  coverageH: string; coverageNote: string; productsH: string;
  filterH: string; filterAll: string; filterNone: string;
  status: Record<ProductStatus, string>;
  reason: Record<string, string>;
  itemsH: string; source: string; sourceLink: string; published: string; availability: Record<"GA" | "PREVIEW" | "UNKNOWN", string>;
  factsH: string; insightH: string; unknownH: string; quotesH: string; anchorRef: string;
  type: Record<StatementType, string>;
  division: Record<string, string>;
}

export const kiroDict: Record<Lang, KiroDict> = {
  en: {
    title: "Kiro updates (unofficial)",
    lead: "Unofficial tracking of selected Kiro information. It is limited to the approved scope below.",
    unofficial: "This is an unofficial tracker. It is not affiliated with or endorsed by Kiro.",
    sample: "Sample data for UI verification. Not real Kiro information.",
    approved: "A person approved this view for publication. The approval is not a check of each fact. Check the official source before relying on it.",
    emptyH: "Nothing has been published for Kiro",
    emptyBody: "No Kiro information has been published yet. This page does not mean Kiro information was collected.",
    errorH: "Kiro information cannot be shown",
    errorBody: "The Kiro data did not pass the display checks, so nothing is shown. No Kiro information is implied by this page.",
    scopeH: "Declared scope",
    scopeApproved: "Approved scope",
    scopeWindow: "Window",
    scopeUnsupported: "Declared unsupported items",
    scopeDeclaredAt: "Declared on",
    scopeValidUntil: "Valid until",
    scopeReason: "Reason",
    scopeReviewed: "Reviewed",
    notComplete: "This list is not a complete record of Kiro changes.",
    coverageH: "Coverage",
    coverageNote: "Coverage is shown per product. It is not coverage of the whole Kiro product.",
    productsH: "Kiro products",
    filterH: "Filter by division",
    filterAll: "All",
    filterNone: "No published update for this division.",
    status: { COVERED: "Covered", NOT_COVERED: "Not covered", UNSUPPORTED_DECLARED: "Unsupported (declared)", UNKNOWN: "Unknown" },
    reason: { NO_SOURCE: "No source", TERMS_UNCONFIRMED: "Terms unconfirmed", CLASS_UNKNOWN: "Class unknown", NOT_YET_BUILT: "Not yet built" },
    itemsH: "Updates",
    source: "Source",
    sourceLink: "Open the source",
    published: "Published",
    availability: { GA: "Generally available", PREVIEW: "Preview", UNKNOWN: "Availability not stated" },
    factsH: "Source facts (as stated by the source)",
    insightH: "AI interpretation and insight (unofficial, not stated by the source)",
    unknownH: "Not stated in the source",
    quotesH: "Evidence quotes from the source",
    anchorRef: "Evidence",
    type: { SOURCE_FACT: "Source fact", TECHNICAL_INTERPRETATION: "Interpretation (AI, unofficial)", ORIGINAL_INSIGHT: "Insight (AI, unofficial)", UNKNOWN: "Unknown" },
    division: { ide: "IDE", cli: "CLI", web: "Web", crew: "Crew", powers: "Powers", extensions: "Extensions", models: "Models", general: "General", mobile: "Mobile", blog: "Blog", agents: "Agents", unclassified: "Unclassified" },
  },
  ja: {
    title: "Kiro の更新（非公式）",
    lead: "Kiro の一部の情報を非公式に追跡しています。下記の承認済み範囲に限ります。",
    unofficial: "これは非公式のトラッカーです。Kiro とは提携しておらず、承認も受けていません。",
    sample: "UI 検証用のサンプルデータです。実際の Kiro 情報ではありません。",
    approved: "この表示内容は、人が公開を承認したものです。承認は個々の事実の確認ではありません。利用前に公式の情報源を確認してください。",
    emptyH: "Kiro について公開された情報はありません",
    emptyBody: "Kiro の情報はまだ公開されていません。このページは Kiro の情報を取得済みであることを意味しません。",
    errorH: "Kiro の情報を表示できません",
    errorBody: "Kiro のデータが表示前の検査に通らなかったため、何も表示しません。このページは Kiro の情報があることを示すものではありません。",
    scopeH: "宣言された範囲",
    scopeApproved: "承認済みの範囲",
    scopeWindow: "対象期間",
    scopeUnsupported: "未対応と宣言した項目",
    scopeDeclaredAt: "宣言日",
    scopeValidUntil: "有効期限",
    scopeReason: "理由",
    scopeReviewed: "確認日",
    notComplete: "この一覧は Kiro の変更の完全な記録ではありません。",
    coverageH: "カバレッジ",
    coverageNote: "カバレッジは製品ごとに示します。Kiro 製品全体のカバレッジではありません。",
    productsH: "Kiro の製品",
    filterH: "区分で絞り込む",
    filterAll: "すべて",
    filterNone: "この区分に公開された更新はありません。",
    status: { COVERED: "対応済み", NOT_COVERED: "未カバー", UNSUPPORTED_DECLARED: "未対応（宣言済み）", UNKNOWN: "不明" },
    reason: { NO_SOURCE: "情報源なし", TERMS_UNCONFIRMED: "利用条件が未確認", CLASS_UNKNOWN: "分類が不明", NOT_YET_BUILT: "未実装" },
    itemsH: "更新",
    source: "出典",
    sourceLink: "出典を開く",
    published: "公開日",
    availability: { GA: "一般提供", PREVIEW: "プレビュー", UNKNOWN: "提供状況の記載なし" },
    factsH: "出典の事実（出典に書かれていること）",
    insightH: "AI による解釈と見解（非公式、出典には書かれていません）",
    unknownH: "出典に記載がない事項",
    quotesH: "出典からの根拠引用",
    anchorRef: "根拠",
    type: { SOURCE_FACT: "出典の事実", TECHNICAL_INTERPRETATION: "解釈（AI、非公式）", ORIGINAL_INSIGHT: "見解（AI、非公式）", UNKNOWN: "不明" },
    division: { ide: "IDE", cli: "CLI", web: "Web", crew: "Crew", powers: "Powers", extensions: "拡張機能", models: "モデル", general: "一般", mobile: "モバイル", blog: "ブログ", agents: "Agents", unclassified: "未分類" },
  },
};
export const kt = (lang: Lang): KiroDict => kiroDict[lang];
