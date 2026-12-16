# OPS 統合 最終報告

対象: PR #19 のブランチ `feat/phase1.1-content-quality-hardening` に main の OPS Hotfix (#20) を統合した作業。この文書は報告であり、承認ではありません。人による判断が必要な項目は `human-acceptance-checklist.md` にまとめています。

## 1. 結論

- main (`28a5a861`) をマージコミット `644cf37b` で取り込みました。rebase と force push はしていません。
- マージ直後の 130 件の失敗は、原因が 1 つでした。Hotfix が `run-prompt.md` と 2 つのスケジュール定義を変更した一方で、CURRENT のプロンプト契約世代が古いハッシュを固定していたため、`PROMPT_CONTRACT_STALE` になっていました。
- 新しい世代 `prompt-contract-v3-t` を追加し、`prompt-contract-v3-s` を LEGACY に移しました。旧世代の定義はバイト単位で変更していません。130 件はすべて通過します。
- クリーンチェックアウト (Linux、Python 3.11.15、Node 22.24.0) で、Python 2828 件通過、Vitest 638 件通過、Astro Check エラー 0、公式ビルド 83 ページ (承認済み 34 記事、68 URL) を確認しました。
- 承認済みデータ、Approval Registry、Phase 0/1 のエビデンス、公開監査行ダイジェスト、旧プロンプト契約定義は変更していません。GA4 は停止したままです。
- スケジュールタスクの登録、有効化、起動はしていません。実際の AI 分析も実行していません。

## 2. 主な変更

| 内容 | コミット |
|---|---|
| 新世代 v3-t、閉じた Legacy 検証レジストリ (73 件)、現行世代の強制 | `0a88283` ほか FEAT-002 |
| 旧候補の再検証結果と Candidate Migration Matrix | `e52b60a` |
| `session_cap: null` が上限 5 に戻る不具合の修正 | `fe67fd0` |
| 必須ネガティブテスト 20 件の対応付け、ミューテーション実行器 | `4e687e7`、`6c46852`、`02c7bf7` |
| Ledger v1 フィクスチャ、品質契約 v2 | `e3d9e11`、`74efce1` |
| クリーンチェックアウトで見つかった、ローカル専用の `pr-19` ブランチ名を読むテストの修正 | `df25312` |

## 3. 検証結果

詳細は `clean-checkout-report.md` にあります。npm ci、Python 全テスト、Vitest、Astro Check、公式ビルド、隔離した候補ビルド、Quality Gate、Candidate Gate、analyze-ingest (モック出力)、Publication Gate、publish-check、approval-check、scheduled-check (検証経路のみ)、Revision Provenance、Evidence Integrity、Ledger のミューテーション、プロンプト契約とランタイムのネガティブテストを実行し、すべて通過しました。ミューテーションは 24 件を検出し、2 件が残りました (M09b と M13b、どちらも二重防御の 2 層目)。

scheduled-check はサンドボックスの `url.insteadOf` による書き換え先をオリジンとして拒否します。これは想定どおりの安全側の動作です。実際の GitHub オリジンでは両方の定義が通過しました。

## 4. Phase 2 (PR #18) の隔離統合

PR #18 の最新 head `2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001` (git ls-remote で確認) をリポジトリ外のワークツリーで Phase 1.1 とマージしました。PR #18 へのコミット、プッシュ、編集はしていません。パッチと報告はリポジトリ外 (`adp-p11-ops-integration-impl/phase2-integration/`) にあります。

- 競合は `tests/adp/test_adp_technical_evidence_audit.py` の 1 件でした。PR #18 のガード方式を採り、Phase 1.1 のパスはガードに任せています。
- `evidence_guard` は H6 の案 A に沿って拡張しました。Phase 1.1 の Ledger は読まず、解析は `evidence_integrity` だけが行います。2 つの Ledger ファイルだけを正確なパスで受け入れます。Phase 1.1 のパスを検査し、マージベースにある Phase 1.1 ファイルの変更、削除、改名を拒否します。ほかのファイルは引き続き UNEXPECTED_FILE です。5 種類のミューテーションはすべて検出されました。
- `agentic.py` と `analysis.py` の固定値、2 つのプロンプト文書、`kiro.json`、`build.yml` の固定値は、差分の意味を確認したうえで更新しました。プロンプト文書の固定値は、CURRENT 世代のハッシュと一致することもテストで確認しています。
- WP6 のスクリプト監査では、走査の正規表現が `phase-1.1` を凍結済みの `phase-1` と誤認していました。また `_evidence_write` 経由の書き込みを見落としていました。両方を直したうえで、元の 43 スクリプトの結果が変わらないことを確認しました。Phase 1.1 の 33 スクリプトは追補の文書で分類しています。
- 統合ツリーでの結果: Python 4778 件通過 (厳格モード)、Vitest 756 件通過、Astro Check エラー 0、公式ビルド 83 ページ、両方のエビデンス検証器で違反 0 件です。H8 (Chromium、Firefox、WebKit) はブラウザを取得できず、NOT_EXECUTED です。macOS の Tab の挙動は解決済みとしていません。

## 5. 未解決のリスクと人の判断

- HD-AI-LAUNCH-GATE: AI の役割を起動する Python コードはありません。そのため、run-targets-verify による起動の制御は、終了コードとプロンプトの順序だけで成り立っています。`dual-register-run` も検証の通過を要求しません。ネガティブテスト 7 と 8 はこの事実を固定しているだけで、コードによる阻止を主張していません。
- HD-CANDIDATE-LINE: Candidate Migration Matrix は、固定の順序で Crew 候補 27 件を SUPERSEDED としています。しかし 4 つの候補セットは同じ承認済みの親を持つ兄弟であり、作成日は Crew 候補のほうが新しいです。どの系列を公開候補にするかは人の判断です。
- 元の 530 件の指摘は未確認の範囲のままです。このたびの作業では 1 件も閉じていません。安全に関わる MEDIUM の指摘 (SA-002、SC-010、SC-014、SC-036) も開いたままです。
- 増分監査の引き継ぎ (再利用の分類の再計算) は非公開記録から作成したため、リポジトリ外にあります。報告されていた 1,425 という数値は前提にせず、記録から計算し直しました。旧候補と新候補を二重に数えないよう、候補系列ごとに分けています。

## 6. 実行していないこと

macOS と Windows、H8 のブラウザ受け入れ、リモート CI (`remote-ci-report.md` に後で記入)、独立レビュー (`independent-review-report.md`)、スケジュールタスクの起動、実際の AI 分析、PR の説明文の編集 (案は `pr-description-draft.md`)、プッシュ。
