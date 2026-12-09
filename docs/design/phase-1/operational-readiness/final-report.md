# Phase 1 Operational Readiness: Final Report

Language: 日本語(英語の用語を併記)。Japanese with English key terms.
Labels: VERIFIED(この作業で実行・確認した)、REPORTED(オーケストレーターまたは既存ファイルの記述。再実行していない)、INFERENCE(推論)、UNKNOWN(確認できない)、NOT_EXECUTED(実行していない)。
Status: IMPLEMENTED(コードまたは文書がある)、VERIFIED(確認を実行した)、HUMAN_APPROVED(人間が承認した)。**HUMAN_APPROVED はこの報告のどの項目にも設定していない。** 人間の承認記録は作成していない。

> **後続の作業への注記 / Pointer (content quality improvement, 2026-12-09).** この報告の数値と記述は当時のもので、履歴として変更していない。AI-DLC v2.11.5 と v2.11.4 の分析は、その後 prompt v3 で再生成された(commit に固定した参照、補足の一次情報、`core/` の 2 ファイルの読み取り)。現在のレビュー対象は `docs/evidence/phase-1/content-quality/aidlc-final/`、最終報告は `docs/design/phase-1/content-quality-improvement/final-report.md`。This report's numbers are kept as written; the analyses it describes are superseded for review.

## 1. 開始条件 / Starting conditions

| 項目 | 値 | ラベル |
|---|---|---|
| Branch | `feat/phase1-autonomous-mvp` | REPORTED(オーケストレーター) |
| 開始 HEAD | `be73eb68ca553300936ce2a1f4aad81027a074c4`(`origin/feat/phase1-autonomous-mvp` と同一) | VERIFIED(`git rev-parse origin/feat/phase1-autonomous-mvp`) |
| main | `aaa1d5e0965976c0d3adaf2cb2e2bb28bc4c965c` | VERIFIED(`git rev-parse origin/main`) |
| 前回の tested SHA | `3e40f1b07a80eecbe02bb35f7bd8e90784f10d85`(pytest 751、vitest 87) | REPORTED |
| 制約 | push しない、PR に触れない、履歴を書き換えない、Scheduled Task の登録・実行をしない、実 PR を作らない、Pages・Discussions・giscus を有効化しない、Ruleset を変更しない、情報源を有効化しない、依存関係を major 更新しない、`docs/evidence/phase-0` を編集しない、kiro.dev を取得しない | REPORTED(依頼文)。遵守は section 8 を参照 |
| `sources.json` の `"enabled": true` | 0 件 | VERIFIED |
| 追跡された `analysis-input/` ファイル | 0 件 | VERIFIED |

## 2. WP別の実施結果 / Results per work package

| WP | 内容 | IMPLEMENTED | VERIFIED | HUMAN_APPROVED |
|---|---|---|---|---|
| WP1 | `adp.cli deliver`(既定は dry run。実書き込みは `--execute` と `ADP_ENABLE_REMOTE_WRITES=1` が必要) | yes | fake remote のテストのみ。実 GitHub への書き込みは NOT_EXECUTED | no |
| WP2 | AI-DLC v2.11.5 と v2.11.4 の分析を上流 commit SHA に固定して事実確認 | yes | 同一 agent による確認のみ。独立モデルによる確認、人間の事実確認は NOT_DONE | no |
| WP3 | 配信 PR が record store、site-data の詳細、`index.json` を運ぶ。`publish-check` に `RECORD_STORE_MISMATCH`。収集から公開までの対応表 | yes | プレビュー build 12 ページ、公開経路の拒否。ブラウザの表示確認は NOT_EXECUTED | no |
| WP4 | Kiro パッケージの運用方針(情報源表、A/B/C の比較と推奨、新規パッケージ追加の確認) | yes | 情報源表は既存文書と `sources.json` のみに基づく。kiro.dev は取得していない。共通モジュールの調査は grep とテストで確認 | no(推奨のみ) |
| WP5 | 運用手順、旧入力と引用基準の整合、npm audit の再確認と条件付きリスク受容案 | yes | `npm audit` 再実行(結果は変化なし)。手順は実行していない(人間の手順) | no(推奨のみ) |

WP1 から WP3 は前回の実行の結果で、ここでは REPORTED として再掲する(詳細は section 3 から 5 と `.kiro/specs/phase1-mvp/tasks.md` の "Operational Readiness")。WP4 と WP5 はこの実行で行った。

### WP4 の要点(`docs/design/phase-1/quality-integration/kiro-product-division.md`)

- Kiro は 1 パッケージのまま、区分 IDE、CLI、Web、Crew、Powers を維持した。独立パッケージへの分割はしていない(VERIFIED: `packages/kiro/package.json` 変更なし)。
- 情報源表(`kiro` の 10 件すべて `enabled=false`):取得方法、利用条件、更新頻度、取得できる情報、分析利用の可否を記載した。更新頻度は文書に記載がないため大半が UNKNOWN。Crew の 3 件(tags、release-meta、git-files)のみが取得可能な候補(ELIGIBLE の候補、permission の GRANTED は agent の提案で人間未検証)。Crew の Release Notes 本文、`kiro.dev` の Feed とページ、Blog は CONDITIONAL で利用しない。docs、Issue、その他は EXCLUDED。
- 収集できていない区分:IDE、CLI、Web、Powers(情報源が割り当てられていない)。これはパッケージ全体の収集完了とは別に表示する。Crew だけを Kiro 全体として扱わない(`whole_product_coverage: false`、`NOT_COVERED`)。
- 比較した 3 案と推奨は section 6。

### WP5 の要点

- 運用手順 13 項目(登録、初回、定期、新着なし、収集失敗、分析レビュー、PR の確認とマージ、公開データ、Pages、誤情報の訂正、コメント、新規パッケージ、クレジット記録)は、既存の `docs/ops/scheduled-tasks/README.md` に "Human runbook" として追加し、他の既存文書へリンクした。新しい運用文書は作成していない。コマンド名とフラグは `src/adp/cli.py` で確認した(VERIFIED)。
- 新規パッケージの追加チェックリストも同じ README にある。
- 旧入力と引用基準:`quote-policy.md` に、引用基準が自主基準であること、文字数は適切さを保証しないこと、必要な範囲に限り出典を示し全文の転載・翻訳を避けること、Option C を方針として維持するが正式な人間の承認記録は作らないこと、旧入力は Git 履歴に残ることを追記した。`input-retention-review.md`、`input-retention-manifest.json`、`tasks.md`、前回の最終報告と矛盾がないことを確認した(VERIFIED: grep による読み合わせ)。
- npm audit:section 7 と `docs/ops/npm-audit-triage.md`。

## 3. 修正内容と理由 / Changes and reasons

| 変更 | 理由 | ラベル |
|---|---|---|
| `tests/adp/test_adp_extensibility.py`(新規 4 テスト) | 共通モジュールに特定パッケージ名の分岐が入らないことを固定する。また一時ディレクトリの合成パッケージが、コード変更なしで読み込み・収集・計画できることを示す | VERIFIED(4 passed、全体は section 7) |
| `kiro-product-division.md` に WP4 の節 | 製品区分ごとの情報源、推奨案、grep の所見 | IMPLEMENTED |
| `docs/ops/scheduled-tasks/README.md` に運用手順と追加チェックリスト | 運用文書の集約 | IMPLEMENTED |
| `docs/ops/npm-audit-triage.md` に再確認と受容条件 | 人間が判断できる材料 | IMPLEMENTED |
| `quote-policy.md` に standing statements | 旧入力と引用基準の記述の不足を補う | IMPLEMENTED |
| `tasks.md` の "Operational Readiness" を更新、前回の最終報告にポインタ | 文書間の一致 | IMPLEMENTED |

前回の実行で修正した欠陥(REPORTED):`GhApiRemote.write_branch` が既存ファイルの更新に blob sha を付けていなかった。`analyze-ingest` は `--repo` 指定時にリモート main の状態を読むようになった。

この実行で `src/adp`、`site/`、`sources.json`、`packages/` は変更していない(VERIFIED: `git diff be73eb6 HEAD -- src site` が空)。

### 共通モジュールへのパッケージ固有ロジックの混入(VERIFIED: `src/adp`、`schemas/`、`site/src` の grep)

- `aidlc` の名前:`src/adp` のロジックにはない(`cli.py` の使用例 docstring のみ)。`aidlc` / `kiro` の package id による分岐もない(テストで固定)。
- `kiro` の名前が共通コードに残る箇所:`division.KNOWN_DIVISIONS`(Kiro の 5 区分の語彙)、`package.OFFICIAL_SITE_HOSTS = ("kiro.dev",)`、`kiro-agent`(分析を行う agent の識別子で、パッケージではない。`agentic.py`、`gate.py`、schema)、`agentic.FORBIDDEN_SOURCE_MARKERS` の `"kiro.dev"`(source id に対して照合するため一致しない。他の ELIGIBLE と GITHUB_API の条件が効くため無害)。
- AWS 向けの語彙:`agentic.py` と分析 schema の `aws_developer_impact`。これはプロジェクト全体の分析契約で、パッケージ設定ではない。別の対象読者のパッケージでは見直しが必要(INFERENCE)。
- `site/src/lib/load.ts` の既定プレビューパスが AI-DLC の証拠ディレクトリ(ローカルプレビュー用)。
- 判断:いずれも小さく、変更していない(YAGNI)。新しい区分名または別の公式サイトホストを持つパッケージを加えるときに触る箇所として文書化した。**パッケージ追加が共通基盤の大幅変更を要する構造にはなっていない**(INFERENCE。実際に AWS パッケージを追加して確かめてはいない)。

## 4. AI-DLC分析の確認結果 / AI-DLC analysis check

> 注記(履歴の保持): この節が挙げる `operational-readiness/aidlc-final/review-table.md` の v2.11.4 の行番号(L104 から L247 を基準とした値)は v2.11.5 の commit のファイルの行で、v2.11.4 の commit では 100 行小さい(run 1 の `verify-refs` で VERIFIED)。後続の再生成で自身の commit の行番号に直した。数値は当時のまま残す。`docs/evidence/phase-1/content-quality/aidlc-final/` を参照。

(前回の実行の結果。REPORTED。この実行では再確認していない。)

- 対象:AI-DLC v2.11.5(`30d674ed196c7051222130ce344bf513c82eff2b`)と v2.11.4(`61fdb122428d86b56b7e8d598787095f2c97d3e1`)。上流の commit に固定し、ファイルハッシュを比較した。
- 結果:一覧にした変更 15 件(修正 10、追加 3、削除 2)。レビュー表は `docs/evidence/phase-1/operational-readiness/aidlc-final/review-table.md`(日英)。
- 検証器は ACCEPTED、Quality Gate は REVIEW。model 名は UNKNOWN。
- 限界:同一 agent による確認であり、独立モデルでも人間でもない。**人間による事実確認は NOT_DONE。**

## 5. 収集から公開までの接続状況 / Collection-to-publication connection

対応表は `docs/ops/publication-boundary.md`。

| 段階 | 状態 | ラベル |
|---|---|---|
| 収集 `plan` | 実装済み。リモートの main、PR、ブランチを読み取り専用で読む | VERIFIED(テスト)。実 GitHub は NOT_EXECUTED |
| 分析 `analyze-prepare` → agent → `analyze-ingest` | 実装済み。前回、AI-DLC の 2 版で実行した | REPORTED |
| Quality Gate | `analyze-ingest` と `deliver` の両方で実行 | VERIFIED(テスト) |
| 配信 `deliver` | dry run が既定。PR は record store、site-data の詳細、`index.json` の 3 ファイル | VERIFIED(fake remote)。実 PR 経路は NOT_EXECUTED |
| 人間のレビュー編集 | 4 か所を手で編集する(helper は未実装) | IMPLEMENTED(手順)。helper なし |
| `publish-check` | 肯定的証拠で判定。`RECORD_STORE_MISMATCH` を拒否。`data/site-data` が無いので REJECTED `NO_PUBLISHED_INDEX` | VERIFIED |
| マージ、Pages デプロイ | 人間の操作。`deploy-pages.yml` は手動で、変数 `ADP_PAGES_DEPLOY_ENABLED` が必要 | NOT_EXECUTED |
| UI | 12 ページを build。ブラウザ表示は未確認 | VERIFIED(build)、NOT_EXECUTED(ブラウザ) |

既知のギャップ:レビュー編集が手作業、2 つの配信 PR が `index.json` で競合する、実 GitHub PR 経路が未実行、ブラウザ確認が未実行。

## 6. Kiroパッケージの推奨運用方針 / Recommended operating policy for the Kiro package

比較(詳細は `kiro-product-division.md`):

| 案 | 要約 | 評価 |
|---|---|---|
| A. AI-DLC の先行運用 | `aidlc` のタスクと情報源のみ | 必要な情報源がすべて ELIGIBLE の候補。外部の回答を待たない。Gate は変更なし。ただし MVP 完成条件と Public Beta 開始条件は満たさない |
| B. Kiro の利用可能な区分から段階運用 | 現状で利用可能なのは Crew のみ | パッケージ状態は COLLECTION_PARTIAL のままで、変更のない Gate はすべての Kiro 更新を BLOCK する。回避には人間によるパッケージ定義の変更(Crew 範囲)か、Crew 専用の公開経路(未実装)が要る。「Crew = Kiro」と読まれるリスクが最も高い。登録した場合、Kiro のタスクは毎日 NOT COMPLETE を報告する |
| C. Kiro 全体と AI-DLC が揃ってから | 揃うまで何も運用しない | MVP 完成条件を満たす終着点。ただし kiro.dev の確認(H-1)の時期が UNKNOWN で、その間すべてが止まる |

**推奨(INFERENCE。決めるのは人間):A を先に運用し、B は次の段階として準備し、C は終着点とする。** 理由:A だけが外部の許諾を待たず、Gate を弱めずに運用経験(レビュー、PR、訂正、クレジット記録)を得られる。B には先に 2 つの人間の判断(Kiro パッケージを Crew 範囲に再定義するか全 5 区分を必須のままにするか、Crew の rc タグの扱い)が要る。B を始めるのにコード変更は不要(区分レポートは実装済み)。いずれの場合も、A は MVP 完成条件と Public Beta 開始条件を満たさないと明記する。

情報源を有効化していない。`kiro.json` は登録しない(NOT_REGISTERED のまま)。

## 7. テスト結果 / Test results

| 項目 | 値 |
|---|---|
| **Tested SHA**(最後のコード・テスト・サイトの変更) | `92e623a6c397ceedfe94ef7153f6c92e144fd9e5`(`test: pin that common modules carry no package-specific logic ...`) |
| tested SHA より後のコミット | 文書のみ。`git diff 92e623a HEAD --stat` が `docs/` と `.kiro/specs/` だけを示す |
| 実行した作業ツリー | コミット前の作業ツリー。コードとテストは tested SHA と同一で、文書だけが後のコミットで追加された |

| コマンド | 結果 | ラベル |
|---|---|---|
| `python3 -m pytest -q` | **755 passed, 789 subtests passed**(前回 751、今回 +4 は `test_adp_extensibility.py`) | VERIFIED |
| `cd site && npm test`(vitest) | 7 ファイル、**87 passed**(変更なし) | VERIFIED |
| `npm run build` | **12 ページ** | VERIFIED |
| `npx astro check` | **0 errors, 0 warnings, 0 hints** | VERIFIED |
| `ruff check src --select F,E9` | All checks passed | VERIFIED |
| `python3 -m adp.cli publish-check` | REJECTED `NO_PUBLISHED_INDEX`、exit 1(想定どおり) | VERIFIED |
| `npm audit --json` | 8 件(low 1、moderate 1、high 3、critical 3)、前回と同一 | VERIFIED |

`node_modules` は存在した(`npm ci` は不要)。build と astro check はこの環境で telemetry の設定ファイルに書けないため、`HOME=/tmp ASTRO_TELEMETRY_DISABLED=1` を付けて実行した。Chromium は取得していない(再試行しない)。ブラウザ表示の確認は NOT_EXECUTED。

注:このレポートは自身の commit SHA を含められない。最終 HEAD と PR 状態はオーケストレーターの最終回答と PR 本文に記載する。

## 8. 未実施事項 / Not done

- Scheduled Task の登録と実行(NOT_EXECUTED。人間の作業)。
- 実 GitHub の PR 配信(`--execute`)。
- ブラウザ表示の確認(Chromium 取得不可)。
- 独立モデルまたは人間による AI-DLC 分析の事実確認。
- 情報源の有効化、Pages、Discussions、giscus の有効化、Ruleset の変更。
- 依存関係の major 更新、`npm audit fix`、`package.json` とロックファイルの変更。
- kiro.dev の取得・確認(していない)。Release Notes 本文の取得(していない)。
- push、PR の操作(していない)。人間の承認記録の作成(していない)。
- AWS パッケージの実装、Phase 0 の再確認(範囲外)。

## 9. 残存課題と優先度 / Remaining issues and priority

| 優先度 | 課題 | 備考 |
|---|---|---|
| P1 | 実 GitHub PR 経路が未実行。Kiro Web の agent がブランチと PR を作れるかが UNKNOWN | 人間が登録後に dry run、次に実行で確認する |
| P1 | レビュー編集が 4 か所の手作業 | 手順は文書化済み。helper は人間の判断待ち |
| P1 | Kiro パッケージの定義(Crew 範囲か全 5 区分か)と H-1(kiro.dev) | B と C の前提 |
| P2 | 2 つの配信 PR が `index.json` で競合する | 1 つをマージしてから再実行する |
| P2 | 誤情報の訂正の経路:`removed` / `corrected` を付けると `publish-check` が全体を拒否する。取り下げは手動で、可視の訂正注記の仕組みはない | `docs/ops/scheduled-tasks/README.md` 項目 10 |
| P2 | npm audit の 8 件(受容か改善かは人間が決める) | section 10、`docs/ops/npm-audit-triage.md` |
| P2 | ブラウザ表示の確認 | `docs/ops/ui-browser-check.md` |
| P3 | `KNOWN_DIVISIONS`、`OFFICIAL_SITE_HOSTS` の設定化 | 新しい区分やホストを持つパッケージを加えるときに |
| P3 | 更新頻度の記録(情報源ごと)が UNKNOWN | 登録簿にフィールドがない |

## 10. 人間が実施する受入テスト / Human acceptance tests

1. `docs/ops/ui-browser-check.md` の "Acceptance check on your own machine"(レイアウト 4 幅、フィルター、ja/en、詳細、関連リンク)。
2. `docs/evidence/phase-1/operational-readiness/aidlc-final/review-table.md` を使った AI-DLC 分析の事実確認。
3. Draft PR #16 のレビュー。マージは人間。
4. `docs/ops/ruleset-recheck.md` の 6 行を人間が確認する(管理者権限が必要な場合がある)。
5. Scheduled Task を登録する場合は、dry run で 1 回実行し、`delivery-result.json` の `DRY_RUN_OK` を確認する(`docs/ops/scheduled-tasks/README.md` の項目 1 と 2)。
6. 配信 PR のレビュー編集と `publish-check` PASSED の確認(`docs/ops/publication-boundary.md`)。

## 11. 人間による判断事項 / Decisions for a human

いずれも記録されていない(HUMAN_APPROVED なし)。

1. パッケージ運用:A、B、C のどれを採るか(推奨は A、次に B)。Kiro パッケージの定義、Crew の rc タグの扱い(`prerelease_policy`)。
2. H-1:kiro.dev の自動取得の許諾または文書化した判断。
3. 旧入力 Option C の受容。引用基準(200/1,500 文字)の受容。
4. npm audit:条件付きリスク受容(triage 文書の受容条件 1 から 7 を採用するか)、緩和、または改善。
5. 実 PR 配信の有効化(`DELIVERY_MODE: EXECUTE`、`ADP_ENABLE_REMOTE_WRITES=1`)、レビュー編集 helper の要否。
6. 情報源の有効化(レビュー済み PR)、Scheduled Task の登録(T6.6)、Pages(T4.7)、Discussions と giscus(T6.7)。
7. 最終承認。

### npm audit(根拠は `docs/ops/npm-audit-triage.md`)

推奨:**条件付きのリスク受容**(INFERENCE)。Astro と Vitest の major 更新はしない。公開サイトは静的 HTML と CSS で、8 件のパッケージは配信されない(build 出力に `vitest` と `tinypool` の文字列がないことを grep で確認、VERIFIED)。`build.yml` は読み取り専用の token で secrets を使わず、`npm audit` の step はない(VERIFIED)。vitest が `dependencies` にあることは `npm audit --omit=dev` の表示に影響するだけで、公開サイトの出力には影響しない。astro と sharp の advisory が挙げる機能(`define:vars`、server islands、画像最適化、view transitions、MDX 等)は `site/src` にない(VERIFIED: grep)。advisory 本文は読んでいない(INFERENCE)。受容条件と残存リスクは triage 文書に記載した。正式な受容は人間の判断である。

## 12. 最終Commit SHAとPR状態 / Final commit SHA and PR state

- このレポートは自身の commit SHA を含められない。**最終 HEAD はオーケストレーターの最終回答と PR 本文に記載される。**
- PR #16:Draft、Open、未マージ(この実行の開始時点。REPORTED。オーケストレーターが最後に確認する)。この実行では push せず、PR に触れていない。
- この実行のローカルコミット(古い順。文書のみのものを含む):

| SHA | Message |
|---|---|
| `92e623a` | test: pin that common modules carry no package-specific logic; a new package loads from data only (WP4) |
| `b96a0f3` | docs: Kiro division source table, options A/B/C and recommendation, leak findings (WP4) |
| `2312e0f` | docs: human runbook and new-package checklist in the scheduled-task README (WP5) |
| `30d0608` | docs: npm audit re-check and recommended conditional risk acceptance (WP5) |
| `9cf5f9a` | docs: quote standard and retention option C standing statements (WP5) |
| (後続) | このレポート、`tasks.md`、前回の最終報告のポインタ。SHA は `git log` で確認する |

## 13. 消費クレジットと実行時間 / Credits and execution time

- 消費クレジット:**UNKNOWN**。この環境は agent にクレジットを公開しない。数値は推測しない。
- 実行時間:**UNKNOWN**。同様に、この環境から計測値を得られない。

## 14. MVP完成までの残作業 / Remaining work to MVP completion

MVP 開発完了(M1 から M6)、Public Beta 開始、14 日間の運用安定は別の条件である(`docs/design/phase-1/m1/requirements.md` の section 5)。

1. 2 パッケージ(AI-DLC と Kiro)の実データでの通過。Kiro は H-1 とパッケージ定義が前提。
2. 情報源の有効化(人間)、Scheduled Task の登録と実行、実 PR 配信の初回実行(人間)。
3. AI-DLC 分析の人間による事実確認、レビュー編集 helper の判断。
4. ブラウザ表示の確認、Pages の有効化。
5. npm audit の判断、Option C と引用基準の受容、最終承認。

AI-DLC のみの先行運用(推奨案 A)はこれらを満たさない。
