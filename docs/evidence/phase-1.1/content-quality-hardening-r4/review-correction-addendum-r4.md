# レビュー指摘への訂正と追補 (r4)

対象: `.agents/tasks/task-phase1-1-final-closure/2026-12-13-065500-review.md` の 7 件。登録済みの Evidence と Human Review Package r3 は変更していない。この追補は新しいファイルである。ラベルは **VERIFIED** (この作業で実行した)、**NOT_EXECUTED** (実行していない)、**人の判断** (決めていない)。

## 1. 対応の一覧

| # | 指摘 | 対応 | 状態 |
| --- | --- | --- | --- |
| 1 | `__pycache__` の抜け道 | `src/adp/evidence_integrity.py` の免除を、git が追跡せず無視もしているディレクトリだけに狭めた。追跡されているファイルと、無視されていない `__pycache__` は他のファイルと同じ検査を受ける。git が使えない場合も検査する。負のテスト 3 件 (`tests/test_evidence_integrity.py`)。 | VERIFIED |
| 2 | 登録済み `artifact-hashes.json` の書き換え | 報告の帰属を訂正した (3 節)。受け入れか戻すかは人の判断 (D18 の訂正)。 | 訂正済み、判断は未了 |
| 3 | 監査表の古い記述 | `script-safety-audit.md` の行 2 を現状に合わせた。 | VERIFIED |
| 4 | 既定の `check` が MISMATCH | 既定の対象を現行の索引 `artifact-hashes-r4.json` にした。設計文書を訂正したので r3 は一致しなくなり、r4 に置き換えた。 | VERIFIED |
| 5 | npm ビルド中の差し替え | ビルド後にもう一度ディレクトリの同一性を確認し、変わっていたら終了コード 2 で「ok」と表示しない。`open_dir` の `OSError` も終了コード 2 にした。負のテスト `test_swap_during_npm_build_is_detected_and_not_reported_as_ok`。fd 相対の作業ディレクトリ (`npm` が相対パスで書く) は採用しなかった。ビルド中の差し替えは検出するが防げない。権限のあるローカルの攻撃者は想定外とし、残余リスクとして残す。 | VERIFIED、残余リスクあり |
| 6 | 検証器とワークフローの迂回 | コードでは閉じない。下の 4 節の人の判断が済むまで、「保護されている」と主張しない。 | 人の判断 |
| 7 | ベース参照がないときの通知 | `.github/workflows/build.yml` で、ベース参照そのものがない場合はエラーで失敗し、参照はあるが検証器がない場合だけ bootstrap の通知を出すようにした。 | 変更済み、GitHub Actions は NOT_EXECUTED |

## 2. 検証器の抜け道について

レビューが再現した手順 (`docs/evidence/phase-1.1/.../__pycache__/x.pyc` を強制追加) は、`test_tracked_pycache_cannot_bypass_the_ledger` で `UNLISTED_PHASE11_FILE` になる。Phase 0 と Phase 1 は、これまでもベース参照との diff が捕まえていた。

## 3. 登録済み `artifact-hashes.json` の訂正 (指摘 2)

- 変更したコミット: `4742e3f` (この最終クロージャの WP1)。FEAT-002 ではない。
- 変更前の blob: `e53701c6d272ce2da132bcb13049af677c2ec75a` (`6b22219`、260 ファイル)。
- 変更後の blob: `a213ec9b383ec62253792c9a7fad2e9c87f4dd96` (`4742e3f`、263 ファイル。設計文書 3 件が加わった)。台帳の登録 (`source_commit` = `4742e3f`) がこの blob を固定した。
- 影響: 内容は索引が増えただけ。他の登録済みファイルと Phase 0/1 は変わっていない (`git diff 6b22219..HEAD --diff-filter=MDRT` はこの 1 件だけ)。検証器はこの変更を検出できない。検出できるのは `6b22219` との diff だけである。
- 誤りのある文: `content-quality-hardening-r2/evidence-reconciliation.md` (登録済みなので変更しない) と Human Review Package r3 の D18 の「根拠」にある「FEAT-002 が登録前にその場で再生成した」。設計文書側 (`evidence-integrity.md` 4 節、`final-report-corrections.md` の C13) は訂正した。

### D18 (訂正版、人の判断)

- 選択肢 A: blob `a213ec9` を受け入れる。台帳はそのままで、以後はスクリプトが上書きを拒否する。
- 選択肢 B: `e53701c` に戻す。台帳の `registration` が変わるので、アンカーの承認前に台帳を作り直す必要がある。Evidence の書き換えにあたるので、人が決める。
- 推奨: A (内容は索引の追加だけで、現行の索引 r4 が全体を覆う)。これは推奨であり、この作業はどちらも実行していない。

## 4. 保護の主張に必要な人の判断 (指摘 6、リポジトリ設定は変更していない)

次の 3 点が済むまでは、Phase 1.1 の Evidence が「保護されている」とは言えない。

1. 信頼アンカー (`docs/evidence/ledgers/trust-anchor.json`) の人による承認。
2. `evidence-integrity` ジョブを必須のステータスチェックにする。
3. `.github/workflows/`、`scripts/evidence_*`、`src/adp/evidence_integrity.py`、`docs/evidence/ledgers/` に CODEOWNERS または Ruleset でコードオーナーのレビューを必須にする。

どれも適用していない。

## 5. 実行した確認

pytest 全体、`evidence_integrity_check.py --base-ref origin/main`、`phase1_1_review_build` の安全テストをこの作業で実行した。GitHub Actions、独立 Security Review、4 回の再監査セッションは NOT_EXECUTED のまま。
