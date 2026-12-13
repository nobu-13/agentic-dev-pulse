# 最終報告: Phase 1.1 コンテンツ品質・本番化強化

作成: FEAT-006 (WP10 から WP13)。回復作業 (FEAT-001 から FEAT-005) の最終結果は 0 節が最新で、以降の節は履歴である。コードレビュー v3 (APPROVED) までの状態に更新した。本文と検証結果の数値は HEAD `62ec729` とこのコミットを含む現在のツリーの値で、末尾の独立レビュー第 1 回から第 6 回の追記は、その回の時点の値を履歴として残す。この報告は実装担当エージェントの自己申告であり、独立監査の結果ではない。実行していない項目は NOT_EXECUTED と書く。

## 0. 回復作業 (Recovery) の最終結果 (FEAT-001 から FEAT-005)

この節が現在の状態で、以降の節のうち 530 件の判定、GO/NO-GO、リスク番号に関する記述と食い違う場合はこの節を優先する (以降の節は FEAT-006 時点の履歴で、食い違う箇所には 3 節と 12 節に訂正を入れた)。実装担当エージェントの自己申告であり、独立監査の結果ではない。実行していない項目は NOT_EXECUTED と書く。

**判定: NO-GO。** 目標 (日本語 95、英語 95) は未達で、達成を示す独立再監査も実行していない。公開、マージ、本番反映の GO ではない。

### 0.1 監査入力の完全性

| 項目 | 結果 |
|---|---|
| 入力 | `FINAL_REPORT_JA.md` (427864 bytes) と `adp-en-audit-2026-12-12.md` (265234 bytes)。sha256 は `audit-input-manifest.json` と一致 (JA `32e5b3bd...8b01b`、EN `97c017d8...4167d`) |
| 取得元 | 非公開リポジトリ `nobu-13/agentic-dev-pulse-private` のコミット `d11db4f` (読み取り専用)。原本は公開リポジトリに無い (`git ls-files` に監査原本なし) |
| 抽出 | JA-001 から JA-310 と EN-001 から EN-220、合計 530 件、各 1 回、本文欠落なし (`audit-parse-result.json`、パーサ `scripts/phase1_1_audit_parse.py` は PASS) |

### 0.2 530 件の最終判定

UNVERIFIABLE は 0 件。以前の 527 件の UNVERIFIABLE は、原本を取得して全件を再判定したことで解消した (`finding-adjudication.md`、`unified-findings.json`、`remediation-matrix.json`)。

| 判定 (verdict) | 件数 | 意味 |
|---|---|---|
| FIXED_IN_CODE | 53 | 監査時点のビルドに存在し、現在の公式ビルドに存在しない (コード修正) |
| FIXED_IN_DOCS | 1 | JA-013。`range_sha256` の定義の文書化とテストのみ。承認済みデータは変更なし |
| FIXED_IN_CANDIDATE | 111 | 候補ビルドでは解消。候補は未登録で公開されていない。人間の承認が必要 |
| HUMAN_DECISION_REQUIRED | 19 | 既存の許可範囲外の情報源、または同意バナーの変更が必要 |
| OPEN | 346 | 現在の公式ビルドと候補ビルドの両方に残る、または部分的にしか解消していない |
| NOT_REPRODUCED / JUSTIFIED | 0 / 0 | |
| UNVERIFIABLE | 0 | |
| 合計 | 530 | |

重大度別の未解決: HIGH は FIXED_IN_CANDIDATE 19 と HUMAN_DECISION_REQUIRED 5 で、OPEN の HIGH は 0 件。VERIFIED_FIXED は 0 件 (独立再監査が必要)。FIXED_IN_CODE 以外は実装担当者の確認で、独立した確認ではない。

### 0.3 未解決の指摘と理由

- HUMAN_DECISION_REQUIRED 19 件: 修正に `contents/CHANGELOG.md` の外の本文 (他のファイル、コミット差分、GitHub リリース本文) が必要で、`aidlc-release-notes` の利用許可が UNCONFIRMED (判断 H-1) であるため。HIGH の 5 件は JA-015、JA-026、JA-034、EN-004、EN-005。JA-007 は同意バナーの変更で人間の判断。
- OPEN 346 件のうち 15 件は、この作業のどの機能も変更しないレンダラー、サイト項目 (404 ページ、sitemap、robots.txt、並び順、タップ領域 20 件など)。残りの 331 件は内容の指摘で、原文の語句が公式ビルドと候補の両方に残っている。解消には記録の再分析、新しい版の承認、または日本語の読み手の判断が要る。MEDIUM 178、LOW 153、SUGGESTION 15。
- FIXED_IN_CANDIDATE 111 件は、候補の承認 (新しい Approval Manifest とレジストリ登録) まで公開ページに反映されない。理由と一覧は `finding-adjudication.md`。

### 0.4 BLOCK 7 件の修正結果

候補 34 件の報告のみの検査で出ていた BLOCK 7 件 (`MISSING_LANGUAGE_FIELD`) は、Metadata-only 記録に対するルール適用範囲の欠陥だった。ルールを緩めずに適用範囲を修正した。現在の報告のみの結果: **BLOCK 0、REVIEW 1** (`AWS_IMPACT_CLASS_MISMATCH`、`aidlc-tag-v2.1.5`。AWS クラスは人間の判断、`aws-impact-decisions.json`)。`phase11-report-only-findings.json` を参照。

### 0.5 Publication Gate への接続

`PHASE11_RULES` の BLOCK は `check_published` (publication-contract/2、`publication-contract.md`) に接続した。固定した旧版 34 件 (legacy pin) 以外の新しい版は、このルールで公開前に止まる。Quality Gate `adp.gate` (`adp-gate/2`) は未変更でこのルールを実行しない。承認済み 34 記事の約 120 件の主張は `basis_i18n.ja` を持たず、legacy pin を通してのみ公開される。古い承認は適合の証明ではない。`EVIDENCE_MUTATED` は `check_published` では実行しない (基準レコードが必要)。`publish-check` は PASSED (`regression/final/publish-check.log`)。

### 0.6 日本語 `basis_i18n` 120 件の検証

120 件を、英語の根拠、主張、固定コミットの CHANGELOG の該当行、適用範囲と条件に照らして 1 件ずつ読んだ。結果は OK 110、FIXED 9 (日本語を修正)、ESCALATE 1 (人間の判断)。**これは実装担当者のレビューで、独立した検証でも人間の検証でもない** (`basis-ja-review.json` の `independent_review` は NOT_DONE、`human_verified` は false)。である調とです・ます調の混在は文体の判断として人間に残した。

### 0.7 スコア (同一の基準での前後)

| | 日本語 | 英語 |
|---|---|---|
| 目標 | 95 | 95 |
| 前 (元の監査の見出し値) | 74.6 | 82.1 |
| 後 (修正後) | NOT_EXECUTED | NOT_EXECUTED |

修正後のスコアは、独立再監査を元の監査と同じ基準で実行するまで付けない。値を推定しない。6.1 節の第 1 回から第 6 回の点数は減点方式の別の基準で、元の監査の値とは比べられず、ここの「後」には使わない。第 6 回の修正後も、その後の修正 (FEAT-003 と FEAT-004) も再採点していない。

### 0.8 独立再監査

結果: **(orchestrator が実行する独立レビュアーの結果をここに記入する。現在は NOT_EXECUTED)**。入力一式は 530 件の判定表、候補 34 件、`human-review-package/`、`artifact-hashes.json`。実装担当者は自分の作業を独立再監査として扱わない。

### 0.9 Phase 2 互換性

PR #18 (ブランチ `feat/phase2-kiro-information-pipeline`、観測した先頭は `2b78fb6`、指示書の `d1f2100` ではない) は**未変更**。隔離クローン (`/projects/sandbox/_p2_trial`、リポジトリ外) での試行: 修正なしで 8 件失敗、`evidence_guard` のパッチ (`phase2-trial/evidence-guard-phase11.patch.txt`) を当てて **5 件失敗、3438 件成功** (`phase2-trial/trial-results.json`)。残る 5 件は `evidence_guard` ではなく、Phase 2 計画の手順 7 (プロンプト契約の固定 1 件。パッチ案 `phase2-trial/step7-prompt-pins.patch.txt` で `test_adp_wp5_analysis.py` は 58 passed、そのファイルだけの実行で全体では未確認) と手順 8 (スクリプトの分類監査、4 件、未解決) に属する (`trial-results.json`)。結論: **非互換が残る**。解決方針 (A、B、C) は人間の判断 (`phase2-compatibility.md`)。

### 0.10 ローカル検証 (FEAT-005 の実行結果)

実行日 2026-12-13、ブランチ `feat/phase1.1-content-quality-hardening`、Node 24 (CI は Node 22)、`ASTRO_TELEMETRY_DISABLED=1`、書き込み可能な `HOME`。ログは `docs/evidence/phase-1.1/content-quality-hardening/regression/final/` と `analytics/final-*.log`。

| 項目 | 結果 | ログ |
|---|---|---|
| pytest | PASS: 2003 passed、1 skipped、789 subtests passed | `regression/final/pytest-full.log` |
| Vitest | PASS: 36 ファイル、545 テスト | `regression/final/vitest.log` |
| astro check | PASS: 95 ファイル、0 errors、0 warnings、0 hints | `regression/final/astro-check.log` |
| astro build (公式データ、`ADP_REQUIRE_PUBLISHED=1`) | PASS: 83 ページ | `regression/final/build-official.log` |
| Publication Gate (`publish-check --dir data`) | PASS | `regression/final/publish-check.log` |
| approval-check (コミット済みコメント) | PASS | `regression/final/approval-check.log` |
| run-state-verify | PASS (`evidence/runs` はまだ無い) | `regression/final/run-state-verify.log` |
| 証跡の整合 (`verify-refs`) | PASS: 660 MATCH、7 NON_GIT (GitHub Contents API を読む) | `regression/final/verify-refs.log` |
| `git diff --check e2aea21` | PASS (パッチファイルの空白は `.gitattributes` で除外) | `regression/final/git-diff-check.log` |
| 成果物ハッシュ | `scripts/phase1_1_artifact_hashes.py check`、コミット前に再生成 (7 節参照) | |
| 実ブラウザ (headless Chrome 151、公式ビルド) | PASS: 581 ページ読み込み、はみ出し 0、コンソールエラー 0、HTTP 失敗 0、44 px 未満のタップ領域 0、日本語ページの英語残り 7 行 (1 文字列。引用 UI ラベル) | `ui/phase11-acceptance/official-final.json` |
| 実ブラウザ (バナー有効、ダミー ID) | PASS (ハード検査)。バナーが最初のビューで操作要素を覆うのは 581 件中 418 件 (設計は未変更、人間の判断 R10、R30) | `ui/phase11-acceptance/official-data-banner-enabled-dummy-id-final.json` |
| 分析通信 (スタブタグ) | PASS: 26 passed、0 failed。否定対照は想定どおり 6 件失敗 (終了コード 1)。検索履歴は 16 passed、0 failed | `analytics/final-default.log`、`final-negative-control.log`、`final-search-history.log` |
| CI (GitHub Actions、Node 22) | NOT_EXECUTED (ローカルでは実行できない。push は orchestrator) | |
| `approval-check --live` | NOT_EXECUTED | |
| `deliver --execute`、実 Scheduled Task | NOT_EXECUTED | |
| 実 Google タグ、GA4 の拡張計測 | NOT_EXECUTED | |
| Safari、Firefox、実機、スクリーンリーダー | NOT_EXECUTED | |
| Docker ビルド | 対象外 (Dockerfile なし) | |

GA4 の検索語 (EN-001) について、再現できたものとできなかったものを分ける。**再現した**: 監査時点 (`e2aea21`) のビルドでは、検索語がアドレスと外部への Referer に含まれうる。現在のビルドでは、スタブタグ (Google のタグではない) の経路で、アドレス、`dl`、`dr`、Referer のどこにも合成検索語が出ない (取得した外部リクエストは少数の標本)。**再現できなかった**: 実際の Google タグと GA4 側の設定 (拡張計測のサイト内検索 `view_search_results`) では、検索語が送られるかどうかを観測していない。再現できないことは存在しない証明ではない。GA 管理者の事前確認が要る (R11、R47)。

### 0.11 最終 HEAD

直前のチェックポイントは `c7bb7ea` (FEAT-004)。この報告を含むチェックポイントのハッシュは報告自身に書けないため、コミット後に orchestrator が確認する。push していない。

### 0.12 残リスクと人間の判断

残リスクは `remaining-risks.md` の R1 から R51 (R1、R7、R8 は現在の状態に更新済み)。人間の判断が必要な事項は 11 節 (項目 8 の Phase 2 非互換、項目 9 の候補承認、項目 13 の報告のみ指摘の解消を含む) と、次の追加分:

16. HUMAN_DECISION_REQUIRED 19 件の情報源 (`aidlc-release-notes` の許可、H-1)
17. FEAT-004 の 2 回目の変更 (候補 12 件のコード修正と、候補 43 件の文言) の人間レビュー (R49、R50)
18. 日本語 `basis_i18n` 120 件のうち ESCALATE 1 件と、文体の統一 (である調かです・ます調か)
19. Phase 2 の手順 7、8 (プロンプト契約の固定、スクリプト監査の改訂) の扱い

### 0.13 目標の達成状況と GO/NO-GO

| 目標 | 状態 |
|---|---|
| 日本語 95 | 未達 (修正後 NOT_EXECUTED。直近の独立採点は候補 74、公開 39) |
| 英語 95 | 未達 (修正後 NOT_EXECUTED。直近の独立採点は候補 83、公開 73) |
| 530 件に最終判定 | 達成 (UNVERIFIABLE 0)。ただし VERIFIED_FIXED は 0 |
| 独立再監査 | NOT_EXECUTED |
| 人間の承認、登録、公開 | 未実施 (候補は未登録、`human_approved` は false) |
| Phase 2 互換 | 未達 (5 テスト失敗が残る) |
| CI | NOT_EXECUTED |

すべての目標を満たしていないため **NO-GO**。

## 1. 基本情報

| 項目 | 内容 |
|---|---|
| 開始 HEAD | `e2aea21` (main、PR #16 マージ時点) |
| 最終 HEAD | この報告の整合修正を含むコミット (直前は `62ec729`)。報告自身のハッシュは報告に書けない (コミット後に orchestrator が確認する)。第 6 回対応の開始点は `f6ba5b5` (その上に第 6 回レビュー 3 ファイルのコミット `5160377`) |
| main の状態 | 変更なし。`origin/main` は `e2aea21` のまま。公開データ `data/site-data`、承認レジストリ、過去の証跡は未編集 |
| Draft PR URL | (プレースホルダ: orchestrator が記入する) |
| ブランチ | `feat/phase1.1-content-quality-hardening`。push していない |
| 所要時間 | 最初のコミット (`6d28276`、2026-12-12 14:21 UTC) から `62ec729` (22:24 UTC) まで約 8 時間 3 分。コードレビュー v3 のレビューファイルは 22:34 UTC に作成されており、そこまで含めると約 8 時間 15 分 (コミット時刻とファイル時刻からの概算で、壁時計の正確な計測ではない。このコミットはその後) |
| クレジット | 不明 (計測していない) |

## 2. WP 結果

| WP | 結果 |
|---|---|
| WP0 基線 | 完了。pytest 1794 passed / 2 skipped、Vitest 381、astro check 0 errors、build 成功 |
| WP1 分析 (GA4) | 実装済み、人間レビュー待ち。EN-001 は再現せず。Referer 経路の隙間を修正 (Referrer-Policy meta、外部 referrer は origin のみ) |
| WP2 指摘の統合 | 530 件の ID 表を作成。詳細は報告書が無いため大半が UNVERIFIABLE |
| WP3 安全性 | 証跡収集のみ。170 行中 167 行が引用済み。意味判断は人間待ち |
| WP4 AWS 影響分類 / 情報源 | 6 分類を実装。候補のクラス変更案は 5 件 (v2.1.5 の案は第 1 回で取り下げ)。`aidlc-release-notes` は有効化せず提案のみ |
| WP5 言語残り | 実装済み。英語残り 192 件 (監査の主張は 276 件、計測方法は不明) から、印なしの英語 0 件へ。215 件は `lang="en"` と表示付きの意図した英語 |
| WP6 用語集 / 承認文言 | 用語集 19 項目のうち 18 件が公式根拠あり (VERIFIED_OFFICIAL)、1 件 (Construction) は UNVERIFIED_DEFINITION で表示しない (第 2 回で 18 件に拡張、第 5 回で Construction を未検証にした)。reader view、承認状態の文言を実装 |
| WP7 UI | 16 項目中 10 件を実ブラウザで再現し修正、6 件は再現せず。タップ領域 44 px 未満は、最初の実行で 230 件 (224 ページ) あり、第 2 回の CSS 修正で解消した。第 2 回から第 6 回の実ブラウザ受け入れで 0 件 |
| WP8 品質ルール | `PHASE11_RULES` を実装。**Publication Gate には接続していない。公開時にこれらのルールで止まる検査は存在しない** (新しい generator contract 世代が必要で、承認済みレコードの判定が変わるため人間判断)。候補に対する報告のみの実行 (`test_report_mode_runs_phase11_findings_over_all_candidates_without_blocking`) と `scripts/phase1_1_findings.py` がある。報告のみの結果 (`phase11-report-only-findings.json`) は、候補 34 件に BLOCK 7 件 (`MISSING_LANGUAGE_FIELD`) と REVIEW 1 件 (`AWS_IMPACT_CLASS_MISMATCH`)。承認前に人間が解消または受容する |
| WP9 候補 | 34 件の候補 (REVIEW_REQUIRED、未登録)。27 件が変更、7 件 (metadata-only) は変更なし |
| WP10 回帰 | 全て成功。最新: pytest 1949 passed / 1 skipped、Vitest 540、astro check 0 errors、公式ビルド 83 ページ、`git diff --check e2aea21` 問題なし (7 節)。実ブラウザ受け入れ (全ページ) は第 6 回が最後で、第 2 回から第 6 回は 0 件。コードレビュー v2 で検索履歴の実ブラウザ検査 16/16 を追加 |
| WP11 独立レビュー | 第 1 回から第 6 回まで独立セッションが実施 (日本語、英語、第 6 回は言語間の比較を含む)。すべて NEEDS_CHANGES。目標 95 は未達。第 6 回の修正後は NOT_EXECUTED。別にコードレビュー (差分のコード審査) を 3 回受けた。v1 NEEDS_CHANGES (7 件)、v2 NEEDS_CHANGES (5 件)、v3 **APPROVED** (非ブロックの指摘 4 件)。これはコード審査の判定で、コンテンツのスコア (目標 95) を満たしたという意味ではない (6.3 節)。レビューファイルはリポジトリ外 |
| WP12 互換性 | Phase 2 (PR #18) は**非互換**。Scheduled Task はコード上の衝突なし、古い記述を 1 件修正 |
| WP13 最終成果物 | この報告、`remediation-matrix.json`、`artifact-hashes.json`、`state.json` ほか |

## 3. 530 件の判定 (履歴: FEAT-006 時点。現在の値は 0.2 節)

**この節の件数は古い (527 件 UNVERIFIABLE は原本の取得後に解消した)。現在の値は 0.2 節を参照。**

判定 (adjudication) の件数:

| 判定 | 件数 |
|---|---|
| UNVERIFIABLE | 527 (ID のみ既知) |
| PARTIALLY_CONFIRMED | 1 (JA-245。AWS クラス変更案あり、報告書の本文が無く特定の記事は未確認) |
| CONFIRMED | 1 (JA-013。第 2 回レビューで再現。内容の誤りではなく定義の未記載) |
| NOT_CONFIRMED | 1 (EN-001。payload にクエリ無し) |
| DUPLICATE | 0 |

最終状態 (final_status) の件数:

| 最終状態 | 件数 |
|---|---|
| DEFERRED (527 件。完全な監査本文が必要) | 527 |
| FIXED (JA-013。空行を除く `range_sha256` の定義を文書化しただけで、内容は変更なし) | 1 |
| HUMAN_DECISION_REQUIRED (JA-245。候補は未登録で人間が判断する) | 1 |
| NOT_APPLICABLE (EN-001。Referer の隙間は別件として RM-01 で FIXED) | 1 |
| VERIFIED_FIXED | 0 |

値は上記の語彙だけを使う。細かい説明は `adjudication_detail` と `status_detail` に置く。

詳細は `remediation-matrix.json` (全 530 件と RM-01 から RM-22 の対応。RM-21 と RM-22 が第 6 回)。

第 6 回での判定の補足 (`finding-adjudication.md`):

- 英語版第 5 回の HIGH「v0.1.5 の後の CHANGELOG に節がある」は **NOT_CONFIRMED**。orchestrator が `4e3f7a0` (v0.1.6 のタグのコミット) の `CHANGELOG.md` を検証し、4 行目に `## [0.1.5] - 2026-02-24` があることを確認した。記録された理由は事実として正しい (`c86b663` と v0.1.7 以降の固定版にはない)。ページはコミットと行を示す (第 5 回)。
- JA-013 は **CONFIRMED (再現性の欠陥)**。内容の誤りではなく、`range_sha256` の定義 (空行を除く) が文書化されていなかったことが原因で、定義の文書化とテストで対応した (第 2 回)。
- VERIFIED_FIXED は 0 件のまま。第 6 回の修正後に独立セッションを再実行していないため。

## 4. 根本原因ごとの修正

| 根本原因 | 修正 | 状態 |
|---|---|---|
| RC-GA4-QUERY | RM-01 Referrer-Policy、外部 referrer は origin のみ | 実装済み、人間レビュー待ち |
| RC-AWS-BADGE | RM-02 分類 6 種、候補 5 件 | 提案、人間レビュー待ち |
| RC-JA-ENGLISH | RM-03 残り検出と英語の明示表示 | 実装済み、未監査 |
| RC-SAFETY | RM-04 証跡収集、RM-07 ルール (未接続) | 意味判断待ち、未強制 |
| RC-JARGON / RC-STATUS-LINE | RM-05 用語集と承認文言 | 実装済み、人間レビュー待ち |
| RC-SOURCE-GAP | RM-08 提案のみ。情報源は有効化せず | 人間判断待ち |
| RC-JA013-HASH | RM-10 第 2 回で再現 (定義の未記載、内容の誤りではない) | CONFIRMED / FIXED (文書のみ) |
| UI | RM-06 | 16 項目中 10 件を修正、6 件は再現せず。タップ領域 230 件は第 2 回で解消 (第 2 回から第 6 回は 0 件) |
| 全体 | RM-09 候補 34 件 | REVIEW_REQUIRED |

## 5. 記事の扱い

| 区分 | 件数 |
|---|---|
| 候補で変更 (公開データは未変更、未登録) | 27 |
| 変更なし (metadata-only) | 7 |
| 再分析 | 0 |
| 再分析を回避 | 34 |
| 追加した証跡 | 0 |
| 機械下書きの日本語 `basis_i18n` | 120 (未検証) |

## 6. スコアと重大度

**目標は日本語・英語とも 95。どの回でも未達であり、達成したとは主張しない。** 独立レビューは第 1 回から第 6 回まですべて NEEDS_CHANGES だった。第 6 回の修正後のスコアは NOT_EXECUTED (新しい独立セッションが必要)。

### 6.1 スコア履歴 (公開ビルド / 候補ビルド)

| 回 | 日本語 公開 | 日本語 候補 | 英語 公開 | 英語 候補 | 判定 |
|---|---|---|---|---|---|
| 元の監査 | 74.6 | (なし) | 82.1 | (なし) | 元の報告書はディスクになく、見出しの数値だけが分かる |
| 第 1 回 | 58 | 49 | 48 | 45 | NEEDS_CHANGES |
| 第 2 回 | 34 | 71 | 18 | 70 | NEEDS_CHANGES |
| 第 3 回 | 13 | 57 | 47 | 67 | NEEDS_CHANGES |
| 第 4 回 | 37 | 78 | 27 | 67 | NEEDS_CHANGES |
| 第 5 回 | 25 | 66 | 34 | 71 | NEEDS_CHANGES |
| 第 6 回 | 39 | 74 | 73 | 83 | NEEDS_CHANGES |
| 第 6 回の修正後 | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED | 新しい独立セッションが必要 |

読むときの注意:

- **元の監査と再監査では採点基準が違う。** 元の監査 (日本語 74.6、英語 82.1) は報告書がなく、基準は不明。第 1 回以降の再監査は 100 点からの減点方式 (日本語: CRITICAL -25、HIGH -10、MEDIUM -4、LOW -1。英語: 第 6 回は CRITICAL -25、HIGH -8、MEDIUM -3、LOW -1)。元の監査の数値と再監査の数値は直接比べられない。日本語と英語の間も基準が同じではない。
- 同じ指摘は 1 回だけ数える。基準も目標も緩めていない。
- 公開ビルドの点が低いのは、承認済みの記録 (英語のままの根拠の説明、題名、AWS バッジ) が変えられないため。公開ビルドは人間の承認なしには変わらない。候補ビルドは承認前の下書きで、公開されていない。
- 日本語の第 6 回は、候補ビルドで CRITICAL 0、HIGH 0、MEDIUM 4、LOW 10 (74 点)。英語の第 6 回は、候補ビルドで CRITICAL 0、HIGH 0 (83 点)。
- 第 6 回の言語間の比較 (Session C) は数値のスコアを付けていない。

### 6.2 重大度の変化

| | 日本語 | 英語 |
|---|---|---|
| 元の監査 (HIGH / MEDIUM / LOW / SUGGESTION) | 20 / 178 / 98 / 14 | 5 / 102 / 109 / 4 |
| 第 6 回 公開ビルド (CRITICAL / HIGH / MEDIUM / LOW) | 0 / 2 / 8 / 9 | 0 / 1 / 4 / LOW は 6 から 7 項目 (報告は LOW の総数を明記しておらず、項目表からの数え直し) |
| 第 6 回 候補ビルド (CRITICAL / HIGH / MEDIUM / LOW) | 0 / 0 / 4 / 10 | 0 / 0 / 4 / LOW は 4 から 5 項目 (同上。MEDIUM 4 件のうち 2 件は候補だけの指摘) |
| 第 6 回の修正後 | NOT_EXECUTED | NOT_EXECUTED |

### 6.3 コードレビュー (差分のコード審査)

| 回 | 判定 | 指摘数 | 内容 |
|---|---|---|---|
| v1 | NEEDS_CHANGES | 7 | 新しい BLOCK ルールが未強制、`load.ts` による承認済み要約の書き換え、GA4 拡張計測、検索語のアドレス残り、回帰表の古い値、GO の表現、AWS 区分のヒューリスティック |
| v2 | NEEDS_CHANGES | 5 | Back/Forward で検索状態が消える、`q` の検査がソース文字列のみ、プライバシー主張が未検証、報告専用テストは失敗できない、版順ソートが別機能 |
| v3 | APPROVED | 4 (非ブロック) | ブラウザ検査が CI で動かない、Back 復元の検査が弱い、候補に未解消の指摘がある、テストがリポジトリ内に結果を書く |

v1 と v2 の指摘への対応は `code-review-response-v1.md` と `code-review-response-v2.md`。v3 の 4 件はブロックではなく、v3 に対する応答文書は作成していない。レビューファイルは `.agents/tasks/` 配下にありリポジトリには含まれない。コードレビューの APPROVED は、コンテンツ品質の独立レビューの結果 (6.1 節、すべて NEEDS_CHANGES) を変えない。

英語残り: 監査の主張 276 件、スキャン 192 件、印なし 0 件 (スキャンの形に限る)。第 6 回の日本語レビューは、公式ビルドで英語の説明文 120 行、候補ビルドで 0 行を確認した。

## 7. 検証結果

| 項目 | 結果 |
|---|---|
| 安全性 | 証跡収集のみ。条件 (例外、保護への影響) は 11 バージョンで整理。意味判断は未実施。コマンドは推奨していない |
| 分析通信 | EN-001 非再現。ブラウザ実測 29 チェック成功、否定対照は想定通り失敗。実 Google タグは NOT_EXECUTED |
| 証跡 | `verify-refs` 660 MATCH、7 NON_GIT。承認チェック PASSED (コミット済みコメント。`--live` は NOT_EXECUTED) |
| 回帰 | 最新 (コードレビュー v2 対応後、v3 APPROVED 時点): pytest 1949 passed / 1 skipped / 789 subtests passed、Vitest 540 (35 ファイル)、astro check 0 errors (94 ファイル)、公式ビルド 83 ページ、`git diff --check e2aea21` 問題なし。以下は最後に実行した第 6 回時点の値 (コードレビュー対応では再実行していない): 候補ビルド 83 ページ、publish-check PASSED、approval-check PASSED (`--live` は NOT_EXECUTED)、`verify-refs` 660 MATCH / 7 NON_GIT、`git diff --check e2aea21` (基準コミットとの範囲チェック) 問題なし (第 6 回時点。以前の記載は範囲指定なしの作業ツリー確認のみで、末尾空白と EOF 空行を見逃していた。修正済み)、`git diff e2aea21 -- data docs/approvals docs/evidence/phase-0 docs/evidence/phase-1` は空 (詳細 `regression-results.md`) |
| 実ブラウザ | headless Chrome 151。公式ビルド、候補ビルド、バナー有効ビルドの 3 回、各 581 ページ読み込み (7 幅、EN/JA、34 記事と共通ページ)。最後の全ページ実行は第 6 回対応後: 横スクロール 0、コンソールエラー 0、44 px 未満のタップ領域 0 (最初の版で 230 件、第 2 回で 0 に修正。第 6 回の途中で用語集の見出しの配置が 656 件を出し、同じ実行で検出して修正した)、日本語ページの英語残り 1 文字列 (引用 UI ラベル)。バナー有効時は下端の操作要素を最初のビューで 453 ページで覆う (設計は変更なし。人間の判断)。コードレビュー v2 対応で `search-history.playwright.mjs` を追加し、検索履歴 (Back/Forward) の検査は 16/16 合格、旧コードでの否定対照は 3 項目が失敗。すべての取得リクエストに合成検索語なし (外部リクエスト 2 件の狭い標本)。ストリップとタグ要求の順序は 1 回の実測で 1.1 ms (保証ではない)。このスクリプトは CI では動かない |
| 報告のみの品質検査 | 候補 34 件に BLOCK 7 件 (`MISSING_LANGUAGE_FIELD`) と REVIEW 1 件 (`AWS_IMPACT_CLASS_MISMATCH`)。強制ではなく、Gate は未変更 |
| 独立レビュー | 第 6 回まで実施。第 1 回は `independent-review-ja.md` と `independent-review-en.md`、第 2 回から第 6 回は `-r2.md` から `-r6.md`。言語間の比較は `cross-language-parity.md` (第 6 回、Session C)。すべて NEEDS_CHANGES。第 6 回の修正後のスコアは NOT_EXECUTED。コードレビューは v1 NEEDS_CHANGES、v2 NEEDS_CHANGES、v3 APPROVED (6.3 節) |

## 8. 影響

- **Phase 2 (PR #18 `bb2325c`)**: 非互換。`evidence_guard` が `docs/evidence/phase-1.1/` の全ファイルを UNEXPECTED_FILE とし、scratch クローンでの試行マージで 3 テストが失敗 (2046 passed)。さらに `test_adp_technical_evidence_audit.py` が 1 箇所衝突。PR #18 は docs のみではなく `src/adp/evidence_guard.py` とテストを含む。解決は人間判断 (`phase2-compatibility.md`)。共有パイプライン変更 (`aws_impact_class`、`basis_i18n`、用語集、`PHASE11_RULES`、reader view) は PR #18 側にこれらを読むコードが無く、機械的な衝突はない。
- **Scheduled Task**: Phase 1.1 は関連コードを変更していない。run-prompt.md の古い注記 (「17 個の情報源がすべて無効」) をリポジトリ内で修正。実 Scheduled Task は未変更・未確認。

## 9. 未検証項目

実 Google タグ、GitHub Actions の CI (Node 22)、`approval-check --live`、`deliver --execute`、実 Scheduled Task の実行、Safari、Firefox、実機、スクリーンリーダー、色コントラスト、日本語下書きの意味、AWS クラスの妥当性、pytest の skip 数 (2 から 1) の理由。

## 10. 残リスク

`remaining-risks.md` の R1 から R48 (R46 から R48 はコードレビュー対応で追加)。主なもの: 報告書が無く 527 件が UNVERIFIABLE、修正後スコア未測定 (目標 95 は未達)、公開ビルドの指摘は候補の承認までそのまま残る (R45)、PR #18 非互換、同意バナーの扱い、`PHASE11_RULES` 未接続、機械下書きの日本語と候補テキストが未レビュー、レンダラー変更 (キーポイントの選び方を含む) は公開ページも変える (R6、R41)。タップ領域 230 件は第 2 回で解消済み。

## 11. 人間の判断が必要な事項

1. 同意バナーを外すか (検証できなければ維持)
2. 日本語機械下書き 120 件のレビュー
3. AWS 影響クラス 5 件のレビュー (候補の案。ヒューリスティックによる提案で R48)
4. `PHASE11_RULES` を Gate に接続するか (新しい generator contract 世代の生成が必要)
5. テンプレート変更 (WP5 から WP7) の承認
6. `aidlc-release-notes` 情報源の有効化
7. GitHub Pages の sitemap
8. PR #18 との非互換の解決方針 (A、B、C のどれか)
9. 候補 34 件の承認手続き (新しい Approval Manifest とレジストリ登録。この作業では作っていない)。公開ビルドの指摘 (英語の根拠の説明、AWS バッジ、題名など) は、この承認までそのまま残る
10. 第 6 回のレンダラー変更の承認 (キーポイント、リード、用語カードの選び方を英語基準・言語共通にし、行動ラベルの順に並べる。用語集の見出しを公式名にし、引用の途中切れに `[...]` を付ける。公開ページも変わる)
11. 第 6 回の候補テキスト (14 記事。v2.11.5 の助言を INFERENCE にした 3 件を含む) と用語集の日本語の読み
12. 日本語の文体 (です・ます / である) の統一と、CHANGELOG が定義せず公式用語集にもない語 (Record dir、Engine、swarm など) の扱い
13. 候補に残る報告のみの指摘 (BLOCK 7 件 `MISSING_LANGUAGE_FIELD`、REVIEW 1 件 `AWS_IMPACT_CLASS_MISMATCH`) の解消または受容。承認前に必要
14. GA4 拡張計測 (サイト内検索など) の設定確認。ID を有効にする前に GA 管理者が確認する
15. 版順ソート (`version`、`version-asc`) と、メタデータのみのページの説明文を、テンプレート変更の承認に含めること

## 12. 自己採点と判定 (履歴: FEAT-006 時点。現在の判定は 0.13 節の NO-GO)

**この節の「GO」は FEAT-006 時点の限定付きの判定で、置き換えた。現在の判定は NO-GO (0.13 節)。**

自己採点: 70 / 100 (変更なし。実装と回帰の完了度は高い。530 件の大半が未検証で、PR #18 と非互換で、コンテンツの独立レビューは 6 回とも NEEDS_CHANGES、目標 95 に届いていないため減点。コードレビュー v3 の APPROVED は点数に反映していない)。独立セッションの最新の候補スコアは日本語 74、英語 83 で、公開ビルドは日本語 39、英語 73。第 6 回の修正後のスコアは NOT_EXECUTED。

判定: **GO (人間による候補承認手続きを「開始してよい」という意味に限る。品質合格の判定ではない)**。独立レビューの判定は第 6 回まで NEEDS_CHANGES のままで、**スコア目標 95 は日本語・英語とも達成していない (達成とは主張しない)**。公開、マージ、本番反映の GO ではない。HUMAN_APPROVED は設定していない。条件: 上の 11 節の項目 8 を、PR #18 のマージ前に解決すること。公開ビルドは人間の承認なしには変えられない。

## 13. 成果物の整合

`artifact-hashes.json` は `python3 scripts/phase1_1_artifact_hashes.py write` で再生成し、`check` で検証する。最終編集後に再生成すること (第 6 回対応の最後に再生成した。このファイル自身は含まない)。`remediation-matrix.json` は RM-22 まで (コードレビューの項目は含まない)、`state.json` は第 6 回までの記録とスコア履歴、コードレビュー v1 から v3 の記録を含む。

## 独立レビュー第 1 回への対応 (追記)

英語版 (公開 48 / 候補 45) と日本語版 (公開 58 / 候補 49) の独立レビューは、どちらも NEEDS_CHANGES だった。全指摘への対応は `independent-review-response-r1.md` に記録した。スコアは再計算していない (新しい独立セッションが必要)。基準と承認済みデータは変更していない。

- レンダラー修正 (コード、人間の承認待ち): AWS バッジと件数を `aws_impact_class` から導出、承認状態に応じた承認文言、FACT 凡例から「引用つき」を削除、不明件数の表記と全項目の件数を分離、メタデータのみのページの表示、パッケージ用語集へのリンク、プライバシー文言、Kiro パッケージ表示、種別名。
- 候補修正 (REVIEW_REQUIRED のまま): 27 記事の読者向けタイトル、v2.11.4 を NOT_STATED、v2.1.5 のクラス案を取り下げ、v2.11.0 の Guard Policy 既定変更、v2.1.6、v2.11.5 の注意、慣用句の言い換え、日本語ドラフトの文体と内部用語。
- 修正しない項目: 745 件のリンクのみの FACT (引用追加はライセンス確認が先)、用語の定義 (公式根拠が必要)、長い主張の分割、文体の統一。理由は応答文書に記載した。
- 検証: pytest 1877 passed / 1 skipped、Vitest 437、astro check 0 errors、公式ビルド 83 ページ、候補ビルドは実際にレンダリングして検査。実ブラウザでの再確認は未実施 (R26)。

## 独立レビュー第 2 回への対応 (追記)

英語版 (公開 18 / 候補 70) と日本語版 (公開 34 / 候補 71) の独立レビューは、どちらも NEEDS_CHANGES だった (目標は各 95)。全指摘への対応は `independent-review-response-r2.md` に記録した。スコアは再計算していない (新しい独立セッションが必要)。基準と承認済みデータは変更していない。今回の対応で 95 に達したとは主張しない。

- JA-013: 確認済み (CONFIRMED)。`range_sha256` は空行を除いて計算する定義で、L6 から L8 は L7 が空行のため、単純に LF で連結した値とは一致しない。保存値は定義どおりで正しい。544 件の範囲ハッシュのうち、単純連結で一致しないのは v2.11.5 の r1 だけ。定義を `range-sha256-definition.md` に書き、テストで固定した。承認済みの記録と根拠は変更していない。
- レンダラーと共有コンテンツ (コード、人間の承認待ち): 分析方法の欄から内部名を除去、メタデータのみの記事は「タグに固定した CHANGELOG に節がない」と明記、Kiro パッケージの状態語を統一 (未掲載、取得を検証済み)、プライバシーの冒頭の整合、用語集に Claim、Board、Fence、Lead's project、Space、Walking skeleton を追加、根拠の位置名と日付の書式、canonical と hreflang は公開 URL があるときだけ出力し、それ以外は noindex、`phase1_1_review_build.py --help`、タップ領域 (パンくずの Home と注目記事の題名)。
- 候補修正 (REVIEW_REQUIRED のまま): v2.1.1、v2.1.3、v2.1.7 の専門用語、v2.8.1 の Copilot と Cursor の区別、v2.9.0 の参照、v2.11.3 のコレクター条件、v2.11.4 の deny の対処、v2.12.0 の「欠けている、または変更された」と `intent delete` の行動表示 (確認を推奨)、AIDA と State Version の注記。
- 修正しない項目: 128 行の「CHANGELOG によると」の接頭辞、v2.11.4 のコード表記、AIDA の正式名 (情報源に無い)、文体の統一、公式用語集に行が無い用語。理由は応答文書に記載した。
- 検証: pytest 1889 passed / 1 skipped、Vitest 453、astro check 0 errors、公式ビルド 83 ページ。実ブラウザ (Chrome 151、7 幅、3 ビルド): はみ出し 0、コンソールエラー 0、44 px 未満のタップ領域 0 (以前は 224 ページ)。

## 独立レビュー第 3 回への対応 (追記)

英語版 (公開 47 / 候補 67) と日本語版 (公開 13 / 候補 57) の独立レビューは、どちらも NEEDS_CHANGES だった (目標は各 95)。全指摘への対応は `independent-review-response-r3.md` に記録した。スコアは再計算していない (新しい独立セッションが必要)。基準と承認済みデータは変更していない。今回の対応で 95 に達したとは主張しない。

- 高 (HIGH) の 2 件はレンダラーの不具合で、コードで修正した (人間の承認待ち)。(1) v2.1.5 のモデル ID が Markdown リンク除去で壊れて表示された。リンクらしい対象 (URL、パス、アンカー、文書ファイル名) だけを変換し、コードスパン内は変えない。実際の文字列で回帰テストを追加した。(2) 「AWS への影響: なし」を廃止し、判断できない場合は「一次情報から判断できない」、記載がない場合は「一次情報に記載なし」と表示する。
- レンダラーと共有コンテンツ (コード、人間の承認待ち): 関連する更新は同じパッケージの近いバージョンから選ぶ。情報源の収集状態は公開データから導く (許可だけでは収集済みとしない)。メタデータのみの記事は記録された理由コード (`NO_CHANGELOG_FILE`、`NO_CHANGELOG_SECTION`) どおりに説明する。プライバシーのお知らせは Google タグの設定に依存する標準イベントを区別して書く (`ALLOWED_PARAMS` は実行時のフィルターではなくテストで確認しているため、「これだけ」はサイト自身のイベントに限って書く)。そのほか、変更件数に不明を含める、`NOT_MEASURED` を平易な語にする、無効なボタンを注記に置き換える、バッジを区切る、など。
- 候補修正 (REVIEW_REQUIRED のまま、機械作成で未検証): v2.8.0 の対象範囲、v2.11.1 の注意書きを不明の主張へ移動、v2.11.2 の推論の条件を分割、v2.1.3 の根拠のない助言を削除、v2.1.6 と v2.2.0 の用語、v2.10.0 の題名、日本語の「シェル」「フェイルオープン」などの注記、英語の綴りと出典表記の統一。
- 修正しない項目: v2.12.0 などの 1 件の事実に複数の変更が入る構造 (再分析が必要)、「According to the CHANGELOG」の接頭辞、文体の統一、公式用語集に行がない用語、引用された入力例、承認済み記録内の `content_revision` の旗。理由は応答文書に記載した。
- 検証: pytest 1898 passed / 1 skipped、Vitest 470、astro check 0 errors、公式ビルド 83 ページ。実ブラウザ (Chrome 151、7 幅、3 ビルド): はみ出し 0、コンソールエラー 0、44 px 未満のタップ領域 0。

## 独立レビュー第 4 回への対応 (追記)

英語版 (公開 27 / 候補 67) と日本語版 (公開 37 / 候補 78) の独立レビューは、どちらも NEEDS_CHANGES だった (目標は各 95)。全指摘への対応は `independent-review-response-r4.md` に記録した。スコアは再計算していない (新しい独立セッションが必要)。基準と承認済みデータは変更していない。今回の対応で 95 に達したとは主張しない。

- v0.1.5 の「後の CHANGELOG に節がある」は、公式の CHANGELOG を取得して確認した。節は v0.1.6 のタグのコミット (`4e3f7a0`) の CHANGELOG にあり、v0.1.7 以降の固定版と `main` にはない。記録された理由は正しいが、範囲が狭い。ページは「分析パイプラインが記録した理由」として書き、断定しない。承認済みデータは変更せず、訂正案を `correction-candidate-v0.1.5-reason.md` に置いた (未適用)。
- レンダラー (コード、人間の承認待ち): 分析した CHANGELOG の行範囲を全記事に表示、用語の箱 (用語集にある語は公式の引用つき、ない語はその旨)、セミコロンで長く続く項目のリスト表示、ホームのカード表示の見出しを「AWS 影響の主張」に変更、重複する文の除去、Kiro のパッケージ説明の文章化、方法論欄の説明。
- 候補修正 (REVIEW_REQUIRED のまま、機械作成で未検証): v2.7.0 の内部用語と Security の自律モード、v2.8.2 の再確認の条件、v2.10.0 の根拠のない FACT の削除、v2.11.5 の「新しい AI-DLC」の意味、v2.1.3 の会話の例外の条件、v2.1.6 の条件の分離、v2.12.0 の修復で削除されるファイル、アクションラベル (v2.8.0、v2.2.0)、綴りと用語の統一。
- 修正しない項目: 1 件の事実に複数の変更が入る構造 (再分析が必要)、日本語の文体 (です・ます と である)、公式用語集にない語の定義、v2.11.4 の `Integration branch` の行 (すでにコード表記)。理由は応答文書に記載した。
- 検証: pytest 1909 passed / 1 skipped、Vitest 487、astro check 0 errors、公式ビルド 83 ページ。実ブラウザ (Chrome 151、7 幅、3 ビルド): はみ出し 0、コンソールエラー 0、44 px 未満のタップ領域 0。

## 独立レビュー第 5 回への対応 (追記)

英語版 (公開 34 / 候補 71) と日本語版 (公開 25 / 候補 66) の独立レビューは、どちらも NEEDS_CHANGES だった (目標は各 95)。全指摘への対応は `independent-review-response-r5.md` に記録した。スコアは再計算していない (新しい独立セッションが必要)。基準と承認済みデータは変更していない。今回の対応で 95 に達したとは主張しない。

- v0.1.5 の「後の CHANGELOG に節がある」(英語版 HIGH) は、事実の誤りではない。v0.1.6 のタグのコミット (`4e3f7a0`) の CHANGELOG の 4 行目に `## [0.1.5] - 2026-02-24` がある (v0.1.5 のタグのコミット `c86b663` にはない)。読者と監査者が確認できるように、ページにコミットと行へのリンクを表示した。証拠は `v0.1.5-changelog-evidence.json`。
- 用語集 (共有コンテンツ): 「Construction」は公式用語集に項目がないため UNVERIFIED_DEFINITION とし、公式の「Phase」の定義は Phase の項目として引用した。Harness は公式の最初の文を全文引用した。
- レンダラー (コード、人間の承認待ち): 通常の語義を持つ用語 (Scope、Phase) は製品の文脈がある場合だけ用語の箱に入れる、キーポイントの「詳細」リンクと本文の内部 ID を節名に変更、複数の文を持つ長い項目を 1 文ごとの表示にする、関連する更新の題名の形式を統一、ホームの注記の表現。
- 候補修正 (REVIEW_REQUIRED のまま、機械作成で未検証): v2.11.0 の `[y/N]` 確認の廃止と Windows の管理者インストールの緩和を要点とセキュリティに追加、v2.12.0 の repos.json の案内、v2.8.0 の 2.7.2 の節への言及、v2.6.18 の express のレビュアー無効、v1.0.1 の推論への変更、v2.1.3 のドライラン専用の警告、v2.7.0 の AIDLC_UNATTENDED の不明点、「決定論的」、v2.2.0 の「NEW starvation」、内部 ID と「bundle」の除去。
- 修正しない項目: 1 件の事実に複数の変更が入る構造の分割 (再分析が必要)、日本語の文体、公式用語集にない語の定義。理由は応答文書に記載した。
- 検証: pytest 1923 passed, 1 skipped, 789 subtests passed、Vitest 521、astro check 0 errors、公式ビルド 83 ページ。実ブラウザ (Chrome 151、7 幅、3 ビルド): はみ出し 0、コンソールエラー 0、44 px 未満のタップ領域 0。

## 独立レビュー第 6 回への対応 (追記)

日本語版 (公開 39 / 候補 74)、英語版 (公開 73 / 候補 83)、言語間の比較 (Session C、スコアなし) の独立レビューは、どれも NEEDS_CHANGES だった (目標は各 95)。全指摘への対応は `independent-review-response-r6.md` に記録した。スコアは再計算していない (新しい独立セッションが必要。第 6 回の修正後は NOT_EXECUTED)。基準と承認済みデータは変更していない。今回の対応で 95 に達したとは主張しない。

- 最大の原因: キーポイント、リード、用語カードを言語ごとの文字数とテキストで選んでいたため、英語と日本語で見える内容が 19 記事で違った (例: v2.11.1 の英語には対応が必要な項目が上部に出ない)。コードで修正した (人間の承認待ち): 選択は英語のテキストで一度だけ決め、両言語で同じ項目を表示する。項目は行動ラベル (REQUIRED、RECOMMENDED、その他) の順に選び、REQUIRED の文は上限より 100 文字まで長くてもよい。両ビルドで 34 記事すべてを英語と日本語で比べるテストを追加した。
- 用語集 (共有コンテンツ): 見出しを公式の用語名 (Approval gate、Native channel、Copy channel、Unit of work) にし、記事での呼び名は定義の下に示す。公式の項目が続く引用には `[...]` を付ける (各引用を、出典のコミットの公式用語集と比べて `ENTRY` 7 件、`OPENING` 11 件に分けた)。日本語の Gate は検証した引用の 1 文目だけを訳し、Intent、Scope、Copy Channel、Conductor、Unit で落ちていた識別子とパスを戻した。
- そのほかのレンダラー: パッケージページの情報源の行は、下書きのレビュー待ちを「公開済みのデータ」と書かない。記事に使った AWS タグの凡例を表示する。About の公開日の説明にタグだけの項目の「記録なし」を加えた。v0.1.5 の確認日の文に、最終確認とは別の確認であることを書いた。
- 候補修正 (REVIEW_REQUIRED のまま、機械作成で未検証。14 記事): v2.11.0 の「スクリプトを壊す 3 つの変更」を CHANGELOG の 3 つにそろえ、`--channel` の限定を日本語に戻した。v2.11.5 の助言 3 件を FACT から INFERENCE に変え、根拠を付けた。v2.11.4 の `copilot -p` の条件、v2.1.6 の回避用環境変数の限定 (キーポイントの 1 文目に入れた)、v2.11.3 の承認の偽装の修正、v0.1.8 の上流 CI、ghost stage と v1 flow が CHANGELOG の語であること、日本語だけにあった注記の英語版、v2.11.5 の所有格の復元、日本語本文の節名参照を実際の節名に変更。
- 修正しない項目: 日本語の文体の統一、CHANGELOG が定義せず公式用語集にもない語の定義、引用された一部の語句の言い換え。理由は応答文書に記載した。公開ビルドだけにある指摘 (日本語版 O-1 から O-6、英語版 1、2、7、8、9) は、候補では修正済みで、公開ページは承認まで変わらない (R45)。
- 検証: pytest 1931 passed / 1 skipped、Vitest 538、astro check 0 errors、公式ビルド 83 ページ。実ブラウザ (Chrome 151、7 幅、3 ビルド): はみ出し 0、コンソールエラー 0、44 px 未満のタップ領域 0。途中で、用語集の見出し脇に注記を置いたため「公式の出典」リンクが 12 px 幅に潰れる不具合 (656 件) を実ブラウザで見つけ、注記を定義の下に移して修正した。

## コードレビュー v1 対応 (state.json では `code_review_round_7`)

詳細は `code-review-response-v1.md`。要点: (1) `PHASE11_RULES` は Gate に未接続のまま、文書で明示。(2) `load.ts` による承認済み要約の書き換えを撤回。メタデータのみの説明文は詳細ページのテンプレート注記として残し、人間レビューパッケージで承認対象に挙げた。(3)(4) 分析 ID がある場合は検索語をアドレスバーに書かない。GA4 の拡張計測の設定は人間の GA 管理者の事前確認事項のまま。(5) 回帰表を更新。(6) GO の範囲を限定。(7) ヒューリスティックの否定テストを追加し、候補の AWS 区分は提案と明記。

## コードレビュー v2 対応 (state.json では `code_review_v2`)

詳細は `code-review-response-v2.md`。要点: (1) 分析 ID がある場合、検索語を `history.state` に保持し Back/Forward で復元 (アドレスには出さない)。(2) 実ブラウザ (Chrome 151, Playwright) の検証 `search-history.playwright.mjs` を追加。16 項目すべて合格、旧コードでは 3 項目が失敗 (ネガティブコントロール)。(3) 取得した全リクエストに合成検索語なし。ストリップとタグ要求の順序は 1 回の実測で約 1 ms 先行。保証ではないため、プライバシー報告の文言を実測に合わせて修正。(4) 報告専用テストはマニフェストから件数を導き、結果を `phase11-report-only-findings.json` に書く。強制ではない (候補 34 件中 BLOCK 7、REVIEW 1 を記録)。(5) バージョン順の並べ替えは WP7 の要件に基づく。

## コードレビュー v3 (APPROVED)

v2 の 5 件は解消または妥当な根拠つきで許容と判断された。`search-history.playwright.mjs` をレビュー側で実行し 16/16 合格。`git diff e2aea21...HEAD` は `data/`、`.github/`、Gate、approval-check、過去の証跡の既存ファイルに触れていない。判定 **APPROVED**。非ブロックの指摘 4 件: (1) ブラウザ検査は Vitest と CI で動かない、(2) Back 復元の検査で合成語が 0 件に一致するため 0 と 0 の比較になる (検索ボックスの検査が主)、(3) 候補に BLOCK 7 件 (`MISSING_LANGUAGE_FIELD`) と REVIEW 1 件 (`AWS_IMPACT_CLASS_MISMATCH`) が残る (`phase11-report-only-findings.json`)、(4) 報告専用テストが pytest のたびにリポジトリ内のファイルを書き換える (出力は決定的で、ツリーはクリーンのまま)。この 4 件はこのコミットでは修正していない。
