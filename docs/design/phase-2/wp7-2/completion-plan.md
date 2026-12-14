# WP7.2 完了・受入計画 (Track A から I)

状態ラベル: VERIFIED / NOT_EXECUTED / OPEN。H-1 は UNAPPROVED、WP8 は NOT_APPROVED、Phase 1.1 正式受入は NO-GO、PR #18 は Draft / Open のままです。この文書は計画と結果の索引であり、承認ではありません。合成データのみ。

## 1. 目的と範囲

前回の WP7.2 最終報告 (`FINAL_REPORT_JA.md`) 後に残った未達事項を、コードとテストで修正し、証跡を追記し、報告書を最新状態に合わせます。既存文書で代替できるものは重複作成せず、下表のとおり既存文書を参照します。

## 2. トラックと成果物

| Track | 内容 | 担当 Feature | コミット | 成果物 (docs/design/phase-2/wp7-2/) |
|---|---|---|---|---|
| A | ベースライン再測定、報告書の主張監査 | FEAT-001 | 変更なし (cc7a64f で測定) | `baseline-verification.md` (既存)。主張監査は FINAL_REPORT_JA_R2.md 第 9 節に反映 |
| B | 既定の Quality Gate 強制、preview 迂回防止、release_status の根拠紐付け | FEAT-002 | ed1676c | `default-gate-enforcement-report.md`, `release-status-verification.md` |
| C | GitHub 収集を `run_dry` へ配線、resume の再取得防止、availability product | FEAT-003 | 27fe115 | `github-e2e-report.md` |
| D | RSS/HTML 変更検出 (複数ソース)、REVIEW 停止 | FEAT-004 | 93bd6a7 | `update-detection-report.md` |
| E | 再分析の自己申告フラグ廃止、hash 紐付けレコード | FEAT-004 | 93bd6a7 | `revision-provenance-hardening.md` |
| F, G | Phase 1.1 (`cdfc918`) との隔離統合 r2 再試験 | FEAT-005 | 4503215 | `isolated-integration-r2-report.md` (第 9 節に FEAT-006 の追記) |
| H | 19 件のミューテーション維持と追加ミューテーション | FEAT-006 | 下記 | `docs/evidence/phase-2/wp7-2/kiro_mutation_check_r3.py.txt`, `feat006-mutation-r3-results.json` |
| I | 最終報告 R2、独立レビュー r3 の枠 | FEAT-006 | 下記 | `FINAL_REPORT_JA_R2.md`, `independent-review-r3.md` |

## 3. 実行順序と依存

FEAT-001 (測定) → FEAT-002 (gate) → FEAT-003 (GitHub 配線、FEAT-002 の `_enforce_gate` 上) → FEAT-004 (更新検出と provenance) → FEAT-005 (隔離統合) → FEAT-006 (I-1 修正、再統合、ミューテーション、報告)。各 Feature は 1 つずつ実施し、検証してからコミットしました。

## 4. 検証手順

1. `python3 -m pytest -q -p no:cacheprovider` (リポジトリ全体)。
2. `python3 -m pytest tests/adp/test_adp_evidence_guard_strict.py` (証跡追記後)。
3. サイト: `cd site && npm ci && npm test` と `npx astro check` (この変更ではサイト未変更。Phase 2 単体は 499 件、統合ツリーは 685 件)。
4. ミューテーション: 旧ハーネス (`kiro_mutation_check.py.txt`) と新ハーネス (`kiro_mutation_check_r3.py.txt`) を各々実行し、`--json` の出力先はリポジトリ外。
5. 隔離統合: リポジトリ外の detached worktree で `cdfc918` をマージし、`git apply --check` が通る場合のみ r2 パッチを適用。終了後に worktree を削除。

## 5. 受入基準と現状

| 基準 | 状態 |
|---|---|
| 既存テストを削除、スキップ、弱体化しない | 達成 (変更したテストは変更前後を各報告書に記載。I-1 のテストは保護範囲を維持して置換) |
| 新旧ミューテーションが全て検出される | 新ハーネス 45 件全て KILLED。旧ハーネスは 19 件中 17 件 KILLED、2 件は対象コードが FEAT-002 で消えたため NOT_APPLIED (SURVIVED ではない)。後継の 2 件を新ハーネスに追加し KILLED。19/19 の再達成とは書かない |
| 過去 Evidence を上書きしない | 達成 (新規ファイル追加と台帳の追記のみ) |
| CI | 最終コミットでは未確認 (NOT_EXECUTED) |
| 独立レビュー r3 | 未実施 (`independent-review-r3.md` は枠のみ) |
| 人の承認 | 代行しない。H-1 UNAPPROVED、WP8 NOT_APPROVED、Phase 1.1 NO-GO、PR #18 Draft / Open |

## 6. 残る作業 (人または後続ステップ)

独立レビュー r3、CI、ブラウザ受入 (H8)、人間判断事項 (FINAL_REPORT_JA_R2.md 第 7 節)、Phase 1.1 への再統合 (`reintegration-runbook.md`)。
