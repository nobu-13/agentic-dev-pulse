import type { AwsImpactClass, Lang } from "./types";
import { enUi, jaUi, type Ui } from "./i18n-ui";

export interface Dict {
  siteName: string;
  tagline: string;
  nav: { overview: string; updates: string; packages: string; community: string; github: string; about: string; privacy: string; corrections: string; harnesses: string };
  shell: {
    subtitle: string; navLabel: string; breadcrumbLabel: string; menuOpen: string; menuClose: string; language: string;
    unofficialPill: string; unofficialText: string; externalLink: string; footerNav: string;
    searchLabel: string; searchPlaceholder: string; searchSubmit: string; searchOpen: string; searchClose: string;
  };
  harnessNav: { planned: string; note: string };
  pkgStatus: Record<"none" | "published" | "pending" | "listed", string>;
  updates: {
    featured: string; featuredRule: string; searchLabel: string; searchPlaceholder: string; periodLabel: string;
    period: Record<"all" | "7d" | "30d" | "90d", string>;
    productLabel: string; typeLabel: string;
    counts: { direct: string; contextual: string; unknown: string };
    claimCounts: { direct: string; contextual: string; unknown: string };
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
    aiLabel: string; model: string; modelUnknown: string; notVerified: string; notVerifiedPending: string; prompt: string;
    impact: Record<"DIRECT_IMPACT" | "CONTEXTUAL_IMPACT" | "UNKNOWN", string>;
    impactHelp: Record<"DIRECT_IMPACT" | "CONTEXTUAL_IMPACT" | "UNKNOWN", string>;
    awsClass: Record<AwsImpactClass, string>;
    awsClassLegend: string;
    awsContextNote: string;
    awsClassHelp: Record<AwsImpactClass, string>;
    ctx: { notice: string; reasoning: string; context: string; conditions: string; unverified: string; basisSources: string };
    awsUnknown: string; awsStated: string; filterState: string; related: string; noRelated: string; sections: string;
    layer: { quickTitle: string; quickHelp: string; detailNote: string; action: Record<"REQUIRED" | "RECOMMENDED" | "NONE", string>; goTo: string };
    scope: { EXISTING_CONTEXT: string; CHANGED_IN_VERSION: string };
  };
  detail: {
    published: string; lastVerified: string; source: string; officialSource: string; tagSource: string; version: string;
    facts: string; inferences: string; unknowns: string; noneInGroup: string; evidence: string; refLink: string; excerpt: string;
    impact: string; guidance: string; constraints: string; notAnalyzed: string; basis: string; englishOriginal: string;
    aiTitle: string; aiYes: string; aiNo: string; aiUnknown: string; accuracy: string; accuracyNotMeasured: string; accuracyNotApplicable: string;
    discussion: string; discussionKey: string; discussionOff: string; back: string; unknownDate: string; unknownDateTag: string; category: string; backToTop: string;
  };
  giscus: { title: string; disabled: string; key: string };
  about: { title: string; body: string[]; coverageNo: string; coverageYes: string; sources: string; sourcesBody: string; policy: string; policyBody: string[] };
  privacy: {
    title: string; body: string[];
    thirdParty: PrivacySection; analyticsOff: PrivacySection; analyticsSuspended: PrivacySection; analytics: PrivacySection[]; contact: PrivacySection;
    links: { intro: string; policy: string; partner: string; safeguarding: string; cookies: string; optout: string };
  };
  corrections: { title: string; body: string[]; link: string; linkOff: string };
}

export interface PrivacySection { h: string; p: string[] }

export const dict: Record<Lang, Dict> = {
  en: {
    siteName: "Agentic Dev Pulse",
    tagline: "An unofficial tracker of updates to agentic development tools",
    nav: { overview: "Overview", updates: "Latest Updates", packages: "Packages", community: "Community", github: "GitHub", about: "About", privacy: "Privacy", corrections: "Corrections", harnesses: "Harnesses" },
    shell: {
      subtitle: "Independent insights on agentic development", navLabel: "Main", breadcrumbLabel: "Breadcrumb", menuOpen: "Open menu", menuClose: "Close menu", language: "Language",
      unofficialPill: "Unofficial Project", unofficialText: "A personal, non-profit initiative for the developer community.",
      externalLink: "(opens in a new tab)", footerNav: "Site information",
      searchLabel: "Search updates", searchPlaceholder: "Search updates, analysis, or packages…", searchSubmit: "Search", searchOpen: "Open search", searchClose: "Close search",
    },
    harnessNav: { planned: "Planned", note: "Timing is not decided. The order does not show priority." },
    pkgStatus: { none: "Not published yet", published: "Published", pending: "Pending review", listed: "Listed" },
    updates: {
      featured: "Featured update", featuredRule: "Featured rule: the update with the newest published date. If dates tie, an analyzed update comes first, then the smaller update ID.",
      searchLabel: "Search", searchPlaceholder: "Title, summary, package or version", periodLabel: "Period",
      period: { all: "All time", "7d": "Last 7 days", "30d": "Last 30 days", "90d": "Last 90 days" },
      productLabel: "Product", typeLabel: "Source type",
      counts: { direct: "Direct impact", contextual: "Contextual impact", unknown: "Unknown" },
      claimCounts: { direct: "Direct impact claims", contextual: "Contextual impact claims", unknown: "Unknown impact claims" },
    },
    ui: enUi,
    switchTo: "日本語",
    switchLabel: "Switch to Japanese",
    skip: "Skip to content",
    banner: {
      sample: "Sample data",
      preview: "Preview, not published, pending human review",
      sampleDetail: "This site is showing sample or synthetic data. Do not rely on it.",
      previewDetail: "These pages are a preview. The analysis pages have not been published and are waiting for human review. A page marked Metadata only shows release metadata that was already approved for publication.",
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
        NOT_ANALYZED: "No analysis is recorded for this update. The analysis reads the official CHANGELOG at the version's tagged commit. If that commit has no section for the version, nothing is analyzed. A later CHANGELOG may describe it, but analyzing from a later commit needs a human policy decision.",
      },
      kind: { FACT: "FACT", INFERENCE: "INFERENCE", UNKNOWN: "UNKNOWN" },
      kindHelp: { FACT: "Stated in the source. Open the evidence of a claim to see the pinned source lines, with a quoted excerpt where one is recorded", INFERENCE: "Reasoned from the source, not stated in it", UNKNOWN: "The source does not say" },
      section: {
        specific_changes: "Specific changes", aws_developer_impact: "AWS developer impact", use_cases: "Use cases", how_to_use: "How to use",
        applicability: "Who this applies to", constraints: "Constraints", compatibility: "Compatibility", security_considerations: "Security",
        unknowns: "Unknowns",
      },
      aiLabel: "AI generated analysis", model: "Model", modelUnknown: "Not named in the record",
      notVerifiedPending: "A person has not yet approved this revision for publication. Facts are not individually verified. Check the official source before relying on this.",
      notVerified: "A person approved this entry for publication. That approval is not a check of each fact. Check the official source before relying on this.",
      impact: { DIRECT_IMPACT: "Direct impact", CONTEXTUAL_IMPACT: "Contextual impact (inference)", UNKNOWN: "Impact unknown" },
      impactHelp: {
        DIRECT_IMPACT: "The official source states an effect on the user's own AWS resources or environment",
        CONTEXTUAL_IMPACT: "Reasoned from confirmed changes. Not stated by the source and not tested in AWS",
        UNKNOWN: "Not enough grounds to say",
      },
      awsClassLegend: "Tags on the items below",
      awsContextNote: "The AWS link in the items below is this analysis's reasoning from the changes, not a statement of the source. Where the CHANGELOG itself names an AWS service, the item says so.",
      awsClass: { DIRECT_USER_AWS_IMPACT: "Affects your AWS resources", PRODUCT_AWS_DEPENDENCY: "Product uses an AWS service", UPSTREAM_REPO_CI_CD: "Upstream repository CI/CD only",
        AWS_DEVELOPER_CONTEXT: "AWS development context (inference)", NOT_STATED: "No AWS service named", UNDETERMINED: "Impact undetermined" },
      awsClassHelp: {
        DIRECT_USER_AWS_IMPACT: "The official source states an effect on the user's own AWS resources, identity or deployment",
        PRODUCT_AWS_DEPENDENCY: "The product can use an AWS service (for example as a model provider). No effect on your AWS resources is stated",
        UPSTREAM_REPO_CI_CD: "The change concerns the upstream repository's own build or CI/CD workflow, not your environment",
        AWS_DEVELOPER_CONTEXT: "AWS is the assumed setting. The effect is reasoned, not stated by the source",
        NOT_STATED: "The official source names no AWS service and states no AWS effect for this item", UNDETERMINED: "The evidence does not allow a decision",
      },
      ctx: { notice: "INFERENCE: not stated by the official source and not verified in any AWS environment.", reasoning: "Reasoning",
             context: "Assumed AWS development context", conditions: "Conditions for this to apply", unverified: "Not verified",
             basisSources: "Basis in the official source" },
      prompt: "Prompt version", awsUnknown: "AWS impact: unknown", awsStated: "Impact stated (not classified)",
      filterState: "Analysis", related: "Related updates", noRelated: "No related updates.", sections: "Analysis sections",
      layer: {
        quickTitle: "Quick summary", quickHelp: "The main points of this update. Each points at the detailed items below, which carry the evidence. The counts in the header cover only these key points; the technical analysis below has its own counts of all items.",
        detailNote: "Technical analysis follows. Evidence (short quotes and links to the pinned source lines) is shown under each item.",
        action: { REQUIRED: "Action required", RECOMMENDED: "Check recommended", NONE: "No action needed" }, goTo: "Details",
      },
      scope: { EXISTING_CONTEXT: "Existing behavior (context, not new in this version)", CHANGED_IN_VERSION: "Changed in this version" },
    },
    detail: {
      published: "Published", lastVerified: "Last verified", source: "Source", officialSource: "Open the official source", tagSource: "Open the Git commit of tag {tag} (no GitHub Release exists)", version: "Version",
      facts: "Facts", inferences: "Inferences", unknowns: "Unknown", noneInGroup: "None recorded.", evidence: "Evidence", refLink: "Reference link (no quotation). Open the linked lines in the official source.", excerpt: "Quoted excerpt",
      impact: "AWS developer impact", guidance: "Usage guidance", constraints: "Constraints",
      notAnalyzed: "Not analyzed. This update has not been assessed for this topic.", basis: "Basis", englishOriginal: "English original",
      aiTitle: "How this text was produced",
      aiYes: "This text was generated by an AI model. It may contain mistakes.",
      aiNo: "This text was generated from a fixed template and source metadata. No AI model was called.",
      aiUnknown: "How this text was produced is not recorded.",
      accuracy: "Accuracy", accuracyNotApplicable: "Not applicable (no analysis)", accuracyNotMeasured: "Not measured (accuracy has not been measured)",
      discussion: "Discussion", discussionKey: "Discussion key", discussionOff: "Discussion is not enabled yet.", back: "Back to updates",
      unknownDate: "Unknown", unknownDateTag: "Not recorded (tag only, no release date)", category: "Category", backToTop: "Back to top",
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
      sources: "Sources", sourcesBody: "Entries come from public release metadata and change logs of the listed packages. Each entry shows its source link, the publication date when the source gives one (an entry that comes from a tag only shows \"Not recorded\"), and the time it was last verified.",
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
        "This site is a static site. It has no accounts and no sign-up or contact forms. The only forms are the search and filter boxes, which run in your browser and send nothing to a server of this project. The project runs no server or database of its own and keeps no visitor data itself.",
        "Third-party services that the site depends on still process some data when you visit, as described below. The Analytics section below says whether analytics is active in this version of the site. This notice describes the current setup and is not a guarantee of compliance with any law.",
      ],
      thirdParty: {
        h: "Information processed by third parties",
        p: [
          "Hosting: the pages are served by GitHub Pages. GitHub may keep ordinary access logs, for example your IP address and the pages you request, under its own policies. The project does not control or see these logs.",
          "Links: links to official sources and to GitHub open those sites, which have their own policies.",
          "GitHub Discussions and giscus: the comment area on article pages is currently disabled and loads no giscus script. The article page only offers a link to GitHub Discussions, if one is configured. If a maintainer enables the giscus comment area later, it will load content from GitHub and giscus, comments will be posted with your GitHub account and are public, and this notice will be updated first. Do not post personal information in Discussions or issues.",
        ],
      },
      analyticsOff: {
        h: "Analytics",
        p: [
          "Analytics is not active on this version of the site. No Google Analytics script is loaded, no analytics cookies are set and no analytics data is sent. The site does not set any other cookies either.",
        ],
      },
      analyticsSuspended: {
        h: "Analytics",
        p: [
          "Analytics is not active on this version of the site. Google Analytics was suspended because a check found that the Google tag sent the full page address with its query string (for example words in a search link and utm parameters) and the full address of the previous page, which this notice had said would not be sent.",
          "While analytics is suspended, no Google Analytics script is loaded, no analytics data is sent and no analytics cookies are set, whatever you chose before. No consent banner or analytics settings control is shown, because there is nothing to accept. The site does not set any other cookies.",
          "If you accepted analytics on an earlier version of the site, the _ga cookies that the Google tag set then can stay in your browser until they expire or you delete them in your browser settings. This version of the site does not read them or send them anywhere. Your earlier choice also stays in this browser's local storage under the key adp-analytics-consent and is not used. Data that was already sent to Google is not deleted by the suspension.",
          "Analytics will be turned on again only after the problem is fixed and checked with the real Google tag, and after a maintainer decides to do so. This notice will be updated before that, and you will be asked for your consent again.",
        ],
      },
      analytics: [
        {
          h: "Analytics purpose and Google Analytics",
          p: [
            "The project wants to understand how many people reach and use the community: which languages, packages and articles are viewed, and whether links to official sources and to GitHub Discussions are used. The project uses Google Analytics 4, a service of Google, for this. It is used only if you accept it. The project does not use the data for advertising.",
            "If you accept, the site loads the Google tag from Google. The page views and link clicks that the site itself reports are designed to carry these items and no others of the data the site itself adds (the standard data that the Google tag collects by itself is described at the end of this section): the page address without any query string or fragment, the page title, the language of the page, the page type, the package and article identifier when the page has one, and for clicks on links to official sources or to GitHub Discussions, the host name of the target. Google also receives information that any browser request carries, such as your IP address and browser details. The site does not intentionally send text typed into the search box, names, email addresses or other personal data. If your browser provides the address of the page you came from, it is sent without query string or fragment, and only as the site name (origin) when that page is on another site. The page views that the site reports itself are designed to carry the page address without the query string, and words typed into the search box are not intentionally sent. Because the Google tag also collects standard data automatically, the page address and URL query parameters may still reach Google; the analytics property is set to redact the values of q parameters, so they appear as (redacted). The site also tells your browser not to send a Referer header to other sites (referrer policy same-origin), so Google should not receive one either. The tag setup asks the Google tag to turn off Google signals and ad personalization. The site sets the page address and the previous page explicitly and asks the Google tag to turn off its own automatic page view, so that one page view is sent for each page you open. These behaviours were checked with a local stand-in for the Google tag. After you withdraw, some browsers (WebKit, including Safari) may still send one page view that was already queued before you withdrew. The site does not rewrite the address in your browser to measure anything. If you did not accept, or after you withdraw, the site sends nothing and discards events that were still waiting to be sent. Because this notice changed, your earlier choice is not reused and you are asked again. Besides the page views and link clicks that the site reports itself, the Google tag also records the standard data that Google Analytics collects automatically (see Google's list at https://support.google.com/analytics/answer/9234069): page views, the number of users and sessions, engagement time, approximate location such as country or region taken from the IP address, device and browser, how you arrived (for example the traffic source), and standard events such as first_visit, session_start and user_engagement. The project accepts this standard collection. The project does not use Google signals, ad personalization, advertising or remarketing.",
          ],
        },
        {
          h: "Cookies and similar technologies",
          p: [
            "Before you choose, the site loads nothing from Google and sets no analytics cookies. If you accept, the Google tag sets the first-party cookies _ga (distinguishes users) and _ga_<container ID> (keeps session state). Google lists a default lifetime of 2 years for both. The site itself keeps your choice in this browser's local storage under the key adp-analytics-consent, and sets no cookie of its own.",
          ],
        },
        {
          h: "Data processing by Google",
          p: [
            "Google processes the data sent by the Google tag on behalf of the project, under Google's terms and policies. Processing may take place in other countries. Retention is set in the Google Analytics property by the maintainers. See the Google pages listed below for how Google handles this data.",
          ],
        },
        {
          h: "Your choices and withdrawing consent",
          p: [
            "Accepting and rejecting are equal choices, and the site works the same either way. You can change your choice at any time with the analytics settings control on this page. If you withdraw, the site stops new measurement, discards events that were not yet sent, and deletes the analytics cookies it is able to delete in this browser. Data that was already sent to Google is not deleted by withdrawing. You can also block or delete cookies in your browser settings, or install the Google Analytics opt-out browser add-on.",
          ],
        },
      ],
      contact: {
        h: "Contact",
        p: [
          "For questions about this notice, or to ask for a correction or removal, open an issue in the project repository using one of its issue templates. Please do not include personal information in public issues.",
        ],
      },
      links: {
        intro: "Google pages (external):",
        policy: "Google Privacy Policy",
        partner: "How Google uses information from sites or apps that use its services",
        safeguarding: "Safeguarding your data (Google Analytics)",
        cookies: "Cookie usage on websites (Google Analytics 4)",
        optout: "Google Analytics opt-out browser add-on",
      },
    },
    corrections: {
      title: "Corrections and removal requests",
      body: [
        "If an entry is wrong, out of date, or should be removed, open a correction request in the project repository.",
        "Say which entry (its update id, the last part of the page address, for example example-release-v1.2.3) and what should change. Link to the official source if you can.",
        "Rights holders and the people named in entries can ask for removal in the same way.",
      ],
      link: "Open a correction request", linkOff: "The repository link is not configured.",
    },
  },
  ja: {
    siteName: "Agentic Dev Pulse",
    tagline: "エージェント型開発ツールの更新を追う非公式トラッカー",
    nav: { overview: "概要", updates: "最新の更新", packages: "パッケージ", community: "コミュニティ", github: "GitHub", about: "このサイトについて", privacy: "プライバシー", corrections: "訂正依頼", harnesses: "ハーネス" },
    shell: {
      subtitle: "Agentic開発のための独立した技術情報", navLabel: "メイン", breadcrumbLabel: "パンくずリスト", menuOpen: "メニューを開く", menuClose: "メニューを閉じる", language: "言語",
      unofficialPill: "非公式プロジェクト", unofficialText: "開発者コミュニティのための、個人による非営利の取り組みです。",
      externalLink: "(新しいタブで開きます)", footerNav: "サイト情報",
      searchLabel: "更新を検索", searchPlaceholder: "更新、分析、パッケージを検索…", searchSubmit: "検索", searchOpen: "検索を開く", searchClose: "検索を閉じる",
    },
    harnessNav: { planned: "提供予定", note: "時期は未定です。並び順は優先度を表しません。" },
    pkgStatus: { none: "未掲載", published: "公開済み", pending: "レビュー待ち", listed: "掲載中" },
    updates: {
      featured: "注目の更新", featuredRule: "注目の基準: 公開日が最も新しい更新。同日の場合は分析済みの更新を優先し、次に更新 ID が小さいものを選びます。",
      searchLabel: "検索", searchPlaceholder: "タイトル、概要、パッケージ、バージョン", periodLabel: "期間",
      period: { all: "すべての期間", "7d": "過去 7 日", "30d": "過去 30 日", "90d": "過去 90 日" },
      productLabel: "プロダクト", typeLabel: "情報源の種類",
      counts: { direct: "直接の影響", contextual: "文脈上の影響", unknown: "不明" },
      claimCounts: { direct: "直接の影響の主張", contextual: "文脈上の影響の主張", unknown: "影響が不明の主張" },
    },
    ui: jaUi,
    switchTo: "English",
    switchLabel: "英語に切り替え",
    skip: "本文へ移動",
    banner: {
      sample: "サンプルデータ",
      preview: "プレビュー(未公開、人間によるレビュー待ち)",
      sampleDetail: "このサイトはサンプルまたは合成データを表示しています。信頼しないでください。",
      previewDetail: "これらのページはプレビューです。分析のページは公開されておらず、人間によるレビューを待っています。「メタデータのみ」と表示されたページは、公開承認済みのリリースのメタデータを示しています。",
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
        NOT_ANALYZED: "この更新の分析は記録されていません。分析の対象は、そのバージョンのタグが指すコミット時点の公式 CHANGELOG です。そのコミットにこのバージョンの節がなければ、何も分析されません。後のコミットの CHANGELOG に記載があっても、後のコミットから分析するかどうかは人間による方針判断が必要です。",
      },
      kind: { FACT: "事実(FACT)", INFERENCE: "推論(INFERENCE)", UNKNOWN: "不明(UNKNOWN)" },
      kindHelp: { FACT: "情報源に記載がある。各主張の根拠を開くと、固定した情報源の行を確認できる(引用抜粋がある場合は併記)", INFERENCE: "情報源から推論したもので、記載はない", UNKNOWN: "情報源には書かれていない" },
      section: {
        specific_changes: "具体的な変更", aws_developer_impact: "AWS 開発者への影響", use_cases: "ユースケース", how_to_use: "使い方",
        applicability: "対象となる人", constraints: "制約", compatibility: "互換性", security_considerations: "セキュリティ",
        unknowns: "不明な点",
      },
      aiLabel: "AI が生成した分析", model: "モデル", modelUnknown: "記録に名前なし",
      notVerifiedPending: "この改訂は、人間による公開承認をまだ受けていません。事実 1 件ずつの検証も行っていません。利用前に公式の情報源を確認してください。",
      notVerified: "人間がこの記事の公開を承認しましたが、それは事実 1 件ずつの検証ではありません。利用前に公式の情報源を確認してください。",
      impact: { DIRECT_IMPACT: "直接の影響", CONTEXTUAL_IMPACT: "文脈上の影響(推論)", UNKNOWN: "影響は不明" },
      impactHelp: {
        DIRECT_IMPACT: "公式情報に、利用者自身の AWS リソースまたは環境への影響が記載されている",
        CONTEXTUAL_IMPACT: "確認済みの変更内容から考察したもの。情報源には記載がなく、AWS 環境では動作確認していない",
        UNKNOWN: "判断する十分な根拠がない",
      },
      awsClassLegend: "以下の項目に付くタグ",
      awsContextNote: "以下の項目にある AWS との結び付きは、変更内容からのこの分析の推論であり、情報源の記述ではありません。CHANGELOG 自体が AWS のサービスを挙げている場合は、その項目にそう書いてあります。",
      awsClass: { DIRECT_USER_AWS_IMPACT: "利用者の AWS リソースに影響", PRODUCT_AWS_DEPENDENCY: "製品が AWS サービスを利用", UPSTREAM_REPO_CI_CD: "上流リポジトリの CI/CD のみ",
        AWS_DEVELOPER_CONTEXT: "AWS 開発の文脈(推論)", NOT_STATED: "AWS のサービスの記載なし", UNDETERMINED: "影響は判断できない" },
      awsClassHelp: {
        DIRECT_USER_AWS_IMPACT: "公式情報に、利用者自身の AWS リソース、認証情報、デプロイへの影響が記載されている",
        PRODUCT_AWS_DEPENDENCY: "製品が AWS サービス(例: モデルプロバイダー)を利用できる。利用者の AWS リソースへの影響は記載されていない",
        UPSTREAM_REPO_CI_CD: "変更は上流リポジトリ自身のビルドまたは CI/CD に関するもので、利用者の環境には関係しない",
        AWS_DEVELOPER_CONTEXT: "AWS を想定する文脈。影響は推論であり、情報源には記載がない",
        NOT_STATED: "公式情報は、この項目について AWS のサービスも AWS への影響も挙げていない", UNDETERMINED: "根拠からは判断できない",
      },
      ctx: { notice: "推論(INFERENCE): 公式情報には記載がなく、AWS 環境では検証していません。", reasoning: "推論の過程",
             context: "想定する AWS 開発の文脈", conditions: "適用される条件", unverified: "未検証の事項",
             basisSources: "根拠となる公式情報" },
      prompt: "プロンプトのバージョン", awsUnknown: "AWS への影響: 不明", awsStated: "影響の記載あり(分類なし)",
      filterState: "分析", related: "関連する更新", noRelated: "関連する更新はありません。", sections: "分析の項目",
      layer: {
        quickTitle: "クイックサマリー", quickHelp: "この更新の要点です。各項目は、根拠をもつ下の詳細項目を指しています。見出しの件数はこの要点だけの件数で、下の技術分析には全項目の件数があります。",
        detailNote: "以降が技術的な分析です。根拠(短い引用と、固定された情報源の行へのリンク)は各項目の下に表示します。",
        action: { REQUIRED: "対応が必要", RECOMMENDED: "確認を推奨", NONE: "対応は不要" }, goTo: "詳細",
      },
      scope: { EXISTING_CONTEXT: "既存の仕様(背景であり、このバージョンの新規変更ではない)", CHANGED_IN_VERSION: "このバージョンでの変更" },
    },
    detail: {
      published: "公開日", lastVerified: "最終確認", source: "情報源", officialSource: "公式の情報源を開く", tagSource: "タグ {tag} の Git コミットを開く(GitHub Release はありません)", version: "バージョン",
      facts: "事実", inferences: "推論", unknowns: "不明", noneInGroup: "記録はありません。", evidence: "根拠", refLink: "参照リンク(引用なし)。リンク先の行を公式の情報源で確認してください。", excerpt: "引用抜粋",
      impact: "AWS 開発者への影響", guidance: "利用ガイダンス", constraints: "制約",
      notAnalyzed: "未分析です。この更新についてこの項目は評価していません。", basis: "根拠の説明", englishOriginal: "英語の原文",
      aiTitle: "このテキストの作成方法",
      aiYes: "このテキストは AI モデルが生成したものです。誤りを含む可能性があります。",
      aiNo: "このテキストは固定のテンプレートと情報源のメタデータから生成しました。AI モデルは呼び出していません。",
      aiUnknown: "このテキストの作成方法は記録されていません。",
      accuracy: "精度", accuracyNotApplicable: "該当なし(分析なし)", accuracyNotMeasured: "未測定(精度は測定していません)",
      discussion: "ディスカッション", discussionKey: "ディスカッションキー", discussionOff: "ディスカッションはまだ有効ではありません。", back: "更新一覧へ戻る",
      unknownDate: "不明", unknownDateTag: "記録なし(タグのみで、リリース日がない)", category: "カテゴリ", backToTop: "ページの先頭へ戻る",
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
      sources: "情報源", sourcesBody: "項目は、掲載パッケージの公開リリースのメタデータと変更履歴から作成しています。各項目に情報源リンク、公開日(情報源が日付を示している場合。タグだけから作った項目は「記録なし」と表示します)、最終確認時刻を表示します。",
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
        "このサイトは静的なサイトです。アカウントも、登録フォームや問い合わせフォームもありません。フォームは検索とフィルターだけで、ブラウザー内で動き、このプロジェクトのサーバーには何も送りません。このプロジェクトは独自のサーバーやデータベースを運用しておらず、訪問者のデータを自ら保存することはありません。",
        "サイトが依存する第三者のサービスは、訪問時に一部のデータを処理します。詳細は以下のとおりです。アクセス解析がこのバージョンのサイトで有効かどうかは、下の「アクセス解析」の節に書いてあります。このお知らせは現在の構成の説明であり、特定の法令への適合を保証するものではありません。",
      ],
      thirdParty: {
        h: "第三者が処理する情報",
        p: [
          "ホスティング: ページは GitHub Pages から配信されます。GitHub は、IP アドレスや閲覧したページなどの通常のアクセスログを、GitHub 自身の方針に基づいて保持することがあります。プロジェクトはこのログを管理することも閲覧することもできません。",
          "リンク: 公式の情報源や GitHub へのリンク先には、そのサイト独自の方針があります。",
          "GitHub Discussions と giscus: 記事ページのコメント欄は現在無効で、giscus のスクリプトは読み込みません。記事ページには、設定されている場合に GitHub Discussions へのリンクを表示するだけです。将来、管理者が giscus のコメント欄を有効にする場合は、GitHub と giscus からコンテンツを読み込み、コメントはご自身の GitHub アカウントで公開投稿されます。その場合は先にこのお知らせを更新します。Discussions や issue に個人情報を書き込まないでください。",
        ],
      },
      analyticsOff: {
        h: "アクセス解析",
        p: [
          "このバージョンのサイトでは、アクセス解析は有効ではありません。Google Analytics のスクリプトは読み込まれず、解析用の Cookie も設定されず、解析データも送信されません。その他の Cookie も設定しません。",
        ],
      },
      analyticsSuspended: {
        h: "アクセス解析",
        p: [
          "このバージョンのサイトでは、アクセス解析は有効ではありません。Google Analytics は停止しています。確認の結果、Google タグがクエリ文字列 (検索リンクの語や utm パラメーターなど) を含むページのアドレス全体と、移動元ページのアドレス全体を送信していたことが分かりました。これは、このお知らせで送信しないと説明していた内容です。",
          "停止中は、以前にどちらを選んだかに関係なく、Google Analytics のスクリプトは読み込まれず、解析データも送信されず、解析用の Cookie も設定されません。同意するものがないため、同意のバナーとアクセス解析の設定は表示しません。その他の Cookie も設定しません。",
          "以前のバージョンのサイトでアクセス解析に同意した場合、そのときに Google タグが設定した _ga の Cookie は、有効期限が切れるか、ブラウザの設定で削除するまでブラウザに残ることがあります。このバージョンのサイトは、その Cookie を読み取ることも、どこかへ送信することもありません。以前の選択も、このブラウザのローカルストレージの adp-analytics-consent というキーに残りますが、使用しません。すでに Google に送信されたデータは、停止によって削除されることはありません。",
          "アクセス解析を再開するのは、問題を修正し、実際の Google タグで確認し、管理者が再開を決めた後に限ります。その前にこのお知らせを更新し、改めて同意をお願いします。",
        ],
      },
      analytics: [
        {
          h: "解析の目的と Google Analytics",
          p: [
            "プロジェクトは、コミュニティがどれだけ訪問され利用されているかを把握したいと考えています。どの言語、パッケージ、記事が閲覧されているか、公式の情報源や GitHub Discussions へのリンクが使われているかを見るためです。このために Google 社のサービスである Google Analytics 4 を使います。ご同意いただいた場合にのみ使用します。取得したデータを広告には使いません。",
            "同意すると、サイトは Google から Google タグを読み込みます。サイト自身が報告するページビューとリンクのクリックには、サイトが自ら付けるデータとして次の項目だけを付ける設計です(Google タグ自身が収集する標準のデータは、この節の最後に記載します)。クエリ文字列とフラグメントを除いたページのアドレス、ページタイトル、ページの言語、ページの種類、ページに該当する場合はパッケージと記事の識別子、公式の情報源や GitHub Discussions へのリンクをクリックした場合はリンク先のホスト名です。ブラウザの通信に含まれる IP アドレスやブラウザ情報なども Google に届きます。検索ボックスに入力した文字列、氏名、メールアドレスなどの個人データを意図して送信することはありません。ブラウザが移動元ページのアドレスを提供する場合は、そのアドレスもクエリ文字列とフラグメントを除いて送信します。移動元が別のサイトのときはサイト名(オリジン)のみを送信します。サイト自身が報告するページビューはクエリ文字列を除いたページのアドレスを送る設計で、検索ボックスに入力した語を意図して送信することはありません。ただし Google タグは標準のデータも自動的に収集するため、ページのアドレスや URL のクエリパラメータが Google に届く場合があります。アナリティクスのプロパティでは q パラメータの値を伏せる設定にしており、その値は (redacted) と表示されます。また、サイトはブラウザに対し、他のサイトへ Referer ヘッダを送らないよう指示しているため(リファラー ポリシー same-origin)、Google にも Referer は届かないはずです。タグの設定では、Google シグナルと広告のパーソナライズを無効にするよう Google タグに指示しています。サイトはページのアドレスと移動元ページを明示的に設定し、Google タグ自身の自動ページビューを無効にするよう指示しているため、ページを開くたびに 1 回のページビューが送信される想定です。これらの動作は、Google タグの代わりのローカルな模擬タグで確認しました。撤回した後も、一部のブラウザ(Safari を含む WebKit)では、撤回前にすでに待機していたページビューが 1 件送信されることがあります。計測のためにブラウザのアドレスを書き換えることはしません。同意していない場合と、撤回した後は、サイトは何も送信せず、まだ送信されていないイベントも破棄します。このお知らせを変更したため、以前の選択は引き継がず、あらためてお尋ねします。サイト自身が報告するページビューとリンクのクリックのほかに、Google タグは Google アナリティクスが自動的に収集する標準のデータも記録します(Google の一覧: https://support.google.com/analytics/answer/9234069)。具体的には、ページビュー、ユーザー数とセッション数、エンゲージメント時間、IP アドレスから得られる国や地域などのおおよその所在地、デバイスとブラウザ、どこから来たか(たとえば流入元)、および first_visit、session_start、user_engagement などの標準イベントです。プロジェクトはこの標準の収集を受け入れています。Google シグナル、広告のパーソナライズ、広告、リマーケティングは使いません。",
          ],
        },
        {
          h: "Cookie と類似の技術",
          p: [
            "選択する前は、サイトは Google からは何も読み込まず、解析用の Cookie も設定しません。同意した場合、Google タグがファーストパーティ Cookie の _ga (ユーザーの区別)と _ga_<コンテナ ID>(セッション状態の保持)を設定します。Google が示す既定の有効期間はどちらも 2 年です。サイト自身は、ご選択の内容をこのブラウザのローカルストレージの adp-analytics-consent というキーに保存し、独自の Cookie は設定しません。",
          ],
        },
        {
          h: "Google によるデータの処理",
          p: [
            "Google は、Google タグが送信したデータを、Google の規約と方針に従い、プロジェクトに代わって処理します。処理は他の国で行われることがあります。データの保持期間は、管理者が Google Analytics のプロパティで設定します。Google がこのデータをどう扱うかは、下に挙げる Google のページをご覧ください。",
          ],
        },
        {
          h: "選択と同意の撤回",
          p: [
            "同意と拒否は同じ重みの選択肢で、どちらを選んでもサイトは同じように使えます。選択は、このページのアクセス解析設定でいつでも変更できます。同意を撤回すると、サイトは新たな計測を止め、まだ送信されていないイベントを破棄し、このブラウザで削除できる解析用 Cookie を削除します。すでに Google に送信されたデータは、撤回しても削除されません。ブラウザの設定で Cookie をブロックまたは削除することや、Google Analytics オプトアウト アドオンを導入することもできます。",
          ],
        },
      ],
      contact: {
        h: "お問い合わせ",
        p: [
          "このお知らせに関するご質問や、訂正・削除のご依頼は、プロジェクトのリポジトリの issue テンプレートから issue を作成してください。公開の issue には個人情報を書かないでください。",
        ],
      },
      links: {
        intro: "Google のページ(外部サイト):",
        policy: "Google プライバシー ポリシー",
        partner: "Google のサービスを使用するサイトやアプリからの情報を Google が使用する方法",
        safeguarding: "データの保護(Google Analytics)",
        cookies: "ウェブサイトでの Cookie の使用(Google Analytics 4)",
        optout: "Google Analytics オプトアウト アドオン",
      },
    },
    corrections: {
      title: "訂正・削除の依頼",
      body: [
        "項目が誤っている、古い、または削除すべき場合は、プロジェクトのリポジトリで訂正依頼を作成してください。",
        "対象の項目(update id。ページのアドレスの最後の部分で、たとえば example-release-v1.2.3)と、何を変えるべきかを書いてください。可能であれば公式の情報源へのリンクも付けてください。",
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
