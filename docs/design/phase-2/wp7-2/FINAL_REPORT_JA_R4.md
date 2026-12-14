# WP7.2 最終報告 R4 (最終差分受入、合成データのみ)

状態ラベル: VERIFIED / NOT_EXECUTED / OPEN。この文書は承認ではなく、Architect の承認でもありません。H-1: UNAPPROVED。H6、D18、D-004、trust anchor: すべて UNAPPROVED。Phase 1.1 正式受入: NO-GO。WP8: NOT_APPROVED (着手しません)。PR #18: Draft / Open。WP7.2: 最終受入待ち。何も push していません (push は呼び出し元が行います)。

`FINAL_REPORT_JA.md`、`FINAL_REPORT_JA_R2.md`、`FINAL_REPORT_JA_R3.md` と既存 Evidence は変更していません。新しい Evidence は新規ファイルで、台帳 (`docs/evidence/phase-2/ledger.json`) へは追記のみです。新規 WP、新機能、大規模リファクタリングはありません。

## 1. HEAD の区別

| 項目 | 値 |
|---|---|
| 開始 HEAD | `23c21b835f16f78aad065da38b4961b782a25115` (origin と一致、作業ツリーはクリーン) |
| 最終コード HEAD | `3b15f0c46c77498b1c16bda240691aa41d8fa692` |
| 独立レビューの対象 HEAD | `3b15f0c46c77498b1c16bda240691aa41d8fa692` (レビュー v2、APPROVED)。v1 は `483f0947f622315482507c3784c0e21214a20f72` (NEEDS_CHANGES、Major 1 件) |
| 最終 docs HEAD | この文書を含むコミット。文書は自分のコミット ID を書けないため `git log -1` で確認すること |

最終コード HEAD より後のコミットは文書、Evidence、台帳のみです。

実装は Architect (オーケストレーター側) が行い、Coder サブエージェントは使っていません。独立レビューは別の Reviewer が行いました。この点は運用ルールからの逸脱として記録します。

## 2. 残存 3 件の修正結果

| # | 内容 | 結果 |
|---|---|---|
| 1 (Track A) | step 13 が Prompt 世代変更を検出できない | 修正済み。VERIFIED |
| 2 (Track B) | 製品名だけを主語とする Preview 文 (`Kiro IDE is in preview mode.`) が stable として通る | 修正済み。VERIFIED |
| 3 (Track C) | キーワードを含まない機能文が REVIEW になる回帰テストがない | テスト追加。VERIFIED |

### Track A: 原因と修正

原因: `_revision_state` が前回状態にも今回状態にも定数 `PROMPT_GENERATION` を入れており、観測 (observation) は世代を保存していなかった。そのため `classify_revision` の `PROMPT_CHANGED` は step 13 では発火しえなかった。

修正 (`src/adp/kiro_dryrun.py`):

- step 14 が解析ストアの index に `prompt_generation` を記録する (`r.store_index[rid]`)。観測スキーマとリビジョンハッシュは変えていないので、既存の `observed` と `seen` は互換のまま。
- step 13 は前回状態の世代を index から読む (`_stored_prompt_generation`)。欠落、空文字、文字列以外は番兵値 `UNRECORDED_PROMPT_GENERATION` に置き換える。番兵値は現在の世代と一致しないので `PROMPT_CHANGED` になり、独立再分析が必要になる (fail closed)。
- step 14 は、再分析されない既存レコードの保存済み解析が現在の世代と異なる、または世代が欠落している場合に `ANALYSIS_PROMPT_GENERATION_STALE` で停止する。古い解析 Artifact は再利用されない。
- 再分析記録 (reanalysis record) は既存の `PROMPT_CONTRACT_MISMATCH` で、旧世代の記録を拒否する。
- Gate 結果の束縛 (`bind_gate`) は既存の `PROMPT_GENERATION_MISMATCH` で、旧世代の束縛を step 15 で拒否する。
- Phase 1.1 の Prompt Contract、信頼アンカー、既存 AI-DLC 記事 34 件は変更していません (`data/` の差分 0)。

検証項目の対応 (`tests/adp/test_adp_wp72_delta.py`):

| 項目 | テスト |
|---|---|
| 同一 Record・同一世代 | `test_same_record_same_generation_is_reused_without_a_stop`、`test_identical_generation_and_claims_is_unchanged` |
| 世代のみ変更 | `test_only_the_prompt_generation_changed_is_prompt_changed_and_awaits_reanalysis`、`test_an_unchanged_record_with_a_changed_generation_is_not_reused` |
| 世代の欠落、不正 | `test_a_missing_or_invalid_stored_generation_is_not_reused` (6 値)、`test_a_content_update_with_a_missing_stored_generation_names_prompt_changed` |
| 旧世代 Artifact の再利用 | 上記と `test_the_analysis_index_records_the_prompt_generation` |
| 旧世代 Gate 結果の再利用 | `test_a_gate_result_bound_under_an_old_generation_is_refused_at_the_preview` |
| 旧世代の再分析記録の再利用 | `test_an_old_generation_reanalysis_record_and_gate_binding_are_not_reused` |
| Resume 中の世代変更 | `test_resume_after_a_refused_run_records_the_current_generation_only` |
| CONTENT_UPDATE と世代変更 | `test_a_content_update_under_a_new_generation_needs_reanalysis_and_names_prompt_changed` |

### Track B: 原因と修正

原因: `kiro_release._subject` は `Kiro IDE is in preview mode.` を `mode` (機能名詞) だけで feature と判定し、リリース全体の主語として扱わなかった。

修正 (`src/adp/kiro_release.py`): `_product_subject` を追加。文頭が `Kiro <この Record の製品>` で、その直後が be 動詞系 (`is/are/was/were/remains/stays/becomes`) と状態語 (`in`、`generally`、`beta`、`preview` など) の場合だけ、リリース全体の主語とする。

- 別製品 (`Kiro CLI is in preview mode.`)、別バージョン、製品名の後ろに名詞が続く文 (`Kiro IDE spec editor is ...`)、`Kiro IDE has beta support for hooks.` などの非 be 動詞文は、リリースの主語としない。
- 製品名だけの `Kiro is in preview.` は従来どおり主語不明で REVIEW。
- stable 文と矛盾する製品全体の Preview は BLOCK (`RELEASE_STATUS_CONTRADICTION`)。主語が不明な場合は REVIEW。製品名の一致だけでは状態を決めず、`Release status:` 文がなければ `RELEASE_STATUS_NOT_STATED` のまま。
- 機能単位の Preview (`The spec template editor is in public preview.`) は従来どおり stable を妨げない。

独立レビュー v1 の Major (述語が広すぎて機能文が BLOCK になる) は、述語を be 動詞と状態語に絞って修正し、非 be 動詞文のテストを追加しました (v2 で確認済み)。

### Track C

`test_feature_sentence_without_a_listed_keyword_with_stable_is_review_not_pass` (spec editor、Spec editing、agent hooks、Steering files)、`test_pipeline_routes_the_spec_editor_sentence_to_review_with_no_preview` を追加。根拠不足を PASS にする例外は追加していません。Preview は 0 件、Agent 実行は 0 件です。

## 3. 検証結果 (ローカル)

| 項目 | 結果 |
|---|---|
| Python 全回帰 (最終コード HEAD と台帳追記後、strict 証跡ガード含む) | 3732 passed、1 skipped (`test_adp_backfill_wp6_evidence.py:76`、想定どおり)、789 subtests。基準 3692 から +40 (新規 `tests/adp/test_adp_wp72_delta.py` の 40 件) |
| Site Vitest | 499 passed |
| Astro Check | 0 errors、0 warnings、0 hints |
| Build | 19 pages built |
| publish-check / approval-check | PASSED / PASSED |
| `approved_content_build_verify.py`、`final_publication_verify.py --check` | 実行して問題なし (オフライン)。前者は Phase 1 Evidence の `production-build-results.json` を書き換えるため、実行後に `git checkout` で戻し、変更 0 を確認した |
| Mutation | 95/95 KILLED (既存 84 + 追加 11)。`kiro_mutation_check_r5.py.txt` は r4 を無変更で読み込む。結果は `feat008-mutation-r5-results.json` |
| 隔離統合 (`cdfc918` を detached worktree へ merge、r2 patch は `git apply --check` 後に適用) | Python 4258 passed、1 skipped、789 subtests。Site 41 files 685 tests。Astro Check 0 errors。Build 19 pages。publish-check と approval-check PASSED。ガード 122 passed。Evidence は `feat008-isolated-integration-r6-evidence.json`。worktree は削除済み |
| Browser | 再実行なし (NOT_EXECUTED)。根拠: 今回の差分は `src/adp/kiro_dryrun.py`、`src/adp/kiro_release.py` とテストだけで、`site/`、`data/`、Preview データ、表示コードに触れていない。既存 461/461 (`feat007-browser-acceptance-r4.json`、`2c6a67a`) の対象入力は変わらない |

## 4. 受入条件との対応

| 条件 | 結果 |
|---|---|
| 既存 3692 Python テストの退行 | 0 (3732 passed = 3692 + 新規 40) |
| 既存 789 subtests の退行 | 0 |
| 既存 Site 499 の退行 | 0 |
| Prompt 世代不一致の未検出 (対象テスト範囲) | 0 |
| 旧世代 Artifact の不正再利用 | 0 (対象テスト範囲) |
| 根拠不足による不正 PASS | 0 (対象テスト範囲) |
| 明確な Availability 矛盾による PASS | 0 (対象テスト範囲) |
| 承認済み 34 件 | 変更 0 |
| Phase 0/1 Evidence | 変更 0 |
| 登録済み Evidence | 変更 0 (台帳は追記のみ) |
| 実情報源アクセス | 0 |
| 独立 Reviewer の Critical・Major | 0 (v2) |
| CI (Python、Site) | 未取得 (NOT_EXECUTED)。push は呼び出し元が行い、SHA ごとに確認する |

## 5. 独立レビュー

| 版 | 対象 | 結果 |
|---|---|---|
| v1 | `483f094` | NEEDS_CHANGES。Major 1 (製品名主語の述語が広すぎる)、Minor 3 |
| v2 | `3b15f0c` | APPROVED。Critical 0、Major 0、Minor 3 |

レビュー文書: `.agents/tasks/task-wp7-2-final-delta-acceptance/` (git 管理外、`.agents/` は ignore)。

v2 の Minor への対応:

1. `Kiro IDE is in the process of shipping beta hooks.` のような be 動詞文が、状態語 `in` に一致してリリース全体の主語となり、stable 文と併存すると BLOCK になる (偽 BLOCK)。fail closed で、不正 PASS にはならない。対応しない。未解決リスク R-1。
2. 世代を更新した後、変更のない Record には再分析の経路がなく、`ANALYSIS_PROMPT_GENERATION_STALE` で停止する。古い index (世代フィールドなし) も初回に同じ停止になる。許容する。運用: 世代を上げるときは解析ストアを退避して再分析する。これは人間判断 (項目 21) とする。
3. `prompt_generation` は index の項目で、保存ファイルのハッシュには含まれない。`content_sha256` と同じ信頼水準。許容する。index を改ざんできる主体は state 全体を改ざんできる。

## 6. 未解決リスク

- R-1: 上記 Minor 1 の偽 BLOCK。
- R-2: 世代更新後の運用経路が未定義 (Minor 2)。
- R-3: 世代は index に置かれ、保存ファイルのハッシュに束縛されない (Minor 3)。
- R-4: CI は未取得。macOS、Windows は NOT_EXECUTED。
- R-5: 独立性は `BLOCKED_NO_TRUST_ANCHOR` のまま。信頼アンカーが未承認のため、世代変更後の再分析は自動では完了せず、停止する。

## 7. 人間判断待ち

既存項目 (H-1、H6、D18、D-004、信頼アンカー、項目 18 から 20) は変わりません。追加:

- 項目 21: Prompt 世代を更新するときの運用 (解析ストアの退避と再分析、または停止の維持)。

## 8. 内部評価 (100 点満点)

| 観点 | 点 | 備考 |
|---|---|---|
| 残存 3 件の修正と検証 | 35/35 | 原因特定、修正、検証項目 8 件のテスト、Mutation 11 件 |
| 独立レビュー | 18/20 | v1 で Major 検出、修正、v2 APPROVED。Coder 不使用の逸脱を減点 |
| 全回帰と隔離統合 | 20/20 | 実測値のとおり |
| Evidence と台帳の整合 | 10/10 | 追記のみ、既存変更 0 |
| CI、Browser | 7/15 | CI 未取得、Browser は再利用根拠のみ |

合計 90/100。95 点には届いていません。CI 未取得と Browser 再実行なしを成功扱いしていません。

## 9. 停止

WP7.2 の最終受入待ちとして停止します。新しい WP は追加しません。main への Push、PR #19、正式 Merge、Deployment、実情報源取得、人間承認の代行はありません。
