# Phase 2 Integration Readiness 最終報告

文書のみの作業である。

- コード、テスト、ピン、証跡、台帳は変更していない。
- Phase 1.1 のブランチと PR #19 にも触れていない。
- Merge、main への push、実情報源へのアクセス、実 Transport の実装、Scheduled Task の登録、H-1 の承認、WP8 の実行は行っていない。

ラベルの意味:

- **VERIFIED**: この作業で実行した、または読んで確認した。
- **INFERENCE**: 推論で、実行していない。
- **UNKNOWN**: 不明。
- **NOT_EXECUTED**: 未実施。

## 1. 総括

| 項目 | 内容 |
| --- | --- |
| Architect 判断 | WP7.1 と XR-2 は 96/100 点。合成 Fixture による実装を承認。WP7.2 は新設しない。WP8、本番公開、実情報源の利用は未承認 |
| 開始 HEAD | Phase 2 `c22d28e` (Remote と同一、作業ツリーは clean)。VERIFIED |
| Phase 1.1 | `8c82fd2` のまま、新しいコミットはない。PR #19 は Draft で、CI は success。VERIFIED |
| origin/main | `e2aea21` のまま。両ブランチの merge base。VERIFIED |
| 開発完了の宣言 | Phase 1.1 の文書に完了宣言はない。内容レビューは NEEDS_CHANGES で、人間判断事項が 15 件残っている。したがって完了は **UNKNOWN** |
| 成果物 | `docs/design/phase-2/integration-readiness/` に 9 文書。文書だけのコミットを 1 件 push する |
| 停止状態 | Phase 1.1 の正式受入と、人間による Merge 承認を待つ |

## 2. 主な調査結果

### 2.1 試験 Merge (使い捨ての detached worktree、コミットはどのブランチにもなく push もしていない) (`conflict-resolution-plan.md`)

- **前回の 12 件**: 再現して個別に分析した。
  - 本当に統合作業が必要なのは **8 件**。証跡ガード 3 件、監査テスト 1 件、Prompt 契約 1 件、スクリプト監査 3 件。
  - 残り 4 件は修正不要だった。2 件は競合を和集合で解決したことによる見かけの失敗、1 件は Merge を未コミットのまま実行したことによる見かけの失敗、1 件は `0e23de7` で修正済み。VERIFIED
- **正しく解決した場合**: 競合は Phase 2 側を採用し、Phase 1.1 のパスは監査テストでガードに委ねる。この場合 3373 passed、8 failed、2 skipped、789 subtests になった。Skip が 2 件なのは、使い捨て環境に `site/node_modules` がなかったため。VERIFIED
- **Site と AI-DLC**: build、official build、check はいずれも問題なかった。official build に `kiro/` は出ない。Vitest は 658 passed。AI-DLC 34 件のゴールデンテストは一致した。VERIFIED
- **374 件と 187 件の差**: 未コミットの Merge では、Phase 1.1 の証跡 187 件がそれぞれ 2 回報告されていた。ファイル走査による `UNEXPECTED_FILE` と、git status による `PORCELAIN_PHASE1` である。コミット後は 187 件になった。VERIFIED
- **1 つ目の失敗の陰に、もう 1 件ずつ隠れている**:
  - Prompt 契約のピンは `agentic-analysis-instructions.md` だけでなく `run-prompt.md` でも失敗する。
  - スクリプトスキャナの正規表現 `phase-[01]\b` は `phase-1.1` にも一致する。このため、そのまま件数を更新すると Phase 1.1 の 4 本を Phase 0/1 書き込みとして誤登録する。VERIFIED
- **期待値の書き換えは解決ではない**: どの失敗についても、期待値を書き換えただけでは解決としない。各行に、正しい統合後の契約と検証方法を記載した。

### 2.2 証跡の保護 (`evidence-governance-design.md`)

- **Phase 0/1 は完全凍結を維持する**。対象は 1540 ファイル (旧マニフェスト 194 件 + 拡張マニフェスト 1346 件) で、3 つの ref で同じ件数である。VERIFIED
- **Phase 1.1 には専用の台帳を設け、追記型で保護する**。
  - 台帳は `docs/evidence/ledgers/phase-1.1.json` に置く。形式は `adp-evidence-ledger/v2` で、`phase` と `root` のフィールド、および初期登録ブロック (承認済みコミット、tree id、件数) を持つ。
  - 初期登録は、Architect が承認した Phase 1.1 のコミットを基準に作る。生成した台帳を tree id と照合し、git で独立に再計算して一致を確かめる。そのうえで人間が承認する。
- **Phase 2 は既存の v1 台帳を維持する**。
- **設計に含めた検出と制約**:
  - 改変と削除の検出
  - 台帳ごとの履歴検証
  - Merge 時の台帳競合は和集合で解決する。同じパスに異なる値があれば違反とする。
  - Phase 間の移動 (rename) は削除と追加として拒否する。
  - 新しく増える「確認できない状況」は、Strict モードでは STRICT_* 違反とする。
- **除外パスの追加は不採用**とし、理由を記載した。
- **現在の保護の空白**: ガードは Phase 2 にしかない。Phase 1.1 が先に main へ入ると、統合までの間、その証跡は無保護になる。
  - Phase 1.1 の `artifact-hashes.json` は、.gitignore の対象である `.log` 25 件を含む。このため clean checkout では検査が必ず失敗し、改ざんを検出できない。
  - 実際に使い捨てのコミットで証跡を改変・削除しても、Phase 1.1 のテスト 1948 件はすべて passed のままだった。VERIFIED
  - 暫定措置の案を記載した (人間判断事項 3)。

### 2.3 Prompt 契約 (`prompt-contract-migration.md`)

- **Phase 1.1 による変更**: `agentic-analysis-instructions.md` (`f3717b57…` → `d6e3fee3…`) と `run-prompt.md` (`46d6077b…` → `cc1ca518…`) を変更している。追加は 37 行の S 節だけで、削除はない。VERIFIED
- **変更されていないもの**: `PROMPT_VERSION` は v3 のまま。Phase 2 がピン留めしているコード (`agentic.py`、`analysis.py`、`dual.py`) と `kiro.json` も変更されていない。VERIFIED
- **Kiro への影響**: なし。`kiro_analysis.py` は `permission_gate` だけを import している。VERIFIED
- **Phase 1.1 側の問題 (Phase 1.1 のレビュー向け)**:
  - S.1 は `phase11_findings` で BLOCK を判定すると書いているが、`gate.py` は変わっておらず、どこからも呼ばれていない。VERIFIED
  - 指示文を変えたのに、Prompt の版を上げていない。VERIFIED
- **ピン留めの空白**: `schemas/agentic-analysis.schema.json` の変更 (任意フィールドの追加) はピン留めされていない。
- **ピン更新の手順**: Phase 1.1 の受入前には更新しない。受入後は、受入コミットから 2 つのピンを再計算する。ゴールデンハッシュと `KIRO_JSON_SHA256` は更新しない。意味の互換性を確認するチェックリストは 12 項目。

### 2.4 スクリプト監査 (`script-classification.md`)

- **本数**: Phase 1.1 が追加するスクリプトは **15 本** で、18 本ではない。直下が 7 本、`scripts/_wp9/` が 8 本。VERIFIED
  - 既存の WP6 監査は直下しか走査しないため、統合後に監査対象となるのは 50 本である。
- **分類**:
  - Phase 1.1 の証跡に書き込むもの: 4 本
  - 読み取り専用: 2 本
  - その他: 1 本 (一時ビルド)
  - 入出力のないライブラリ: 8 本
  - Phase 0/1 の証跡、本番データ、`packages/` に書き込むもの: **0 本** (静的に確認)。VERIFIED
- **統合後の件数 (提案の規則による)**: A 18、B 14、B2 1、P11 4 (新設)、C 9、D 1、N 3。既存 43 本の分類は変わらない。VERIFIED
- **ブロッカー B-1**: `phase1_1_review_build.py` は、`--out site` や `--out .` を指定すると、ビルド後にそのディレクトリを `rmtree` で削除する。さらに、ガードより前に `mkdir` を実行する。VERIFIED (静的)
- **旧スクリプトの移行**: 今回は実装していない。

### 2.5 実 Transport と WP8 の準備 (`real-transport-design.md`, `wp8-readiness-checklist.md`)

- **実 Transport の設計**: 実装せず、設計だけ作成した。
  - ネットワークのコードは新モジュール `kiro_net` に限定する。
  - Endpoint は完全一致で照合する。正規化はせず、正規化が必要な URL は拒否する。
  - Redirect は自動で追従しない。各ホップで allowlist とゲートを再検証する (最大 2 回、同一ホストのみ)。
  - 応答はストリーミングで受け、サイズ上限で打ち切る。圧縮した応答は受け付けない。
  - Content-Type を情報源の種類ごとに検証する。Timeout は接続・読み取り・合計の 3 種。
  - 403 と 429 では停止する。許可は Request、ページ、ホップごと、および本文の読み取り中に再判定し、撤回されたら停止する。
  - DNS は解決したアドレスに固定する。TLS 検証は必須にする。
  - 実 Transport の承認は `require_approved_transport` で扱う。H-1 と、コード・allowlist のダイジェストに束縛する。`require_synthetic` は変更しない。
  - 実行ごとの Evidence も設計に含めた。
- **現状の不足**: VERIFIED
  - Content-Type の検証がない。
  - Timeout がない。
  - サイズの上限は全体を読み込んだ後に検査している。
  - 条件付き GET ができない (304 をエラーとして扱う)。
  - ACQUIRE の証跡に URL の一覧がない。
- **GitHub Adapter**: 現在の dry run は `github_entries` を接続しておらず、GitHub の情報源は step 1 で拒否される。VERIFIED
  - 2 ページ目以降で 403 が返ると、Retry-After の情報が失われる。VERIFIED
  - 接続計画を作成した。合成の GitHub Transport、ページ送り、レート制限、ETag、重複の解消を含む。
- **Quality Gate が REVIEW の場合**: 現状では、REVIEW でも dry run は COMPLETED で終わり、PASS の場合とバイト単位で同一のプレビューを出力する。VERIFIED
  - 本番の公開経路は存在しない。VERIFIED (コードの読解による)
  - 推奨する規則: step 15 で、ゲートの結果が PASS でない限り `GATE_REVIEW_REFUSED` で拒否し、プレビューを生成しない。`PARTIAL_SCOPE_DECLARED` でも免除しない。検証計画 (変異テストを含む) を作成した。
- **WP8 の開始条件**: チェックリストには 43 項目を並べた。現状は DONE 1、NOT_DONE 32、BLOCKED 7、UNKNOWN 3 である。開始に必須の 13 項目 (H1、H2、H3、H5、H6、T1、T3、T7、T8、O1、O2、O4、E1) には、DONE が 1 件もない。したがって **WP8 は開始できない**。

## 3. 正式な統合順序 (今回は実施しない)

1. Phase 1.1 の開発完了
2. Phase 1.1 の Architect 受入
3. 人間の承認による Phase 1.1 の Merge
4. Phase 2 専用の Integration Branch を作成
5. 最新の main を統合
6. 証跡ガードを統合
7. Prompt 契約を更新
8. スクリプト監査を更新
9. 全回帰テスト
10. 独立レビュー
11. Phase 2 の統合受入

各手順のコマンド、開始条件、終了条件、ロールバック、承認者は `conflict-resolution-plan.md` の第 5 節に記載した。検証の内容と期待する件数は `integration-test-plan.md` に記載した。

## 4. 前回報告の訂正

前回の文書は編集していない。

- **スクリプトの本数**: WP7.1 の `phase1-1-conflict-matrix.md` と `FINAL_REPORT_JA.md` は「Phase 1.1 の新スクリプト 18 本」としていたが、正しくは **15 本** である。VERIFIED
- **import 関係**: WP7.1 の競合マトリクスは「`kiro_pinning` と `kiro_division` が `adp.pinning` を import する」としていたが、これは誤りである。実際に import しているのは `evidence_guard.py` で、Phase 1.1 が `pinning.py` に加えた変更は docstring だけである。VERIFIED
- **374 件**: 前回の報告では、374 件のすべてを `UNEXPECTED_FILE` と書いていた。実際には、187 件の `UNEXPECTED_FILE` と、187 件の `PORCELAIN_PHASE1` の合計である。VERIFIED

## 5. 未実施 (NOT_EXECUTED)

- 試験 Merge 上でのブラウザ受入 (Phase 2 のハーネス、Phase 1.1 の Playwright スクリプト)
- 試験 Merge 上での `npm ci` (既存の node_modules をコピーして代用した)
- 証跡ガードの統合実装、Prompt ピンと監査テストの更新、REVIEW 拒否の実装
- 実 Transport の実装と、実際の通信

## 6. 人間の判断事項

1. **Phase 1.1 の受入コミット**: どのコミットを受け入れるか (完了は現在 UNKNOWN)。台帳の初期登録は、このコミットを基準に行う。
2. **Phase 1.1 証跡の保護方式**: 推奨案は、追記型、`docs/evidence/ledgers/phase-1.1.json`、v2 形式の組み合わせ。この方式を採用するか。
3. **Merge から統合までの暫定措置**: Phase 1.1 の Merge 後、統合までの間、その証跡は無保護になる。推奨案は、受入時に tree id を記録し、統合までは `docs/evidence/phase-1.1/` を変更する PR を Merge しないこと。
4. **Phase 1.1 の受入前に求める修正**:
   - `phase1_1_review_build.py` の危険な `rmtree` (B-1)
   - `artifact-hashes.json` から `.log` の項目を除く
   - 登録後に証跡を上書きするスクリプトを止める
   - S.1 の記述と実装の不一致
   - `PROMPT_VERSION` を上げるかどうか
5. **Phase 1.1 の指示書変更の承認**: 承認された場合に限り、Phase 2 側のピンを更新する。
6. **Quality Gate が REVIEW の場合の扱い**: 案 A (公開を拒否し、プレビューも出さない。推奨) と案 B (レビュー用の成果物として出力する) のどちらにするか。
7. **実 Transport の前提 (D1〜D10)**:
   - H-1 と Track B (情報源・段階ごとの権利確認)
   - 承認記録をどう束縛するか
   - ACQUIRE の証跡に Endpoint 一覧を追加するか
   - Redirect の方針
   - TLS の trust store、GitHub の認証、使う HTTP ライブラリ
   - 実行環境と egress 制御
   - 取得した本文の保存期間
8. **既知の残存リスクの扱い**: XR-2 v2 の Minor 3 件と WP7.1 の残存リスクを、WP8 の前に修正するか、受容するか。
