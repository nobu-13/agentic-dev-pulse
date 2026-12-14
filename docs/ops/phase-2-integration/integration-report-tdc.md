# Phase 2 隔離試験統合 (Targeted Defect Closure WP6、WP10)

状態: 試験結果。PR #18 には何も Push していない。統合の commit はローカルの detached worktree だけにあり、どのブランチにもない。

## 入力

| 項目 | 値 |
| --- | --- |
| Phase 1.1 側 | `phase1.1-regen` の `bc51855` (TDC WP1 から WP8 と独立コードレビューの修正を含む。最初の試験は `a0a7d08` で行い、修正後にこの commit でやり直した) |
| Phase 2 側 (固定、読み取りのみ) | PR #18 `2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001` (2026-12-14 20:54 JST に取得。前回確認の `cc7a64f` から 21 commit 進んでいた) |
| マージの衝突 | `tests/adp/test_adp_technical_evidence_audit.py` の 1 件。前回と同じく Phase 2 側を採用 |
| マージ直後の tree | `f64f21107f536789285af9658edaa2eb7a461761` |
| Patch | `phase2-integration-tdc.patch.txt` (sha256 `b9705f3e8701cee5bd72745c0cb3e49f13cbf1cba091be51220e3fe03ec206db`、12 ファイル) |
| Patch 適用後の tree | `ab06f4f683172f31aef6ca7713ae86eadfc05354` (別の worktree で再現し、同じ tree id になった) |

再現手順:

```
git worktree add --detach ../trial bc51855 && cd ../trial
git merge --no-commit --no-ff 2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001
git checkout --theirs tests/adp/test_adp_technical_evidence_audit.py && git add -A   # write-tree: f64f2110...
git apply <phase2-integration-tdc.patch.txt> && git add -A                          # write-tree: ab06f4f6...
```

## Patch の内容

前回の `phase2-integration-r3-r8-combined-r2.patch.txt` は `tests/adp/test_adp_semantic_claim.py` の 1 hunk だけが当たらなかった (TDC がこの関数を変更したため)。その 1 hunk を TDC 版の関数に移し、残りはそのまま適用した。TDC で追加した変更は次のとおり。

| ファイル | 変更 | 理由 |
| --- | --- | --- |
| `tests/adp/test_adp_semantic_claim.py` | r2 の `:(exclude)docs/evidence/phase-2` を TDC 版に移植 | 上記 |
| `tests/adp/test_h6_single_ledger_parser.py` (新規) | H6 案 A のテスト 5 件 | 4 節 |
| `tests/adp/test_adp_evidence_guard_strict.py` (S32) | build.yml の既知の追加に、TDC の変更 (base 検証器と一緒に `anchor_approval.py` をコピーする 4 行、evidence-integrity job の `pull-requests: read`、tree 検証器の `--live-anchor` と `GITHUB_TOKEN`) を加え、それぞれ 1 回だけ現れることを確認して元の形に戻す。固定 blob `4ba23f92...` は変えない | D-004 で CI を変更したため |
| `tests/adp/wp6_script_scan.py` | 直接の書き込みが option-only のパスだけのスクリプトも、兄弟スクリプトへの委譲を検査する | TDC の `--private-digests` (リポジトリ外への出力) が `phase1_1_crew_handoff` の委譲された `data/` 書き込みを隠していた。走査器の盲点で、件数は変わらない |
| `site/tests/browser/kiro-acceptance.playwright.mjs` (H8) | キーボードの最後の Enter が処理されるまで待つ (`page.waitForFunction` がない偽のページでは待たない。`tests/kiro-harness.test.ts` の偽ページで 2 件失敗したため) | 5 節 |

テストの削除はしていない。前回の r2 patch から引き継いだ再固定・範囲変更 (独立コードレビュー CR-8 の指摘で列挙): S37 は root の `conftest.py` を固定 blob に限って許す (以前は存在自体を禁止)、wp6 の期待件数 (スクリプト数 73、not_frozen 39 など。Phase 1.1 のスクリプト追加による)、`test_approved_records_untouched` から `docs/evidence/phase-2` を除外、wp6 走査器の FROZEN の判定。TDC で加えたのは上の表の変更だけで、wp6 走査器の変更は検査を広げる方向。GA4 の有効状態のビルド検査 8 件は停止中は skip され、再有効化までその経路は検査されない。

## 結果 (macOS、Python 3.12.14、Node 22.24.0)

| 確認 | 結果 |
| --- | --- |
| git apply | PASS (2 つの worktree で同じ tree) |
| Python 全テスト (`ADP_FAIL_ON_SKIP=1`) | 4,410 件中 4,404 passed、3 skipped、3 failed。失敗 3 件は大文字と小文字を区別しないファイルシステムでだけ起きる既知のもの (`test_N07` の `Phase-2`、`test_N19`、`replace_with_same_name_other_case`) |
| 上の 3 件を含む evidence guard と H6 のテスト (case-sensitive APFS、`--basetemp` をその上に置く) | 209 passed |
| npm ci | PASS |
| Vitest | 43 files、756 passed、8 skipped (GA4 有効状態の検査。停止中は意図的に skip) |
| Astro Check | 0 errors、0 warnings |
| Build | PASS |
| H1 から H7、Ledger v2、Source Registry、Revision Contract、Prompt Contract、Quality Gate、CI 設定、conftest.py、build.yml | 上記の Python と Vitest のテストに含まれ、すべて通った (既知の 3 件を除く) |
| H8 Chromium 160.0.8195.19 | 203/203 PASS、外部通信 0 (2 回とも) |
| H8 WebKit 27.2 | 179/203。失敗 24 件はすべて Tab でフィルターのボタンへ移動する検査 (Tab で到達、Enter、Space、フォーカス表示、All に戻す)。macOS の WebKit は既定で Tab がボタンに移らない。サイトの欠陥とは判断していないが、Linux の WebKit では未確認 |
| Linux | NOT_EXECUTED (Docker のデーモンが動いておらず、Linux 環境がない)。macOS の成功を Linux の成功として扱わない |
| Node 20 など他の版 | NOT_EXECUTED |

## 4. H6 案 A

- v2 の台帳パーサーは `adp.evidence_integrity.parse_ledger` の 1 つだけ。`evidence_guard` のコードは v2 を解析せず、`evidence_integrity` も import しない (案 B、案 C を使っていない)。
- `evidence_guard.P11_LEDGER_FILES` は `{P11_LEDGER, ANCHOR_PATH}` と完全に一致する 2 ファイルだけ。
- CI の `evidence-integrity` job は base branch の検証器とこの tree の検証器の両方を実行し、`python` job の pytest が evidence guard を実行する。
- 免除された 2 ファイルは `evidence_integrity` が必ず読む。v1 への格下げや不正な `main_commit` は拒否され、実リポジトリで `LEDGER_MISSING` も `ANCHOR_MISSING` も出ない。
- 既存 Evidence の改変・削除・改名の拒否は既存のテスト (Phase 1.1 の mutation テスト、evidence guard の N 系) が通っている。
- Phase 0/1 の完全凍結、Phase 1.1 台帳の追記型保護は `evidence_integrity` のテストで確認済み。

## 5. H8 のページ遷移競合 (前回 WebKit で観察されたもの)

並列ではなく単独 (1 プロセス、1 ブラウザ、直列) の実行で、Chromium と WebKit の両方で毎回再現した。`page.goto` が `/updates/?q=` へのナビゲーションに割り込まれて止まる。原因は検査スクリプト側のタイミングで、キーボード検査の最後の Enter の処理が終わる前に次の `page.goto` が始まり、遅れたキー入力が次のページのグローバル検索フォームを送信していた。TDC の L-004 の変更を戻した build でも同じく再現したので、L-004 によるものではない。Enter の後に、フィルターが All に戻ったことを待つ 1 行を加えると、2 回とも完走した。

## 6. 検証済みの HEAD

- Phase 2: `2fcc4ec` で検証した。この後に PR #18 が進んだ場合は、新しい HEAD で再試験が必要。
- Phase 1.1: `bc51855` で検証した (独立コードレビューの修正を含む commit。`scripts/phase1_1_crew_handoff.py`、`sources.json`、`provenance.json`、候補の revision の変更はこの commit に含まれる)。後続の `63faaca` はこの文書と patch ファイルだけを変更した。それ以降の commit も文書と記録だけで、統合に関わるコードは変わっていない (`git diff --stat bc51855 <最終 HEAD> -- src scripts tests site .github sources.json` で確認)。
