# WP8-B Pilot 1 利用条件の事前確認（Track D）

方針: Collection-first（`docs/design/phase-2/collection-policy.md`）。個別許諾や問い合わせへの回答を開始条件にしない。適用される明確な禁止・制限がないことを合理的に確認し、明確な禁止または重大な疑義がある場合はその情報源だけを止める。

この確認は **既存の repository 記録だけ** から作った。この作業では GitHub、kiro.dev、AWS へのアクセスをしていない。live で再確認していない項目は「未確認」と書く。許諾を得た、という記録ではない。

## 1. 情報源ごとの状況

| 情報源 | 確認済み（記録場所） | 未確認（live で確認が必要） | 結論 |
|---|---|---|---|
| `kiro-crew-git-tags` | Repository は public、archived でも fork でもない（VERIFIED 2026-12-08, `docs/design/phase-1/m3/kiro-crew-eligibility.md` 2節 #1）。License は Apache-2.0、`LICENSE` と `NOTICE` あり（同 #2）。Tags が存在（同 #3）。`sources.json` の `eligibility_status` ELIGIBLE、`classifications.prohibition_review` RESOLVED、`known_prohibitions` 空。利用範囲は Tag 名、commit SHA、link | GitHub REST API の利用条件を今回読み直していない（`sources.json` の `unconfirmed`）。Repository 公開状態の現在値。API 応答は repository License の対象外 | 開始可。明確な禁止は記録されていない。未確認事項は live で確認する |
| `kiro-crew-release-meta` | 上と同じ。Release が存在し、使うのは `tag_name`、`name`、`published_at`、`prerelease`、`draft`、`html_url` のみ（同 #4）。本文は使わない | GitHub REST API の利用条件。Release object 本文が Apache-2.0 の対象か（不明。本文は取得対象に追加しない。Transport が本文、assets、author を応答から落とす） | 開始可。本文は保存・分析・公開しない |
| `kiro-crew-git-files`（`CHANGELOG.md`、`README.md`） | 両ファイルが repository root に存在（同 #5）。Apache-2.0 は repository ファイルに適用（`classifications.confirmed_terms`）。利用範囲は上記2ファイル、派生事実と200文字以内の引用、ファイル全文の複製なし | GitHub REST API の利用条件。ファイル内の第三者テキストは未レビュー（`classifications.unconfirmed`） | 開始可。ファイル全文は公開しない。private にのみ置く |

共通の記録: 3情報源とも `redistribution_permission` は `UNCONFIRMED`（MVP では不要。原文は再配布しない）。`GRANTED` と読み替えない。

## 2. live で確認すること（Pilot 1 の前後に人間が行う）

| 確認 | 理由 | Request 予算への影響 |
|---|---|---|
| GitHub Terms of Service と REST API の利用条件（`https://docs.github.com/en/site-policy/github-terms/github-terms-of-service`、REST API ドキュメント）に、公開 repository メタデータの認証なし GET を禁じる条項がないか | `sources.json` の `terms_urls` は `checked_at` 2026-12-08。API 応答の条件は読み直していない | なし（docs.github.com の閲覧は情報源 API ではない） |
| `kirodotdev/KiroCrew` が現在も public で、archived でも fork でもなく、License が Apache-2.0 か | 2026-12-08 の記録のみ | **`api.github.com/repos/kirodotdev/KiroCrew` を叩くと10件に数える。スクリプトは叩かない。** ブラウザで repository ページを見て記録する |
| License の適用範囲（repository ファイルのみ。API 応答と Release 本文は対象外） | 記録上の整理。Release 本文の扱いは不明のまま | なし |

上記のいずれかで明確な禁止が見つかった場合は、該当情報源の `known_prohibitions` へ記録して止める。他の情報源は止めない。

## 3. 今回収集しないもの

- `kiro.dev` の Changelog、RSS、Atom、Blog、Docs。自動収集しない。overlay でも無効のまま。
- Release 本文。取得対象に追加しない。Transport が応答から落とす。

## 4. 次回以降の対象候補（記録済みのもののみ）

- AWS Site Terms（`https://aws.amazon.com/terms/`、記録上の版 "Last Updated June 4, 2025"）。`kiro.dev` の footer にある link。個人利用 license を与え、data mining、robots 等の抽出ツールを除くと読める（`docs/design/phase-2/wp1-1/terms-and-rights.md`）。**AWS Site Terms が kiro.dev を対象とするか、kiro.dev に別の利用条件があるかは未確認**（`/terms/` を推測した path は404）。確認できた場合は、`kiro-changelog-feed`、`kiro-changelog-page`、`kiro-blog-feed`、`kiro-docs` の次回候補として報告する。今回は Request を出さず、確認もしていない。
