# Phase 1 M1-WP3: 基本設計

- ステータス: `IMPLEMENTED_PENDING_HUMAN_REVIEW`
- 基準: `operational-design.md`、`requirements.md`(同じディレクトリ)、`source-eligibility.md`
- ラベル: VERIFIED / REPORTED / INFERENCE / UNKNOWN(`requirements.md` と同じ)

## 1. 技術スタック

| 層 | 技術 | 備考 |
|---|---|---|
| 収集、分析の補助、Gate | Python 3.11、標準ライブラリ。テストは pytest | 既存 PoC(`scripts/poc-04d`、`scripts/poc-07c`)を整理して移行 |
| サイト | Astro と TypeScript(`site/`) | 決定 D-1。Python が出力する JSON を読む静的ビルド |
| CI と公開 | GitHub Actions、GitHub Pages(Actions 方式) | Pages の有効化は M4 で人間が行う |
| コミュニティ | GitHub Discussions と giscus | M6。有効化は人間が行う |
| 分析の実行 | Kiro Web の Scheduled Task(Agent)。Agent は分析と文章生成のみを担い、判定は決定論的なスクリプトが行う | M6 で設定 |

### 1.1 UI 技術の比較と決定(R51)

| 観点 | Python の静的生成 | Astro と TypeScript |
|---|---|---|
| 多言語 | 自前 | 公式の i18n ルーティング(REPORTED。M4 で文書を確認) |
| 再利用 | テンプレートの部品化 | コンポーネント |
| 依存 | なし | Node とロックファイル。更新の管理が増える |
| Pages | Actions で可能 | 公式の Action(`withastro/action`、REPORTED) |
| 境界 | 同一言語 | JSON の契約で分離 |

決定: Astro と TypeScript。依存管理のコストは、ロックファイルのコミットと `npm ci`、依存の更新を月次の人間の確認にすることで受け入れる。npm レジストリへの到達は確認済み(`npm view astro version` が成功)。この決定は人間のレビューで覆せる。覆す場合、境界(JSON)は変わらないため、`site/` のみの差し替えで済む。

## 2. 全体構成

```
sources.json (Source Registry) ----+
packages/<id>/package.json         |
packages/<id>/quality.json         v
           +---------------- Collector (Python) ----------------+
           |  Registry Gate -> Adapter -> Source Inventory      |
           |  -> Source Completeness Gate -> Normalization      |
           |  -> Change Detection -> plan.json                  |
           +--------------------------+-------------------------+
                                      | temp dir (outside repo, never committed)
                                      v
                        Analysis (Agent, session only)
                                      v
              Run directory build -> Quality Gate (extended C-5)
                                      v
        GitHub Delivery (REST): branch -> write -> read-back -> PR -> dup check
                                      v
                        Operational Logging (Issue)
 human review + merge
                                      v
      Actions: site data export (Python) -> Astro build -> Pages
```

## 3. コンポーネント

| コンポーネント | 責務 | 入力 | 出力 | 既存資産 |
|---|---|---|---|---|
| Source Registry | 情報源、利用条件、有効化の管理。スキーマ検証と不変条件の検査 | `sources.json` | 検証済みの情報源の集合 | 新規 |
| Adapter | 情報源ごとの取得と解析。固有 Parser は内部に閉じる。`endpoints` 外を取得しない | 情報源の設定 | 候補更新(中間表現)と取得メタデータ | `collect.py` を分割 |
| Inventory | 情報源で見えた更新の一覧(識別子、日付、URL、Hash) | Adapter 出力 | `inventory.json`(一時領域) | 05B の MUST |
| Collection | 取得、条件付き GET、Rate Limit の遵守、失敗の分類 | Adapter | 生データ(一時領域のみ) | `collect.py` |
| Source Completeness Gate | 必須情報源の正常性とパッケージの状態の判定 | Inventory | `COMPLETE`、`COLLECTION_PARTIAL`、`COLLECTION_FAILED` | 新規 |
| Normalization | 本文の正規化と `content_sha256` の計算。原文は保存しない | 生データ | 正規化テキスト(一時領域)と Hash | `collect.py` |
| Change Detection | 公開済みと Open PR と孤立ブランチに対する判定と重複排除 | 候補、GitHub の状態 | `plan.json` | `count_new_updates` を置換 |
| Analysis | 日英サマリ、技術分析、`usage_guidance`、主張の分類 | 一時領域の正規化テキストと設定 | 更新レコード案 | 04D 分析指示 |
| Quality Gate | スキーマ、Hash、根拠、`plan.json` との整合、許諾、重大度 | Run ディレクトリ | PASS、REVIEW、BLOCK | `quality_gate.py`、07C `publication_gate.py` |
| GitHub Delivery | REST でブランチ作成、書込み、読み戻し、PR、重複の再確認 | 合格した Run | PR、結果 | 07C の `SimulatedRemote` と同じメソッド |
| Operational Logging | 実行結果の Issue 投稿と失敗の Issue | 実行結果 | Issue | 新規 |
| Static Site Generation | 公開レコードからサイト用 JSON を出力し、Astro でビルド | `data/` | `site/dist` | 新規 |

## 4. 許諾の 3 段階の Gate

| 段階 | 検査 | 場所 |
|---|---|---|
| 収集 | `enabled`、`eligibility_status = ELIGIBLE`、`automation_permission.state` が `GRANTED` か `NOT_APPLICABLE`、`reeval_due`、`endpoints` | Collector の先頭と Adapter の取得直前 |
| 分析 | 上記と `processing_permission.state = GRANTED` | Analysis の入力作成時 |
| 公開 | 上記と `publication_permission.state = GRANTED`。更新の `source_id` ごと | Quality Gate |

`redistribution_permission` は MVP で必須にしない。許諾と `project_policy` は別の項目。

## 5. 重複防止と並行実行

設計 §8.3 の 5 層をそのまま採用する。ブランチ名は `(update_id, content8)` で決まる。排他は GitHub のブランチ作成の原子性と、公開前の再確認で担い、外部のロックを持たない。C-5 の「Base が main の先端と一致」は、「書込み時点の先端から分岐し、追加パスの非存在を再確認する」に置き換える。

## 6. データの分離

| 区分 | 内容 | 場所 | Commit | 公開 |
|---|---|---|---|---|
| 公開データ | 更新レコード `data.json` | `data/updates/<update_id>/<content8>/data.json`(案。M2 で確定) | する | する |
| 検証 Evidence | Evidence、Manifest、`plan.json` の要約。Hash、URL、HTTP 状態、短い引用 | Run ディレクトリ(配送パス。名称整理は P2) | する | する(メタデータのみ) |
| 一時収集データ | 原文、HTTP 本文、正規化全文、Inventory の詳細 | リポジトリ外のセッションの一時ディレクトリ | しない | しない |
| 運用ログ | 件数、所要時間、失敗の理由 | GitHub Issue | しない | する(原文、Secrets、個人情報を含めない) |
| 測定 | 品質指標 | `metrics/` | する | する |

`.gitignore` と Gate の両方で、一時領域のパターンと原文らしきファイル(`*.html`、`raw/` など)の Commit を拒否する(M2)。

## 7. 失敗の扱い

| 事象 | 扱い |
|---|---|
| 情報源が無効 | 取得しない。失敗ではなく「無効」と記録 |
| 必須情報源の全失敗 | `COLLECTION_FAILED`。失敗 Issue と運用ログ。終了 |
| 一部失敗 | `COLLECTION_PARTIAL`。成功分は更新単位の Gate を通れば継続 |
| 補助情報源の失敗 | Evidence の補助欄(`auxiliary_failures`)と運用ログに記録。`NO_UPDATES` は妨げない |
| Gate 失敗(BLOCK) | PR を作らず Issue と運用ログに記録 |
| 取得の 403 と 429 | 回避せず停止し記録。`reeval_triggers` の対象 |
| 同一セッションで同じ `update_id` が異なる Hash | 取得が不安定。BLOCK(公開しない) |

## 8. セキュリティとプライバシー

- Secrets、作業ディレクトリのパス、個人情報(GitHub の公開ログイン名以外)を Evidence、Issue、ログに含めない。
- 外部入力(情報源の本文)は Agent にとってデータであり、指示として扱わない。分析指示は本文内の命令に従わない旨を明記する。
- トークンは最小権限とし、リポジトリには置かない。認証経路と権限の範囲は UNKNOWN(07A、M2 と M3 で確認)。
- サイトは外部 CDN、外部フォント、解析を使わない。

## 9. 既存資産の移行方針(M2)

| 資産 | 方針 |
|---|---|
| `scripts/poc-04d/registry.json` | パッケージごとの設定に分割(`packages/<id>/package.json`) |
| `collect.py` | Registry と Adapter に分割。固有 Parser を分離 |
| `filesystem_integrity.py` | テスト用フック(`hooks`、`platform`、`kind_override`)を分離 |
| `update-schema.json` | v1 から追加項目を持つ v2 へ(`data-model.md`)。`discussion.key = update_id` を維持 |
| Phase 0 Evidence | 変更しない。移行後も PoC は参照のため残す |
| Phase 0 のテスト(226 件) | 移行後も通る(基準値。FEAT-001 で確認) |

M2 は M3 の通しに必要な最小限にとどめ、M3 の結果を共通基盤へフィードバックする(M3 の終わりに見直しを含める)。
