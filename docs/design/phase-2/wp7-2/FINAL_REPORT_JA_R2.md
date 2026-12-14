# WP7.2 最終報告 R2 (完了作業後、合成データのみ)

状態ラベル: VERIFIED / NOT_EXECUTED / OPEN。この文書は承認ではなく、Architect の承認でもありません。H-1: UNAPPROVED。WP8: NOT_APPROVED。Phase 1.1 正式受入: NO-GO。PR #18: Draft / Open。何も push していません。

`FINAL_REPORT_JA.md` は push 前の情報を含むため、この R2 で置き換えます。旧報告書と過去 Evidence は変更していません。新しい Evidence は新規ファイルとして追加し、台帳 (`docs/evidence/phase-2/ledger.json`) に追記しました。

## 1. 要約

前回報告後に残っていた 7 つの未達事項 (第 8 節) のうち、コードで直せるものを直しました。既定で Quality Gate を強制し、`release_status` を根拠文に紐付け、GitHub 収集を `run_dry` に配線し、RSS/HTML のみの変更を検出し、再分析の自己申告フラグを無効にしました。直らないものは直ったと書いていません。信頼の起点 (trust anchor) が無いため、再分析の独立性は証明できません。独立レビュー r3 と CI は未実施です。

## 2. 最終 HEAD とコミット数、変更ファイル数 (git の実測)

| 項目 | 値 |
|---|---|
| 開始 HEAD (PR #18 の head、Phase 2 の起点) | `2b78fb6ee82f0d950525d707b1ea9aa7d1966d7e` |
| 最終コード HEAD (テストまで) | `f7e7f173878053d9e7011e95867dc60deb6b9630` |
| 最終 HEAD | この文書を含むコミット。文書は自分のコミット ID を書けないため、`git log -1` で確認すること。最終コミットの ID はオーケストレータの報告に記載 |
| `2b78fb6..` 最終 HEAD のコミット数 | 13 (`f7e7f17` までは 12、文書・証跡コミットで +1) |
| `2b78fb6..` 最終 HEAD の変更ファイル数 | 78 (`f7e7f17` までは 72) |
| `origin/main..` 最終 HEAD のコミット数 | 49 (`f7e7f17` までは 48) |
| `origin/main..` 最終 HEAD の変更ファイル数 | 280 (`f7e7f17` までは 274) |
| `origin/main` | `e2aea21` (変化なし、`git fetch` で確認) |

前回報告書の「4 コミット、27 ファイル」は `f3417ae` 時点の値で、現在は古い値です。「5 コミット」「本コミット」も古い記述です。

## 3. テスト結果

| 対象 | 結果 | コミットと環境 |
|---|---|---|
| Python 全体 (この作業ツリー) | 3586 合格、スキップ 1 (WP6 のバンドル未コミット)、サブテスト 789、失敗 0 (開始時 3412 から +174) | 最終コード HEAD 相当 + 本作業の文書・証跡、Linux サンドボックス |
| 厳格な Evidence ガード (`test_adp_evidence_guard_strict.py`) | 95 合格 | 同上 |
| Python 全体 (Phase 2 単体、FEAT-005) | 3585 合格、スキップ 1、サブテスト 789 | `93bd6a7` |
| Python 全体 (開始時ベースライン、FEAT-001) | 3412 合格、スキップ 1、サブテスト 789 | `cc7a64f` |
| Site Vitest (この branch 単体) | 29 ファイル 499 件合格 | `cc7a64f` (FEAT-001) と `93bd6a7` (FEAT-005)。サイトは変更していない |
| Astro Check (この branch 単体) | 90 ファイル 0 エラー (FEAT-001)。FEAT-005 の測定でも 0 エラー | 同上 |
| build | 19 ページ成功 | 同上 |
| 変更したテスト | 変更前後を `default-gate-enforcement-report.md`、`update-detection-report.md`、`revision-provenance-hardening.md`、`isolated-integration-r2-report.md` 第 9 節に記載。削除、スキップ、弱体化なし | |

新規テスト: FEAT-002 で 45、FEAT-003 で 62、FEAT-004 で 66、FEAT-006 で 1 (I-1 の置換で 1 件を分割)。

## 4. CI

最終コミットでは未確認です (NOT_EXECUTED)。push していないため CI は走っていません。`build.yml` と同じコマンドをローカルで実行した結果は第 3 節のとおりで、CI の代わりにはなりません。

## 5. XR-3 v2 と独立レビュー

XR-3 v2 の再レビュー (`.agents/tasks/task-wp7-2-parallel-integration/2026-12-14-130000-review.md`) の判定は APPROVED で、対象コミットは `8b3dd43` です。これはコードレビューの判定であり、人の承認でも Architect の承認でもありません。この記録は gitignore された `.agents/` 配下にあり、git からは再現できません。

`8b3dd43` より後のコード (`ed1676c`、`27fe115`、`93bd6a7`、`f7e7f17`) は XR-3 v2 の対象外です。独立レビュー r3 (`independent-review-r3.md`) の判定は APPROVED (v1) です (Critical 0 件、Major 0 件、Minor 7 件)。レビューの範囲に限りがあります。(a) r3 のミューテーションハーネスはレビュー者が再実行していません (全 Python テスト 3586 passed は再実行)。(b) 最終コミットの CI は未確認です。(c) これはコードレビューであり、人の承認でも Architect の承認でもなく、再分析の独立性を証明するものでもありません。

### 5.1 r3 の Minor 指摘と既知の制限

Minor 5 (前の状態の record id の比較) は修正しました (`PREVIOUS_RECORD_ID_MISMATCH`、元に戻すと失敗するテストを追加)。他の 6 件は修正せず、次の既知の制限として記録します。詳細な理由は `independent-review-r3.md` にあります。

修正後の確認: 全 Python テスト 3587 passed、1 skipped、789 subtests (ベースライン 3586 に追加テスト 1 件)、`test_adp_evidence_guard_strict.py` 95 passed、r3 ミューテーションハーネスを修正後に再実行して 45 件すべて KILLED (SURVIVED 0、NOT_APPLIED 0)。登録済みの証跡は変更していないため台帳への追記はありません。

- Gate の PASS は今回分析した記録のみを対象とします。更新が 0 件でも PASS になり、変更のない項目の preview が書かれます (指摘 1)。内容が変わらず権限やスコープだけが変わった記録は step 15 が扱います。
- GitHub のリクエスト予算は収集後に計上されます。アダプタの上限が残り予算を超えないことは保証していません (指摘 2、判断事項 20)。
- 再分析レコードの `classify_revision` と `verify_reanalysis_record` は `run_dry` から呼ばれません。契約と検証のみです (指摘 3)。
- 再分析の成果物は任意です。成果物が無ければ、2 つの revision hash と異なる任意の 64 桁 hex が通ります。`record_sha256` は鍵なしの自己 hash で、改ざん防止ではありません (指摘 4)。
- e2e フィクスチャの本文は「public preview」と `Release status: stable.` を併記します。`release_status` と availability の主張は比較されません。Gate の PASS を availability の整合の証拠として読まないでください (指摘 6)。
- 実ソースの多くは `Release status:` の文を持たず REVIEW になります。3586 件のテストの PASS は実ソースの証拠ではありません (指摘 7、判断事項 18)。

## 6. 隔離統合と npm ci、685 件の Vitest

前回報告書の「統合環境で `npm ci`、Vitest 685 件、Astro Check が成功」は、Evidence の確認結果、この branch 単体の結果ではなく、Phase 1.1 を取り込んだ隔離ツリーの結果です。この branch 単体は Vitest 499 件、Astro Check 90 ファイルです。

| 回 | Phase 2 コミット | 環境 | `npm ci` | Python | Vitest | Astro Check |
|---|---|---|---|---|---|---|
| 第 1 回 (旧報告書の根拠) | `f3417ae` | リポジトリ外の detached worktree、`cdfc918` をテストマージ + r2 パッチ (ツリー `8ddb9d5`) | 実施 | 3923 合格、スキップ 2 | 41 ファイル 685 件 | 105 ファイル 0 エラー |
| FEAT-005 (r2 再試験) | `93bd6a7` | 同方式、マージ `c5826e14`、ツリー `2e5f43e7` | 実施 (この branch 単体でも実施) | 4109 合格、失敗 1、スキップ 2 | 41 ファイル 685 件 | 105 ファイル 0 エラー |
| FEAT-006 (今回、I-1 修正後) | `f7e7f17` | 同方式、マージ `07e67bce6618b91494fb76b6d6569f83f20adf3f`、ツリー `28b1d820...` (パッチ後 `2afcf0a9...`) | 実施 (486 パッケージ、隔離 worktree 内) | 4111 合格、失敗 0、スキップ 2、サブテスト 789 | 41 ファイル 685 件 | 105 ファイル 0 エラー |

`cdfc918f0719ef72d7c42dd640553851d1e73ab5` は Phase 1.1 の固定 HEAD です。r2 パッチ (SHA-256 `92e8be49f4cb2352fdb1ab1535ac24a49c22793a1cf614cdb9940535a9aa983c`、10 ファイル) は `git apply --check` が通ったテストマージにだけ適用し、この branch 単体には適用できません (Phase 1.1 側にだけあるファイルを編集するため)。マージの衝突は 1 件 (`test_adp_technical_evidence_audit.py`、Phase 2 側を採用)。worktree は削除済みで、ブランチ、タグ、リモート参照は作っていません。

FEAT-005 の失敗 1 件 (I-1) は、`revision_contract.py` が存在しないことをテストが前提にしていたためで、統合で必ず壊れる偶発的な前提でした。今回、`kiro_revision_compat.py` が `revision_contract` を import せず、ファイルを書く手段を持たないことを AST で確認するテストに置き換えました (保護の範囲は維持。詳細は `isolated-integration-r2-report.md` 第 9 節)。隔離ツリーでの成功は正式な統合承認ではありません。

未実施 (NOT_EXECUTED): ブラウザ受入 (H8、この環境にブラウザなし)、公式 CI、公式 68 URL 確認 (該当スクリプトなし、実ネットワーク禁止)、GA4 実タグ、macOS、Windows。

## 7. 人間判断事項

`human-decision-package.md` の 17 件は、この作業でも 1 件も決定していません。コード修正で状況が変わった項目は備考に書きましたが、決定の代行ではありません。

| # | 判断事項 | 備考 (今回の変化) |
|---|---|---|
| 1 | H-1 の権利根拠とソースごとの許可証跡 | 変化なし |
| 2 | レジストリ有効化、トランスポート、予算、範囲、公開の承認 | 変化なし |
| 3 | `run_dry` の REVIEW 時の既定 | コードでは常に厳格 (REVIEW は preview を作らない)。決定は未了、WP7.1 テスト期待値の変更を伴うため人の確認が必要 |
| 4 | `release_status` の出所 | `Release status: <label>` の文でのみ決定 (新規 #18 参照) |
| 5 | METADATA_CHANGED の扱い | 分析に使うメタデータは再分析、guid のみ記録に変更。ルール確定は人 |
| 6 | RSS/HTML のみの変更 | 検出するようになった。実ソースでの採否は人 |
| 7 | `kiro_collect` を `run_dry` の入力にするか | 配線済み (合成のみ)。実ソース適用は項目 2 の後 |
| 8 | H6 台帳 v2 パーサ | 変化なし |
| 9 | trust anchor D-002 | 変化なし。未承認のため再分析の独立性は証明不能 |
| 10 | D18 (`artifact-hashes.json`) | 変化なし |
| 11 | H3 `build.yml` 差分のレビュー | 変化なし |
| 12 | H8 ブラウザ受入 | NOT_EXECUTED |
| 13 | XR-3 の独立レビュー者の指名 | v2 は APPROVED (コードレビューのみ)。r3 は APPROVED (v1、ミューテーション再実行なし、CI 未確認) |
| 14 | リポジトリのガバナンスとレビュー者の命名 | 変化なし |
| 15 | PR #18 への再統合 | 変化なし。`reintegration-runbook.md` |
| 16 | WP8 blocker: `run_dry` が REVIEW で preview を作る | コードでは解消。人の確認と WP8 チェックリスト化は未了 |
| 17 | WP8 blocker: 自己申告 `independent_reanalysis` | フラグは無視する実装に変更。消費側の hash 照合は hash 紐付けレコードで対応。独立性そのものは未証明 |

今回新たに生じた判断事項:

| # | 判断事項 | 選択肢 | 推奨 (決定ではない) |
|---|---|---|---|
| 18 | `Release status: <label>` の文を `release_status` の唯一の根拠とする形式 (ソース側がこの形式で書く必要がある) | 採用、別の形式、レビュー者入力 | 実ソースの調査後に決定。未決の間、実ソースでは多くが `unknown` になり Gate は REVIEW になる |
| 19 | I-1 の置換テストの受入と、r2 パッチを Phase 1.1 側のどの統合手順で取り込むか | 受入、別の保護方法 | 独立レビュー r3 で確認 |
| 20 | 既知の制限の受容 (resume の記録が `FROM_FIRST_PAGE` のまま、GitHub に再試行なし、予算は収集後に計上、散文の矛盾は検出しない) | 受容、追加実装 | WP8 の前に決定 |

## 8. 前回の未達事項の修正状況

| 未達事項 | 修正状況 | 残り |
|---|---|---|
| `run_dry` が REVIEW でも preview を書く | 修正済み (`ed1676c`)。`_enforce_gate` と `_authorize_preview` で PASS のみ通し、`strict_preview=False` は `STRICT_PREVIEW_REQUIRED`。preview の書き込みは `_write_preview` のみで、直前に Gate 結果と成果物の紐付けを再確認 | `run_publication_candidate` は別名として残る。判断事項 3 と 16 は人の確認待ち |
| 収集レコードで Gate が常に REVIEW | 部分的に修正 (`ed1676c`、`27fe115`)。明示的な `Release status: <label>` の文、または release の prerelease/draft フラグ、バージョン付きの文からのみ決定し、根拠を `source_metadata.release_status_basis` に保存。矛盾は BLOCK を上乗せ | 文の形式が無いソースは `unknown` のまま REVIEW (判断事項 18)。stable をフラグから推測しない |
| 自己申告の `independent_reanalysis` | 修正済み (`93bd6a7`)。フラグは bool であることだけ確認し無視。`adp-kiro-reanalysis-record/v1` が record id、前後の revision hash、分析入力 hash、証跡、prompt、成果物 hash に紐付く | trust anchor が無く、レビュー者は自己申告。独立性は `BLOCKED_NO_TRUST_ANCHOR`、`independence_verified` は常に false。人の承認の仕組みなし |
| RSS/HTML のみの変更が NO_UPDATES | 修正済み (`93bd6a7`)。ソースごとの内容 hash、分析メタデータ、証跡、ソース追加と削除を検出し、revision hash を台帳の識別子に使用。矛盾 (版、地域、数値) と原因不明は `UPDATE_REVIEW_REQUIRED` で停止 | 散文の矛盾は検出しない。META_NONANALYTIC (guid) は記録のみ (判断事項 5) |
| `kiro_collect` が `run_dry` に未配線 | 修正済み (`27fe115`)。GITHUB_API ソースは `kiro_collect.collect_github` に委譲 (単一のコレクタ、AI-DLC の `GhApiClient` は未使用)、条件付き GET、ファイル、availability product | 実トランスポート、実ソースは未実施。再試行なし、予算は収集後に計上 |
| resume が 1 ページ目から再取得 | 部分的に修正 (`27fe115`)。取得済みページは実行状態から再生し、再リクエストしない | resume の記録は依然 `FROM_FIRST_PAGE` で、最初のページから再走査する (リクエストは再発行しない)。判断事項 20 |
| availability の製品配線 | 修正済み (`27fe115`)。`availability_products` の任意キーを分析入力、検証、統合に渡す | 製品名を決める根拠は合成フィクスチャのみ |

## 9. 前回報告書の主張監査 (FEAT-001)

3398 件は WP7.2-E 時点で、開始時は 3412 件でした。685 件と 105 ファイルは隔離統合ツリーのみの値です。2 つ目のスキップ (`test_preview_artifact.py:160`) も隔離ツリーのみです。第 6 節で環境とコミットを明示しました。

## 10. ミューテーション (Track H)

| ハーネス | 結果 |
|---|---|
| 旧 `kiro_mutation_check.py.txt` (19 件、無編集で再実行) | 17 件 KILLED、2 件 NOT_APPLIED、ベースライン PASSED。2 件 ("strict preview stop in dry run"、"binding check at preview time") は FEAT-002 の整理で変異対象の文が無くなったため適用できず、SURVIVED ではありません。19/19 の再達成とは書きません |
| 新 `kiro_mutation_check_r3.py.txt` (45 件) | 45 件 KILLED、SURVIVED 0、NOT_APPLIED 0、ベースライン PASSED |

新ハーネスは、既定 Gate 強制と preview 迂回防止、release_status 根拠、GitHub 配線、RSS/HTML 変更検出、provenance 紐付けと自己申告、Phase 1.1 の読み取り専用保護を対象にし、上記 2 件の後継変異を含みます。最初の実行で 3 件が SURVIVED でした。(a) I-1 の保護が git 履歴が無い環境の早期 return の後ろにあり実行されなかった (テストを分離して修正)、(b) 重複引用の検証変異に対応するテストを選んでいなかった (対象テストを追加)。どちらもテストの穴で、修正後に全件 KILLED です。結果は `feat006-mutation-r3-results.json`。

## 11. 保たれている状態

H-1 UNAPPROVED、WP8 NOT_APPROVED、Phase 1.1 正式受入 NO-GO、PR #18 Draft / Open、D18 と trust anchor と H6 は未承認。承認済みデータ 34 件は不変。`origin/main`、PR #19、Phase 1.1 ブランチには触れていません。

## 12. 内部評価

目標は 95 点以上ですが、独立レビュー r3、CI、ブラウザ受入、実ソースでの確認が未実施のため、自己採点で 95 点以上とは主張しません。未達項目は成功扱いにしていません。

## 13. 証跡

`docs/evidence/phase-2/wp7-2/` に `kiro_mutation_check_r3.py.txt`、`feat006-mutation-r3-results.json`、`feat006-isolated-integration-r3-evidence.json` を追加し、台帳に追記しました。FEAT-005 以前の証跡は無変更です。
