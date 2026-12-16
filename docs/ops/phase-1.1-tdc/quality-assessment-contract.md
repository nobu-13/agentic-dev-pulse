# 品質評価契約 v1 (Targeted Defect Closure WP7)

状態: 人間が 2026-12-14 に採用方針を承認した。実装は `src/adp/quality_contract.py` (テスト `tests/adp/test_quality_contract.py`)。重みと合格線は人が変更できる初期値。正式な全件の独立再監査は後続 Session で行い、今回は変更箇所の参考評価に限る。

## 1. 対象の分け方

| ルーブリック | 対象 | 判別 (記録から決める。点数からは決めない) |
| --- | --- | --- |
| TECHNICAL | 技術分析記事 27 件 | `analysis_state` が `ANALYZED` |
| METADATA | Metadata-only 7 件 | `record_kind` が `METADATA_ONLY` かつ `analysis_state` が `NOT_ANALYZED` |

## 2. 新ルーブリック (各観点 0 から 100、重み付き平均)

TECHNICAL: 技術的正確性 25、日英の意味論品質 20、Evidence 20、安全性 15、実践的価値 10、UI/UX 10。

METADATA: メタデータの正確性 25、公式情報源との一致 20、未分析理由 15、誤認防止 15、Evidence 再現性 15、UI/UX 10。分析がないこと自体は減点しない。

## 3. 合格条件と強制不合格

- PASS: 重み付き平均 90 以上、かつ全観点 70 以上、かつ強制不合格の条件に当たらない。
- 強制不合格 (平均点に関係なく FAIL): 未解決の CRITICAL または HIGH、未解決の安全性に関わる MEDIUM 以上、分析の捏造 (本文にない主張、仮の影響評価)。重大な欠陥を平均点で相殺しない。

## 4. 旧契約との併記

| 契約 | 判定 | 現在の値 |
| --- | --- | --- |
| 旧 100 点契約 (目標 95) | 旧契約の点数だけから判定 | 正式な値は NOT_EXECUTED。参考値は Crew 実行時の盲検評価 JA 89.9、EN 91.1 (27 件平均、旧契約、参考のみ)。95 未満 |
| 新契約 v1 | 新ルーブリックだけから判定 | NOT_EXECUTED (全件の独立再監査は後続 Session) |

旧契約の FAIL を新契約で PASS に変換しない。`side_by_side` は 2 つを別の列で返し、一方から他方を導かない。

## 5. 今回の参考評価 (変更箇所のみ)

点数は付けていない (再採点のための新規 Agent 実行は行わなかった)。参考として、今回変更した 11 記事 32 項目の独立レビュー結果を示す。

| 観点 | 結果 |
| --- | --- |
| 技術 (Technical Reviewer、2 回) | 32 項目。1 回目 PASS 25、PASS_WITH_NOTE 6、FAIL 1。FAIL と注記 6 件を修正した 7 項目の 2 回目は PASS 7 |
| 安全性 (Security Reviewer、2 回) | 32 項目。1 回目 PASS 26、PASS_WITH_NOTE 6、FAIL 0。2 回目は PASS 6、PASS_WITH_NOTE 1 |
| 元の 12 FAIL | 両 Reviewer とも全件「解消」と判定 |

これは新契約の点数でも、旧契約の 95 点基準の結果でもない。
