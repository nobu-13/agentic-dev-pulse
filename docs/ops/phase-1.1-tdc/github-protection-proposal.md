# トラストアンカー、D-004 と GitHub 保護設定の提案 (Targeted Defect Closure WP5.2、5.3、5.4)

状態: 実装はローカルの候補コミット。**トラストアンカーは `CANDIDATE_UNAPPROVED` のまま**で、Agent は承認していない。Repository 設定、Ruleset、CODEOWNERS の実ファイルは変更していない。5 節の設定は人が行う。

## 1. 実装したこと (D-004)

`src/adp/anchor_approval.py` を追加し、`adp.evidence_integrity.verify` から呼ぶ。トラストアンカーの `status` が `APPROVED` のとき、次がすべて成り立つ場合に限り通す。以前は承認フィールドが空でない文字列なら通っていた。

| 結合するもの | 確認の方法 |
| --- | --- |
| 承認方式 | **base branch の** `docs/governance/trust-anchor-policy.json` の `method` が `GITHUB_PR_REVIEW`。policy は変更中の tree からは読まない (同じ変更で承認者を追加しても通らない)。`--base-ref` がない検証では承認済みアンカーを通さない (`ANCHOR_APPROVAL_NEEDS_BASE`) |
| リポジトリ | 承認ファイルの `repository` が policy の `repository` と一致し、結合ブロックに `Repository:` 行がある (fork など別リポジトリのレビューは流用できない) |
| マージ | レビューした PR が merged で、その merge commit がアンカーの `main_commit` |
| 承認者 | policy の `approvers` にあり、`agent_accounts` にない。レビューの user が `User`、association が OWNER / MEMBER / COLLABORATOR |
| 承認の種類 | レビューの `state` が `APPROVED`。GitHub は PR 作成者自身の承認レビューを受け付けない (自己承認の防止) |
| 承認参照先 | `docs/governance/trust-anchor-approval.json` の review id と URL がレビューと一致し、アンカーの `approval.record` とも一致 |
| 承認本文 | 本文の SHA-256 が記録と一致 (改変の検出)。本文に結合ブロック `ADP-TRUST-ANCHOR-APPROVAL v1` があり、目的 `evidence-trust-anchor` と契約 `adp-evidence-trust-anchor/v1` を含む (別用途の承認は流用できない) |
| 承認時刻 | `submitted_at` が記録とアンカーの `approved_at` に一致 |
| 承認対象 Commit | レビューの `commit_id` が `reviewed_commit`。HEAD の祖先で、アンカーの `main_commit` (40 桁) の祖先 |
| アンカー | `reviewed_commit` 時点のアンカーが CANDIDATE で、その正規化 SHA-256 が結合値。現在のアンカーは status と approval 以外が同一 |
| Ledger Hash | `reviewed_commit` 時点の `docs/evidence/ledgers/phase-1.1.json` の SHA-256 が結合値 |
| Evidence Tree | `reviewed_commit` 時点の `docs/evidence` の tree id が結合値 |

レビューは既定ではコミットされた写し (承認ファイルの `review_evidence`) から読み、`scripts/evidence_integrity_check.py --live-anchor` では GitHub API からレビューと PR を読み直す。読めなければ失敗する。CI の「validator of this tree」手順は `--live-anchor` で実行する (job に `pull-requests: read` を追加)。アンカーが CANDIDATE の間は API を呼ばない。

**D-004 の実効性の限界 (独立コードレビュー CR-1 を受けて明記)**: 検証器は承認の偽造、流用、差し替えを拒否するが、検証器、policy、Workflow を同じ変更で書き換えることは検証器自身では防げない。base branch の検証器が base の policy を使うので、1 つの PR で承認者の追加と承認を同時に行うことはできない。しかし policy の変更を先にマージすることは、5 節の設定 (CODEOWNERS、承認専用アカウントの必須レビュー、Required Status Checks) がない限り止められない。**5 節の設定が入るまで、D-004 は「検証の実装」であって「保護の強制」ではない。**

Negative Test (`tests/test_evidence_integrity.py` の `test_d004_*`、すべて合成リポジトリ): 1 つの変更での自己完結した偽造 (policy への承認者追加、承認ファイル、レビューの写し、アンカー)、base なしの検証、別リポジトリのレビュー、未マージの PR、別の PR 番号、文字列だけの承認、架空の参照先、存在しない参照先、Agent アカウントの承認、Bot、許可されていない承認者、APPROVED 以外のレビュー、別 Commit へのレビュー、承認対象 Commit の差し替え、Ledger Hash の差し替え (結合値の書き換えを含む)、本文の改変、別用途の承認の流用、アンカー承認欄の不一致、`main_commit` の不正、承認後のアンカーと Ledger の同時改変、git なしでの検証、未承認 Ledger。合計 25 件、すべて拒否されることを確認した。既存の 52 件も通る (承認済みアンカーを使う既存テストは、結合した合成承認を使うよう補助関数を置き換えた)。

`VALIDATOR_FILES` に `src/adp/anchor_approval.py` を加え、CI の「base branch validator」手順も base にこのファイルがあればコピーする。

## 2. 同じアカウントを人と Agent が使う問題

2026-12-14 時点で、Agent の `gh` は `nobu-13` (リポジトリ所有者、唯一の collaborator) として認証されている (`gh api user`)。このため:

- `nobu-13` のコメントやレビューは、人が操作したことを示さない。アカウントの識別は人の操作の証明にならない。
- 既存の公開承認 (`docs/approvals/registry.json`、OWNER のコメント) にも同じ限界があり、その docstring にも書かれている。
- `trust-anchor-policy.json` は `nobu-13` を `agent_accounts` に入れ、`approvers` を空にした。**現状では誰も承認できない**。

信頼境界の提案 (人が選ぶ):

1. 承認専用の別の GitHub アカウント (人だけが持つパスワードと二要素認証。Agent の環境にトークンを置かない) を collaborator に加え、`approvers` に登録する。PR の作成者 (`nobu-13`) とは別人なので、GitHub の自己承認禁止が働く。
2. または、Agent が使えない鍵 (ハードウェアキーに置いた SSH 署名鍵など) による署名コミットを方式に加える。この場合は検証器に署名の検証 (GitHub の `verification.verified` と鍵の指紋) を追加する必要があり、今回は実装していない。

## 3. 承認前と承認後で有効になる保護

| 保護 | 今 (CANDIDATE) | 人の承認と 5 節の設定の後 |
| --- | --- | --- |
| Phase 0/1 Evidence の完全凍結 (アンカーの tree pin) | 有効 | 有効 |
| 登録済み Phase 1.1 Evidence の改変・削除・改名の拒否 (台帳) | 有効 | 有効 |
| base branch の検証器による検査 | CI で実行 (必須ではない) | Required Status Check で必須 |
| アンカーと台帳の同時書き換えの検出 | 無効 (通知 `ANCHOR_UNAPPROVED`) | 有効 (`ANCHOR_SWAPPED`、`ANCHOR_CHANGED_VS_BASE`) |
| 承認の偽造・流用・改変の拒否 (D-004) | 実装済み。承認がないので発動しない | 有効 |
| 検証器・Workflow・台帳・policy の同時改変 | PR 段階で同じ作者が変更できる | CODEOWNERS の別アカウントのレビューが必須 |

## 4. 現行の設定 (読み取りのみで確認、2026-12-14)

- Ruleset `main-human-gate` (id 28970322、active、default branch): 削除禁止、non-fast-forward 禁止、PR 必須 (承認 1、stale review の取り消しあり、code owner review なし、required reviewers なし)、bypass actor なし。
- Required Status Checks: なし。CODEOWNERS: なし。Branch protection (旧方式): なし。
- collaborator は `nobu-13` のみ。PR 作成者は自分の PR を承認できないため、別アカウントがない限り「承認 1」は満たせない。逆に、別アカウントを Agent が使えると自己承認防止は成り立たない。

## 5. 人が行う GitHub 設定 (案。Agent は実行しない)

1. 承認専用の人間アカウントを用意し、二要素認証を有効にする。トークンを Agent の環境に置かない。Write 権限の collaborator として招待する。
2. `.github/CODEOWNERS` を追加する PR を作る (内容案):

```text
# Evidence governance: changes need the human approver account
/src/adp/evidence_integrity.py        @<approver-account>
/src/adp/anchor_approval.py           @<approver-account>
/scripts/evidence_integrity_check.py  @<approver-account>
/scripts/evidence_ledger.py           @<approver-account>
/scripts/_evidence_write.py           @<approver-account>
/docs/evidence/ledgers/               @<approver-account>
/docs/governance/                     @<approver-account>
/docs/approvals/                      @<approver-account>
/.github/                             @<approver-account>
/site/src/config/analytics-suspension.json @<approver-account>
/sources.json                         @<approver-account>
```

3. Ruleset `main-human-gate` を次のように変更する:
   - `require_code_owner_review: true`、`required_approving_review_count: 1`、`dismiss_stale_reviews_on_push: true` (既存)、`require_last_push_approval: true`。
   - Required Status Checks に `evidence-integrity`、`python`、`site` (build.yml の job 名) を追加し、`strict` (最新の base で実行) を有効にする。
   - bypass actor は空のまま (`current_user_can_bypass: never` を維持)。
4. `trust-anchor-policy.json` の `approvers` に承認専用アカウントを加える PR を作り、そのアカウントでレビューする。
5. アンカー承認の手順: 承認したい CANDIDATE の commit で `anchor_sha256`、台帳の SHA-256、`docs/evidence` の tree を計算する (`adp.anchor_approval.binding_block`)。承認専用アカウントがその commit に対して APPROVED レビューを出し、本文に結合ブロックを入れる。マージ後、承認ファイル、レビューの写し、アンカーの approval 欄 (`main_commit` はマージコミット) を記録する PR を作り、`--live-anchor` で検証する。

有効性の確認: 個人リポジトリでも Ruleset、Required Status Checks、CODEOWNERS は使える。ただし CODEOWNERS とレビューの効果は、承認専用アカウントが Agent から独立している場合に限られる。`nobu-13` を code owner にする構成は、自己承認防止が成り立たないので採用しない。

## 6. アンカー承認レビュー本文の文案 (承認専用アカウントが投稿する)

```text
I approve the evidence trust anchor of Agentic Dev Pulse at the reviewed commit below.
This approves only the evidence trust anchor and the Phase 1.1 ledger registration it pins. It does not approve any article, a merge or a deployment.

ADP-TRUST-ANCHOR-APPROVAL v1
Purpose: evidence-trust-anchor
Contract: adp-evidence-trust-anchor/v1
Repository: nobu-13/agentic-dev-pulse
Reviewed-Commit: <40 hex>
Anchor-SHA256: <64 hex>
Ledger-SHA256: <64 hex>
Evidence-Tree: <40 hex>
```

## 7. 残るリスク

- 同じ変更で検証器、policy、Workflow、台帳を書き換えると、その PR 自身の検証器は通る。base branch の検証器と Required Status Checks、CODEOWNERS が対策で、5 節の設定までは有効でない。
- オフライン検証はコミットされたレビューの写しを信頼する。CI でトークンを使う `--live-anchor` が必要。
- 署名コミット方式は未実装。
