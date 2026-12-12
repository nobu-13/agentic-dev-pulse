# 最終報告: Phase 1.1 コンテンツ品質・本番化強化

作成: FEAT-006 (WP10 から WP13)。この報告は実装担当エージェントの自己申告であり、独立監査の結果ではない。実行していない項目は NOT_EXECUTED と書く。

## 1. 基本情報

| 項目 | 内容 |
|---|---|
| 開始 HEAD | `e2aea21` (main、PR #16 マージ時点) |
| 最終 HEAD | この報告を含むコミット。親は `e729ebc`。ハッシュは同コミットのコミットメッセージ送付時に確定する (報告自身には書けない) |
| main の状態 | 変更なし。`origin/main` は `e2aea21` のまま。公開データ `data/site-data`、承認レジストリ、過去の証跡は未編集 |
| Draft PR URL | (プレースホルダ: orchestrator が記入する) |
| ブランチ | `feat/phase1.1-content-quality-hardening`。push していない |
| 所要時間 | 最初のコミット 14:21 UTC から FEAT-006 完了 約 16:40 UTC まで約 2 時間 20 分 (コミット時刻からの概算。壁時計の正確な計測ではない) |
| クレジット | 不明 (計測していない) |

## 2. WP 結果

| WP | 結果 |
|---|---|
| WP0 基線 | 完了。pytest 1794 passed / 2 skipped、Vitest 381、astro check 0 errors、build 成功 |
| WP1 分析 (GA4) | 実装済み、人間レビュー待ち。EN-001 は再現せず。Referer 経路の隙間を修正 (Referrer-Policy meta、外部 referrer は origin のみ) |
| WP2 指摘の統合 | 530 件の ID 表を作成。詳細は報告書が無いため大半が UNVERIFIABLE |
| WP3 安全性 | 証跡収集のみ。170 行中 167 行が引用済み。意味判断は人間待ち |
| WP4 AWS 影響分類 / 情報源 | 6 分類を実装。6 件のクラス変更案。`aidlc-release-notes` は有効化せず提案のみ |
| WP5 言語残り | 実装済み。英語残り 192 件 (監査の主張は 276 件、計測方法は不明) から、印なしの英語 0 件へ。215 件は `lang="en"` と表示付きの意図した英語 |
| WP6 用語集 / 承認文言 | 用語 12 件 (公式根拠あり)。reader view、承認状態の文言を実装 |
| WP7 UI | 16 項目中 10 件を実ブラウザで再現し修正、6 件は再現せず。タップ領域は一部未達 (後述) |
| WP8 品質ルール | `PHASE11_RULES` を実装。Publication Gate には未接続 (新しい generator contract 世代が必要) |
| WP9 候補 | 34 件の候補 (REVIEW_REQUIRED、未登録)。27 件が変更、7 件 (metadata-only) は変更なし |
| WP10 回帰 | 全て成功 (3 節)。実ブラウザ受け入れを実行 |
| WP11 独立レビュー | プレースホルダのみ。PENDING_INDEPENDENT_SESSION |
| WP12 互換性 | Phase 2 (PR #18) は**非互換**。Scheduled Task はコード上の衝突なし、古い記述を 1 件修正 |
| WP13 最終成果物 | この報告、`remediation-matrix.json`、`artifact-hashes.json`、`state.json` ほか |

## 3. 530 件の判定

判定 (adjudication) の件数:

| 判定 | 件数 |
|---|---|
| UNVERIFIABLE | 528 (JA-245 を含む) |
| NOT_REPRODUCED | 1 (EN-001) |
| CONFIRMED_REPRODUCIBILITY_DEFECT | 1 (JA-013。第 2 回レビューで再現。内容の誤りではなく定義の未記載) |
| VERIFIED_FIXED | 0 |

最終状態 (final_status) の件数:

| 最終状態 | 件数 |
|---|---|
| OPEN_UNVERIFIED (ID のみ既知) | 527 |
| CONFIRMED_DEFINITION_DOCUMENTED_NO_CONTENT_ERROR (JA-013。空行を除く `range_sha256` の定義を文書化) | 1 |
| NOT_REPRODUCED_REFERRER_GAP_FIXED (EN-001。payload にクエリ無し、Referer の隙間は修正) | 1 |
| PROPOSED_PENDING_HUMAN_REVIEW (JA-245。AWS クラス変更案あり) | 1 |
| VERIFIED_FIXED | 0 |

詳細は `remediation-matrix.json` (全 530 件と RM-01 から RM-10 の対応)。

## 4. 根本原因ごとの修正

| 根本原因 | 修正 | 状態 |
|---|---|---|
| RC-GA4-QUERY | RM-01 Referrer-Policy、外部 referrer は origin のみ | 実装済み、人間レビュー待ち |
| RC-AWS-BADGE | RM-02 分類 6 種、候補 6 件 | 提案、人間レビュー待ち |
| RC-JA-ENGLISH | RM-03 残り検出と英語の明示表示 | 実装済み、未監査 |
| RC-SAFETY | RM-04 証跡収集、RM-07 ルール (未接続) | 意味判断待ち、未強制 |
| RC-JARGON / RC-STATUS-LINE | RM-05 用語集と承認文言 | 実装済み、人間レビュー待ち |
| RC-SOURCE-GAP | RM-08 提案のみ。情報源は有効化せず | 人間判断待ち |
| RC-JA013-HASH | RM-10 再現せず | NOT_REPRODUCED |
| UI | RM-06 | 一部修正、タップ領域 230 件が残る |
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

| | JA | EN |
|---|---|---|
| 修正前スコア | 74.6 | 82.1 |
| 修正後スコア | NOT_EXECUTED (独立監査まで) | NOT_EXECUTED |
| 重大度 前 (HIGH / MEDIUM / LOW / SUGGESTION) | 20 / 178 / 98 / 14 | 5 / 102 / 109 / 4 |
| 重大度 後 | NOT_EXECUTED | NOT_EXECUTED |

英語残り: 監査の主張 276 件、スキャン 192 件、印なし 0 件 (スキャンの形に限る)。

## 7. 検証結果

| 項目 | 結果 |
|---|---|
| 安全性 | 証跡収集のみ。条件 (例外、保護への影響) は 11 バージョンで整理。意味判断は未実施。コマンドは推奨していない |
| 分析通信 | EN-001 非再現。ブラウザ実測 29 チェック成功、否定対照は想定通り失敗。実 Google タグは NOT_EXECUTED |
| 証跡 | `verify-refs` 660 MATCH、7 NON_GIT。承認チェック PASSED (コミット済みコメント。`--live` は NOT_EXECUTED) |
| 回帰 | pytest 1873 passed / 1 skipped、Vitest 424、astro check 0 errors、公式ビルド 83 ページ、publish-check PASSED、`git diff --check` 無し (詳細 `regression-results.md`) |
| 実ブラウザ | headless Chrome 151。公式ビルド、候補ビルド、バナー有効ビルドの 3 回、各 581 ページ読み込み (7 幅、EN/JA、34 記事と共通ページ)。横スクロール 0、コンソールエラー 0、タップ領域 230 件未達、日本語ページの英語残り 1 文字列 (引用 UI ラベル)。バナー有効時は下端の操作要素を最初のビューで覆う |
| 独立レビュー | PENDING_INDEPENDENT_SESSION (`independent-review-ja.md`、`independent-review-en.md`、`cross-language-parity.md`) |

## 8. 影響

- **Phase 2 (PR #18 `bb2325c`)**: 非互換。`evidence_guard` が `docs/evidence/phase-1.1/` の全ファイルを UNEXPECTED_FILE とし、scratch クローンでの試行マージで 3 テストが失敗 (2046 passed)。さらに `test_adp_technical_evidence_audit.py` が 1 箇所衝突。PR #18 は docs のみではなく `src/adp/evidence_guard.py` とテストを含む。解決は人間判断 (`phase2-compatibility.md`)。共有パイプライン変更 (`aws_impact_class`、`basis_i18n`、用語集、`PHASE11_RULES`、reader view) は PR #18 側にこれらを読むコードが無く、機械的な衝突はない。
- **Scheduled Task**: Phase 1.1 は関連コードを変更していない。run-prompt.md の古い注記 (「17 個の情報源がすべて無効」) をリポジトリ内で修正。実 Scheduled Task は未変更・未確認。

## 9. 未検証項目

実 Google タグ、GitHub Actions の CI (Node 22)、`approval-check --live`、`deliver --execute`、実 Scheduled Task の実行、Safari、Firefox、実機、スクリーンリーダー、色コントラスト、日本語下書きの意味、AWS クラスの妥当性、pytest の skip 数 (2 から 1) の理由。

## 10. 残リスク

`remaining-risks.md` の R1 から R20。主なもの: 報告書が無く 527 件が UNVERIFIABLE、修正後スコア未測定、PR #18 非互換、タップ領域 230 件、同意バナーの扱い、`PHASE11_RULES` 未接続。

## 11. 人間の判断が必要な事項

1. 同意バナーを外すか (検証できなければ維持)
2. 日本語機械下書き 120 件のレビュー
3. AWS 影響クラス 6 件のレビュー
4. `PHASE11_RULES` を Gate に接続するか (新しい generator contract 世代の生成が必要)
5. テンプレート変更 (WP5 から WP7) の承認
6. `aidlc-release-notes` 情報源の有効化
7. GitHub Pages の sitemap
8. PR #18 との非互換の解決方針 (A、B、C のどれか)
9. 候補 34 件の承認手続き (新しい Approval Manifest とレジストリ登録。この作業では作っていない)

## 12. 自己採点と判定

自己採点: 70 / 100 (実装と回帰の完了度は高い。独立監査が無く、530 件の大半が未検証で、PR #18 と非互換で、タップ領域が未達のため減点)。

判定: **GO (人間による候補承認手続きに進める状態のみ)**。公開、マージ、本番反映の GO ではない。HUMAN_APPROVED は設定していない。条件: 上の 11 節の項目 8 を、PR #18 のマージ前に解決すること。

## 13. 成果物の整合

`artifact-hashes.json` は `python3 scripts/phase1_1_artifact_hashes.py write` で再生成し、`check` で検証する。最終編集後に再生成すること。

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
