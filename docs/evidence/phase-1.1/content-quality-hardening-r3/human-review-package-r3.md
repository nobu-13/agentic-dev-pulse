# Human Review Package r3 (最終クロージャ、FEAT-006)

状態: すべて REVIEW_REQUIRED。この文書は何も承認、登録、公開しない。人間の判断を代行しない。
前版との関係: `content-quality-hardening/human-review-package/` (記事ごとの 34 ファイルと `approval-needed.json`) は登録済み Evidence で、変更していない。記事ごとの変更内容はそちらを参照する。この r3 は判断事項の一覧を作り直したもので、前版の README の「判断事項」部分と最終報告 `final-report.md` 11 節と 0.12 節の一覧を置き換える。

## 1. 統合の方法

入力は次の 3 つで、重複をまとめて 19 項目にした。

| 記号 | 出所 | 件数 |
|---|---|---|
| O | `final-report.md` 11 節の既存の人間判断 (O1 から O15) | 15 |
| R | Recovery が報告した HUMAN_DECISION_REQUIRED の指摘 (`finding-verdicts-530-r2.json`、R-F1 から R-F19) と、0.12 節の追加 (R16 から R19) | 19 + 4 |
| N | 最終クロージャ (FEAT-001 から FEAT-006) で新たに出た判断 | 下表 |

対応表 (旧番号 → 新番号): O1→D6、O2→D3、O3→D4、O4→D9、O5→D2、O6→D5、O7→D8、O8→D12、O9→D1、O10→D2、O11→D1、O12→D3、O13→D4 (BLOCK 7 件は解消済み、REVIEW 1 件だけ残る)、O14→D7、O15→D2、R16→D5、R17→D1、R18→D3、R19→D11 と D12。R-F1 から R-F19: JA-007→D6、残り 18 件→D5。

## 2. 判断事項

各項目: 根拠 (Evidence)、推奨、代替案、影響。推奨は実装担当者の意見で、決定ではない。

### D1. 候補 34 件の内容の承認 (O9、O11、R17)

- 根拠: FIXED_IN_CANDIDATE_RECHECKED 111 件は候補ビルドでだけ解消している (`content-quality-hardening-r2/finding-verdicts-530-r2.json`)。候補は `content-quality-hardening/candidates/`、記事ごとの説明は `human-review-package/<update_id>.md`。FEAT-004 の 2 回目の変更 (候補 12 件のコード修正、43 件の文言) を含む。
- 推奨: Session A、B、C (`final-closure/audit-session-briefs.md`) の結果を見てから、記事ごとに承認または差し戻す。承認する場合は人間が新しい Approval Manifest とレジストリ登録を作る。
- 代替案: (a) 一部の記事だけ承認する。(b) すべて差し戻し、現在の公開版を維持する。
- 影響: 承認した記事だけ 111 件の修正が公開される。承認しなければ公開ページの指摘はそのまま残る。

### D2. テンプレートとレンダラーの変更の承認 (O5、O10、O15、N)

- 根拠: 読者に見える変更で、34 記事すべてのページが変わる。WP5 から WP7 の変更、第 6 回のレンダラー変更、版順ソート (`version`、`version-asc`)、メタデータのみのページの説明文、最終クロージャで追加した製品概要 (`data-section="product-overview"`) と情報源の範囲の注記 (`data-source-scope-note`)、用語集の 4 語 (Directive、Engine、Sensor、Worktree)。公式ビルドの前後差分は `content-quality-hardening-r2/render-diff-main-vs-branch.json`。
- 推奨: 一括で承認する前に Session B と C の確認を得る。
- 代替案: 項目ごとに承認する (たとえば版順ソートだけ外す)。
- 影響: マージすると公開ページがすべて変わる。部分承認ならコードの取り消しが必要。

### D3. 日本語の文体と日本語文字列 (O2、O12、R18、N)

- 根拠: `basis_i18n` 120 件の実装担当者レビュー (OK 110、FIXED 9、ESCALATE 1、`content-quality-hardening/basis-ja-review.json`)。これに 7 件を加えた 127 件のです・ます調の候補 (`content-quality-hardening-r2/basis-ja-desumasu-candidates-r2.json`、文末だけを規則で変更)。用語集の翻訳 17 件をです・ます調に変更。承認済み 34 記事の日本語にはである調が残る。
- 推奨: です・ます調に統一する。127 件は Session A で 1 件ずつ確認し、規則が作った不自然な文 (例: `する可能性があります`) を直してから採用する。ESCALATE 1 件は人間が決める。
- 代替案: である調に統一する。または混在を許す。
- 影響: どちらを選んでも、承認済み記事の新しい版と承認が必要になる。

### D4. AWS 影響の分類 (O3、O13、N)

- 根拠: 候補の `aws_impact_class` 5 件はキーワードによる提案 (R48)。報告のみの REVIEW 1 件 `AWS_IMPACT_CLASS_MISMATCH` (`aidlc-tag-v2.1.5`)。未決定 3 件 (v0.1.8、v2.11.4、tag v2.1.5) の根拠と選択肢は `content-quality-hardening-r2/aws-impact-evidence-r2.json`。BLOCK 7 件 (`MISSING_LANGUAGE_FIELD`) は解消済みで判断は不要 (`phase11-report-only-findings.json`)。
- 推奨: 3 件を根拠の CHANGELOG 行で読み、分類を決める。残る 2 件の提案も同じ方法で確認する。
- 代替案: 分類を「undetermined」のままにする。
- 影響: バッジと記事の AWS 欄の表示が変わる。

### D5. 情報源 `aidlc-release-notes` の有効化 (O6、R16、R-F2 から R-F19、判断 H-1)

- 根拠: 18 件は `contents/CHANGELOG.md` の外の本文 (他のファイル、コミット差分、GitHub リリース本文) がないと直せない。HIGH 5 件: JA-015、JA-026、JA-034、EN-004、EN-005。MEDIUM 12 件: JA-030、JA-036、EN-017、EN-018、EN-019、EN-020、EN-022、EN-023、EN-025、EN-030、EN-080、EN-085。SUGGESTION 1 件: EN-220。利用許可は UNCONFIRMED。
- 推奨: 利用条件を人間が確認するまで無効のままにする。現状は製品概要と範囲の注記で「読んでいない範囲」を読者に示している。
- 代替案: 許可を確認して有効にし、該当記事を再分析する。
- 影響: 有効にすると 18 件の修正が可能になるが、再分析、新しい版、承認が必要。

### D6. 同意バナー (O1、R-F1 = JA-007)

- 根拠: バナーが最初のビューで操作要素を覆うページが 581 件中 418 件 (`ui/phase11-acceptance/official-data-banner-enabled-dummy-id-final.json`、R10、R30)。
- 推奨: 同意方式の変更は法令と運用の判断なので人間が決める。検証できなければ現在の方式を維持する。
- 代替案: バナーの配置を変える。または分析 ID を有効にしない。
- 影響: 分析 ID を有効にする場合だけ影響する。

### D7. GA4 の拡張計測の確認 (O14)

- 根拠: スタブタグでは検索語が外部に出ないことを確認した。実際の Google タグと GA4 の設定は未確認 (R11、R47)。
- 推奨: ID を有効にする前に GA 管理者がサイト内検索の計測を確認する。
- 代替案: 拡張計測を無効にしてから有効化する。
- 影響: 確認しないと検索語が GA4 に送られる可能性が残る。

### D8. GitHub Pages の sitemap (O7)

- 根拠: sitemap と robots.txt は OPEN (G9)。
- 推奨: 公開 URL が決まってから人間が決める。
- 代替案: sitemap を出さない。
- 影響: 検索エンジンでの見つけやすさだけ。

### D9. Candidate Gate の受け入れ (O4)

- 根拠: `PHASE11_RULES` は候補生成と Draft PR の段階で Candidate Gate (`src/adp/candidate_gate.py`) として実行されるようになった。`adp.gate` は未変更 (blob `24cdebeb`)。E2E 40 件と変異テスト 18 件が通る (`wp9-quality-gate-e2e.txt`、`wp9-quality-gate-mutation.txt`)。設計は `final-closure/quality-gate-enforcement.md`。
- 推奨: Session D の確認後に受け入れる。
- 代替案: `adp.gate` 本体に組み込む (新しい gate 世代と Phase 2 の `GATE_BLOB_SHA` の更新が必要)。
- 影響: 新しい候補は Phase 1.1 の規則に通らないと公開に進めない。

### D10. OPEN 346 件の扱い (N)

- 根拠: `content-quality-hardening-r2/open-classification-r2.json`。主張単位の再分析が必要な G4 から G6 が 151 件、監査原文がないと細かく分類できない G10 が 81 件、担当のないサイト UI の G9 が 10 件、共通修正を実装済みで再監査待ちが 53 件、部分修正が 24 件。OPEN の HIGH は 0 件。
- 推奨: Session A と B で共通修正の効果を測り、G4 から G6 は次の作業として主張単位の再分析を計画する。
- 代替案: LOW と SUGGESTION の 168 件を受容する。
- 影響: このままでは目標 95 に届かない見込み (推定、未測定)。

### D11. プロンプト契約の世代 (R19 の一部、N)

- 根拠: ワイヤー ID は `agentic-analysis-prompt/v3` のままで、意味の変更を `prompt-contract-v3-s` (CURRENT) として登録した (`final-closure/prompt-contract-version.md`)。関連テスト 140 件が通る (`wp9-prompt-contract.txt`)。
- 推奨: v3-s を受け入れる。
- 代替案: v4 に上げる (strict 判定の変更、新しい generator 世代、Phase 2 のゴールデン値の更新が同時に必要)。
- 影響: v3-s なら保存済みのバンドルと実行状態はそのまま使える。

### D12. Phase 2 との統合方法とパッチ候補 (O8、R19 の一部、N)

- 根拠: 試行統合 (`phase2-trial-r3.json`)。そのままのマージで 9 件失敗、3564 件成功。パッチ候補 r3 (`phase2-patch-candidate-r3.json`) を当てると 3600 件成功、失敗 0。サイトはマージ後に Vitest 670 件成功、astro check 0 エラー、ビルド成功。
- 推奨: Phase 2 の担当者がパッチ候補をレビューし、Phase 1.1 を取り込んだ後の Phase 2 ブランチに当てる。引き継ぎ項目は最終報告の「Phase 2 引き継ぎ」を参照。
- 代替案: `phase2-compatibility.md` の A、B、C のどれかを選ぶ。
- 影響: パッチを当てないと Phase 2 側で 9 件のテストが失敗する。

### D13. 信頼アンカーの承認と台帳の形式 (N)

- 根拠: `docs/evidence/ledgers/trust-anchor.json` は CANDIDATE_UNAPPROVED (`final-closure/evidence-integrity.md` 2 節)。承認するまで、Evidence、台帳、アンカー、検証器を同時に書き換える変更は検出できない (同 7 節のリスク 1)。台帳形式 v2 (D-E3)、`registration.main_commit` が null であること、登録時だけ許した古い名前 (37 件の `.log`、`.gitattributes`、`.patch.txt`、`.mjs`)。
- 推奨: Session D の確認後、人間がベースブランチ上の 1 コミットでアンカーを承認する。
- 代替案: v1 と別の登録ファイルの組み合わせにする (Phase 2 設計の代替案)。
- 影響: 承認後はアンカーをバイト単位で固定する。

### D14. CI の変更とリポジトリ設定 (N)

- 根拠: `.github/workflows/build.yml` に `evidence-integrity` ジョブを 1 つ追加した。`permissions: contents: read` は変更なし。ワークフローを編集すれば検査を外せる (`evidence-integrity.md` 7 節のリスク 2)。CODEOWNERS や Ruleset はこの作業では変更禁止。
- 推奨: ワークフローの差分を承認し、別の作業で `.github/workflows/`、`scripts/evidence_*`、`src/adp/evidence_integrity.py`、`docs/evidence/ledgers/` にコードオーナーのレビューを必須にする。
- 代替案: 現状のまま運用し、レビューで見る。
- 影響: リポジトリ設定の変更は人間の作業。

### D15. スクリプトの安全性 (N)

- 根拠: `final-closure/script-safety-audit.md` (S-1 HIGH、S-2 MEDIUM を修正)。安全性テスト 22 件が通る (`wp9-script-safety.txt`)。独立した Security Review は未実施 (`final-closure/security-review-request.md`)。
- 推奨: Security Reviewer の判定 (APPROVE、APPROVE_WITH_CONDITIONS、REJECT) を待つ。決まったパスに書く再生成スクリプトを新規ファイル専用にするかもそこで決める。
- 代替案: 実装担当者の監査で受け入れる (推奨しない)。
- 影響: 独立レビューがないままでは安全性の主張は自己申告にとどまる。

### D16. 独立監査 A から D の実施 (N)

- 根拠: 日本語と英語の再採点、日英整合の監査、技術監査はどれも NOT_EXECUTED。手順は `final-closure/audit-session-briefs.md`。
- 推奨: 4 セッションを別々のレビュアーで実行する。監査原本を読めるセッションで行う。
- 代替案: 人間のレビューで代える。
- 影響: 実行しない限りスコアは付けられない。

### D17. 「実装担当者が読んだ 44 件」の特定 (N)

- 根拠: 依頼にある 44 件の集合が保存済みの項目と対応しない。最も近いのは WORDING_ONLY 117 件 (`reviewer-brief-r2.md` 2 節 3)。
- 推奨: 依頼者がどの 44 件かを示す。
- 代替案: この集合を使わない。
- 影響: 判定の数値は変わらない。

### D18. `artifact-hashes.json` の扱い (N)

- 根拠: 登録済みの `artifact-hashes.json` は FEAT-002 が登録前にその場で再生成した (`content-quality-hardening-r2/evidence-reconciliation.md`)。後継の `artifact-hashes-r2.json` は FEAT-005 の後の変更を含まず、`check` が MISMATCH になる。最終の索引は `content-quality-hardening-r3/artifact-hashes-r3.json`。
- 推奨: r3 を現行の索引として受け入れ、古い 2 つは履歴として残す。
- 代替案: なし (登録済み Evidence は上書きできない)。
- 影響: レビュアーは r3 で照合する。

### D19. 実ブラウザ確認の範囲 (N)

- 根拠: この作業で実行できたのは headless Chromium による 4 ページの描画確認だけ (`wp9-browser-probe.json`、PARTIAL)。以前の 581 ページの確認 (`ui/phase11-acceptance/`) は FEAT-005 以前のビルド。
- 推奨: 承認前に、製品概要と範囲の注記を含む現在の候補ビルドで実ブラウザ確認をもう一度行う。
- 代替案: 以前の結果で受け入れる。
- 影響: FEAT-005 の表示変更は実ブラウザで見ていない。

## 3. 承認しないもの

この文書は、マージ、デプロイ、公開、Draft リリース、Scheduled Task、Ruleset、Variables、GA の設定のどれも承認しない。
