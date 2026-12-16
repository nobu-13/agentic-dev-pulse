# 最終受け入れ検証 r8 (WP7 契約と統合の閉鎖、WP8 最終受け入れ)

追記専用 (design 配下は r4 の hash 索引に固定されているため evidence 配下に置く)。既存の `final-closure-report.md` は変更しない。証跡は `docs/evidence/phase-1.1/content-quality-hardening-r8/`。対象 HEAD は本ファイルを含むコミットの親 `dd1ff78` (テスト追加) とその後の r8 チェックポイント。PR #18 は変更していない。Push はしていない。

## 1. Prompt Contract v3 と v3-s の意味的差分 (WP7)

名前ではなく適用条件で区別する。両者は同じワイヤ識別子 `agentic-analysis-prompt/v3` を共有する。

| 観点 | `prompt-contract-v3` (LEGACY) | `prompt-contract-v3-s` (CURRENT) |
| --- | --- | --- |
| 指示文 | A から R | A から R に節 S を追記のみ (削除と編集なし) |
| 出力スキーマ | 旧 | `aws_impact_class` と `basis_i18n` を任意項目として追加 (旧出力は検証を通る) |
| 実行プロンプト | 旧 | 注記の差し替えのみ。手順は同一 |
| 公開契約 | `adp-publication-contract/1` | `adp-publication-contract/2` |
| 適用対象 | 承認済み 34 件 (承認 manifest `196c3197...`) と Phase 1.1 前の証跡 | 新規候補と修正候補の全て |

v4 へ名前だけ変えると、既存 v3 bundle が緩い経路に移る理由 (コードで確認済み):

- `adp.agentic` の strict 判定は `bundle["prompt_version"] == PROMPT_VERSION` の等値比較である (`src/adp/agentic.py` の 532, 676, 845, 868, 887, 965 行、`src/adp/dual.py` 362 行)。
- `adp.quality.is_strict_record` は `rules_prompt_version == STRICT_PROMPT` の等値比較である。
- よって識別子だけを v4 に上げると、保存済みの v3 stamp は strict 条件を満たさなくなり、`evidence.pinning`、`analysis.unknown_reason`、`analysis.aws_impact` と内容レビューが飛ばされる。
- bundle と integration の fingerprint (`bundle-gen-1`, `integration-gen-2`) にも識別子が入るため `CONTRACT_REGISTRY_STALE` になる。

迂回防止の確認 (`tests/adp/test_adp_prompt_contract_applicability.py`, 7 件):

1. v3 と v3-s は 3 ファイルの hash と公開契約が異なり、識別子は同じ。
2. v3-s の指示文は v3 の先頭一致 (追記のみ) で、スキーマ追加項目は required に入らない。
3. 両世代の stamp が現行値と等しいときだけ strict になる。
4. 識別子を v4 に置き換えると、v3 stamp の record は strict でなくなる (緩い経路の再現)。
5. 識別子を変えて世代登録を追加しないと `PROMPT_CONTRACT_STALE` になる。
6. Candidate Gate は現行値と一致しない stamp (v1, v2, v4, 欠落, 空, 混在) を新規候補として BLOCK する。現行値が変わった場合も同様に v3 を拒否する。
7. 固定 3 ファイルのどれを 1 byte 変えても `PROMPT_CONTRACT_STALE` になる。

v4 への移行は引き続き人間判断である。必要な一括変更は `prompt-contract-version.md` 節 2 のとおり。

## 2. Phase 2 (2b78fb6) との互換性 (隔離環境)

`/projects/sandbox/_p2_iso` (現 HEAD の clone、branch `trial-r8`、未 push)。2b78fb6 を merge (競合は従来と同じ `test_adp_technical_evidence_audit.py` 1 件を Phase 2 側で解決)、`phase2-patch-candidate-r3.json` の patch を適用。`_trial` と PR #18 は変更していない。

| 構成 | 結果 |
| --- | --- |
| merge + r3 patch (現 HEAD) | 3631 passed, 1 skipped, 4 failed |
| 上に r8 増分 patch | 3634 passed, 1 skipped, 1 failed |

r3 patch の後に Phase 1.1 側で増えたものによる 4 件の失敗:

- `test_S32_ci_fetches_full_history_for_the_python_job_only`: `.github/workflows/build.yml` の base ref 欠落時エラー追加 (f6ce96a)。Phase 2 の blob pin `428b72c3` が `4ba23f92` に変わる。
- 3 件の script 分類テスト: scripts が 62 から 68 に増加 (`phase1_1_official_build_pages`, `recovery_r7_*` 5 本)。

r8 増分 patch (`phase2-patch-r8-incremental.patch.txt`) は build.yml の pin 更新と、script 監査表と件数 (62 から 68) の更新。H1 から H8 は変更なし (H1 のガード規則テスト 6 件を含め通過)。

**未解決 1 件**: `test_every_script_is_classified_once_and_matches_the_static_scan`。`scripts/recovery_r7_candidates.py` は `r.write(out)` (メソッド呼び出し) で `--out` に書くが、Phase 2 の静的走査 (`wp6_script_scan.py`) は書き込み sink として認識しない (sinks 0)。そのため N 分類は「書き込み構成なし」テストに、D 分類は走査との一致テストに反する。解決は Phase 2 側の判断で、走査が `.write(` を認識するよう拡張するか、スクリプトを可視の `Path.write_text` に直す。テストは弱めていない。

H8 (Phase 2 ブラウザ受け入れ) は引き続き未実行 (下記 3)。

## 3. 最終受け入れ検証の結果

| 項目 | 結果 | 証跡 |
| --- | --- | --- |
| Python 全テスト | PASS: 2175 passed, 1 skipped | `pytest-head.txt` |
| Vitest 全テスト | PASS: 38 files, 562 tests | `vitest.txt` |
| Astro Check | PASS: 0 errors, 0 warnings, 0 hints | `astro-check.txt` |
| 本番相当 Build (`ADP_REQUIRE_PUBLISHED=1`, `ADP_SITE_DATA=../data/site-data`) | PASS: 83 pages | `build-official.txt` |
| 全記事ルート検証 | PASS: 承認 34 件 x JA/EN = 68 ページ、失敗 0、候補専用文言の混入 0 | `official-routes.json` |
| Evidence Integrity | origin/main PASS (0 violations)、f6ce96a PASS、6b22219 は `P11_BASE_MISMATCH` 1 件 (人間判断 D18、履歴書き換えなしでは解消不能。既知) | `evidence-integrity-bases.txt` |
| Script Safety | PASS: 16 件 | `safety-qg-mutation-ledger.txt` |
| Quality Gate E2E | PASS: 40 件 | 同上 |
| Mutation Test (Gate mutant) | PASS: 18 件 (全 mutant 検出) | 同上 |
| Ledger Mutation Test | PASS: 52 件 | 同上 |
| publish-check, approval-check | PASS | 本節の下 |
| Clean Checkout | 最終コミット後に実施 (結果は task state の FEAT-003 findings) | |
| Phase 2 試験統合 | 上記 2。失敗 1 件が未解決 | `phase2-trial-*.txt` |
| ブラウザ検証 | **未実施 (NOT_RUN)**。headless Chrome は sandbox 内で起動直後にクラッシュ (`chrome_crashpad_handler: --database is required`, core dump)。`--no-sandbox`、`--headless`、`--disable-crash-reporter` も試行。ページ分割では解消しない起動不能のため全ページ未検証 | |
| GA4 実タグ検証 | **未実施 (未解決リスク)**。実 Property と実ネットワーク配信が必要で、GA 設定変更も禁止。実装側の単体テスト (Vitest) のみ通過 | |
| 独立セキュリティレビュー | 未実施 (従来どおり) | |

publish-check と approval-check はコマンド出力が 1 行のため、結果のみここに記す: `publish-check PASSED`、`approval-check PASSED (committed comment evidence)`。

## 4. 残るリスク

- push CI の `P11_BASE_MISMATCH` (D18)、Ledger 信頼基点の承認、PR #18 側の Phase 2 pin 更新とスクリプト走査の扱いは人間判断。
- ブラウザ表示と GA4 の実動作は未確認。
