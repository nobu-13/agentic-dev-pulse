// Frontend display metadata. Ids, URLs and the data contract never change; only what a reader sees.
// A package or division that is not listed here still gets a readable name (see lib/display.ts).

/** Names for package ids whose package definition has no usable display name. */
export const PACKAGE_NAMES: Record<string, string> = { aidlc: "AI-DLC", kiro: "Kiro" };

/** Names for product divisions (the keys of a package definition "divisions" object). */
export const DIVISION_NAMES: Record<string, string> = { ide: "IDE", cli: "CLI", web: "Web", crew: "Crew", powers: "Powers" };

/** Icon of a product division, by key. A division that is not listed gets the generic package icon. Values are icon names of components/Icon.astro. */
export const DIVISION_ICONS: Record<string, string> = { ide: "code", cli: "terminal", web: "globe", crew: "community", powers: "sparkle" };

/**
 * List filter categories derived from the update id, per package. Real Kiro records carry no primary_category, so the category comes from the
 * source part of the id. Rules are tried in order; the first matching prefix wins. Powers has no source, so no rule exists for it.
 */
export const ID_CATEGORY_RULES: Record<string, [prefix: string, category: string][]> = {
  kiro: [
    ["kiro-tag-", "crew"], ["kiro-blog-", "blog"],
    ["kiro-changelog-ide-", "ide"], ["kiro-changelog-cli-", "cli"], ["kiro-changelog-web-", "web"], ["kiro-changelog-crew-", "crew"],
    ["kiro-changelog-models-", "models"], ["kiro-changelog-general-", "general"], ["kiro-changelog-extensions-", "extensions"], ["kiro-changelog-mobile-", "mobile"],
  ],
};

/** Short UI descriptions of packages, by id and language. A package that is not listed gets a generic line (see lib/display.ts). */
export const PACKAGE_DESCRIPTIONS: Record<string, { en: string; ja: string }> = {
  aidlc: {
    en: "AI-driven development life cycle workflows from AWS Labs, tracked through the official GitHub repository.",
    ja: "AWS Labs が公開する AI 駆動開発ライフサイクルのワークフロー。公式 GitHub リポジトリを通じて追跡しています。",
  },
  kiro: {
    en: "Agentic development tooling from Kiro. Tracks the official Kiro changelog and blog (IDE, CLI, Web, Models, General, Extensions, Mobile) and the Kiro Crew repository. Coverage is partial, and Powers has no source yet.",
    ja: "Kiro のエージェント型開発ツール。公式の changelog と blog (IDE、CLI、Web、モデル、一般、拡張機能、モバイル) と Kiro Crew リポジトリを追跡しています。対象は一部で、Powers には情報源がまだありません。",
  },
};

/**
 * Words of source ids, in both languages. A source id looks like "<package>-<words>"; the package prefix is removed and the
 * longest matching word group at the end of the rest is replaced. Unmatched leading words are prettified and kept as a qualifier.
 */
export const SOURCE_PHRASES: Record<string, { en: string; ja: string }> = {
  "git-files": { en: "Repository files", ja: "リポジトリのファイル" },
  "git-tags": { en: "Git tags", ja: "Git タグ" },
  tags: { en: "Git tags", ja: "Git タグ" },
  "release-meta": { en: "Release metadata", ja: "リリースのメタデータ" },
  "release-notes": { en: "Release notes", ja: "リリースノート" },
  "changelog-feed": { en: "Changelog feed", ja: "変更履歴フィード" },
  "changelog-page": { en: "Changelog page", ja: "変更履歴ページ" },
  "blog-feed": { en: "Blog feed", ja: "ブログフィード" },
  docs: { en: "Documentation", ja: "ドキュメント" },
  pages: { en: "Project site", ja: "プロジェクトサイト" },
  "github-atom": { en: "Releases feed", ja: "リリースフィード" },
  "github-issues": { en: "Issues", ja: "Issue" },
  "github-other": { en: "Other repositories", ja: "その他のリポジトリ" },
  "third-party": { en: "Third-party issues", ja: "第三者の Issue" },
  issues: { en: "Issues", ja: "Issue" },
};

/** URL segment of the scoped product view page (built only when a reviewed display view is supplied; see lib/product-view.ts). */
export const PRODUCT_VIEW_ROUTE = "kiro";

/** schema_version of the scoped product view contract (schemas/kiro-view.schema.json). */
export const PRODUCT_VIEW_SCHEMA = "adp-kiro-view/v1";
