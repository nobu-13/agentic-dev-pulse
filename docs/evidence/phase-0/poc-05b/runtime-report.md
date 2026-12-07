# Phase 0 / POC-05 Workflow ランタイム検証レポート

対象リポジトリ: nobu-13/agentic-dev-pulse
基準 main HEAD: `de4cd8cd801b20b3cd35f7ba6b46c66204f9fd7e`
作業ブランチ: `poc/05b-workflow-runtime`

状態の凡例: **実機検証済み** = 実際に実行して結果を確認した。**静的確認済み** = コードや定義を読んで確認した。**設計案** = 文書のみ。**NOT_PROVEN** = 証明できていない。**NOT_ANCHORED** = 外部アンカーなし。**UNKNOWN** = 取得できなかった。

## 1. 重要な注意: 検証用 Workflow であること

本書が扱う3つの Workflow(`poc-05b1-smoke`、`poc-05b1-r1-aggregation`、`poc-05b2-e2e`)は、**Phase 0 のランタイム検証専用**であり、本番運用向けではない。

- `.kiro/workflows/` 配下に置かれると Kiro が実行可能な Workflow として検出し得る。誤って定期実行や本番処理に使わないこと。
- `poc-05b2-e2e` は、Update ID 2件、取得対象2件(Kiro CLI 3.8.1 のチェンジログ、AI-DLC の特定リリース)、Quality Gate のハッシュ(期待値)を固定している。汎用の収集・分析基盤ではない。
- 実行すると外部 HTTP 取得(収集ステップのみ)、非公開実行ディレクトリへの書き込み、複数モデルの呼び出し(クレジット消費)が発生する。
- 実行モデル、外部アンカー、意味的な分析品質は未検証である(後述)。

## 2. 各 POC の目的と判定

| POC | 目的 | Workflow ID | 判定 |
|---|---|---|---|
| POC-05A | 実行環境と Workflow 機能の事前確認(Workflow は実行しない) | なし | 条件付き PASS |
| POC-05B1 | 最小構成 Workflow の実行能力確認(合成データ) | `wf_8d575370e74eba19` | **FAIL** |
| POC-05B1-R1 | POC-05B1 の失敗箇所(Aggregation)のみを `wf-planner` で再検証 | `wf_7ee54c657472322a` | PASS |
| POC-05B2 | 実際の公式アップデート2件を使う 8 ステップのエンドツーエンド検証 | `wf_da55507984e5ce49` | 実行能力は条件付き PASS。分析品質と取得の網羅性は **PARTIAL** |
| POC-05B2-R1 | 取得漏れと分析漏れの原因調査、Parser 修正 | 実行なし | 条件付き PASS |

POC-05B1 の FAIL 記録は維持する。POC-05B1-R1 が成功しても、POC-05B1 の Workflow が一度の実行で成功したことにはならない。

## 3. POC-05A

- Workflow、Scheduled Tasks、Autonomous は実行していない。
- Kiro の表示値(推定値、確定請求額ではない): Est. Credits Used 1.30、Elapsed Time 1m 26s。
- 手順逸脱が1件あった。環境確認中に、Kiro 内部ディレクトリ(認証関連の名前を含む)直下のエントリ名を一覧した(ファイルの中身は読んでいない)。以降の POC では当該領域の一覧取得と探索も禁止した。

## 4. POC-05B1(FAIL)

構成は、Prepare、並列の Analysis A / B、Aggregation の 4 ステップ。

| ステップ | エージェント | 指定モデル | 結果 |
|---|---|---|---|
| prepare | `wf-planner` | 親から継承 | 成功 |
| analysis-a | `wf-planner` | `claude-sonnet-4.6` | 成功 |
| analysis-b | `wf-planner` | `gpt-5.6-sol` | 成功 |
| aggregation | `wf-review-aggregator` | 親から継承 | **失敗** |

- Aggregation は、「このステップには shell ツールがなく、SHA-256 計算と排他的ファイル作成ができない」と**エージェント自身が報告**して失敗した。成果物 `smoke-aggregate.json` は作成されていない。
- `wf-review-aggregator` のツール定義そのものは未確認である。すべての環境で shell が使えないとは断定しない(NOT_PROVEN)。
- 成功した3ステップの成果物は、親セッションから独立に検証した(実機検証済み): 入力ファイルの内容とハッシュ、A/B の JSON 構文、`run_id`、`analysis_id` の区別、入力ハッシュの一致、結果 `0.0.0-test` の一致。

## 5. Aggregation 失敗と対策(POC-05B1-R1)

- 対策として、Aggregation のエージェントを `wf-planner` に変更し、Python 標準ライブラリのみのスクリプトで、読み取り、SHA-256 計算、照合、排他的作成(`open(path, "x")`)を行った(実機検証済み)。
- 入力は、POC-05B1 の既存4成果物(読み取り専用)。出力は新規ディレクトリの `smoke-aggregate.json` のみ。既存実行ディレクトリへの書き込みはなかった。
- 独立検証で、新旧の `run_id` の整合、入力と A/B のハッシュ、`result_match`、`result`(`0.0.0-test`)を確認した。
- 排他的作成が既存ファイルを拒否する異常系は、検証していない(NOT_PROVEN)。

## 6. POC-05B2(8 ステップ)

`wf_da55507984e5ce49` は全体ステータス `completed`。実行は1回で、再試行はない。

| # | ステップ | 指定モデル | 結果 |
|---|---|---|---|
| 1 | source-collection | 親から継承 | 完了(終了コード 0、2件取得) |
| 2 | analysis-a-kiro | `claude-sonnet-4.6` | 完了 |
| 3 | analysis-b-kiro | `gpt-5.6-sol` | 完了 |
| 4 | analysis-a-aidlc | `claude-sonnet-4.6` | 完了 |
| 5 | analysis-b-aidlc | `gpt-5.6-sol` | 完了 |
| 6 | aggregate-kiro | `claude-sonnet-4.6` | 完了 |
| 7 | aggregate-aidlc | `claude-sonnet-4.6` | 完了 |
| 8 | quality-gate | 親から継承 | 完了(終了コード 0) |

- 分析4件は `joinPolicy: all` の並列、集約2件も `joinPolicy: all` の並列として実行された。全ステップで `wf-planner` を使用した。
- Quality Gate 前の安全確認(パスと配下のシンボリックリンク、想定ファイルとの完全一致、`validation.json` の未存在、3秒間の変化なし、`quality_gate.py` のハッシュ)は `SAFETY_CHECK_PASSED`。これはベストエフォートの確認であり、TOCTOU や OS レベルの分離を保証しない。
- 実行ディレクトリには、通常ファイル12件とサブディレクトリ1件(`raw/`)が存在する。
- 取得結果の概要(実機検証済み): Kiro は HTTP 200、公開日 `2026-12-01`、バージョン `3.8.1`、カテゴリ `CLI`。AI-DLC は HTTP 200、`prerelease`、公開日 `2026-12-07T02:26:29Z`。修正前の Parser による Kiro の本文は345文字で、詳細が欠落していた(`source-completeness-report.md` を参照)。

## 7. Quality Gate の結果(POC-05B2)

- 終了コード 0、`overall: PASSED`、checks 521、failed 0、warnings 1。
- 警告1件は `manifest.anchor`(外部記録された Manifest ハッシュなし、NOT_ANCHORED)。
- 2件の Update とも `recommended_review_status` は `REVIEW_REQUIRED`。`APPROVED` と `PUBLISHED` は使用していない。
- `validation.json` の `artifact_sha256` は11件で、`validation.json` 自身を含まない。実ファイルのハッシュと不一致は0件だった。
- Gate 自身の `coverage` が示すとおり、意味的な検証(事実性、翻訳品質、推論の妥当性)、モデルの検証、ペイロードの網羅性は実施されない。Gate の PASSED は、取得の網羅性や分析の網羅性を保証しない(`analysis-coverage-report.md` を参照)。

## 8. Manifest Integrity

- Manifest SHA-256(`run.json`): `77bb1b8ec3522db54b51993175fa1aa09fb3a1bb78f0db4631821dcb85488b77`。実ファイルのハッシュと一致した。
- ただし、親セッションがこのハッシュを受け取ったのは Workflow の完了後だった。分析完了後に初めて得たハッシュは事前アンカーではない。**NOT_ANCHORED**。
- 外部アンカーの仕組みは POC-07 で検証する。

## 9. モデル検証の制約

- 「異なる `modelId` を指定したステップが成功した」ことと、「実際に異なるモデルが使われた」ことは別である。
- `inspect_workflow` の出力に、実行モデルを示す客観的なメタデータはなかった。成果物の `model_claim` は全て `null`(自己申告もなし)。
- 実行モデルの客観的証明は **NOT_PROVEN**。
- 分析内容の違い(例: Kiro の changes が A は7件、B は2件)は、独立した生成を示唆するが、モデルの証明にはならない。

## 10. 固定スクリプトと LLM の役割分担

| 処理 | 担当 |
|---|---|
| メタデータのコピー、SHA-256 計算、事前チェック、JSON 保存(排他的作成) | Python 標準ライブラリの固定スクリプト |
| 分析内容、日英サマリ、推論、A/B の比較、集約内容、人間による確認事項 | LLM |
| 最終の機械検証 | `quality_gate.py` |

Workflow 定義には、更新固有の内容(公式記事の本文、個別の変更内容、結論)は含まれていない(静的確認済み)。分析内容は起動前から固定されていない。

## 11. コスト・実行時間

| POC | 推定クレジット | 実行時間 |
|---|---|---|
| POC-05A | 1.30(Kiro 表示値、推定) | 1m 26s |
| POC-05B1 | UNKNOWN | UNKNOWN |
| POC-05B1-R1 | UNKNOWN | UNKNOWN |
| POC-05B2 | UNKNOWN | UNKNOWN |
| POC-05B2-R1 | モデル呼び出しなし(UNKNOWN: 使用量の確認は人間) | UNKNOWN |

- `inspect_workflow` の出力には、時間とクレジットが含まれなかった。Kiro Web の使用量表示から、人間が取得する必要がある。
- 参考: POC-05B2 の成果物の更新時刻から見た目安は、起動から `validation.json` 生成まで約2分20秒。これは公式の計測値ではない。
- 公式モデル表の倍率では、`gpt-5.6-sol` は 4.4x、`claude-sonnet-4.6` は 1.3x である(公式ドキュメントの値、実測ではない)。

## 12. 確認済み成果物のハッシュ(非公開実行ディレクトリ)

内容は公開しない。以下はハッシュのみである。

**POC-05B1** (`poc05b1-20261207T100609Z-2444a21d`、通常ファイル4件)

| ファイル | SHA-256 |
|---|---|
| `smoke-input.txt` | `e31a2e387c600d70a94762fce46cfc50d3f09cb296396bd11a6016b555d03033` |
| `smoke-input.sha256` | `173929f9b89a7dfb642295a0d565a718a587ad8a9533cf2bff0e9b8bafe340e7` |
| `smoke-analysis-a.json` | `ac4ca81d26249f0aca7a9ddde5f908837dbefed898fb21e4abece1dd84711da1` |
| `smoke-analysis-b.json` | `fe5b9ffe854526bdcc79baba469d410cd35d91736ddc4e4d07c31917920c1f97` |

**POC-05B1-R1** (`poc05b1r1-20261207T101109Z-9aac557e`、通常ファイル1件)

| ファイル | SHA-256 |
|---|---|
| `smoke-aggregate.json` | `756234f5aa1e97dbb5088662ce8f5fcfd9c23ed56ef16b80b559c31f72a32aa2` |

**POC-05B2** (`20261207T101728Z-2379d03c`、通常ファイル12件とサブディレクトリ1件)

| ファイル | SHA-256 |
|---|---|
| `run.json` | `77bb1b8ec3522db54b51993175fa1aa09fb3a1bb78f0db4631821dcb85488b77` |
| `source-kiro-changelog-cli-3-8-1.json` | `0eeec78df4968226d269fd81f8a4a3075d9f02b041eb318f113190ea3d413521` |
| `source-aidlc-release-v2.11.6-preview.20261206.1.json` | `1cd79d984aca86abfb9d6f99b87ad1d3f5a526a7e664f3057300356303dbe0c5` |
| `raw/kiro-changelog-cli-3-8-1.raw` | `2413e4e454d69bf9206e97eb034f06f453addd47f67bc6457453d84c604c0c75` |
| `raw/aidlc-release-v2.11.6-preview.20261206.1.raw` | `61801697aaec695c7557a41b4eee6bc77f05deba30000c3803fb2f22ae2de40a` |
| `analysis-a-kiro-changelog-cli-3-8-1.json` | `2775dc19df1949c243c15145f9414d48903e614ee3f3a8c37c346acdb1409ecf` |
| `analysis-b-kiro-changelog-cli-3-8-1.json` | `6526978be95a54bf498ed82a37b640ffc004085359a0fe798bbd54d67fb792e6` |
| `analysis-a-aidlc-release-v2.11.6-preview.20261206.1.json` | `3d77a44f6506cec9b15e0153ec258aa361d33e43dce2064d32ca38e41ed0d6ee` |
| `analysis-b-aidlc-release-v2.11.6-preview.20261206.1.json` | `93323b6a38c67754c0a9f1a78fbdbd97e022beaa783496951c25d5bad6a826ea` |
| `aggregate-kiro-changelog-cli-3-8-1.json` | `8faeaa6fe6a2c5cc76096b310f46b5db0e6a9f27f9c62e08a79566d2b1c9342b` |
| `aggregate-aidlc-release-v2.11.6-preview.20261206.1.json` | `402087f9c4e51ef59153cc0c464c785e193355ecce560cfe852a9f6b5de54f86` |
| `validation.json` | `1f5b579543a06e1e878bb7f69ef38c9bec3810c97be06b6fd80805ba6977e109` |

収集した本文の SHA-256(`content_sha256`): Kiro `feb5355abc3bee94d908139b9113ef0d2b49510d0c28c966d4848c4ac011beb1`(修正前 Parser の345文字の本文)、AI-DLC `d0efc0d6992a7a456137cd5f37e4c8d62fe10054442e0b7e81bf582792e083cc`。

## 13. 技術的制約(未検証事項)

- 書き込み範囲、ネットワーク範囲、読み取り範囲の制限は、プロンプトによる指示である。技術的に強制されていることは確認していない。
- 排他的作成が既存ファイルを拒否する異常系は未検証。
- `validate_workflow` はこのセッションのツール一覧になく、使用できなかった。Workflow 定義は、静的確認(構造、ID、テンプレート変数、埋め込みスクリプトのコンパイル)と、ランタイムでの受理で確認した。
- POC-07 の残存課題: `validation.json` の書き込み境界、実行ディレクトリ自体のシンボリックリンク、TOCTOU、Manifest の外部アンカー、エージェントの技術的アクセス制限、Branch Protection、並行実行と競合防止。
- Scheduled Tasks との連携は未検証(POC-05C)。
- 最初の Workflow 起動の直後から、リポジトリ内に空の `.kiro/settings/permissions.json` と `permissions.yaml`(各0バイト)が出現した。生成元は未確認で、コミット対象外である。

## 14. 訂正事項

1. **AI-DLC の分析漏れ。** POC-05B2 の初回報告では、Aggregate が `Windows / opencode` を扱ったと記載したが、誤りだった。正しくは、`Linux / result` と `Windows / opencode` の2項目が、Analysis A、Analysis B、Aggregate のすべてで欠落している。これらは一次情報に存在する。詳細は `analysis-coverage-report.md` を参照。
2. **成果物件数。** POC-05B2 の実行ディレクトリは、通常ファイル12件とサブディレクトリ1件(`raw/`)である。初回報告の「13エントリ」「11ファイル」という記述は不正確だった。`validation.json` の `artifact_sha256` は11件で、`validation.json` 自身を含まない。
3. **固定スクリプトの役割。** 初回報告の「分析と集約の成果物は固定スクリプトで生成する」は誤解を招く。成果物の骨格(メタデータのコピー、ハッシュ計算、機械的検証、JSON 保存)を固定 Python スクリプトが担当し、分析内容、日英サマリ、推論、集約内容は LLM が生成した。
