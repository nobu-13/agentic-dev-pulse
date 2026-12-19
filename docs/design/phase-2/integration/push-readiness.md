# Phase 2 統合 WP4: push 準備資料

状態: **PREPARED, NOT PUSHED**。この資料を書いた時点で、push、PR 作成、ワークフロー・Ruleset・Variables の変更は行っていない。push は人間の承認後に実施する。

## 1. 候補 SHA

| 項目 | 値 |
|---|---|
| ブランチ | `integration/phase2-on-main` |
| コード確定コミット (検証済み) | `05402a7553fa04a76780ef19580586d8c8afbde4` |
| レビュー指摘対応コミット (コード・テスト) | `9cb383e51a4d06c314ad36380cf1c2eb8c83fd27` (pytest 5377 passed, 2 skipped, 0 failed。`wp3-verification-results.md` 8 節) |
| 最終候補 SHA | このファイルと `wp3-verification-results.md` を追加したコミット。自身のコミットの SHA はファイル内に書けないため、`git rev-parse HEAD` で確認する。作業報告にも記載する |
| コード確定コミットから最終候補までの差 | `docs/design/phase-2/integration/` 配下の 2 文書の追加と、レビュー対応 (`9cb383e`: `src/adp/registry.py`、`src/adp/evidence_guard.py` のコメント、`tests/adp/`) と文書の更新 |
| ベース `main` | `c9d9ba67a6fd800e3a5e06fb25fba751e800a8b4` (PR #23 のマージ) |
| PR #18 head | `2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001` |

push 前に最終候補で次を実行し、この表の値と照合すること。

```
git rev-parse HEAD
git status --short          # 空であること
git diff --name-status 05402a7..HEAD   # docs/design/phase-2/integration の A 2 件、レビュー対応の src/ と tests/ の変更 (9cb383e)、docs の M
```

## 2. PR #18 head が祖先であること、push が fast-forward であること

実行結果 (2026-12-16、`git fetch origin` 後):

```
git merge-base --is-ancestor 2fcc4ecf HEAD                                   -> exit 0 (祖先)
git rev-parse origin/feat/phase2-kiro-information-pipeline                    -> 2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001
git merge-base --is-ancestor origin/feat/phase2-kiro-information-pipeline HEAD -> exit 0
git merge-base --is-ancestor c9d9ba67 HEAD                                   -> exit 0 (main 先端も祖先)
```

リモートの `feat/phase2-kiro-information-pipeline` は PR #18 head (`2fcc4ecf`) そのもので、候補はその子孫である。したがって次の push は **非 force の fast-forward** になる (force は使わない)。

```
git push origin integration/phase2-on-main:feat/phase2-kiro-information-pipeline
```

PR #18 の base は `main`、状態は open、`mergeable_state` は `dirty` (main が先に進んだため)。候補は main の先端 `c9d9ba67` を取り込み済みなので、push 後に競合は解消される想定である (push 後に GitHub の表示で確認する)。

Ruleset `main-human-gate` は `main` だけが対象で、`feat/phase2-kiro-information-pipeline` への push には作用しない。

## 3. 変更ファイルの要約 (`c9d9ba67..05402a7`)

310 ファイル、追加 300、変更 10、削除 0、リネーム 0、型変更 0 (+48,884 行、-6 行)。この資料の 2 文書が加わり、最終候補では 312 ファイルになる。

| 領域 | ファイル数 | 内容 |
|---|---|---|
| `docs/design` | 123 | Phase 2 設計、WP1 から WP8 準備、統合準備、`integration/test-contract-mapping.md` |
| `tests` | 80 | Phase 2 のテストと fixtures、Track B/C/E の新規・更新テスト |
| `docs/evidence/phase-2` | 59 | PR #18 の証跡。`2fcc4ecf` とバイト同一 |
| `src/adp` | 23 | Kiro 用モジュールほか 21 (追加) (`kiro_*`、`permission_gate.py`、`evidence_guard.py` など) と変更 2 (`adapters.py`、`registry.py`) |
| `site/tests` | 10 | Kiro ページと harness のテスト |
| `schemas` | 8 | Kiro 用スキーマ 7 と `sources.schema.json` の変更 |
| `site/src` | 6 | `/kiro/` と `/ja/kiro/` の合成プレビュー用ページと `display-names.ts` の 6 行追加 |
| `docs/ops` | 1 | `kiro-operations-runbook.md` |

変更された既存ファイル 10 件: `schemas/sources.schema.json`、`site/src/config/display-names.ts`、`src/adp/adapters.py`、`src/adp/registry.py`、`tests/adp/adp_helpers.py`、`tests/adp/test_adp_candidate_lineage.py`、`test_adp_extensibility.py`、`test_adp_ops_integration_negatives.py`、`test_adp_semantic_claim.py`、`test_adp_technical_evidence_audit.py`。変更理由は `test-contract-mapping.md` に記載済み。

## 4. main との差分の要約

- `data/`、`docs/approvals`、`docs/evidence/phase-0`、`phase-1`、`phase-1.1`、`docs/evidence/ledgers`: 変更なし。
- `.github`: 変更なし (`git diff --stat c9d9ba67..HEAD -- .github` は空)。
- `sources.json`: 変更なし。Kiro ソース 10 件はすべて `enabled: false`。AI-DLC の有効 4 件は main と同じ。
- 既定サイトのビルド成果物 (`site/dist`) は main のビルドと `diff -r` で差分なし (157 ファイル)。
- 検証結果は `wp3-verification-results.md` を参照: pytest 5365 passed, 2 skipped, 0 failed (`05402a7` 時点。レビュー対応後 `9cb383e` は 5377 passed, 2 skipped, 0 failed)。vitest 756 passed, 8 skipped (Analytics 停止による既存 skip)。`astro check` 0 errors。publish-check と approval-check は PASSED。ミューテーション 12 件すべて検出。

## 5. マージ方法の推奨

リポジトリ設定 (`gh api repos/nobu-13/agentic-dev-pulse`): `allow_merge_commit: true`、`allow_squash_merge: true`、`allow_rebase_merge: true`。
Ruleset `28970322` `main-human-gate` (enforcement: active):

- `deletion`: main の削除を禁止。
- `non_fast_forward`: main への force push を禁止。
- `pull_request`: 承認 1 件必須 (`required_approving_review_count: 1`)、許可するマージ方法は `merge`、`squash`、`rebase`、新しい push で古い承認を失効 (`dismiss_stale_reviews_on_push: true`)、スレッド解決必須。
- `required_status_checks`: `python`、`publication-check`、`site` (strict: ブランチが main に対して最新であること)。

**推奨: merge commit (Create a merge commit)。** 理由:

1. `main..HEAD` の 72 コミット (うち PR #18 由来 66) の履歴 (WP ごとの証跡と、`docs/evidence/phase-2` の追加を含む) を main に残せる。squash では WP ごとのコミットと証跡の対応が失われる。
2. 候補は main の先端を取り込み済みで、PR ブランチ上の SHA がそのまま main の第 2 親になる。リバート時に merge commit を `git revert -m 1` で 1 回で戻せる。
3. rebase はコミット SHA を書き換える。証跡が参照するコミット (`2fcc4ecf` など) が main 上に存在しなくなる。

`dismiss_stale_reviews_on_push` により、承認後の追加 push は承認を失効させる。承認は最終 SHA が確定してから受けること。strict のため、main が進んだら再度 main を取り込む必要がある。

**観察期間: 2026-12-17 から 2026-12-23 は main へのマージ禁止。** PR #18 の push (feature ブランチ側) は可能だが、承認とマージはこの期間が終わってから行う。期間中に main が進んだ場合は、候補への main の取り込みと再検証が必要になる。

## 6. 人間の受け入れチェックリスト

push 前:

- [ ] 最終候補の SHA が作業報告と一致し、`git status` が clean。
- [ ] 作業報告のとおり、`wp3-verification-results.md` の検証済み項目と未検証項目を読んだ。
- [ ] `.github`、`data/`、`docs/approvals`、`docs/evidence/phase-0`、`phase-1`、`phase-1.1` の差分が空であることを確認した。
- [ ] `git diff --name-status 2fcc4ecf..HEAD -- docs/evidence/phase-2` が空であることを確認した。
- [ ] `sources.json` で Kiro ソースがすべて `enabled: false` であることを確認した。
- [ ] 非 force の fast-forward であること (本資料 2 節のコマンド) を確認した。

push 後、マージ前:

- [ ] 4 節の CI 確認が全ジョブ success (`python`、`publication-check`、`site`)。
- [ ] PR #18 の `mergeable_state` が `dirty` でなくなった。
- [ ] 観察期間 (2026-12-17 から 12-23) が終わっている。
- [ ] 別の人間レビュアーが承認した (承認 1 件)。レビュー後に push した場合は承認し直す。
- [ ] マージ方法に merge commit を選んだ。

## 7. 復旧計画

- push 前の SHA: リモートの `feat/phase2-kiro-information-pipeline` は `2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001`。ローカルの候補は `integration/phase2-on-main`。
- ローカルのバックアップ tag (push 前に作る。push はしない): `git tag backup/phase2-integration-prepush <最終候補 SHA>` と `git tag backup/pr18-head 2fcc4ecf`。
- 問題が見つかったとき (push 後、マージ前): **force push はしない。** 修正の新しいコミットを積んで通常の push をする。
- push 済みの変更を取り消したいとき: 新しい revert コミットを作って push する (`git revert <sha>`)。ブランチを `2fcc4ecf` に戻すことは force push が必要になるため行わない。
- ブランチを放棄するとき: PR #18 を閉じ、ブランチは削除せずに残す (履歴と証跡の参照のため)。新しい統合は、バックアップ tag から新ブランチを切って行う。
- main にマージした後に問題が見つかったとき: merge commit を `git revert -m 1 <merge sha>` で戻す PR を作る。`data/` と承認記録は本統合で変更していないため、データの巻き戻しは不要。
- 候補の検証をやり直す手順: clean clone を作り、`wp3-verification-results.md` の 1 節のコマンドを再実行する (証跡を上書きするスクリプトは作業ツリー本体では実行しない)。

## 8. push 後の CI 確認手順 (REST のみ、GraphQL は使わない)

```
SHA=$(git rev-parse HEAD)
gh api "repos/nobu-13/agentic-dev-pulse/commits/$SHA/check-runs" \
  --jq '.check_runs[] | {name, status, conclusion}'
gh api "repos/nobu-13/agentic-dev-pulse/actions/runs?head_sha=$SHA" \
  --jq '.workflow_runs[] | {id, name, event, status, conclusion}'
gh api repos/nobu-13/agentic-dev-pulse/pulls/18 --jq '{state, head: .head.sha, mergeable_state}'
```

確認すること:

1. `python`、`publication-check`、`site` の 3 件が `completed` かつ `success`。
2. `head.sha` が候補 SHA と一致する。他の SHA のチェックを成功とみなさない。
3. 失敗時は `gh run view <id> --log-failed` で原因を読み、修正コミットを積む。
4. `publication-check` は PR 文脈で `PENDING_MERGE` を 27 件出す (ローカル検証と同じ)。これは正常で、承認は人間のマージである。

## 9. 残りの WP8 計画

WP8 は 2 つに分ける。**WP8-B は WP8-A の完了を必要とする。** 合成環境の開発 (WP8-A) はソースのライセンスを必要としない。実ソースの取得、実 Agent の記事生成、公開準備の操作 (WP8-B) には明示的な承認が必要である。

### WP8-A: 合成環境での実装と検証 (外部への実行なし)

1. 実 Transport の実装 (`kiro_transport` の実装、実ネットワークなし)。
2. 合成 Transport での検証。
3. 現行 CLI への接続。
4. Permission Gate の強制。
5. 共有 Run State。
6. 共有 Prompt 生成管理。
7. 人間判断の項目 21 (Prompt 世代更新時の運用) を WP8 の着手前に解決する。
8. 独立 Agent の契約。
9. Runtime Gate と Delivery Gate への統合。
10. 合成環境での実行経路の検証。

### WP8-B: 承認が必要な操作

1. H-1 とライセンスの確認 (H-1 は **UNAPPROVED**)。
2. 予算の承認 (H6 WP8 Budget は **未承認**)。
3. 限定したソース取得。
4. 実 Agent による JA/EN 記事生成。
5. Quality Gate と Candidate Gate。
6. 人間レビュー。
7. 本番統合の準備。

依存: WP8-B は WP8-A に依存する。WP8-A の各項目は、合成 fixtures だけで通ることを証明する。WP8-B の 1、2、3 は、人間の明示的な承認なしには開始しない。

## 10. 過去の決定の扱い

| 項目 | 扱い |
|---|---|
| D-004 | **閉じる。ただし、古い Trust Anchor 問題としてだけ** 閉じる。Gateway の真正性や Agent の独立性が証明されたという意味ではない。 |
| H6 の古い Ledger Parser | 必須条件から **外す**。main は Ledger、Trust Anchor、承認コメント参照を使わず、人間によるレビュー済み PR のマージを承認とする (`.github/workflows/build.yml` の publication-check の説明、`docs/ops/publication-runbook.md`、`docs/ops/human-handoff-runbook.md`、`docs/ops/phase-1.1-final-defect-closure/phase2-integration-report.md`、いずれも main の `c9d9ba67`)。 |
| H6 WP8 Budget | **未承認のまま**。WP8-B の開始条件。 |
| D18 の古い契約の廃止 | 根拠は main の上記文書 (承認は人間のマージ。Ledger と Trust Anchor を使わない)。D18 自体は `docs/ops/phase-1.1-final-verification.md` で `CANDIDATE_UNAPPROVED` と記録されており、この統合で承認していない。 |
| Phase 1.1 Evidence Publication Gate | 本統合の **範囲外**。Phase 1.1 の証跡は、証跡ガードの追記のみ規則で守る。 |
| 項目 21 | WP8 の前に解決する (WP8-A の 7)。`wp7-2/deferred-risk-register.md` の R2 (OPEN、必須)。 |
| H-1 | **UNAPPROVED**。 |
| Kiro ソース | すべて `enabled: false`。本統合は有効化していない。 |
