# Phase 1.1 Targeted Defect Closure (TDC) 実行記録

状態: ローカルの候補 commit のみ (ブランチ `phase1.1-regen`、未 Push)。判定は `READY_FOR_INDEPENDENT_ACCEPTANCE` で、正式受入 GO、Merge、Deployment の承認ではない。

| 項目 | 値 |
| --- | --- |
| 開始 | 2026-12-14 20:54 JST、ローカル `a73655e` (タグ `p11-pre-tdc`)、PR #19 `cdfc918`、main `e2aea21`、PR #18 `2fcc4ec` |
| 承認範囲 | 人間による 12 項目の方針承認 (2026-12-14、チャット)。Ledger 信頼基点の承認、記事の公開承認、Merge、Deployment、GitHub 設定の変更は含まない |
| 文書 | `ga4-privacy-containment.md` (WP1)、`d18-correction-record.md` (WP5.1)、`github-protection-proposal.md` (WP5.2 から 5.4)、`quality-assessment-contract.md` (WP7)、`audit-digest-management.md` (WP8)、`../phase-2-integration/integration-report-tdc.md` (WP6、WP10) |

## 結果の要約

- GA4: 現行本番で Query String、utm、referrer の Query、撤回後の送信を実タグで確認 (合成データ、送信は遮断)。候補コードで GA4 を停止し、測定 ID を設定した公式ビルドでも Google 通信 0 を確認した。**本番は停止していない** (人が手順を実行する)。
- Quality Gate: `claims[].contextual` の型違反を Candidate Gate と Publication Gate で BLOCK、サイトの validator も同じ契約。
- 12 FAIL: 7 記事 11 箇所を限定修正し、別の Agent 実行による技術・安全性レビュー 2 回で 0 FAIL。
- 情報源: README と実装ファイルを、ファイルごとのライセンス確認と固定 (path、commit、blob、SHA-256) で 6 件だけ有効化 (`aidlc-pinned-files`)。Release Notes、公式 Docs、Issue、PR は無効のまま。
- D18: Git 履歴で再確認し、訂正記録を新規作成。D-004: base branch の policy に基づく PR レビュー承認の検証を実装 (現状は承認者 0 人で、誰も承認できない)。
- H6 案 A のテストを Phase 2 統合 patch に追加。Phase 2 最新 `2fcc4ec` との隔離試験統合を再現可能な patch で実施。
- 監査行 digest: 新規公開を停止 (凍結と hash の固定)、新しい digest はリポジトリ外の HMAC のみ。

## 独立レビュー

| レビュー | 実行 | 結果 |
| --- | --- | --- |
| 内容 (技術) | `bb5a58a8bd5d156d`、`db9012c0490d6ddb` | 32 項目。1 回目 FAIL 1、2 回目 0 |
| 内容 (安全性) | `a985f0c40449f28c`、`acdbeb744e2f77fa` | 32 項目。FAIL 0 |
| コードとガバナンス | `173f23b8c3ef96e3`、`d4c7eb778555eb90` | 1 回目 CHANGES_REQUIRED (HIGH 1、MEDIUM 4、LOW 4)。修正後の 2 回目 APPROVE_WITH_NOTES (9 件すべて解消、新規 MEDIUM 1、LOW 3 は残存リスクとして記録) |

いずれも同じ Crew の別実行の Agent で、人間でも外部の第三者でもない。
