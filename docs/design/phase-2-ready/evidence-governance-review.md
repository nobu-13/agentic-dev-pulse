# Evidence Governance レビュー (WP8)

状態: **提案とレビュー**。承認は人間の操作です。この文書は誰の承認も代行せず、`docs/evidence/ledgers/` の台帳とトラストアンカーは `CANDIDATE_UNAPPROVED` のままです。Evidence のバージョンは変更しません。監査原文はこのリポジトリにコピーしていません。

## 1. D-002 から D-005

| ID | 内容 | 現状 | 必要な人間の操作 |
| --- | --- | --- | --- |
| D-002 | マージ前の Evidence 保護が自己参照 (base に検証器が無い、アンカーが候補) | 未解決。設計上、マージ後かつアンカー承認後に有効 | アンカーの承認、`evidence-integrity` を必須ステータスチェックに、CODEOWNERS か Ruleset の設定 |
| D-003 | `artifact-hashes.json` の履歴上書き (D18) | 未解決。判断待ち | 3 節の推奨を受け入れるか差し戻すか決める |
| D-004 | アンカー承認が文字列の存在確認だけ | 未解決。4 節の項目で設計 | 承認の方式 (署名付きコミットまたは保護された承認) の決定 |
| D-005 | プロンプト契約の世代が識別できない | 世代刻印と候補ゲートの検査は FEAT-002 で実装済み | v4 への移行は承認と互換性確認の後 |

## 2. D-005 の進め方

1. 世代刻印 (prompt_contract) を候補に付け、`src/adp/candidate_gate.py` が検証する。実装済み。
2. v4 への移行は、既存の記録との互換性を確認した後の提案に限る。互換性の確認前には変更しない。

## 3. D18 の推奨 (人間が決める)

対象は `docs/evidence/phase-1.1/content-quality-hardening/artifact-hashes.json` です。

| 項目 | 内容 |
| --- | --- |
| 旧 blob | `e53701c6d272ce2da132bcb13049af677c2ec75a` (260 ファイル。コミット `6b22219` 時点) |
| 新 blob | `a213ec9b383ec62253792c9a7fad2e9c87f4dd96` (263 ファイル。設計文書 3 件を追加) |
| 変更したコミット | `4742e3f` (WP1)。台帳の `source_commit` はこの新 blob を登録している |
| CI の失敗 | `--base-ref 6b22219` では `P11_BASE_MISMATCH` で失敗する。`--base-ref origin/main` では通る |
| 訂正の履歴 | `content-quality-hardening-r4/review-correction-addendum-r4.md` 3 節が誤帰属を訂正。元の `evidence-reconciliation.md` と Human Review Package r3 は登録済みで書き換えられず、誤記が残る |
| 以後の上書き | `scripts/_evidence_write.py` が拒否する |

選択肢:

- **A (推奨): 現行の blob `a213ec9` を受け入れる。** 内容は索引の追加だけで、r4 の索引が全体を覆っています。差し戻さないので、台帳の registration を作り直す必要がありません。
- B: 旧 blob に戻す。台帳の registration を作り直す Evidence の書き換えを伴うので推奨しません。

受け入れる場合は、判断を新しい文書として人間が記録します。この文書は判断の記録ではなく、台帳は `CANDIDATE_UNAPPROVED` のままです。

## 4. Evidence Governance の項目

| 項目 | 現状 | 今回の実装 |
| --- | --- | --- |
| トラストアンカーの自己承認の防止 | 検証器は承認フィールドの形式のみ確認。人か自動化かは区別できない | 無し。承認方式の決定 (D-004) が先 |
| 承認 ref の存在とハッシュ検証 | `record` の参照先の検証は無い | 無し。方式の決定後に設計 |
| 承認済みコミットへの束縛 | アンカーは `main_commit` を持つが承認前は null | 無し |
| 台帳と検証器の同時改ざん対策 | PR 段階は同じ作者が両方を変更できる (D-002)。base 側の検証器を使う検査は存在する | 無し。必須チェックと CODEOWNERS (人の操作) が対策 |
| base 側の検証器の使用 | `validator_changes` と base 検査あり | 既存の維持 |
| 親ディレクトリの symlink 拒否 | 木の走査は symlink を拒否。書き込み側は対象ファイルのみ確認 | **実装**: `write_evidence` と `replace_atomic` が親の symlink を拒否 |
| 台帳の原子的更新 | `write_text` による直接書き込み | **実装**: 同じディレクトリの一時ファイル、fsync、`os.replace` |
| 登録済み Evidence の上書き禁止 | `write_evidence` が排他作成。異なる内容は拒否 | 既存のテストと新しいテストで維持 |

実装した 2 件は `tests/test_evidence_write_hardening.py` のテストで覆っています。既存の検査は弱めていません。トラストアンカーに関する 4 項目は、人間による承認方式の決定がないまま実装すると誤った安心感を与えるため、設計だけに留めました。
