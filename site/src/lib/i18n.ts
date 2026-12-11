import type { Lang } from "./types";
import { enUi, jaUi, type Ui } from "./i18n-ui";

export interface Dict {
  siteName: string;
  tagline: string;
  nav: { overview: string; updates: string; packages: string; community: string; github: string; about: string; privacy: string; corrections: string };
  shell: {
    subtitle: string; navLabel: string; breadcrumbLabel: string; menuOpen: string; menuClose: string; language: string;
    unofficialPill: string; unofficialText: string; externalLink: string; footerNav: string;
    searchLabel: string; searchPlaceholder: string; searchSubmit: string; searchOpen: string; searchClose: string;
  };
  pkgStatus: Record<"none" | "published" | "pending" | "listed", string>;
  updates: {
    featured: string; featuredRule: string; searchLabel: string; searchPlaceholder: string; periodLabel: string;
    period: Record<"all" | "7d" | "30d" | "90d", string>;
    productLabel: string; typeLabel: string;
    counts: { direct: string; contextual: string; unknown: string };
  };
  ui: Ui;
  switchTo: string;
  switchLabel: string;
  skip: string;
  banner: { sample: string; preview: string; sampleDetail: string; previewDetail: string; pagesPreview: string; pagesPreviewDetail: string };
  footer: { unofficial: string; noLogos: string };
  home: {
    title: string; lastVerified: string; filters: string; package: string; category: string; all: string;
    empty: string; withdrawn: string; noMatch: string; count: string; dataWarnings: string; generated: string;
  };
  badge: { pendingReview: string; sample: string; tagOnly: string; metadataOnly: string };
  agentic: {
    state: Record<"ANALYZED" | "INSUFFICIENT_SOURCES" | "TEMPLATE" | "NOT_ANALYZED", string>;
    stateDetail: Record<"ANALYZED" | "INSUFFICIENT_SOURCES" | "TEMPLATE" | "NOT_ANALYZED", string>;
    kind: Record<"FACT" | "INFERENCE" | "UNKNOWN", string>;
    kindHelp: Record<"FACT" | "INFERENCE" | "UNKNOWN", string>;
    section: Record<string, string>;
    aiLabel: string; model: string; modelUnknown: string; notVerified: string; prompt: string;
    impact: Record<"DIRECT_IMPACT" | "CONTEXTUAL_IMPACT" | "UNKNOWN", string>;
    impactHelp: Record<"DIRECT_IMPACT" | "CONTEXTUAL_IMPACT" | "UNKNOWN", string>;
    ctx: { notice: string; reasoning: string; context: string; conditions: string; unverified: string; basisSources: string };
    awsUnknown: string; awsStated: string; filterState: string; related: string; noRelated: string; sections: string;
    layer: { quickTitle: string; quickHelp: string; detailNote: string; action: Record<"REQUIRED" | "RECOMMENDED" | "NONE", string>; goTo: string };
    scope: { EXISTING_CONTEXT: string; CHANGED_IN_VERSION: string };
  };
  detail: {
    published: string; lastVerified: string; source: string; officialSource: string; tagSource: string; version: string;
    facts: string; inferences: string; unknowns: string; noneInGroup: string; evidence: string; refLink: string; excerpt: string;
    impact: string; guidance: string; constraints: string; notAnalyzed: string; basis: string;
    aiTitle: string; aiYes: string; aiNo: string; aiUnknown: string; accuracy: string; accuracyNotMeasured: string;
    discussion: string; discussionKey: string; discussionOff: string; back: string; unknownDate: string; category: string;
  };
  giscus: { title: string; disabled: string; key: string };
  about: { title: string; body: string[]; coverageNo: string; coverageYes: string; sources: string; sourcesBody: string; policy: string; policyBody: string[] };
  privacy: { title: string; body: string[] };
  corrections: { title: string; body: string[]; link: string; linkOff: string };
}

export const dict: Record<Lang, Dict> = {
  en: {
    siteName: "Agentic Dev Pulse",
    tagline: "An unofficial tracker of updates to agentic development tools",
    nav: { overview: "Overview", updates: "Latest Updates", packages: "Packages", community: "Community", github: "GitHub", about: "About", privacy: "Privacy", corrections: "Corrections" },
    shell: {
      subtitle: "Independent insights on agentic development", navLabel: "Main", breadcrumbLabel: "Breadcrumb", menuOpen: "Open menu", menuClose: "Close menu", language: "Language",
      unofficialPill: "Unofficial Project", unofficialText: "A personal, non-profit initiative for the developer community.",
      externalLink: "(opens in a new tab)", footerNav: "Site information",
      searchLabel: "Search updates", searchPlaceholder: "Search updates, analysis, or packages…", searchSubmit: "Search", searchOpen: "Open search", searchClose: "Close search",
    },
    pkgStatus: { none: "Not available", published: "Published", pending: "Pending review", listed: "Listed" },
    updates: {
      featured: "Featured update", featuredRule: "Featured rule: the update with the newest published date. If dates tie, an analyzed update comes first, then the smaller update ID.",
      searchLabel: "Search", searchPlaceholder: "Title, summary, package or version", periodLabel: "Period",
      period: { all: "All time", "7d": "Last 7 days", "30d": "Last 30 days", "90d": "Last 90 days" },
      productLabel: "Product", typeLabel: "Source type",
      counts: { direct: "Direct impact", contextual: "Contextual impact", unknown: "Unknown" },
    },
    ui: enUi,
    switchTo: "日本語",
    switchLabel: "Switch to Japanese",
    skip: "Skip to content",
    banner: {
      sample: "Sample data",
      preview: "Preview, not published, pending human review",
      sampleDetail: "This site is showing sample or synthetic data. Do not rely on it.",
      previewDetail: "These pages are a preview. They have not been published and are waiting for human review.",
      pagesPreview: "PREVIEW for design and function acceptance. SYNTHETIC data.",
      pagesPreviewDetail: "Every record here is invented (SYNTHETIC). This is not official and not published, and nothing here is real Kiro or AI-DLC information. The noindex setting only asks search engines to skip this site. It is not access control.",
    },
    footer: {
      unofficial: "Unofficial. Agentic Dev Pulse is an independent project and is not affiliated with, endorsed by, or sponsored by Amazon Web Services or Kiro.",
      noLogos: "No official logos are used.",
    },
    home: {
      title: "Latest updates", lastVerified: "Last verified", filters: "Filters", package: "Package", category: "Category", all: "All",
      empty: "No updates are available yet.", withdrawn: "All previously published updates were withdrawn after review (see Corrections).", noMatch: "No updates match the selected filters.", count: "updates shown",
      dataWarnings: "Some entries were skipped because their data was invalid:", generated: "Data generated",
    },
    badge: { pendingReview: "Pending human review", sample: "Sample", tagOnly: "Tag-only (no GitHub Release)", metadataOnly: "Metadata only" },
    agentic: {
      state: { ANALYZED: "Analyzed by AI", INSUFFICIENT_SOURCES: "Not analyzed (sources too thin)", TEMPLATE: "Template only", NOT_ANALYZED: "Not analyzed" },
      stateDetail: {
        ANALYZED: "An AI agent read the collected source excerpts and wrote this analysis.",
        INSUFFICIENT_SOURCES: "An AI agent looked at this update and found too little source text to analyze.",
        TEMPLATE: "Only a fixed template and source metadata were used. No analysis of the content was done.",
        NOT_ANALYZED: "No analysis is recorded for this update.",
      },
      kind: { FACT: "FACT", INFERENCE: "INFERENCE", UNKNOWN: "UNKNOWN" },
      kindHelp: { FACT: "Stated in the source, with a quoted excerpt", INFERENCE: "Reasoned from the source, not stated in it", UNKNOWN: "The source does not say" },
      section: {
        specific_changes: "Specific changes", aws_developer_impact: "AWS developer impact", use_cases: "Use cases", how_to_use: "How to use",
        applicability: "Who this applies to", constraints: "Constraints", compatibility: "Compatibility", security_considerations: "Security",
        unknowns: "Unknowns",
      },
      aiLabel: "AI generated analysis", model: "Model", modelUnknown: "UNKNOWN (not recorded)",
      notVerified: "Facts have not been verified by a human. Check the official source before relying on this.",
      impact: { DIRECT_IMPACT: "Direct impact", CONTEXTUAL_IMPACT: "Contextual impact (inference)", UNKNOWN: "Impact unknown" },
      impactHelp: {
        DIRECT_IMPACT: "The official source states an impact on AWS environments",
        CONTEXTUAL_IMPACT: "Reasoned from confirmed changes. Not stated by the source and not tested in AWS",
        UNKNOWN: "Not enough grounds to say",
      },
      ctx: { notice: "INFERENCE: not stated by the official source and not verified in any AWS environment.", reasoning: "Reasoning",
             context: "Assumed AWS development context", conditions: "Conditions for this to apply", unverified: "Not verified",
             basisSources: "Basis in the official source" },
      prompt: "Prompt version", awsUnknown: "AWS impact: unknown", awsStated: "Impact stated (not classified)",
      filterState: "Analysis", related: "Related updates", noRelated: "No related updates.", sections: "Analysis sections",
      layer: {
        quickTitle: "Quick summary", quickHelp: "The main points of this update. Each points at the detailed items below, which carry the evidence.",
        detailNote: "Technical analysis follows. Evidence (short quotes and links to the pinned source lines) is shown under each item.",
        action: { REQUIRED: "Action required", RECOMMENDED: "Check recommended", NONE: "No action needed" }, goTo: "Details",
      },
      scope: { EXISTING_CONTEXT: "Existing behavior (context, not new in this version)", CHANGED_IN_VERSION: "Changed in this version" },
    },
    detail: {
      published: "Published", lastVerified: "Last verified", source: "Source", officialSource: "Open the official source", tagSource: "Open the Git commit of tag {tag} (no GitHub Release exists)", version: "Version",
      facts: "Facts", inferences: "Inferences", unknowns: "Unknown", noneInGroup: "None recorded.", evidence: "Evidence", refLink: "Reference link (no quotation). Open the linked lines in the official source.", excerpt: "Quoted excerpt",
      impact: "AWS developer impact", guidance: "Usage guidance", constraints: "Constraints",
      notAnalyzed: "Not analyzed. This update has not been assessed for this topic.", basis: "Basis",
      aiTitle: "How this text was produced",
      aiYes: "This text was generated by an AI model. It may contain mistakes.",
      aiNo: "This text was generated from a fixed template and source metadata. No AI model was called.",
      aiUnknown: "How this text was produced is not recorded.",
      accuracy: "Accuracy", accuracyNotMeasured: "NOT_MEASURED (accuracy has not been measured)",
      discussion: "Discussion", discussionKey: "Discussion key", discussionOff: "Discussion is not enabled yet.", back: "Back to updates",
      unknownDate: "Unknown", category: "Category",
    },
    giscus: {
      title: "Comments",
      disabled: "Comments are not enabled. When a maintainer turns them on, discussion for this update will use the key below. No external script is loaded.",
      key: "Discussion key",
    },
    about: {
      title: "About and usage policy",
      body: [
        "Agentic Dev Pulse is an unofficial, independent project that lists updates to agentic development tools and shows what each source says.",
        "It is not affiliated with, endorsed by, or sponsored by Amazon Web Services or Kiro. No official logos are used.",
        "Each entry links to its official source. Check the source before acting on anything here.",
      ],
      coverageNo: "Coverage is limited. This site does not cover all of Kiro or all of any product. It lists only the sources and update types it has been set up to read.",
      coverageYes: "The data reports whole product coverage.",
      sources: "Sources", sourcesBody: "Entries come from public release metadata and change logs of the listed packages. Each entry shows its source link, publication date and the time it was last verified.",
      policy: "Usage policy",
      policyBody: [
        "Text on this site is a summary aid. Facts, inferences and unknowns are separated, and each fact points to evidence.",
        "Where text is AI generated, the page says so. Where it is generated from a template, the page says that no AI model was called.",
        "Accuracy of generated text has not been measured.",
      ],
    },
    privacy: {
      title: "Privacy Notice",
      body: [
        "This site is static. It has no accounts, no forms and no analytics, and it sets no cookies.",
        "Pages do not request resources from other sites. Links to official sources open those sites, which have their own policies.",
        "The comment area is disabled. If a maintainer enables it later, this notice will be updated first.",
        "The hosting provider may keep ordinary access logs outside this project's control.",
      ],
    },
    corrections: {
      title: "Corrections and removal requests",
      body: [
        "If an entry is wrong, out of date, or should be removed, open a correction request in the project repository.",
        "Say which entry (its update id) and what should change. Link to the official source if you can.",
        "Rights holders and the people named in entries can ask for removal in the same way.",
      ],
      link: "Open a correction request", linkOff: "The repository link is not configured.",
    },
  },
  ja: {
    siteName: "Agentic Dev Pulse",
    tagline: "エージェント型開発ツールの更新を追う非公式トラッカー",
    nav: { overview: "概要", updates: "最新の更新", packages: "パッケージ", community: "コミュニティ", github: "GitHub", about: "このサイトについて", privacy: "プライバシー", corrections: "訂正依頼" },
    shell: {
      subtitle: "Agentic開発のための独立した技術情報", navLabel: "メイン", breadcrumbLabel: "パンくずリスト", menuOpen: "メニューを開く", menuClose: "メニューを閉じる", language: "言語",
      unofficialPill: "非公式プロジェクト", unofficialText: "開発者コミュニティのための、個人による非営利の取り組みです。",
      externalLink: "(新しいタブで開きます)", footerNav: "サイト情報",
      searchLabel: "更新を検索", searchPlaceholder: "更新、分析、パッケージを検索…", searchSubmit: "検索", searchOpen: "検索を開く", searchClose: "検索を閉じる",
    },
    pkgStatus: { none: "利用不可", published: "公開済み", pending: "レビュー待ち", listed: "掲載中" },
    updates: {
      featured: "注目の更新", featuredRule: "注目の基準: 公開日が最も新しい更新。同日の場合は分析済みの更新を優先し、次に更新 ID が小さいものを選びます。",
      searchLabel: "検索", searchPlaceholder: "タイトル、概要、パッケージ、バージョン", periodLabel: "期間",
      period: { all: "すべての期間", "7d": "過去 7 日", "30d": "過去 30 日", "90d": "過去 90 日" },
      productLabel: "プロダクト", typeLabel: "情報源の種類",
      counts: { direct: "直接の影響", contextual: "文脈上の影響", unknown: "不明" },
    },
    ui: jaUi,
    switchTo: "English",
    switchLabel: "英語に切り替え",
    skip: "本文へ移動",
    banner: {
      sample: "サンプルデータ",
      preview: "プレビュー(未公開、人間によるレビュー待ち)",
      sampleDetail: "このサイトはサンプルまたは合成データを表示しています。信頼しないでください。",
      previewDetail: "これらのページはプレビューです。公開されておらず、人間によるレビューを待っています。",
      pagesPreview: "デザインと機能の受け入れ確認用のプレビューです。合成データです。",
      pagesPreviewDetail: "ここにある記録はすべて架空(合成、SYNTHETIC)です。公式のものではなく、公開もされていません。Kiro や AI-DLC の実際の情報は一切含まれません。noindex は検索エンジンに載せないよう依頼する設定にすぎず、アクセス制御ではありません。",
    },
    footer: {
      unofficial: "非公式です。Agentic Dev Pulse は独立したプロジェクトであり、Amazon Web Services および Kiro とは提携・承認・後援の関係にありません。",
      noLogos: "公式ロゴは使用していません。",
    },
    home: {
      title: "最新の更新", lastVerified: "最終確認", filters: "絞り込み", package: "パッケージ", category: "カテゴリ", all: "すべて",
      empty: "まだ表示できる更新がありません。", withdrawn: "これまでに公開した更新はすべて、レビューのうえ取り下げました(訂正ページを参照)。", noMatch: "選択した条件に合う更新はありません。", count: "件を表示",
      dataWarnings: "データが不正なため、次の項目を除外しました:", generated: "データ生成時刻",
    },
    badge: { pendingReview: "人間のレビュー待ち", sample: "サンプル", tagOnly: "タグのみ(GitHub Release なし)", metadataOnly: "メタデータのみ" },
    agentic: {
      state: { ANALYZED: "AI 分析済み", INSUFFICIENT_SOURCES: "未分析(情報源が不足)", TEMPLATE: "テンプレートのみ", NOT_ANALYZED: "未分析" },
      stateDetail: {
        ANALYZED: "AI エージェントが収集した情報源の抜粋を読み、この分析を書きました。",
        INSUFFICIENT_SOURCES: "AI エージェントがこの更新を確認しましたが、分析するには情報源のテキストが不足していました。",
        TEMPLATE: "固定のテンプレートと情報源のメタデータだけを使っています。内容の分析は行っていません。",
        NOT_ANALYZED: "この更新の分析は記録されていません。",
      },
      kind: { FACT: "事実(FACT)", INFERENCE: "推論(INFERENCE)", UNKNOWN: "不明(UNKNOWN)" },
      kindHelp: { FACT: "情報源に記載があり、引用抜粋つき", INFERENCE: "情報源から推論したもので、記載はない", UNKNOWN: "情報源には書かれていない" },
      section: {
        specific_changes: "具体的な変更", aws_developer_impact: "AWS 開発者への影響", use_cases: "ユースケース", how_to_use: "使い方",
        applicability: "対象となる人", constraints: "制約", compatibility: "互換性", security_considerations: "セキュリティ",
        unknowns: "不明な点",
      },
      aiLabel: "AI が生成した分析", model: "モデル", modelUnknown: "UNKNOWN(記録なし)",
      notVerified: "事実は人間による検証を受けていません。利用前に公式の情報源を確認してください。",
      impact: { DIRECT_IMPACT: "直接の影響", CONTEXTUAL_IMPACT: "文脈上の影響(推論)", UNKNOWN: "影響は不明" },
      impactHelp: {
        DIRECT_IMPACT: "公式情報に AWS 環境への影響が記載されている",
        CONTEXTUAL_IMPACT: "確認済みの変更内容から考察したもの。情報源には記載がなく、AWS 環境では動作確認していない",
        UNKNOWN: "判断する十分な根拠がない",
      },
      ctx: { notice: "推論(INFERENCE): 公式情報には記載がなく、AWS 環境では検証していません。", reasoning: "推論の過程",
             context: "想定する AWS 開発の文脈", conditions: "適用される条件", unverified: "未検証の事項",
             basisSources: "根拠となる公式情報" },
      prompt: "プロンプトのバージョン", awsUnknown: "AWS への影響: 不明", awsStated: "影響の記載あり(分類なし)",
      filterState: "分析", related: "関連する更新", noRelated: "関連する更新はありません。", sections: "分析の項目",
      layer: {
        quickTitle: "クイックサマリー", quickHelp: "この更新の要点です。各項目は、根拠をもつ下の詳細項目を指しています。",
        detailNote: "以降が技術的な分析です。根拠(短い引用と、固定された情報源の行へのリンク)は各項目の下に表示します。",
        action: { REQUIRED: "対応が必要", RECOMMENDED: "確認を推奨", NONE: "対応は不要" }, goTo: "詳細",
      },
      scope: { EXISTING_CONTEXT: "既存の仕様(背景であり、このバージョンの新規変更ではない)", CHANGED_IN_VERSION: "このバージョンでの変更" },
    },
    detail: {
      published: "公開日", lastVerified: "最終確認", source: "情報源", officialSource: "公式の情報源を開く", tagSource: "タグ {tag} の Git コミットを開く(GitHub Release はありません)", version: "バージョン",
      facts: "事実", inferences: "推論", unknowns: "不明", noneInGroup: "記録はありません。", evidence: "根拠", refLink: "参照リンク(引用なし)。リンク先の行を公式の情報源で確認してください。", excerpt: "引用抜粋",
      impact: "AWS 開発者への影響", guidance: "利用ガイダンス", constraints: "制約",
      notAnalyzed: "未分析です。この更新についてこの項目は評価していません。", basis: "根拠の説明",
      aiTitle: "このテキストの作成方法",
      aiYes: "このテキストは AI モデルが生成したものです。誤りを含む可能性があります。",
      aiNo: "このテキストは固定のテンプレートと情報源のメタデータから生成しました。AI モデルは呼び出していません。",
      aiUnknown: "このテキストの作成方法は記録されていません。",
      accuracy: "精度", accuracyNotMeasured: "NOT_MEASURED(精度は測定していません)",
      discussion: "ディスカッション", discussionKey: "ディスカッションキー", discussionOff: "ディスカッションはまだ有効ではありません。", back: "更新一覧へ戻る",
      unknownDate: "不明", category: "カテゴリ",
    },
    giscus: {
      title: "コメント",
      disabled: "コメントは有効ではありません。管理者が有効にした場合、この更新のディスカッションには下のキーを使います。外部スクリプトは読み込みません。",
      key: "ディスカッションキー",
    },
    about: {
      title: "このサイトについて・利用方針",
      body: [
        "Agentic Dev Pulse は、エージェント型開発ツールの更新を一覧し、各情報源の記載内容を示す非公式の独立プロジェクトです。",
        "Amazon Web Services および Kiro とは提携・承認・後援の関係にありません。公式ロゴは使用していません。",
        "各項目は公式の情報源へリンクしています。ここにある内容に基づいて行動する前に、情報源を確認してください。",
      ],
      coverageNo: "対象範囲は限定的です。このサイトは Kiro の全体や、どの製品の全体も網羅していません。読み取るよう設定した情報源と更新の種類だけを扱います。",
      coverageYes: "このデータは製品全体を網羅しているとしています。",
      sources: "情報源", sourcesBody: "項目は、掲載パッケージの公開リリースのメタデータと変更履歴から作成しています。各項目に情報源リンク、公開日、最終確認時刻を表示します。",
      policy: "利用方針",
      policyBody: [
        "このサイトのテキストは要約の補助です。事実、推論、不明を分けて表示し、事実には根拠を付けています。",
        "AI が生成したテキストにはその旨を表示します。テンプレートから生成したテキストには、AI モデルを呼び出していないことを表示します。",
        "生成テキストの精度は測定していません。",
      ],
    },
    privacy: {
      title: "プライバシーに関するお知らせ",
      body: [
        "このサイトは静的です。アカウント、フォーム、アクセス解析はなく、Cookie も設定しません。",
        "ページは他のサイトのリソースを読み込みません。公式の情報源へのリンク先には、そのサイト独自の方針があります。",
        "コメント欄は無効です。将来管理者が有効にする場合は、先にこのお知らせを更新します。",
        "ホスティング事業者が通常のアクセスログを保持することがありますが、このプロジェクトでは制御できません。",
      ],
    },
    corrections: {
      title: "訂正・削除の依頼",
      body: [
        "項目が誤っている、古い、または削除すべき場合は、プロジェクトのリポジトリで訂正依頼を作成してください。",
        "対象の項目(update id)と、何を変えるべきかを書いてください。可能であれば公式の情報源へのリンクも付けてください。",
        "権利者や項目に名前が出ている方も、同じ方法で削除を依頼できます。",
      ],
      link: "訂正依頼を作成する", linkOff: "リポジトリへのリンクは設定されていません。",
    },
  },
};

export const t = (lang: Lang): Dict => dict[lang];

export function correctionUrl(slug: string, template: string): string {
  return `https://github.com/${slug}/issues/new?template=${encodeURIComponent(template)}`;
}
