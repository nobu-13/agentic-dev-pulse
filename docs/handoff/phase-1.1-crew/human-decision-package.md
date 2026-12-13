# 人間の判断パッケージ (Phase 1.1)

状態: **判断待ち**。この文書は判断の記録ではなく、誰の承認も代行しません。D18、台帳 (`docs/evidence/ledgers/phase-1.1.json`) は `CANDIDATE_UNAPPROVED` のままです。ソース設定 (`sources.json`) は変更していません。

## 判断の一覧

| ID | 判断 | 推奨 | 根拠の文書 |
| --- | --- | --- | --- |
| 1 | D18: `artifact-hashes.json` の現行 blob `a213ec9b383ec62253792c9a7fad2e9c87f4dd96` | 現行 blob を受け入れる (**承認はしない**。人が新しい文書で記録する) | `docs/design/phase-2-ready/evidence-governance-review.md` 3 節 |
| 2 | 台帳のトラストアンカー (承認の方式と承認者) | 方式を先に決める。署名付きコミットまたは保護された承認が候補 | 同 4 節 |
| 3 | 新しい品質評価契約の採用 | 提案のまま人が採否を決める。95 点基準は据え置き | `docs/design/phase-2-ready/quality-assessment-contract.md` |
| 4 | ソースの有効化 (下の表) | 判断 4a から 4c は分析の対象を変えるため、Crew の実行前に決める | `docs/design/phase-2-ready/source-coverage/` |
| 5 | H6: 台帳 v2 パーサー | 案 A (v2 パーサーは `evidence_integrity` に 1 つだけ) | `docs/ops/phase-2-integration/h6-ledger-v2-analyzer-design.md` |
| 6 | Evidence Governance D-004: アンカー承認が文字列の存在確認だけ | 判断 2 と同時に決める。決定前は実装しない | `docs/design/phase-2-ready/evidence-governance-review.md` 4 節 |

## 1. D18

旧 blob `e53701c6...` (260 ファイル) に対し、現行は `a213ec9b...` (263 ファイル、設計文書 3 件の追加)。受け入れの場合、台帳の登録を作り直す必要はありません。差し戻す場合は台帳の再登録を伴う Evidence の書き換えになるため、推奨しません。受け入れた記録は人が別の文書として作ります。

## 2 と 6. トラストアンカーと D-004

次の 4 項目は設計のみで、実装していません。自己承認の防止、承認 ref の存在とハッシュ検証、承認済みコミットへの束縛、台帳と検証器の同時改ざん対策 (必須チェックと CODEOWNERS)。承認の方式が決まってから実装します。

## 3. 新しい品質評価契約

技術分析記事 27 件とメタデータのみの記事 7 件で基準を分けます。既存の fail を新基準で pass に変換しません。修正後のスコアは独立再監査まで NOT_EXECUTED で、推定値は付けません。

## 4. ソース有効化

| ID | ソース | 分類 | 影響する finding | 推奨 |
| --- | --- | --- | --- | --- |
| 4a | Release Notes | UNKNOWN (Release 本文のライセンス範囲が未確認) | B-001, B-002, B-004 | 範囲を確認するまで有効化しない |
| 4b | README | CONDITIONAL | JA-026/A-007, JA-034/A-008 の一部, B-004 | 固定コミットのファイルに限り、条件付きで検討 |
| 4c | 実装ファイル (ワークフロー等) | CONDITIONAL | JA-015/A-006 | 固定コミットのファイルに限り、条件付きで検討 |
| 4d | 公式ドキュメント | バージョンの根拠としては INELIGIBLE | なし | 有効化しない |
| 4e | Issue/PR | INELIGIBLE | なし | 有効化しない |

有効化しない間、これらの finding は Severity を下げずに HANDED_OFF として残ります。A-008 は新しいソースを必要としません。

## 5. H6

案 A は、v2 パーサーを 1 つに保ち、`evidence_guard` が 2 つの台帳ファイルを免除する現状を維持します。案 B と案 C は二重実装またはモジュール結合のリスクがあります。`registration.main_commit` は承認の手続きが入れるまで null のままです。

## Crew が実行できる範囲

判断 4 の前でも、CHANGELOG だけで足りる主張 (`claim-work-packages/` の 392 件のうち、ソース判断待ちを除くもの) は Crew が分析できます。ソース判断待ちの主張は `SOURCE_DECISION_NEEDED` として戻ります。
