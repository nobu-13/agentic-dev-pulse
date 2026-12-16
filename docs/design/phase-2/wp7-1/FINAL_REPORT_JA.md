# WP7.1 Integration & Hardening 最終報告

対象ブランチ: `feat/phase2-kiro-information-pipeline`。Draft PR は #18。データはすべて合成 (SYNTHETIC) である。この期間に、実ソースへのアクセス、実モデル、実 Backfill、情報源の有効化、Scheduled Task の登録、公開、デプロイ、main への push、Merge、WP8 は一切行っていない。H-1 は **UNAPPROVED** のままである。

## 1. 総括

| 項目 | 内容 |
| --- | --- |
| 開始 HEAD | `86fb45d501a1094baf903e2a5228a2d7bc921d7c` (Remote と同一。CI success) |
| 検証済みコード HEAD | `6ac5255b28cc9ffa21437dff5a7eebda021e5311` |
| 終了 HEAD | `6ac5255` の後の文書・証跡コミット (コード変更なし)。値と CI 結果は PR #18 のコメントに記録する |
| 総合判定 | WP7.1-A〜G と XR-2 を合成データの範囲で完了。受入条件 (セクション 11) をすべて満たした (下表)。ただし内部判定であり、Architect の承認ではない |
| Draft PR #18 | Draft のまま、Merge していない |
| 本番影響 | なし。`data/`、`sources.json`、Phase 0/1 証跡、`.github/`、`scripts/`、`packages/` に差分はない。既定ビルドに Kiro ルートは出ない |

## 2. 実装内容と修正前後の比較

| Track | 修正前 | 修正後 | 詳細 |
| --- | --- | --- | --- |
| A Record ID | ID が入力順と衝突相手の有無に依存し、衝突時は接尾辞を付けていた | ID は正規化したアンカーキーのダイジェストで決まる。衝突は序数でなくダイジェストで区別する。永続 Identity Map (`kiro_identity.py`) で、確定した同一 Record の ID を GUID や URL が変わっても維持する。曖昧な一致は PROVISIONAL のままにし、自動確定しない | `identity-stability-report.md` |
| B Permission / Transport | Adapter が任意の callable を Transport として受け付けた。`simulated=True` の自己申告で足りた。テストフックはモジュールのグローバル変数だった | `kiro_transport.synthetic_transport` が発行したものだけを受け付ける。発行表、予約ホスト、ネットワークモジュール不使用で確認する。ACQUIRE の判定と対象 URL を Plan に束縛し、レジストリの差し替え・変更や対象の変更を拒否する。テストフックは pytest 実行中だけ使える context manager にした | `permission-boundary-report.md` |
| C 分析品質 | GA と Preview の判定がブロックリストだった。範囲限定の GA や "Atlanta, GA" を GA と誤判定した | 肯定表現の許可リスト方式にした。製品全体の GA とするのは、限定語のない主張だけである。文をまたぐ否定、将来の予定、ライフサイクル語、引用中の GA も扱う。根拠が不足すれば UNKNOWN にする。解釈 (Interpretation) と知見 (Insight) では提供状況を断定できない | `analysis-quality-report.md` |
| D 運用 | Retry-After の不正値を「制約なし」と扱っていた。Backfill の予算承認は自己申告だった。seen と analysed の不整合を検出できなかった | 不正値はすべて承認不可 (far-future) にした。承認記録を予算ダイジェスト、ゲート、証跡参照、承認者の分離に束縛した。不整合の検出と、追記だけの安全な復旧を加えた。Inventory Schema を追加した。`kiro.json` を監査し、登録はしていない | `docs/ops/kiro-operations-runbook.md` |
| E E2E | 実行時に接続する入口がなかった | `kiro_dryrun.run_dry` が 17 工程を接続する。合成 Fixture 専用で、出力は一時ディレクトリだけ、公開経路はない | `synthetic-e2e-report.md` |
| F UI / ブラウザ | ブラウザ検証は NOT_EXECUTED だった | 欠陥 6 件を修正し、ビルド済み HTML の a11y 検査を加えた。リモート Chromium で 461/461 のチェックに合格した | `browser-acceptance-report.md` |
| G 訂正 | 夜間報告書の値が実際の Git、CI、XR-1 の状態と食い違っていた | `docs/design/phase-2/overnight/FINAL_REPORT_JA_R2.md` と訂正証跡を新規に作成した。既存の証跡は編集していない | 同左 |

## 3. テストと検証結果

| 指標 | 開始時 | 終了時 |
| --- | --- | --- |
| Python | 2424 passed、1 skipped、789 subtests | **3228 passed、0 failed、1 skipped、789 subtests** (+804) |
| 新規テストファイル (収集数) | なし | identity 59、permission 119、analysis 412、ops 161、e2e 52 |
| Strict Evidence Guard | 177 passed | 177 passed |
| Site vitest | 403 passed | **499 passed** (29 ファイル) |
| Astro build / check | 成功 / 0 errors | 成功 / 0 errors、0 warnings。既定ビルドに `kiro/` はない |
| ブラウザ (Desktop 1440、Tablet 768、Mobile 375、EN/JA、4 種類の合成バリアント) | NOT_EXECUTED | **461/461 合格**。外部リクエスト 0 件 |
| Synthetic E2E | 入口なし | 52 件合格。初回、再実行、更新なし、新規、更新、重複、未承認、途中失敗と Resume、予算超過、各段階の許可撤回、不正 Manifest、Gate 拒否、JA/EN 改ざん、公開拒否を含む |
| CI (`6ac5255`) | — | push run 49045276109 と pull_request run 49045281609 の python と site ジョブがすべて **success** |

既存テストの変更は 2 種類だけである。

- 偽の Transport を発行済みの合成 Transport に置き換えた。
- より厳しい挙動に合わせた (Retry-After の不正値、承認の必須化、承認者の分離、`kiro.json` のピン留めをファイル単位のハッシュにした)。

削除、Skip、弱体化はない (XR-2 で確認した)。

## 4. 受入条件 (セクション 11)

| 条件 | 結果 |
| --- | --- |
| 既存 2424 Python、789 subtests、403 Site テストの退行 0 件 | 達成 |
| 新規テストの成功率 100% | 達成 |
| Strict Evidence Guard の成功 | 達成 |
| Synthetic E2E の成功 | 達成 |
| Record ID 安定性の検証成功 | 達成。既知の制限は D4、D16、D17 (バッチをまたぐ URL 変更と GUID 再生成) |
| 未承認操作の許可 0、実情報源アクセス 0、情報源有効化 0 | 達成 |
| Phase 0/1 証跡の変更 0、AI-DLC の本番データ・ID・URL の変更 0 | 達成。AI-DLC の 34 件はゴールデンテストで一致 |
| GitHub Actions の Python と Site ジョブ成功 | 達成 (`6ac5255`) |
| XR-2 の Critical と Major 0 件 | 達成 (v2 APPROVED) |
| ブラウザ検証 | 実施して合格。WP7 の最終受入はこれで保留を解除できる。ただし判断は人間が行う |

## 5. XR-2 の結果

詳細は `xr2-review.md` にある。v1 は NEEDS_CHANGES (Major 1 件、Minor 6 件) で、すべて `6ac5255` で修正した。v2 は **APPROVED** で、残ったのは非ブロッキングの Minor 3 件である。

ミューテーションは、v1 が手選びの 22 個中 18 個を検出し、生存 4 個のうち 3 個はテストを追加して検出できるようにした。残る 1 個は等価と見られる。v2 は 11 個中 11 個を検出した。これはリポジトリ全体のミューテーションスコアではない。

## 6. Phase 1.1 との並行開発

詳細は `phase1-1-conflict-matrix.md` にある。

- **状況**: 開始時、Phase 1.1 はリモートで確認できず、状態は UNKNOWN だった。作業中に `feat/phase1.1-content-quality-hardening` (`8c82fd2`) と PR #19 (Draft) が現れた。origin/main は `e2aea21` のままである。
- **試験 Merge**: 使い捨ての worktree で行い、テキスト競合が 1 件 (`tests/adp/test_adp_technical_evidence_audit.py`) あった。和集合で解決すると、12 件のテストが失敗した。原因はいずれも、Phase 2 の証跡ガード、AI-DLC Prompt 契約のピン留め、スクリプト監査のピン留めが、Phase 1.1 の追加 (`docs/evidence/phase-1.1/`、指示書の更新、18 本の新スクリプト) を想定していないことである。
- **回避した競合**: Phase 1.1 の成果物と共有ファイルは一切変更していない。`kiro.json` のテストを、ディレクトリ単位からファイル単位のハッシュ固定に変えた。これで Phase 1.1 による `run-prompt.md` の変更では失敗しなくなった。
- **未検証**: Phase 1.1 との統合後の成功は検証していない。このブランチ単体の CI 成功を、統合後の成功とみなさないこと。

## 7. 残存リスク

- **GA 判定**: 主張の前に置かれたラベル ("Tokyo: …") や、改行で分割された文は、範囲限定を見逃す。逆に安全側に倒した結果、"Starting today," などの正当な GA 告知が UNKNOWN になる。主語と項目名の照合はしていない。
- **ID のバッチ依存**: バッチをまたぐ URL 変更と GUID 再生成では、ID が最初に処理したバッチに依存する。
- **改変への耐性**: 同じプロセス内のコードは、ゲートやチェックをモンキーパッチで無効化できる。承認記録は名前ラベルの照合であり、署名ではない。
- **Dry run の範囲**: Quality Gate は収集段階のレコードを見る。REVIEW 判定でも実行は完了する。エージェントはスタブで、GitHub Adapter の経路は接続していない。
- **未検証の項目**: 日本語の文面のネイティブレビュー、実機、Safari、Firefox、スクリーンリーダーは確認していない。

## 8. WP8 の開始可否

**現時点では開始不可**。技術的な準備 (ゲートの実行時強制、Transport の境界、承認記録、Dry run) は整った。ただし次の 3 点が人間の判断として残っている。

- H-1 が未承認であり、実情報源の許諾根拠がない。
- 実 Transport を許可する方式が決まっていない。
- Phase 1.1 との統合が未実施である。

WP8 へは自動で進行しない。

## 9. 人間の判断事項

人間にしか判断できない項目に限る。

1. **H-1**: 実ソースの取得・処理・公開・再配布の許諾根拠を承認するか。承認しない限り、WP8 は開始できない。
2. **実 Transport の承認方式**: `kiro_transport` に実ネットワークの Transport を追加する条件と、レビュー手順。
3. **Phase 1.1 との統合順序**: 推奨は、Phase 1.1 を先に main へ入れ、その後、統合用ブランチで Phase 2 を検証することである。
4. **`docs/evidence/phase-1.1/` の証跡ガード上の扱い**: 凍結 (新しいマニフェスト) と追記のみ (専用の台帳) のどちらにするか。競合している 1 行の解決方法も、これで決まる。
5. **Phase 1.1 による AI-DLC 指示書更新の承認**: 承認すれば、WP5 のピン留めを更新する。新しい 18 本のスクリプトの分類も必要になる。
6. **WP7 の最終受入**: ブラウザ検証の結果をもって WP7 を受け入れるか。
7. **提供状況の判定方針**: 安全側に倒した結果、正当な GA 告知が UNKNOWN になる。これを実データでいつ調整するか。DEPRECATED と RETIRED を status UNKNOWN として扱う方針の承認も含む。
8. **日本語文面のレビュー担当**。

## 10. 成果物

設計文書 (`docs/design/phase-2/wp7-1/`):

- implementation-plan.md
- identity-stability-report.md
- permission-boundary-report.md
- analysis-quality-report.md
- synthetic-e2e-report.md
- browser-acceptance-report.md
- phase1-1-conflict-matrix.md
- xr2-review.md
- この FINAL_REPORT_JA.md

証跡 (`docs/evidence/phase-2/wp7-1/`):

- verification-summary.json
- browser-acceptance.json
- overnight-report-correction.json

証跡は台帳 (ledger) に追記した。夜間報告の訂正版は `docs/design/phase-2/overnight/FINAL_REPORT_JA_R2.md` にある。
