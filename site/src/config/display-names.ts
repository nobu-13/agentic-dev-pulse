// Frontend display metadata. Ids, URLs and the data contract never change; only what a reader sees.
// A package or division that is not listed here still gets a readable name (see lib/display.ts).

/** Names for package ids whose package definition has no usable display name. */
export const PACKAGE_NAMES: Record<string, string> = { aidlc: "AI-DLC", kiro: "Kiro" };

/** Names for product divisions (the keys of a package definition "divisions" object). */
export const DIVISION_NAMES: Record<string, string> = { ide: "IDE", cli: "CLI", web: "Web", crew: "Crew", powers: "Powers" };

/** Icon of a product division, by key. A division that is not listed gets the generic package icon. Values are icon names of components/Icon.astro. */
export const DIVISION_ICONS: Record<string, string> = { ide: "code", cli: "terminal", web: "globe", crew: "community", powers: "sparkle" };

/** Short UI descriptions of packages, by id and language. A package that is not listed gets a generic line (see lib/display.ts). */
export const PACKAGE_DESCRIPTIONS: Record<string, { en: string; ja: string }> = {
  aidlc: {
    en: "AI-driven development life cycle workflows from AWS Labs, tracked through the official GitHub repository.",
    ja: "AWS Labs が公開する AI 駆動開発ライフサイクルのワークフロー。公式 GitHub リポジトリを通じて追跡しています。",
  },
  kiro: {
    en: "Agentic development tooling from Kiro. Currently tracked through the Kiro Crew repository.",
    ja: "Kiro のエージェント型開発ツール。現在は Kiro Crew リポジトリを通じて追跡しています。",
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
