# POC-04D 設計メモ

状態の凡例: **実装済み** = コードあり・テスト実行済み。**設計案** = 文書のみ。**NOT_PROVEN** = 未検証。

## 1. 役割分担

| 層 | 担当 | 状態 |
|---|---|---|
| 取得 | `scripts/poc-04d/collect.py`(決定論的、LLMなし) | 実装済み(実取得2件、合成データでテスト) |
| 分析 | Agent(A/B、集約)。ファイルに明示保存 | 設計案(Workflow未実行、NOT_PROVEN) |
| 機械検証 | `scripts/poc-04d/quality_gate.py` が `validation.json` を生成 | 実装済み(テスト実行済み) |
| 意味検証・承認 | 人間(レビュー、PR、マージ)。Workflow の外 | 設計案 |

Workflow はスクリプトを Agent に実行させるだけで、取得も検証もスクリプトが行う。Agent の報告は権威を持たない。人間がワークフロー外で Gate を再実行する。

## 2. 非公開入力と公開 Evidence の分離

- 非公開: `<repoの隣>/.adp-private-runs/<run_id>/`(権限 0700、リポジトリ外、git 管理外)。`run.json`、`source-<id>.json`(原文を含む)、`raw/`(生HTTP本文)、`analysis-*.json`、`aggregate-*.json`、`validation.json`。
- 公開: `docs/evidence/phase-0/poc-04d/`。メタデータ、ハッシュ、テスト結果、設計のみ。原文全文と生レスポンスは含めない。
- 場所の理由: このサンドボックスでは `/tmp` と `/dev/shm` はコマンドごとに消え、`/projects` 直下は読み取り専用で、永続的に書けるのは `/projects/sandbox` 配下だけだった。`collect.py` はリポジトリの内部(`.git` を持つ祖先)を拒否する。
- 実行ID `YYYYMMDDTHHMMSSZ-<8hex>` ごとにディレクトリを分け、既存IDへの書き込みは失敗する。成果物の `run_id` と更新時刻も Gate が確認する。
- 注意: 非公開ディレクトリは workspace 直下にあるため、セッションの Files に表示される可能性がある(コミット対象ではない)。

## 3. データモデル(`update-schema.json`)

- 1更新 = 1レコード。Update ID は `製品-種別-正規ソースキー`(URLパスまたはタグ)から生成する。タイトルや本文には依存しないため、記事が更新されても ID と Discussion の関連付けは変わらない。
- `discussion.key` = Update ID。`discussion_id` は Discussion が実在するまで `null`。AI 生成物で非 null なら Gate が拒否する。日英で同一のDiscussionを使う。
- 製品カテゴリ(`primary_category` + `related_categories`)と変更種別(`change_types`)は別属性。カテゴリは `registry.json` で管理し、追加はレジストリ編集で行う。
- 未分類の Kiro 更新は `primary_category = null` で保持し、製品表示(Kiro全体)には含まれ、`General` カテゴリには含まれない(テスト済み)。
- 表示は同一データから導出する: Overview = 全件、Product = 製品で絞り込み、Category = 主または関連カテゴリで絞り込み(`select_view`、テスト済み)。
- 日付は `{value, precision, source}`。公開日、更新日、HTTP `Last-Modified`、取得日時(`retrieved_at`)は別属性。日付のみの場合は時刻を補完しない。
- 分析レベルに応じて必須項目が増える(1 Archived は最小、2 で日英サマリ、3 で影響・注意事項、4 で `cross_check`)。

## 4. 状態管理

- `pipeline_stage`: `COLLECTED` / `ANALYZED` / `CROSS_CHECKED`(スクリプトまたは AI)。`CROSS_CHECKED` は二重分析の完了を表し、人間の承認ではない。未解決の確認事項(`human_review_items`)と両立する。
- `review_status`: `REVIEW_REQUIRED`(AI成果物で許可される唯一の値)、`VALIDATION_FAILED`(Gate が推奨する値。成果物には書かせない)、`APPROVED`、`PUBLISHED`。
- `APPROVED` / `PUBLISHED` は、人間の `approval` / デプロイの `publication` 記録を伴う場合だけスキーマ上有効。実行ディレクトリ内の AI 成果物に現れたら Gate が拒否する(テスト済み)。
- 人間による承認の記録、公開成功の確認(例: GitHub Actions の成功)は未実装(設計案)。

## 5. Quality Gate の範囲

実装済み(機械的): 成果物の存在と非空、JSON構文、スキーマの部分集合による検証、状態値、Update ID の整合・重複、入力 SHA-256、生レスポンス SHA-256、マニフェストの整合、収集済みメタデータ(title、version、published_date、updated_date、release_status、primary_category、related_categories、source_type、retrieved_at、source_metadata〔source_commit を含む〕)が分析結果で変更・補完されていないこと(null は null のまま)、成果物パスの境界(絶対パス・`..`・シンボリックリンク・実行ディレクトリ外を、内容を読む前に拒否。マニフェストの `raw_file` は期待パスと照合)、実行ID一致、更新時刻による再利用検出、孤立成果物、A/B 両方の存在と相違、集約が引用するハッシュの実在、根拠参照の存在、FACT の根拠必須、抜粋が原文に実在すること、INFERENCE の `basis`、UNSUPPORTED/CONTRADICTED の公開禁止、日英トークン一致(バージョン、PR番号、`識別子`)、製品とカテゴリの整合、Discussion ID の捏造禁止、AI による APPROVED/PUBLISHED の拒否。

PR #2 の独立監査で見つかった2点(収集済みメタデータの照合不足、成果物パスの境界未検証)は修正済み。回帰テストを追加した(テスト数は `test-results.txt` を参照)。収集値は確定値であり、LLM が書き換える設計にしない。カテゴリの補完が必要になった場合は、収集値を上書きせず、将来 `suggested_categories` のような別属性で提案する(設計案、未実装)。

パス境界の制約: 標準ライブラリによるパス検査のみで、OSレベルのアクセス分離ではない。チェックと読み取りの間に差し替えられる競合(TOCTOU)は防げない。Gate はシンボリックリンクを一律に拒否し、辿らない。

未検証・非対象: 完全な JSON Schema 準拠(標準ライブラリの部分実装。`format` は未適用)、事実の正確性、翻訳品質、推論の妥当性、実行モデルの確認(`NOT_PROVEN`)、改ざん耐性(下記)。

SHA-256 は内容の一致を示すだけである。マニフェストの期待値を外部(人間が転記した Step 1 の出力など)で記録していない場合、Gate は `NOT_ANCHORED` の警告を出し、`--require-anchor` で失敗扱いにできる。

## 6. 分析レベルと運用方針

| レベル | 内容 | 方針 |
|---|---|---|
| 1 Archived | タイトル、公開日、カテゴリ、URL | 過去データの初期取り込み |
| 2 Summarized | 日英サマリ、変更内容 | 過去データの段階的な補完 |
| 3 Analyzed | 影響、セキュリティ、互換性 | 公開後の新規更新の基本(単一モデル) |
| 4 Cross-checked | 異なるモデル系列による独立分析と集約 | 重要機能、セキュリティ、Breaking Change、品質警告のある Preview |

- 初期リリースでは過去データの網羅を必須としない。公開後の新規更新の正確性、継続性を優先する。
- 単一モデル構成: `poc-04d-single-model.workflow.yaml.example`(設計案)。Multi-Model が使えない場合も、スクリプト検証と人間レビューで運用できる。
- 既存契約内のクレジット消費は運用コストとして、POC-05 で実測する(未計測)。
- Scheduled Tasks からの起動は POC-05 で検証する(今回は未実施)。実行IDと `run_root` は入力で渡すため、固定パスには依存しない。

## 7. 未解決・NOT_PROVEN

- `poc-04d-analysis.workflow.yaml` は Kiro に受理されるか未確認(`run_workflow` 未呼び出し)。YAML構文とテキストレベルの確認のみ。
- `gpt-5.6-sol` / `claude-sonnet-4.6` の利用可否と実行モデル。
- Agent のファイル読み書き制限は指示のみで、技術的に強制されない。A と B のファイルシステム分離は NOT_PROVEN。
- Agent が非公開ディレクトリ(workspace 直下)へ書けるか、`wf-planner` / `wf-review-aggregator` の権限で足りるか。
- 公式 `artifacts` は使っていない。パスが workspace ルートに制限される可能性があり、挙動を確認できていないため。
- ブランチ保護や Ruleset による強制は未検証。マージ権限は人間側の運用に依存する。
- Workflow は 2 件の更新のID固定(POC用)。更新数が変わる場合の動的な展開は設計案のみ。
- 既存 POC-04C の `audit-report.md` は転載量の問題があるため、将来のコミット対象から除外する必要がある。今回は保全のみで、除外設定は人間が行う。
