# D18 訂正記録 (Targeted Defect Closure WP5.1)

状態: **訂正の記録**。人間は 2026-12-14 のチャットで「D18: 現行 Blob を受け入れ、過去の違反履歴を維持する」という方針を承認した。これはチャットでの承認であり、GitHub 上の認証済み承認ではない。この文書は承認を代行せず、正式な承認コメントの文案 (5 節) を人に提示する。登録済み Evidence、過去の CI 失敗記録、`evidence-reconciliation.md` などの既存文書は変更していない。

## 1. 対象

`docs/evidence/phase-1.1/content-quality-hardening/artifact-hashes.json`

## 2. Git 履歴での再確認 (2026-12-14)

| 項目 | 確認結果 | 方法 |
| --- | --- | --- |
| 旧 blob | `e53701c6d272ce2da132bcb13049af677c2ec75a` (コミット `6b22219` 時点) | `git rev-parse 6b22219:<path>` |
| 現行 blob | `a213ec9b383ec62253792c9a7fad2e9c87f4dd96` (コミット `4742e3f` 以降、HEAD でも同一) | `git rev-parse 4742e3f:<path>`、`HEAD:<path>` |
| 変更したコミット | `4742e3f53bea378bf9b3367364fb776085f39a2e` (2026-12-13 04:10 UTC、WP1) | `git log -- <path>` |
| ファイル数 | `files` が 260 件から 263 件。`file_count` もそれに合わせて変化 | 両 blob の JSON を比較 |
| 追加された 3 件 | `docs/design/phase-1.1/content-quality-hardening/final-closure/execution-plan.md`、`.../script-safety-audit.md`、`.../security-review-request.md` (いずれも設計文書) | 同上 |
| 既存 hash の変更・削除 | なし (260 件すべて同一の値) | 同上 |
| その他のトップレベルの差 | `file_count` のみ | 同上 |
| CI の記録 | run `49079496953` (push、head `f6ce96a`、`BASE_REF` `6b22219`) の evidence-integrity が `P11_BASE_MISMATCH` で failure。対の PR run `49079502476` は success。登録済みの `content-quality-hardening-r5/ci-evidence-integrity-r5.json` に記録がある | 登録済み Evidence を読んだだけ |
| 再現 | `scripts/evidence_integrity_check.py --base-ref 6b22219` は現在も同じ `P11_BASE_MISMATCH` 1 件で FAILED。`--base-ref origin/main` と `--base-ref cdfc918` は PASSED | 2026-12-14 に実行 |
| 既存 Evidence への影響 | 台帳 (`docs/evidence/ledgers/phase-1.1.json`) の `source_commit` は `4742e3f` で、現行 blob を登録済み。差し戻すと台帳の registration の作り直し (登録済み Evidence の書き換え) になる | `evidence-governance-review.md` 3 節と一致 |

差分は報告内容 (260 から 263、設計文書 3 件の追加、既存 hash の変更なし) と一致した。承認された範囲を超える差はない。

## 3. 訂正の内容

- 受け入れるもの: 現行 blob `a213ec9` を D18 の正とする。
- 維持するもの: `--base-ref 6b22219` での `P11_BASE_MISMATCH` は過去の上書きの記録として残す。CI run `49079496953` の失敗記録、`evidence-reconciliation.md` と Human Review Package r3 の誤記、r4 の訂正 addendum は書き換えない。
- 変えないもの: 台帳、トラストアンカー (`CANDIDATE_UNAPPROVED` のまま)、`artifact-hashes.json` 自体。

## 4. この記録が意味しないこと

- GitHub 上の承認ではない。承認者の本人性は記録されていない。
- トラストアンカーの承認ではない。台帳の `registration.main_commit` は null のまま。
- `P11_BASE_MISMATCH` を検査から外すものではない。`--base-ref 6b22219` では今後も失敗する。

## 5. 正式承認コメントの文案 (人が投稿する。Agent は投稿しない)

PR #19 に、Agent が使えない人間のアカウントで投稿する。現時点では Agent の `gh` が `nobu-13` で認証されているため、`nobu-13` の投稿は人の操作を示さない (`github-protection-proposal.md` 2 節)。

```text
D18 decision (Phase 1.1)
Accept the current blob of docs/evidence/phase-1.1/content-quality-hardening/artifact-hashes.json:
  current blob a213ec9b383ec62253792c9a7fad2e9c87f4dd96 (commit 4742e3f53bea378bf9b3367364fb776085f39a2e, 263 files)
  previous blob e53701c6d272ce2da132bcb13049af677c2ec75a (commit 6b22219, 260 files)
  difference: three design documents added under docs/design/phase-1.1/content-quality-hardening/final-closure/, no existing hash changed
Keep the history of the violation: the P11_BASE_MISMATCH against 6b22219 and CI run 49079496953 stay recorded and are not rewritten.
This decision does not approve the evidence trust anchor, any article, a merge or a deployment.
Record: docs/ops/phase-1.1-tdc/d18-correction-record.md at commit <commit of this record>
```
