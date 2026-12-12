# 最終報告 (Phase 2 夜間自律開発 WP2〜WP7 と XR-1)

> **更新 (XR-1 v1 レビュー後)**: 独立レビュー XR-1 v1 (対象 HEAD `026dca5`) の判定は **NEEDS_CHANGES** (Major 3 件、Minor 7 件、Critical なし)。指摘への修正を後続コミットで行ったが、**修正は独立レビューを受けていない**。再レビュー (XR-1 v2) は orchestrator が次に実施する。以下の本文は XR-1 v1 以前の記録で、変更箇所は個別に注記している。

対象ブランチ: `feat/phase2-kiro-information-pipeline`。合成フィクスチャのみを使用し、実ソースへのアクセス、push、デプロイは行っていない。

## 1. Executive Summary

| 項目 | 内容 |
| --- | --- |
| 総合判定 | **部分完了 (PARTIAL)**。WP2〜WP7 は合成データで実装・テスト済みだが、モジュール間を実行時につなぐ入口 (CLI、スケジューラ) は未実装で、実ソース・実モデル・ブラウザでの検証は未実施。全体の安全性を保証したとは報告しない |
| 完了 WP | WP2、WP3、WP4、WP5、WP6 (実装とテスト完了。WP7 は下の部分完了 WP に一度だけ記載する。いずれも人間・アーキテクトの承認は無し。各 WP にレビュー用エージェントのレビュー記録があり、最終判定は APPROVED) |
| 部分完了 WP | WP7 (実装とテストは完了。ブラウザ確認 NOT_EXECUTED、アクセシビリティ自動検査なし)。XR-1 (判定 NEEDS_CHANGES、修正は再レビュー待ち、未接続経路と未実施検証が残る) |
| BLOCKED WP | なし |
| 未着手 WP | WP8 は**実行していない**。準備ドラフト (承認なし、未実行) のみ `docs/design/phase-2/wp8-prep/` にある |
| 内部評価 | 実装品質は合成データの範囲で高い。ただし (a) 実行時接続なし、(b) PROCESS / PUBLISH / REDISTRIBUTE ゲートの `kiro_analysis` と `kiro_view` への配線は XR-1 v1 の指摘後に追加したが再レビュー前 (当初は未配線で、REDISTRIBUTE はどこからも呼ばれていなかった)、(c) 実データ形状は未検証、が残る |
| 最終 HEAD | XR-1 の文書コミット (`git log -1` で確認)。XR-1 修正コミットは `0985c3d`、その前の HEAD は `64a20e5` |
| Draft PR の状態 | PR #18 は open かつ draft。head はまだ `bb2325c` (新コミットは未 push)。push は orchestrator が後で行う |
| 本番影響 | 想定なし。`data/`、`docs/evidence/phase-0`、`docs/evidence/phase-1` は origin/main と差分なし。この実行で `.github` と `sources.json` は未変更。既定ビルドに Kiro ルートは出力されない。**新コミットの CI は未実行** |
| H-1 | **UNAPPROVED**。実ソース有効化は一切行っていない。`sources.json` の Kiro 10 件はすべて `enabled: false` (以前の版は 9 件と誤記していた) |

## 2. 定量評価

| 指標 | 値 |
| --- | --- |
| 開始時テスト | 1971 passed, 2 skipped, 789 subtests passed |
| 最終テスト (Python) | 2398 passed, 1 skipped, 789 subtests passed (XR-1 v1 の修正後は 2424 passed、下記参照) |
| 追加テスト数 | passed が +427。vitest は 403 passed (WP7 開始前の基準 381 から +22) |
| passed / failed / skipped | 2398 / 0 / 1 (skip は `tests/adp/test_adp_backfill_wp6_evidence.py:76`、入力束が未コミットのため)。開始時の skip 2 のうち 1 は `test_preview_artifact.py:155` で、`site/node_modules` が無いと skip される。今回の環境には存在するため実行された |
| Strict evidence guard | 177 passed (`ADP_EVIDENCE_STRICT=1`) |
| サイト | build 成功、`astro check` 0 errors / 0 warnings / 0 hints |
| ミューテーションテスト | 手作りミュータント 24 個。初回 22 個 kill、生き残り 2 個 (kiro_dedupe) にテストを追加して kill。最終 24/24。kill 率の限界: 24 個は手選びのガード反転で、ミューテーションスコアとは言えない。`kiro_view`、`kiro_division`、`kiro_pinning`、`kiro_html`、`kiro_run_state`、サイト側は未実施。追加後に再実行したのは 2 個のみ |
| CI 結果 | **未実行** (新コミットは未 push) |
| 変更ファイル数 | `bb2325c..HEAD` で XR-1 文書コミット前に 102 ファイル (11,045 行追加)。XR-1 文書とエビデンスで増加 |
| コミット数 | 開始から XR-1 修正までで 14、XR-1 文書コミットを加えて 15 |
| 実行時間 | 最初のコミット 14:20 から XR-1 文書まで約 2.5 時間 (コミット時刻からの推定、UTC) |
| クレジット使用量 | UNKNOWN (取得手段なし) |

## 3. Phase 1.1 との並行開発

| 項目 | 内容 |
| --- | --- |
| 開始時 Phase 1.1 HEAD | UNKNOWN。origin に Phase 1.1 ブランチも PR も確認できなかった。origin/main は `e2aea21` |
| 終了時 HEAD | origin/main は `e2aea21` のまま (read only の `git fetch` で再確認、全 6 ブランチの先頭は開始時記録と同一) |
| 検出した衝突 | なし (比較対象の Phase 1.1 作業が確認できないため、「衝突なし」ではなく「検出なし」) |
| 回避した衝突 | `gate.py`、`sources.json`、`scripts/`、`.github`、`packages` は未変更。新規モジュール中心で追加のみ |
| 未解決 | 台帳 `ledger.json` は追記のみだが、並行追記があれば textual conflict になる (和集合で解消) |
| 推奨統合順序 | (1) Phase 1.1 を先に main へ、(2) 本ブランチを main に更新して再テスト、(3) 台帳の衝突は和集合で解決 |
| 共有モジュールの変更 | `src/adp/registry.py` (+17 行)、`schemas/sources.schema.json` (+26 行)、`tests/adp/test_adp_extensibility.py` (+14 行、許可リスト)、`site/src/config/display-names.ts` (+6 行)、`docs/evidence/phase-2/ledger.json` (追記)。すべて追加的 |
| 最新 main との統合検証 | **最新 main (`e2aea21`) は HEAD の祖先で、main は動いていない**。そのため統合はファストフォワードになるが、「新しい main との統合を検証した」とは主張しない。Phase 1.1 の状況は UNKNOWN |

## 4. WP ごとの結果

独立レビューはエージェントによるレビュー記録 (リポジトリ外のタスクディレクトリ) であり、人間やアーキテクトの承認ではない。XR-1 で追加した修正にはレビューがない。

### WP2 Permission Gate とソースレジストリ
- 実装: 4 段階 (ACQUIRE、PROCESS、PUBLISH、REDISTRIBUTE) を独立に判定する `src/adp/permission_gate.py`。レジストリに追加的な証跡フィールド。
- 受入基準・検証: ゲートのテスト 39 件。ミュータント 8/8 kill。
- 独立レビュー: v1 で APPROVED。
- 残リスク: CONDITIONAL の条件がステージ別でなくソース単位、MANUAL ソースが ACQUIRE で拒否される (旧 `check_stage` と差)。
- 証跡: `docs/evidence/phase-2/wp2/`、設計 `docs/design/phase-2/wp2/`。
- 次の作業: PROCESS/PUBLISH の呼び出し位置の決定。

### WP3 アダプタ、正規化、重複排除
- 実装: RSS/Atom/HTML アダプタ、エントリキー、順位付き重複排除、人間レビューキュー。D1〜D22 が 22/22 通過。
- 検証: レビュー v1 は NEEDS_CHANGES (ゲート迂回など) を修正、v2 で APPROVED。XR-1 でミュータント 2 個の生き残りを発見しテスト追加。
- 残リスク: レコード ID が入力順に依存 (WP4 の整列で緩和)、衝突時の接尾辞、マークアップのみの編集が検出されない。
- 証跡: `docs/evidence/phase-2/wp3/`。
- 次の作業: 実データ形状での確認 (WP8)。

### WP4 ピン留め、マニフェスト、スコープ宣言
- 実装: 非 Git ソースのピン留め、分類 v2 インベントリ、PARTIAL_SCOPE_DECLARED とスコープ付きゲート (`gate.py` は未変更)。
- 検証: v1 NEEDS_CHANGES を修正し v2 で APPROVED。
- 残リスク: 日付のないレコードは免除できない (fail closed)、インベントリのスキーマファイルなし。
- 証跡: `docs/evidence/phase-2/wp4/`。
- 次の作業: インベントリのスキーマ化。

### WP5 共通分析基盤
- 実装: 12 軸、型付き文、証跡アンカー、データ駆動の Agent A/B (スタブ)、JA/EN ビュー、AI-DLC ハードコード監査。
- 検証: v1 NEEDS_CHANGES を修正し v2 で APPROVED。XR-1 で提供状況のカットを追加 (pre-GA、deprecated など) しテスト追加。
- 残リスク: 提供状況の判定はブロックリスト方式 (範囲限定の GA 主張など)。実モデルの出力は未検証。
- 証跡: `docs/evidence/phase-2/wp5/`。
- 次の作業: 許可リスト方式への移行検討。

### WP6 Backfill 実行機構と運用
- 実装: 実行状態、予算、チェックポイント、再開、403/429 停止、スクリプト監査、運用 Runbook。シミュレーション転送のみ受け付ける。
- 検証: v1 NEEDS_CHANGES を修正し v2 で APPROVED。XR-1 で `Retry-After` の例外を修正し回帰テスト追加、監査分類 (`approved_content_delta` を A から B) を修正。
- 残リスク: 修正前の状態ファイルで未分析のまま `seen` にあるキーは復元不能 (そのような状態の存在は不明)。WP6 の証跡ファイル r2 は 19/13 のままで、追記のみの規則により編集していない。
- 証跡: `docs/evidence/phase-2/wp6/`、`docs/ops/kiro-operations-runbook.md`。
- 次の作業: 実行入口の実装 (WP8)。

### WP7 Kiro UI と公開契約
- 実装: スコープ表示、カバレッジ、Fact/Insight 分離、JA/EN、空状態とエラー状態、`adp-kiro-view/v1`。ビューを渡したときだけ Kiro ルートを出力。
- 検証: v1 は APPROVED (Major あり、`c7bcdaa` で修正)、v2 で APPROVED。XR-1 で公開マーカーの大小文字・深さ、シンボリックリンクの検査を修正。
- 残リスク: ブラウザ確認 **NOT_EXECUTED**、アクセシビリティ自動検査なし、`example.invalid` ホスト配下の実文面は preview ビルドで通る、サイドバーリンクなし。
- 証跡: `docs/evidence/phase-2/wp7/`。
- 次の作業: ブラウザ確認 (WP8)。

### XR-1 v1 レビューと修正
- Major 1: REDISTRIBUTE がどこからも呼ばれていないのに、ビューが原文の引用を再掲していた。修正: `kiro_view.build_view` と `kiro_analysis.render` が REDISTRIBUTE の PERMITTED を要求する。満たさない場合は引用を隠すのではなく拒否する。
- Major 2: PROCESS / PUBLISH が分析とビューで強制されていなかった。修正: `build_input` (PROCESS)、`build_view` (PROCESS、PUBLISH、REDISTRIBUTE) に必須の `registry` 引数を追加。実 Kiro ソースは拒否される。
- Major 3: 宣言検証、`evaluate_scope`、`run_gate_scoped` の公開 `permit=` 引数でゲートを置換できた。修正: 引数を削除し、テスト専用のモジュール非公開フック `_TEST_PERMIT_HOOK` に置換。
- Minor: 巨大な `Retry-After` は fail closed に修正。Kiro レジストリ件数の誤記 (9 件は誤りで 10 件) を訂正。「Major なし」の記述と WP7 の二重記載を修正。Backfill 予算に下限・上限と日付順序の検査を追加。アダプタが任意の転送を受け付ける点は、実転送の承認方法が WP8 の判断事項のため修正せず `remaining-work.md` に記載。
- 新しいエビデンス: `docs/evidence/phase-2/wp9/xr1-v1-fixes-r2.json` と `.md` (既存のエビデンスは編集していない。`xr1-cross-cutting-verification.json` の「9 件」は追記のみの規則のため訂正できず、r2 で 10 件と記載)。
- テスト: 2424 passed, 1 skipped, 789 subtests passed。Strict guard 177 passed。サイトのファイルは変更していない。
- **状態**: これらの修正は独立レビューを受けていない。XR-1 v2 (orchestrator が実施) を待つ。

### WP8 (参考)
実行していない。準備ドラフトのみ (承認なし)。

### XR-1 横断レビュー
- 実施: ゲート配線の grep、レジストリ整合、Phase 0/1 と `data/` の差分なし確認、origin の再確認、全テスト、ミューテーション 24 個。
- 修正: 上記 WP3/5/6/7 の軽微指摘。
- 未接続・未実施: 当初は PROCESS/PUBLISH ゲートが `kiro_analysis` と `kiro_view` から呼ばれず、REDISTRIBUTE も未使用だった (XR-1 v1 の Major、修正済みだが再レビュー待ち)。実行時入口なし。実データ・実モデル・ブラウザ・CI 未検証。
- 独立レビュー: XR-1 v1 は NEEDS_CHANGES。XR-1 v1 後の修正には独立レビューが**まだ無い** (XR-1 v2 は orchestrator が次に実施)。人間・アーキテクトの承認も無い。
- 証跡: `docs/evidence/phase-2/wp9/`、`docs/design/phase-2/overnight/cross-cutting-review.md`。

## 5. 朝の人間判断事項

人間だけが決められる項目のみ。

1. **H-1**: 実ソース (kiro.dev など) へのアクセスと処理・公開の許可根拠を承認するか。現在は UNAPPROVED で、承認がない限り WP8 は始められない。
2. **WP8 の開始**: 準備ドラフトを承認し、パイロット実行を開始するか。
3. **WP2〜WP7 の承認**: エージェントのレビューとは別に、人間またはアーキテクトとして承認するか。
4. **ゲートの責任範囲**: PROCESS/PUBLISH/REDISTRIBUTE は分析入口とビュー生成に配線した (XR-1 v1 後)。引用の再掲を PUBLISH と REDISTRIBUTE のどちらで扱うかは許可モデルの判断で、人間の確認が必要。
5. **Phase 1.1 の有無と統合順序**: 手元に未 push の Phase 1.1 作業があるか。ある場合の merge 順序。
6. **日本語文面の確認**: 公開される日本語文言を誰がレビューするか。
7. **WP6 証跡 r2 の訂正方法**: 追記のみの規則のため、新しい証跡ファイルで訂正するか、現状の注記で足りるとするか。
