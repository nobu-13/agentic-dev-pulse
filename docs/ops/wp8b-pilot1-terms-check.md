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

## 5. live 確認の記録（2026-12-17）

上の 1 から 4 節（2026-12-08 の記録）は変更しない。この節は 2026-12-17 に web ページで行った確認で、`api.github.com` へは Request を出していない（情報源 API の Request は使っていない）。個別許諾や問い合わせへの回答は求めていないし、開始条件にもしない。

| 確認先 | 読んだ内容 | Pilot 1 への影響 |
|---|---|---|
| [GitHub Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service)（effective April 27, 2026） | H節 API Terms は、濫用や過度に頻繁な Request、Rate limit を超えるための token 共有、スパムや個人情報の販売目的のデータ取得を禁じる。公開 repository メタデータの低頻度な認証なし GET を禁じる条項はない。D.8 "Public Repositories and Lawful Access": "Unless specifically set forth herein, these Terms do not restrict lawful access to or use of the contents of public repositories by third parties"。D.9 Access Reciprocity は商用 AI システムの学習目的の自動アクセスに関する条項で、この収集（ニュース分析、学習なし）には**該当しない** | 禁止なし。Pilot は 10 件以下、手動1回 |
| [GitHub Acceptable Use Policies](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies) | §4 は過度な自動 bulk 活動と過負荷を禁じる（Pilot は 10 件以下、手動1回）。§7 Information Usage Restrictions は、API で scrape または収集したかにかかわらず許される用途として研究（open access publication）とアーカイブを挙げ、スパムや個人情報の販売を禁じる。§8 は個人情報について GitHub Privacy Statement の遵守を求める | Pilot 1 は収集のみ。公開なし、個人情報なし（author 欄は落とす） |
| `kirodotdev/KiroCrew`（github.com ページ、未認証） | public（2026-12-17 に未認証でページに到達、"open source development workspace"）。`main` の `LICENSE` は 201 行、11.1 KB で、Apache-2.0 の標準本文（201 行）と整合する。ライセンス名そのものはこの確認で本文を読み直していない（**推論**）。2026-12-08 の記録は Apache-2.0 を VERIFIED としている | License は repository ファイル（`CHANGELOG.md`、`README.md`）に適用。API メタデータ（tags、releases）と Release 本文は repository License の対象外。Release 本文は収集しない |

### 判断

- `kiro-crew-git-tags`、`kiro-crew-release-meta`、`kiro-crew-git-files` について、Pilot 1（収集のみ、10 件以下、公開なし）に対する明確な禁止や重大な適用条件の疑義はない。開始可。
- **未解決（人間の判断）**: AUP §7 を記事の公開（Pilot 2、本番公開）にどう解釈するか。Pilot 1 の停止条件ではない。既存の AI-DLC は Apache-2.0 の repository の GitHub API データから派生した記事をすでに公開しているので、同じ問いが AI-DLC にも当てはまる。解決済みとは書かない。
- `kiro.dev` の情報源は引き続き収集しない（AWS Site Terms の適用は未確認）。
- 2 節の「live で確認すること」のうち、GitHub 利用条件、public 状態、License 範囲はこの節で確認済み。ライセンス名の再読は未実施（推論）。

## 6. 2026-12-17 利用規約分析（AUP §7, ToS §D.8, §H）

1 から 5 節は変更しない。この節は 5 節の「未解決（人間の判断）」を整理するための分析で、法的助言ではない。オーケストレーターが 2026-12-17 に docs.github.com から取得した原文を引用する。この作業ではネットワークにアクセスしていない。

ラベル: **FACT** は原文の引用または repository の記録。**INFERENCE** は読み取りによる解釈で、確定ではない。**人間の判断** は人間が決めるべき事項。

### 6.1 FACT: 原文

AUP §7 Information Usage Restrictions（[GitHub Acceptable Use Policies](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies)）:

> You may use information from our Service for the following reasons, regardless of whether the information was scraped, collected through our API, or obtained otherwise: Researchers may use public, non-personal information from the Service for research purposes, only if any publications resulting from that research are open access. Archivists may use public information from the Service for archival purposes. Scraping refers to extracting information from our Service via an automated process, such as a bot or webcrawler. Scraping does not refer to the collection of information through our API. Please see Section H of our Terms of Service for our API Terms. You may not use information from the Service (whether scraped, collected through our API, or obtained otherwise) for spamming purposes, including for the purposes of sending unsolicited emails to users or selling personal information... Your use of information from the Service must comply with the GitHub Privacy Statement.

ToS §D.8（[GitHub Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service)）:

> Unless specifically set forth herein, these Terms do not restrict lawful access to or use of the contents of public repositories by third parties.

ToS §H API Terms（要約。原文の引用ではない）: 濫用や過度な API Request、Rate limit を超えるための token 共有、スパムと個人情報の販売は禁止。

プロジェクトの事実（repository の記録）: 収集対象は `kirodotdev/KiroCrew` の tags、Release metadata、`CHANGELOG.md`、`README.md` の metadata のみ。Apache-2.0 が適用されるのは repository ファイルで、API 応答と Release 本文は対象外。保存前に応答を縮約し、Release 本文と author は保存しない。公開物は日本語と英語の独自分析記事。

### 6.2 区分ごとの整理

| 区分 | FACT（原文・記録） | INFERENCE（解釈） | 人間の判断 |
|---|---|---|---|
| 公開 repository の技術情報（tag 名、commit SHA、Release の日時など） | §D.8 は公開 repository の内容への合法的なアクセスと利用を、別段の定めがない限り制限しないとある。§7 の列挙用途は研究とアーカイブ | 技術的な事実の取得と内部利用は §D.8 と整合する。§7 の列挙は「許される理由」の例示とも、限定列挙とも読める。どちらかは原文だけでは決まらない | §7 を限定列挙と読むか否か |
| 利用者の個人情報 | §7 は個人情報の販売とスパム目的を禁じ、GitHub Privacy Statement の遵守を求める。このプロジェクトは author を保存しない | author 等を落とす設計は §7 のリスクを下げる。公開物に利用者名や連絡先を載せなければ、スパム・販売の禁止には該当しないと読める | 記事内で個人名や handle を扱う場合の方針 |
| API 経由の事実情報 | §7 は「scraped, collected through our API, or obtained otherwise」を同列に扱い、Scraping は API 経由の収集を含まないと定義する。API の利用は §H に従う | 低頻度（Pilot 1 は 10 件以下、手動1回）の認証なし GET は §H の濫用・過度な Request に当たらないと読める。事実そのものは repository License の対象外という整理と矛盾しない | API 利用量の上限と運用ルール |
| 独自分析記事の公開 | §7 の原文に、独自の分析記事の公開を禁じる文言はない。禁じられるのはスパムと個人情報の販売、条件は Privacy Statement の遵守 | 事実から独自に書いた分析を公開することは、§7 の禁止対象に明示されていないと読める。ただし §7 の列挙用途（研究は open access 公開が条件）との関係は不明で、禁止とも許可とも断定しない | 記事公開（Pilot 2、本番）を進めるか、AUP §7 の解釈をどう記録するか |
| 原文の複製・再配布 | `redistribution_permission` は 3 情報源とも `UNCONFIRMED`。Apache-2.0 は repository ファイルに適用され、API 応答と Release 本文は対象外。MVP は原文を再配布しない | repository ファイルは Apache-2.0 の条件（表示、NOTICE 等）に従えば再配布の余地がある。API 応答と Release 本文は別の根拠が必要。引用は 200 文字以内に留める現行方針が安全側 | 原文を引用・再配布する場合の範囲と表示方法 |

### 6.3 結論

- **FACT**: 引用した範囲に、Pilot 1（収集のみ、公開なし）を禁じる文言はない。
- **INFERENCE**: 独自分析記事の公開が §7 や §D.8 で禁止されているとする根拠は、引用した原文にはない。同時に、許可を明示する文言もない。
- **人間の判断（未解決）**: 記事公開のライセンスと利用条件の扱い、AUP §7 の解釈、原文引用の範囲。これは Pilot 1 の停止条件ではない。解決済みとは書かない。

## 7. WP9 での更新（2026-12-19）

1 から 6 節は変更しない。kiro.dev の利用条件と robots.txt を live で読み直し、Kiro の公式 feed と Markdown 索引を収集対象にした記録は `docs/ops/wp9-kiro-terms-check.md` にある。3 節の「`kiro.dev` の Changelog、RSS、Atom、Blog を自動収集しない」は、その文書の 4 節の決定（feed と `.md` 索引は収集対象、HTML ページと Docs は対象外）に置き換わる。判断の根拠はリポジトリ所有者の WP9 指示で、AWS や情報源の所有者からの許諾ではない。
