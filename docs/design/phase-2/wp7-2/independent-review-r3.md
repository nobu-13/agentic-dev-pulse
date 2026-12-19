# WP7.2 独立レビュー r3 (結果: APPROVED v1)

状態: レビュー実施済み。判定は APPROVED (Critical 0 件、Major 0 件、Minor 7 件)。ただしこれはコードレビューの判定であり、人の承認でも Architect の承認でもありません。H-1 は UNAPPROVED、WP8 は NOT_APPROVED、Phase 1.1 は NO-GO、PR #18 は Draft のままです。

| 項目 | 内容 |
|---|---|
| レビュー対象 | `git diff cc7a64f..HEAD` (`feat/phase2-kiro-information-pipeline`、6 コミット、50 ファイル)。レビュー時の HEAD は `60cf529` |
| レビュー種別 | 新規レビュー。XR-3 v2 の APPROVED は再利用していない |
| 判定 | APPROVED (v1) |
| 原文 | `.agents/tasks/task-wp7-2-completion-acceptance/2026-12-14-003416-review.md` (gitignore 配下) |
| レビューの範囲と限界 | 全 Python テストを HEAD で再実行し 3586 passed、1 skipped、789 subtests (ブリーフィングと一致)。**r3 のミューテーションハーネス (45 件) はレビュー者が再実行していない**。最終コミットの CI は未確認 |

## 要旨 (レビューの記述)

`run_dry` は PASS 以外の Gate 判定をすべて拒否し、1 回の preview 書き込みの直前に Gate の紐付けを再確認する。`release_status` は原文の `Release status:` の文だけから決まる。GitHub ソースは `run_dry` 内で `kiro_collect` を通る。更新検出はソースのコピーごとに hash を取る。自己申告の `independent_reanalysis` は無視され、hash 紐付けのレコードに置き換わったため、独立性は未証明のままである。Critical と Major はなく、Minor は主にドキュメントで開示済み。

注視点: (1) PASS の Gate で更新が 0 件でも、変更のない項目の preview が書かれる (confirmed、Minor)。(2) GitHub のリクエスト予算が、リクエスト後に確認される (possible、Minor)。(3) 再分析レコードが `run_dry` に配線されておらず、成果物も任意である (confirmed、Minor)。

## 全体の見方

- Gate 強制は単一の仕組み。`_enforce_gate` が PASS 以外で step 11 で停止し、`_authorize_preview` は `_write_preview` 内でディスク上の Gate ファイル、manifest、Gate 結果を再読込する。`_Run.write` は認可された書き込み以外の `preview/` パスを拒否する。`strict_preview=False` は例外になり、CLI フラグは何もしない。他の preview 書き込み経路は見つからなかった。
- `release_status` は明示の文に従い、無ければ `unknown` で Gate は REVIEW になる。根拠は原文位置と文 hash で保存され、`verify_basis` が検証する。ソース間の矛盾は免除不可の BLOCK になる。実ソースの多くはこの形式で書かれていないため、既定の strict 実行は多くの場合拒否される (判断事項 18)。
- GitHub 収集は `collect_github` を再利用し、状態から再生するため、再開時に保存済みページを再リクエストしない。更新検出はソースごとの正規化 hash を比較し、RSS または HTML だけの変更でも再分析される。
- 再分析の来歴は限界を正直に示している。boolean は無視され、`awaiting_independent_reanalysis` はこのモジュールが解除せず、検証済みレコードは `HASH_BOUND_INDEPENDENCE_UNPROVEN` になる。レビュー者は自己申告の文字列で trust anchor は無い。

## Minor 指摘 (原文 7 件) と対応

| # | 指摘 (確度) | 対応 | 内容 |
|---|---|---|---|
| 1 | NO_UPDATES での空の Gate (confirmed)。更新ファイルが 0 件でも Gate は PASS (3 checks)、変更のない項目の preview が書かれる。変更のない項目も Gate にかけるか、PASS は今回分析した記録だけを対象とすると明記する | 修正しない。既知の制限として記録 | 変更のない項目も Gate にかけると Gate の入力と step 11 の更新ファイル構造が変わり、小さく安全な修正ではない。レビュー自身も、内容が変わった記録は revision hash が変わって再 Gate され、残る差は内容が変わらず権限やスコープだけが変わった記録で、これは step 15 が扱うと述べている。FINAL_REPORT_JA_R2.md に「Gate の PASS は今回分析した記録のみを対象とする」と明記 |
| 2 | リクエスト予算が事後に確認される (possible)。`_github_acquire` は `collect_github` の返却後に `left` と比較する。アダプタ自身の上限が `left` を超えないことの確認、または `left` を厳密な上限として渡すこと | 修正しない。既知の制限として記録 | 収集アダプタへ上限を渡す変更は `kiro_collect` の公開インタフェースに及ぶ。既存の判断事項 20 (予算は収集後に計上) と同一で、WP8 の前に人が決める。テストが `SCOPE_LIMITED` と `REQUEST_LIMIT_SESSION` のどちらかを許容している点も記録 |
| 3 | 再分析レコードがパイプラインから使われていない (confirmed)。`classify_revision` と `verify_reanalysis_record` の呼び出し元が `src/` に無い | 修正しない。既知の制限として記録 | 配線は新機能であり本タスクの範囲外。ドキュメントに「`run_dry` からは呼ばれない、契約と検証のみ」と明記 |
| 4 | 再分析の成果物が任意 (confirmed)。`artifact` が None なら成果物 hash は検証されず、`ARTIFACT_NOT_DISTINCT` は 2 つの revision hash との比較のみ。`record_sha256` は鍵なしの自己 hash | 修正しない。既知の制限として記録 | 出力は hash 紐付けのみと表示済みで、ドキュメントの論点。成果物を必須にすると既存の呼び出しとテストの契約が変わる。「任意の 64 桁 hex は成果物が無ければ通る、自己 hash は改ざん防止ではない」と明記 |
| 5 | 前の状態の record id を確認していない (likely) | **修正済み** | `verify_reanalysis_record` で `previous["record_id"]` と `current["record_id"]` を比較し、不一致なら `PREVIOUS_RECORD_ID_MISMATCH` を返す (`src/adp/kiro_revision_compat.py`)。revision hash は状態全体を含むため、他レコードの previous を正しい hash で束ねたレコードは従来すり抜けた。テスト `test_a_previous_state_of_another_record_id_is_rejected_even_when_hash_bound` を追加し、修正を戻すと失敗することを確認した |
| 6 | フィクスチャの自己矛盾 (confirmed)。e2e の本文が「The feature is in public preview」で終わり、同時に「Release status: stable.」を含む。`release_status` と availability の主張を比較する処理は無い | 修正しない。既知の制限として記録 | フィクスチャ本文の変更は e2e の期待値と引用位置に波及し、テストの変更を伴う。散文の矛盾は検出しないことは既に判断事項 20 の制限に含まれる。Gate の PASS を availability の整合の証拠として読まないことを明記 |
| 7 | 実ソースの多くは REVIEW で終わる (disclosed) | 修正しない。開示済み | 判断事項 18 は未決のまま。3586 件のテストの PASS は実ソースの証拠ではない |

## 修正に伴う確認

修正は #5 の 1 件だけです。ミューテーションハーネスと全テストの結果は `FINAL_REPORT_JA_R2.md` 第 5.1 節とタスクの findings に記録しました。

## 範囲外の事項

- この判定は r3 ミューテーションハーネスの再実行を含みません。
- 最終コミットの CI は未確認です。
- レビュー者は trust anchor を持たず、独立性の証明にはなりません。
