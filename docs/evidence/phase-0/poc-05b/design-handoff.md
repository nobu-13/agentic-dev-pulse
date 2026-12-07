# Phase 0 / POC-05B 本体開発(Phase 1)への設計引き継ぎ

対象リポジトリ: nobu-13/agentic-dev-pulse
基準 main HEAD: `de4cd8cd801b20b3cd35f7ba6b46c66204f9fd7e`

状態の凡例: **MUST** = Phase 1 の確定要件。**設計案** = 文書のみで未実装。**実機検証済み** / **NOT_PROVEN** / **UNKNOWN**。本書の内容は、設計案を含む。実装済みとして扱わない。

## 1. 前提

- 初期対象は **Kiro** と **AI-DLC**。
- 将来の追加対象は **AWS**、**Claude**、**Claude Code** など、Agentic Engineering 関連の製品・技術・サービス。
- 特定製品に特化した専用システムにしない。製品の追加で、既存製品の処理、Workflow、データモデル、UI、テストを大きく変更しない構成を目指す。
- 既存の Adapter で対応できる情報源は、設定の追加を中心に登録できる構造とする。新しい取得方式や固有の解析が必要な場合に限り、Adapter を追加・拡張する。
- Multi-Model は品質向上の手段で、初期公開の必須条件ではない。単一モデル、決定論的な検証、人間によるレビューの代替運用を可能にする。

## 2. Phase 1 の MUST 要件

| 要件 | 内容 |
|---|---|
| Product Registry | 製品の定義(ID、名称、日英の表示情報、説明、カテゴリ、表示順、有効・無効、公式サイト、分析ポリシー)を一元管理する。製品名を共通処理や UI にハードコードしない。無効化した製品の過去データを自動で削除しない。 |
| Category Registry | カテゴリを製品ごとに管理する。複数カテゴリ、未分類の保持、表示順、有効・無効に対応する。未分類のデータも、製品全体と Overview から欠落させない。 |
| Source Registry | 情報源の定義(ID、製品 ID、URL、種別、Adapter ID、既定カテゴリ、カテゴリの対応、取得頻度、分析ポリシー、優先度、有効・無効、処理件数の上限)を、製品の定義と分離して管理する。信頼する情報源は、レビュー済みの設定で管理し、実行時の外部コンテンツから自動で追加しない。 |
| Source Adapter Layer | 取得方式(RSS、Atom、GitHub Releases、HTML、JSON API など)ごとに共通化する。HTTP 取得、タイムアウト、エラー分類、ETag、Last-Modified、Content Hash、Canonical URL、取得結果の正規化を共通処理にする。HTML や API に固有の処理は、Adapter 固有の Parser に閉じ込める。外部コンテンツをコードや命令として実行しない。 |
| Common Data Model | すべての製品と情報源の情報を共通モデルに正規化する。Update ID はタイトルや本文の変更で変わらない。製品追加による ID の衝突を防ぐ。情報源内の重複排除と、異なる情報源間の関連付けを区別する。 |
| **Source Completeness Gate** | 取得結果が一次情報を十分に保持していることを検証する(§3)。**MUST。** |
| **Source Inventory** | 一次情報の重要項目に識別子を付与し、分析と集約での Coverage を追跡する(§4)。**MUST。** |
| Common Analysis Engine | 分析処理を製品に依存させない。FACT、INFERENCE、UNKNOWN、UNSUPPORTED、CONTRADICTED の5分類を維持する。製品固有の観点は、設定または拡張ルールで管理する。製品追加のたびに Workflow を複製しない。 |
| **Analysis Coverage Gate** | 分析と集約が、重要項目を維持していることを検証する(§5)。**MUST。** |
| Deterministic Quality Gate | 共通検証(構造、必須属性、Update ID、重複、ハッシュ、Source Metadata Integrity、Artifact Path Boundary、日英の整合、根拠参照、状態遷移、AI による承認・公開の自己判定の防止)と、製品・情報源固有の検証を分離する。製品追加で、既存製品の品質保証を弱めない。 |
| Human Gate | AI は承認も公開もしない。承認は人間が行い、公開は信頼できるデプロイの結果でのみ記録する。 |
| Dynamic UI | Overview、Product、Category の3階層を、Registry に基づいて生成する。製品追加のための個別画面を作らない。同一の Update ID は、表示や言語に関わらず、同じデータと Discussion を参照する。 |
| Scheduling and Cost Control | 製品・情報源ごとに、有効・無効、取得頻度、分析レベル、Multi-Model の利用条件、処理件数の上限、再試行方針を設定できる。特定の情報源の失敗が、無関係な製品の更新を止めない。ただし、失敗を成功扱いにしない。重複実行、競合書き込み、無制限の再試行、無制限のクレジット消費を防ぐ。 |

## 3. Source Completeness Gate(MUST、設計案)

POC-05B2 で、Kiro のチェンジログの箇条書きが欠落しても、Parser も Quality Gate も検出できなかった(`source-completeness-report.md`)。

- **共通検証**(全製品共通): 見出しだけで中身がない状態、複数の取得経路(DOM と埋め込みデータなど)の整合、折りたたみや遅延描画の領域が空のまま残っていること、取得した項目数と構造上の項目数の対応、Parser が想定する構造の変化の検知。
- **Adapter 固有検証**: 製品ごとのセクション名や構造は、Adapter の設定として持つ。共通 Gate に、特定製品の構造を書かない。AWS や Claude の追加は、固有ルールの追加で拡張する。
- すべての製品に同じセクション構造を強制しない。文字数の閾値だけで網羅性を保証しない。公式記事の形式変更を検知できるようにする。
- 警告(今回の `collapsed_sections_without_content:N` など)を、情報源ごとの設定で失敗または `REVIEW_REQUIRED` に昇格できるようにする。

## 4. Source Inventory(MUST、設計案)

- 一次情報から、重要項目(警告、失敗したジョブ、PR、コミット、バージョン、変更項目、リンク付き項目)を決定論的に抽出し、識別子を付与する。
- 識別子は、Update ID を含み、本文の軽微な変更で変わらない規則とする(具体的な形式は Phase 1 で決める)。
- 分析の主張と、集約の主張は、対応する Inventory の識別子を参照する。省略は「意図的な省略」として明示し、単なる欠落と区別する。
- 識別子の存在は、意味的な正確性を保証しない。人間による確認を維持する。

## 5. Analysis Coverage Gate(MUST、設計案)

POC-05B2 で、`Linux / result` と `Windows / opencode` が A、B、Aggregate のすべてで欠落したが、検出されなかった(`analysis-coverage-report.md`)。

- 各分析が参照した Inventory 項目を、機械可読な形で記録する。
- Aggregation 後も、重要項目が維持されていることを、項目単位で照合する。日本語と英語の両方に存在するかも確認する。
- 重要な警告、Breaking Changes、セキュリティ関連の項目は、欠落を失敗扱いにする。
- 未解決の項目は、人間による確認事項に自動で追加する。
- 全文の要約は要求しない。構造的な網羅性(機械)と、意味的な網羅性(LLM または人間)を分ける。LLM の自己評価のみで網羅性を保証しない。
- 根拠の弱い推論(一次情報にない対象を含む INFERENCE、誤った出典)の検出方法は、別途検討が必要(Phase 1 の課題)。

## 6. Workflow に関する引き継ぎ

- 実行能力として確認できたこと(実機検証済み): `wf-planner` による shell 実行、ファイルの読み書き、排他的作成、並列ステップの `joinPolicy: all`、2つの `modelId` の指定での完了。
- `wf-review-aggregator` は、POC-05B1 で shell が使えないと報告された(エージェントの自己申告。ツール定義は未確認)。Aggregation には `wf-planner` を使う前提で設計する。
- 更新ごとにステップを追加する方式は、拡張性要件に反する。共通スクリプトによる処理対象の振り分けや、更新単位で共通 Workflow を実行する方式を検討する(設計案)。公式仕様で未確認の機能(動的なステップ生成など)を、利用可能と仮定しない。
- Scheduled Tasks との連携(Workflow の起動、`modelId` の有効性、結果の回収)は未検証(POC-05C)。
- 実行モデルの客観的証明、Manifest の外部アンカー、書き込み境界、TOCTOU、並行実行の防止は未解決(POC-07)。

## 7. 既知のハードコードと技術的制約(拡張を妨げるもの)

- `scripts/poc-04d/collect.py` の取得対象(Kiro のチェンジログ1件、AI-DLC のリリース1件)が、コードに固定されている。Source Registry への置き換えが必要。
- `scripts/poc-04d/registry.json` は、Kiro と AI-DLC の2製品のみ。AI-DLC のカテゴリは空で、`primary_category` が `null` になる前提で UI を設計する必要がある。
- `poc-05b2-e2e` の Workflow は、Update ID 2件、取得対象、Quality Gate のハッシュを固定している(検証用)。
- Next.js の埋め込みデータ(Flight Payload)の解析は、Kiro 固有 Parser に閉じ込める。共通基盤を、特定製品の HTML 構造に依存させない。現在の実装は `collect.py` 内にあり、Adapter 固有 Parser として分離する作業が必要。
- Quality Gate の `META_FIELDS` などは、現行のデータモデルに依存している。製品固有の検証は、共通 Gate から分離する必要がある(未着手)。

## 8. 検証用 Workflow の扱い

`.kiro/workflows/` の3つの検証用 Workflow は、Phase 0 の実機検証の記録である。Phase 1 の本番用 Workflow ではない。本番用は、共通 Workflow と Registry に基づいて、別途設計する。
