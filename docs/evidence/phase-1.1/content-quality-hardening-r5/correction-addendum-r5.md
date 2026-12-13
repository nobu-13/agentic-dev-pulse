# 訂正追記 r5 (ビルドページ数と push 時の evidence-integrity 失敗)

既存の Evidence は変更していない。この追記と同じディレクトリの JSON が測定値である。

## 1. ページ数 19 と 83 (`build-regression-r5.json`)

- 19 ページは環境変数なしのビルド (`npm run build`) の値である。`ADP_SITE_DATA` がないため、`site/src/lib/load.ts` の `DEFAULT_SITE_DATA` (Phase 1 M3 の Evidence データ、2 件) を読む。
- 83 ページは正式ビルド (`ADP_REQUIRE_PUBLISHED=1`、`ADP_SITE_DATA=../data/site-data`、`deploy-pages.yml` と同じ `ADP_BASE` と `ADP_SITE_URL`) の値である。内訳は固定ページ 15 と、承認済み 34 件の日英 68 ページ。
- main (`e2aea21`) と HEAD (`f6ce96a`) は、どちらの条件でもページ数とページ一覧が一致した。消えたページはないので、コードは変更していない。
- 正式ビルドを HTTP で配信し、34 件の日英 68 URL がすべて 200 を返し、`<main>` に本文 (最少 1283 文字) と承認済みの題名または版を含むことを確認した (`scripts/phase1_1_official_build_pages.py`)。未承認候補だけにある文 826 件は、どのページにも現れなかった。

## 2. push 時の evidence-integrity 失敗 (`ci-evidence-integrity-r5.json`)

- ジョブ 150971069407 のログを取得した。違反は `P11_BASE_MISMATCH` 1 件で、対象は `content-quality-hardening/artifact-hashes.json`、比較基準は push 前の Commit `6b22219` である。
- 同じ Commit と同じ基準とコマンドで再現した。失敗するのは基準 `6b22219` だけで、`origin/main`、`f6ce96a` (次の push の基準)、`4742e3f` (Ledger 候補の `source_commit`)、`d3463fe` では違反 0 件である。正式な信頼基点はまだない (アンカーは `CANDIDATE_UNAPPROVED`)。
- 原因は、`4742e3f` で登録済みの索引をその場で書き換え、その blob を Ledger 候補が登録したことである。
- 使い捨てのクローンで `e53701c` に戻す方法を試したところ、Ledger の履歴検査がすべての基準で `LEDGER_ENTRY_CHANGED` と `LEDGER_REGISTRATION_CHANGED` を出した。戻すことは登録済み Ledger の書き換えにあたるので、実施していない。`6b22219` 基準で通すには履歴か Ledger の書き換えが必要で、どちらも禁止されている。受け入れるか作り直すかは引き続き人の判断 D18 である。

## 3. 既存記述の訂正

- `docs/design/phase-1.1/content-quality-hardening/final-closure/evidence-integrity.md` 4 節の「検証器はこの変更を検出できず、`6b22219` との差分だけが検出できる」は誤りである。基準を `6b22219` にすれば、検証器は `P11_BASE_MISMATCH` として検出する (CI の push 実行がその例)。設計文書は r4 の索引の対象なので、変更せずにここで訂正する。

## 4. 再生成スクリプトの分離

`scripts/phase1_1_artifact_hashes.py write` は `--out` を必須にした。git が追跡しているパスと Ledger にあるパスは、内容が同じでも拒否する。リポジトリの外の一時ファイルへの出力は許可する。テストは `tests/test_phase1_1_artifact_hashes_targets.py` と、`tests/test_evidence_integrity.py` に追加した 2 件である。
