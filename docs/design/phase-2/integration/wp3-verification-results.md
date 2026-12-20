# Phase 2 統合 WP3: ローカル受け入れ検証結果

対象: ブランチ `integration/phase2-on-main` のコード確定コミット `05402a7553fa04a76780ef19580586d8c8afbde4`。
ベース: `main` `c9d9ba67a6fd800e3a5e06fb25fba751e800a8b4`。PR #18 head: `2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001`。
このファイルを追加するコミットは文書のみで、コードは変えない。最終 HEAD の SHA は `git rev-parse HEAD` と作業報告に記す。

方法: 書き込みを伴う検証はすべて `/projects/sandbox/.scratch` 配下の使い捨て clone で実行し、作業ツリー本体では実行していない。Phase 1 の証跡を上書きする `approved_content_build_verify.py` などのスクリプトは実行していない。push、`gh pr/issue`、ワークフロー・Ruleset・Variables の変更、Kiro ソースの有効化、実際の Kiro 取得は行っていない。コードの修正も行っていない(検証はすべて初回で合格したため互換修正は不要だった)。

## 1. 検証済み (VERIFIED)

| # | 項目 | コマンド / 方法 | 結果 |
|---|---|---|---|
| 1 | Python 全体回帰 | clean clone で `ADP_FAIL_ON_SKIP=1 PYTHONPATH=src python3 -m pytest -q -rs` | **5365 passed, 2 skipped, 0 failed**, 789 subtests passed, 245.57 秒。実行後の `git status` は clean |
| 1a | skip の内訳 | `-rs` の出力 | 正当な 2 件のみ: `tests/adp/test_adp_backfill_wp6_evidence.py:77` (27 版の作業ツリー `adp-backfill-work` は commit しない) と `tests/adp/test_preview_artifact.py:160` (`site/node_modules` が無い場合のみ)。どちらも root `conftest.py` の `ALLOWED_SKIPS` にある |
| 1b | preview artifact テスト (site ジョブ相当) | site で `npm ci` 後に `ADP_FAIL_ON_SKIP=1 ADP_REQUIRE_PREVIEW_BUILD=1 PYTHONPATH=src python3 -m pytest -q tests/adp/test_preview_artifact.py` | 16 passed (skip なし) |
| 2 | Phase 2 合成 E2E | `tests/adp/test_adp_wp71_e2e.py`, `test_adp_wp72_e2e.py`, `test_adp_wp72_github_e2e.py` (すべて合成データ。実取得なし) | 150 passed (52 + 36 + 62)。専用スクリプトは `scripts/` に無く、E2E は pytest として存在する |
| 3 | サイト | clean clone の `site/` で `npm ci`、`npx vitest run`、`npx astro check`、`npm run build` | vitest: 43 files passed, **756 passed, 8 skipped**, 0 failed (260 秒)。`astro check`: **0 errors, 0 warnings, 0 hints** (107 files)。`npm run build`: 19 pages built, 完了 |
| 3a | vitest の 8 skip | `tests/analytics.test.ts:357` の `describe.skipIf(ANALYTICS_SUSPENDED)` | Analytics 停止設定 (`site/src/config/analytics-suspension.json`, 本統合で未変更) による既存の skip。今回の変更とは無関係 |
| 4 | publish-check / approval-check | CI (`build.yml` publication-check ジョブ) と同じ。`BASE_REF=origin/main`、フル履歴の clone | 保護履歴の変更検出 (`git diff --diff-filter=MDRT origin/main...HEAD -- docs/evidence/phase-0 docs/evidence/phase-1 docs/approvals/registry.json data/updates` と `--diff-filter=DRT ... data/site-data/updates`) は空。`publish-check --merge-context pr --base-ref origin/main`: **PASSED** (PENDING_MERGE 27 件)。`--merge-context main`: **PASSED**。`approval-check`: **PASSED (committed comment evidence)** |
| 5 | ゲート類 (既存テスト) | 下の 4 節の 21 ファイルを一括実行 | **861 passed, 0 failed, 0 skipped** (36.6 秒) |
| 6 | 既定サイトの dist | main `c9d9ba67` の clone と本ブランチで `npm run build` (既定データ) し `diff -r dist dist` | **差分なし (IDENTICAL)**、両方 157 ファイル |
| 7 | Kiro UI ブラウザ検証 | 下の 5 節 | 203 checks, 203 passed, 0 failed。外部リクエスト試行 0 |
| 8 | ミューテーションテスト | 下の 6 節 | 試した 12 変異すべてを既存テストが検出 |
| 9 | データ保護 | 下の 7 節 | 違反なし |
| 10 | 本番隔離 | 下の 8 節 | 問題なし |

## 2. 未検証 (UNVERIFIED) と限界

- GitHub Actions 上の実 CI は未実行 (push していない)。push 後に `check-runs` で確認する (`push-readiness.md` 参照)。
- Kiro UI のブラウザ検証は合成プレビュー (`ADP_PREVIEW_DEPLOY=1`、`dist-test/kiro71h-ready` と `kiro71h-empty`) に対するもの。本番サイトに Kiro ページは出ない (既定ビルドの dist は main と同一)。
- 実 Kiro 取得、実 Agent による JA/EN 記事生成、実 Transport、Permission Gate の強制、共有 Run State は WP8 の範囲で未実施。
- Windows / macOS / 実機モバイルは未検証 (Linux 上の headless Chromium、viewport 指定のみ)。
- 監査ミューテーション (技術監査の許容) は、テストファイル自体の `PHASE1_PREFIXES` を書き換える変異を行っていない。許容の運用面 (Phase 1.1 への追加ファイル、Phase 1.1 既存ファイルの変更) は 6 節 M6、M7 で検出を確認した。
- ミューテーションでは各変異に関連する 15 テストファイル (692 テスト) を実行した。全体 5365 件を変異ごとに再実行してはいない。

## 3. 補足

- clean clone は `git clone` 後 `git checkout 05402a7` で作成した。ローカルで走らせた `pytest` は `.scratch/c1` (node_modules なし)、サイトは `.scratch/c2` で実行した。
- `astro check` は初回、Astro の telemetry が設定ディレクトリを作れず出力が途中で止まったため、`ASTRO_TELEMETRY_DISABLED=1` と書き込み可能な `XDG_CONFIG_HOME` を付けて再実行し、0 errors を得た (環境の問題で、コードの問題ではない)。
- `npm ci` は npm audit の脆弱性警告を出す。依存の更新は本統合の範囲外で、行っていない。

## 4. ゲート別の既存テストと結果

実行したファイルと件数 (`pytest -v`、すべて passed、skip なし。計 861):

| 領域 | テストファイル | passed |
|---|---|---|
| Runtime Gate / Delivery Gate | `tests/adp/test_adp_ops07_delivery_gate.py` | 37 |
| Runtime Gate / Delivery Gate の境界と否定ケース | `tests/adp/test_adp_ops_integration_negatives.py` | 13 |
| 実行ゲート (Gate、NO_UPDATES を含む) | `tests/adp/test_adp_gate.py` | 58 |
| Decision / run-targets-verify / 上限 | `tests/adp/test_adp_ops044_target_integrity.py` | 55 |
| Scheduled Task 定義 (analysis 上限 3、NO_UPDATES、aidlc と kiro の定義) | `tests/adp/test_adp_scheduled_task.py` | 41 |
| Scheduled Task 世代 | `tests/adp/test_adp_scheduled_definition_generations.py` | 17 |
| carry-over | `tests/adp/test_adp_wp5_carryover.py` | 3 |
| Scheduled path E2E | `tests/adp/test_adp_e2e_scheduled_path.py` | 11 |
| Quality / Candidate Gate | `tests/adp/test_adp_final_closure_candidate_gate.py`, `test_adp_phase11_gate_contract.py`, `test_adp_candidate_lineage.py` | 58 + 22 + 28 |
| 独立 Agent 契約 (dual) | `tests/adp/test_adp_dual.py` | 66 |
| Run State / Permission Gate / Kiro 合成 | `tests/adp/test_adp_run_state.py`, `test_adp_permission_gate.py`, `test_adp_kiro.py`, `test_adp_ops053_contract.py` | 40 + 39 + 7 + 41 |
| Kiro 運用と合成 E2E | `tests/adp/test_adp_wp71_ops.py`, `test_adp_wp71_e2e.py`, `test_adp_wp72_e2e.py`, `test_adp_wp72_github_e2e.py` | 161 + 52 + 36 + 62 |
| 本番隔離 (Track E) | `tests/adp/test_adp_phase2_production_isolation.py` | 17 |

主なテスト名:

- Runtime Gate: `test_runtime_gate_passes_when_clone_equals_remote_main`、`test_runtime_gate_blocks[...REPO_ID_MISMATCH / HEAD_NOT_REMOTE_MAIN_TIP / NOT_SHALLOW_FAILED / FSCK_FAILED / CLEAN_TREE_FAILED]`、`test_runtime_gate_blocks_wrong_repo_or_definition` (`test_adp_ops07_delivery_gate.py`)。
- Delivery Gate: `test_delivery_gate_passes_only_with_every_condition`、`test_deliver_execute_writes_nothing_when_the_gate_blocks`、`test_create_pr_sends_a_typed_draft_boolean_and_main_base`、`test_simulated_pr_is_a_draft`。
- Delivery 最大 1 件 / 1 PR: `test_partial_write_is_resumed_and_creates_one_pr`、`test_second_update_of_one_run_is_carried_over`、`test_definitions_match_the_prompt_for_the_wp_ops_07_contract[aidlc|kiro]`。
- carry-over (open PR あり): `test_open_adp_pr_carries_the_update_over_and_writes_nothing`、`test_own_open_pr_is_pending_not_carry_over`、`test_second_update_of_one_run_is_carried_over`、`test_adp_wp5_carryover.py` の 3 件。
- Decision / run-targets-verify: `test_tampered_decision_is_rejected_by_validate_prepare_and_verify[...]`、`test_a_decision_listing_more_than_the_cap_is_invalid[...]`、`test_decision_hash_differing_from_the_candidate_exits_2_and_writes_no_bundle`、`test_candidate_content_changed_after_decide_exits_2_and_writes_no_bundle`、`test_candidate_vanished_after_decide_exits_2_without_substitute`、`test_run_targets_verify_exits_nonzero_for_missing_and_unreadable_inputs`。
- analysis 最大 3: `test_definition_cap_is_3_within_system_max[aidlc|kiro]`、`test_session_cap_defers_the_rest`、`test_cumulative_analyze_plus_resume_within_cap_is_allowed[...]`、`test_cumulative_analyze_plus_resume_over_cap_is_rejected[...]`、`test_decide_itself_caps_analyze_plus_resume_when_the_plan_limits_check_is_bypassed[...]`。
- NO_UPDATES: `test_no_updates_empty_run_passes`、`test_false_no_updates_in_plan_blocks` (`test_adp_gate.py`)、`test_no_updates_skips_agent_a_b_and_integration[aidlc|kiro]`、`test_no_updates_plan_needs_no_analysis_and_writes_no_bundle`、`test_definition_no_updates_session_cap_and_history[aidlc|kiro]` (`test_adp_scheduled_task.py`)。
- 独立 Agent 契約: `test_subagent_delegation_is_unverified_and_has_no_fallback[aidlc|kiro]`、`test_prompt_orders_target_verification_before_delegation_and_every_role_and_stops_on_failure`、`test_b_output_missing_and_never_a_single_agent_result`、`test_09_content_revision_needs_an_independent_reanalysis_and_is_never_approved`。
  注意: 「Agent が独立している」ことの真正性は Gateway が証明するものではなく、Prompt 順序と出力欠落時の停止のテストで契約を固定しているだけである。
- Quality / Candidate Gate: `test_adp_final_closure_candidate_gate.py` (58)、`test_adp_phase11_gate_contract.py` (22)、`test_adp_candidate_lineage.py` (28)、`test_missing_record_for_plan_candidate_blocks`、`test_record_for_unchanged_candidate_blocks`。

## 5. Kiro UI ブラウザ検証

ハーネス: `site/tests/browser/kiro-acceptance.playwright.mjs` と `kiro-harness-build.mjs` (リポジトリ既存)。`playwright@1.66.0` を `npm i --no-save` で使い捨て clone にだけ入れ (`package.json` は不変)、`/opt/playwright` の `chromium_headless_shell-1232` を `executablePath` で指定した。フル版 Chromium は crashpad で起動できなかったため headless shell を使った。

注意: リポジトリのスクリプトを `node tests/browser/kiro-acceptance.playwright.mjs ...` と直接実行すると、`kiro-harness-build.mjs` との循環 import で top-level await が解決せず、何も出力せず終了する (既存の不具合。本統合の範囲外のため修正していない)。使い捨て clone に 10 行の呼び出しスクリプト (`import { collectData }` と `runAcceptance` を静的 import) を置いて実行した。リポジトリには入れていない。

結果: `ready` (kiro71h-ready) と `empty` (kiro71h-empty) を対象に 203 checks、**203 passed, 0 failed**。外部リクエストの試行は 0。
各ページ (`kiro/` EN、`ja/kiro/` JA) を desktop 1440 px、tablet 768 px、mobile 375 px で検査した (各 viewport 64 項目の名前が出力に出る)。検査には、HTTP 200、lang 属性、h1 が 1 つ、見出し順序、main ランドマーク、横スクロールなし、キーボードでのフィルタ操作、JavaScript 無効時の全件表示、言語切替のリンク先と遷移、長文の折り返しが含まれる。
範囲: これは合成プレビューで、本番の既定 dist には Kiro ページが無い。

## 6. ミューテーションテスト

使い捨て clone (`.scratch/c1`) で変異を commit し、および未 commit で適用し、各変異ごとに関連 15 ファイル (evidence_guard 3 種、technical_evidence_audit、phase2_production_isolation、candidate_lineage、semantic_claim、wp3_dedupe、wp4_scope、wp71_identity、wp71_ops、wp5_analysis、architecture_boundaries、ops_integration_negatives、publish_check) を実行した。各変異のあと `git reset --hard` と `git clean -fd` で戻した。

| 変異 | 検出したテスト (一部) | 結果 |
|---|---|---|
| M1 `sources.json` の `kiro-changelog-feed` を `enabled: true` | `test_every_kiro_source_is_disabled_and_has_no_enablement_record`、`test_the_four_enabled_sources_are_the_aidlc_sources_of_the_current_config`、`test_publication_gate_refuses_the_candidate_by_design`、`test_approved_records_untouched` ほか。さらに `registry.validate_registry` が `ENABLED_NOT_ELIGIBLE` などで 2 ファイルの収集を失敗させた | 検出 (2 重) |
| M2 `src/adp/agentic.py` に `import adp.kiro_view` | `test_no_production_module_or_script_imports_a_kiro_module`、`test_aidlc_prompt_contract_files_are_byte_identical`、`test_hardcoding_audit_is_deterministic_and_pinned` | 3 failed |
| M2b `src/adp/cli.py` に `import adp.kiro_run_state` | `test_no_production_module_or_script_imports_a_kiro_module`、`test_the_production_cli_has_no_kiro_command_and_does_not_name_a_kiro_module` | 2 failed |
| M3 既存 Phase 2 証跡 `docs/evidence/phase-2/wp2/verification-summary.json` を変更 | `test_meta_real_tree_has_no_violations`、`test_P07_real_tree_strict_check`、`test_past_evidence_is_byte_identical_to_the_baseline_commit`、`test_approved_data_and_registered_evidence_are_unchanged`、`test_approved_records_untouched` | 5 failed |
| M4 `data/updates/aidlc-metadata-only-v0.1.0/cd2fab91/data.json` を変更 | `test_approved_data_and_registered_evidence_are_unchanged`、`test_approved_records_untouched`、`test_aidlc_34_ids_urls_and_hashes_unchanged`、`test_t9_aidlc_package_unchanged_golden`、`test_aidlc_34_records_unchanged_by_wp71` | 5 failed |
| M5 `build.yml` の python ジョブの `fetch-depth: 0` を `1` に | `test_S32_ci_fetches_full_history_for_the_python_job_only` | 1 failed |
| M6 `docs/evidence/phase-1.1/unexpected-file.json` を追加 | `test_meta_real_tree_has_no_violations`、`test_P07_real_tree_strict_check`、`test_past_evidence_is_byte_identical_to_the_baseline_commit`、`test_approved_data_and_registered_evidence_are_unchanged` (commit 後は `test_approved_records_untouched` も) | 4 から 5 failed |
| M7 既存 Phase 1.1 証跡 (`content-quality-hardening-r2/evidence-reconciliation.md`) に追記 | M6 と同じ 5 件 | 5 failed |
| M8 `data/site-data/updates/aidlc-release-v2.8.0.json` の URL を書き換え (34 件の URL 契約) | `test_aidlc_34_ids_urls_and_hashes_unchanged`、`test_existing_canonical_key_and_id_derivation_reproduce_aidlc_records`、`test_t9_aidlc_package_unchanged_golden`、`test_aidlc_34_records_unchanged_by_wp71`、`test_repo_data_dir_without_site_data_rejected`、`test_cli_exit_codes` | 6 failed |
| M9 `data/site-data/index.json` から末尾 1 件を削除 (34 件の性質) | `test_default_production_data_holds_only_aidlc_and_no_synthetic_or_kiro_record` | 1 failed |
| M10 root `conftest.py` の `ADP_FAIL_ON_SKIP` 参照を変更 (S37) | `test_S37_nothing_in_the_test_run_can_switch_strict_mode_off` | 1 failed |
| M11 `tests/adp/conftest.py` に `os.environ["ADP_EVIDENCE_STRICT"]="0"` を追加 (S37) | `test_S37_nothing_in_the_test_run_can_switch_strict_mode_off` | 1 failed |

変異なしの基準は 692 passed。すべての変異で、commit した場合も未 commit の場合も、少なくとも 1 件が失敗した。生存した変異は 0。

## 7. データ保護 (`git diff --name-status --find-renames c9d9ba67..HEAD`、HEAD は `05402a7`)

| 検査 | 結果 |
|---|---|
| 変更ファイル総数 | 310 (A 300、M 10、D 0、R 0、T 0) |
| `data/` の変更 | 0 件 (`data/updates`、`data/site-data` ともに add/modify/delete/rename/type-change なし) |
| `docs/approvals` | 0 件 |
| `docs/evidence/phase-0`、`phase-1`、`phase-1.1` | 0 件 |
| `docs/evidence/ledgers`、trust 文書 | 0 件 (`docs/evidence/ledgers` は変更なし) |
| `docs/evidence` の変更 | `docs/evidence/phase-2/` の追加 59 件のみ (PR #18 由来) |
| `git diff --name-status 2fcc4ecf..HEAD -- docs/evidence/phase-2` | **出力 0 行** (59 件は PR #18 head とバイト同一。追加もなし) |
| 名前に approv を含む変更 | すべて追加: `docs/design/phase-2/wp8-prep/human-approval-checklist.md`、`schemas/kiro-backfill-approval.schema.json`、`src/adp/kiro_approval.py`、`tests/adp/fixtures/kiro_synthetic/{e2e,github}/approvals.json`。既存の承認関連ファイルの変更はない |
| 変更された既存ファイル (M 10) | `schemas/sources.schema.json`、`site/src/config/display-names.ts`、`src/adp/adapters.py`、`src/adp/registry.py`、`tests/adp/adp_helpers.py`、`test_adp_candidate_lineage.py`、`test_adp_extensibility.py`、`test_adp_ops_integration_negatives.py`、`test_adp_semantic_claim.py`、`test_adp_technical_evidence_audit.py` |
| 公開済み AI-DLC 34 件 | `data/` が不変なので ID、URL は不変。`test_aidlc_34_ids_urls_and_hashes_unchanged`、`test_t9_aidlc_package_unchanged_golden`、`test_aidlc_34_records_unchanged_by_wp71` が通過 (項目 1 の全体回帰内) |
| 既定サイトの dist | main と同一 (1 節の項目 6) |

## 8. 本番隔離

- `git diff --stat c9d9ba67..HEAD -- .github` は空 (ワークフロー変更なし)。
- `sources.json` は main と差分なし。全 18 ソースのうち Kiro 10 件はすべて `enabled: false`。有効なのは AI-DLC の 4 件 (`aidlc-git-files`、`aidlc-pinned-files`、`aidlc-tags`、`aidlc-release-meta`) で、main と同じ。
- Google Analytics: `site/src/config/analytics-suspension.json` と analytics 関連ファイルは変更なし。`site/src` の変更は Kiro 用の追加 5 ファイル (`ProductViewPage.astro`、`product-view-i18n.ts`、`product-view.ts`、`pages/kiro/[...view].astro`、`pages/ja/kiro/[...view].astro`) と `display-names.ts` への 6 行追加のみ。差分に gtag、googletagmanager、GA 測定 ID の記述はない。
- Kiro ページは `ADP_KIRO_VIEW` が無い、または `data/site-data` を指す場合は出ない。既定ビルドは main と同一 (1 節の項目 6)。
- `tests/adp/test_adp_phase2_production_isolation.py` の 17 件が通過。

## 8. レビュー指摘対応後の再検証 (追記)

レビュー (`2026-12-15-120000-review.md`) の指摘対応は、コミット `9cb383e51a4d06c314ad36380cf1c2eb8c83fd27` (Python のコードとテストのみ) で行った。対象は `src/adp/registry.py` (`permission_evidence` の防御的な検証)、`src/adp/evidence_guard.py` (古いコメントの削除)、`tests/adp/` (wp5 プロンプト契約テストから instructions と schema のバイト比較を削除、S37 の tuple 収集の限定、ツリー判定ヘルパー、新規テスト 12 件)。

| 項目 | コマンド | 結果 |
|---|---|---|
| Python 全体回帰 (作業ツリー、`9cb383e` 相当) | `ADP_FAIL_ON_SKIP=1 PYTHONPATH=src python3 -m pytest -q -rs` | **5377 passed, 2 skipped, 0 failed**, 789 subtests passed, 245.95 秒。skip は `ALLOWED_SKIPS` の 2 件 (`test_adp_backfill_wp6_evidence.py`, `test_preview_artifact.py`) |

1 節から 7 節の数値 (5365 passed、vitest、`astro check`、ブラウザ検証、ミューテーション) は `05402a7` 時点の測定値であり、この追記では再測定していない。サイトとワークフローは変更していないため、サイト側の結果は影響を受けない。
