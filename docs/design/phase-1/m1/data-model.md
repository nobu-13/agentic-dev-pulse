# Phase 1 M1-WP3: データモデルと契約の変更

- ステータス: `IMPLEMENTED_PENDING_HUMAN_REVIEW`
- 現行の更新レコードは `docs/evidence/phase-0/poc-04d/update-schema.json`(`adp-update-record/v1`)。**このファイルは変更しない。** 拡張は M2 で、新しい場所に `adp-update-record/v2` として作る。
- 例の値は説明用の合成値であり、実データではない(`synthetic`)。

## 1. 識別子

| 項目 | 規則 |
|---|---|
| `package` | `kiro`、`aidlc` など。`packages/<id>/package.json` の `id` と一致 |
| `update_id` | `<prefix>-<kind>-<slug>`。記事パスやリリースタグから導出。タイトル、言語、カテゴリで変わらない(04D 実装済み)。例: `aidlc-release-v1.2.3`(合成) |
| `content_sha256` | 正規化後の本文の SHA-256(64 桁 hex) |
| `content8` | `content_sha256` の先頭 8 文字。ブランチ名に使う |
| `canonical_key` | 公式な一次情報源の正規化した URL。小文字のホスト、末尾スラッシュ、`utm_*`、フラグメントを除去 |
| `discussion.key` | `update_id` と等しい(現行規則を維持)。日英で 1 スレッド |
| `run_id` | 監査用。毎回異なり、重複防止に使わない |

## 2. 更新レコード v2 の追加と変更

v1 の項目をすべて維持し、次を追加する。後方互換のため、追加項目は `schema_version = adp-update-record/v2` の場合に必須とする。

| 項目 | 型 | 必須 | 内容 |
|---|---|---|---|
| `package` | 文字列 | はい | 所属パッケージ。`product` と整合 |
| `canonical_key` | 文字列 | はい | 上記 |
| `title` | `{ "ja": 文字列, "en": 文字列 }` | はい | 日英のタイトル(v1 は単一の文字列) |
| `summary` | `{ "ja": 文字列, "en": 文字列 }` | はい | v1 の `summary_ja`、`summary_en` を統合 |
| `localized` | オブジェクト | いいえ | `changes` などの主張の文章を言語別に持つ。主張の ID は共通で、文章を言語別に持つ |
| `supersedes` | `update_id` または null | いいえ | 情報源の URL が変わった場合の旧 ID |
| `supersedes_content_sha256` | 64 桁 hex または null | 内容更新なら必須 | 公開済みのレコードの Hash。PR に「更新」と明示 |
| `relations` | 配列 | いいえ | `{ "update_id", "kind": "related" or "same_topic", "note" }`。自動統合しない |
| `also_relevant_to` | 文字列の配列 | いいえ | 正本でない他パッケージの ID。レコードは複製しない |
| `usage_guidance` | 配列 | いいえ | 活用方法と適用上の制約。各要素: `{ "id", "kind": "INFERENCE", "text": {ja, en}, "constraints": {ja, en}, "evidence_refs": [] }`。`evidence_refs` が空なら Gate が BLOCK |
| `flagged_claims` | 配列 | はい(空可) | v1 と同じ。公開する主張の配列に入れない |
| `source_references` | 配列 | はい | 各要素: `{ "source_id", "role", "url", "retrieved_at", "http_status", "raw_sha256", "content_sha256", "origin": "AUTO" or "MANUAL" }`。`origin` で手動登録を区別(R58) |
| `claims[].kind` | 列挙 | はい | `FACT`、`INFERENCE`、`UNKNOWN`。主張ごとに `evidence_refs` |
| `collection` | オブジェクト | はい | その更新の Run に必要な情報源の結果(下記 §4) |
| `removed` | 真偽 | いいえ | 削除依頼への対応。真ならサイトに出さない(CP-05) |

`review_status` は作成時のまま。公開済みは「main に存在すること」で導出する(07A)。`approval` と `publication` は人間の記録がある場合のみ。

### 2.1 例(合成。実データではない)

```json
{
  "schema_version": "adp-update-record/v2",
  "package": "aidlc",
  "update_id": "aidlc-release-v0.0.0-example",
  "canonical_key": "https://example.invalid/releases/v0.0.0",
  "title": { "ja": "例のタイトル", "en": "Example title" },
  "supersedes": null,
  "supersedes_content_sha256": null,
  "relations": [],
  "also_relevant_to": [],
  "discussion": { "key": "aidlc-release-v0.0.0-example", "discussion_id": null, "url": null },
  "source_references": [{ "source_id": "aidlc-release-meta", "origin": "AUTO" }]
}
```

## 3. Source Registry(`sources.json`)

適格性文書 §6.1、§6.2 の項目を、次の構造に落とす。スキーマ(`schemas/sources.schema.json`)は M2 で作る。要点のみを示す。

```
{
  "schema_version": "adp-sources/v1",
  "sources": [{
    "source_id": "aidlc-tags", "package_id": "aidlc",
    "role": "REQUIRED" | "AUXILIARY", "provider": "AWS Labs",
    "method": "OFFICIAL_FEED" | "GITHUB_API" | "PERMITTED_WEB" | "MANUAL",
    "endpoints": ["repos/awslabs/aidlc-workflows/tags"],
    "content_types": ["metadata"],
    "terms_urls": [{ "url", "last_updated", "checked_at" }],
    "license": { "spdx": "MIT-0" | "NONE" | "UNKNOWN", "scope": "..." },
    "robots_status": "ALLOWED" | "DISALLOWED" | "UNCHECKED",   // informational only
    "automation_permission":    { "state", "basis": [kinds], "evidence": "..." },
    "processing_permission":    { ... },
    "publication_permission":   { ... },
    "redistribution_permission":{ ... },
    "attribution": { "required_text", "link_to_source": true },
    "project_policy": { "no_full_reproduction": true, "no_full_translation": true,
                        "no_image_reproduction": true, "no_raw_html_in_public_repo": true,
                        "quote_limit_chars": 200 },
    "rate_limit": { "documented", "self_imposed": { "max_requests_per_run", "min_interval_s", "conditional_get": true } },
    "eligibility_status": "ELIGIBLE" | "CONDITIONAL" | "PENDING" | "EXCLUDED",
    "conditions": [{ "text", "satisfied": false }],
    "mvp_adoption": "ADOPT" | "DEFER" | "OUT_OF_SCOPE",
    "verified_at", "verified_by", "evidence": [{ "url", "label": "VERIFIED"|"REPORTED"|"INFERENCE"|"UNKNOWN" }],
    "reeval_due", "reeval_triggers": [],
    "enabled": false, "enabled_at": null, "enabled_by": null,
    "fallback_source_id": null, "manual_registration": { ... }
  }]
}
```

- 許諾の `state`: `GRANTED`、`NOT_GRANTED`、`CONDITIONAL`、`UNCONFIRMED`、`NOT_APPLICABLE`。
- `basis` の種類は `LICENSE`、`SERVICE_TERMS`、`WRITTEN_PERMISSION`、`HUMAN_DECISION`、`NO_RESTRICTION_FOUND`、`NONE` のみ。`ROBOTS_TXT`、`FEED_EXISTS`、`NON_COMMERCIAL`、`ACCESS_SUCCEEDED` はスキーマで拒否する。
- 不変条件(適格性文書 §6.2)を `validate_registry()` が機械的に検査する: (1) `enabled = true` なら ELIGIBLE かつ `automation_permission.state` が GRANTED か NOT_APPLICABLE かつ `reeval_due` が期限内。(2) CONDITIONAL、PENDING、EXCLUDED は `enabled = false`。(3) `permission_evidence` にメールアドレスらしき文字列を含めない。(4) 1 情報源は 1 パッケージ。
- `enabled = true` への変更は、人間の PR レビューを経る。Agent は有効化しない(M2 の初期 `sources.json` はすべて `enabled = false`)。

### 3.1 初期登録(M2)

適格性文書 §2.2 の 16 情報源を登録する。`enabled` はすべて `false`。ELIGIBLE の候補(`aidlc-git-files`、`aidlc-tags`、`aidlc-release-meta`、Kiro Crew の 3 件)も、`enabled = true` は人間の判断(H-2)で、`verified_by` が人間の名義になるまで `false`。

## 4. 収集状態と Source Completeness

```
collection: {
  "status": "COMPLETE" | "COLLECTION_PARTIAL" | "COLLECTION_FAILED",   // this run's required sources
  "failures": [ { "source_id", "kind", "http_status", "message_code" } ],     // required sources only
  "auxiliary_failures": [ { "source_id", "kind", "http_status", "message_code" } ],  // new in v2
  "disabled_sources": [ "source_id" ]
}
```

- v1 では `collection.status` と `failures` が連動し、補助の失敗を入れられなかった。v2 は `auxiliary_failures` を分ける。
- パッケージ全体の状態は運用ログ。更新レコードには、その更新の Run に必要な情報源の結果を入れる。
- 必須の情報源が `enabled = false` の場合、パッケージは `COMPLETE` にならない。状態は `COLLECTION_FAILED` ではなく `NOT_ENABLED`(運用ログのみ)とし、`NO_UPDATES` と判定しない。

## 5. `plan.json`

```
{
  "schema_version": "adp-plan/v1",
  "package": "aidlc", "session_id": "...", "generated_at": "...Z",
  "package_state": "COMPLETE" | "COLLECTION_PARTIAL" | "COLLECTION_FAILED" | "NOT_ENABLED",
  "source_completeness": {
    "required": [ { "source_id", "status": "OK" | "FAILED" | "DISABLED", "inventory_count" } ],
    "auxiliary": [ ... ]
  },
  "candidates": [ {
    "update_id", "content_sha256", "canonical_key", "source_ids": [],
    "decision": "NEW" | "CONTENT_UPDATE" | "UNCHANGED" | "PENDING" | "EXCLUDED",
    "reason_code": "...",                       // required for EXCLUDED and PENDING
    "dedupe": { "published": false, "open_pr": null, "orphan_branch": null }
  } ],
  "limits": { "max_updates_per_session": 5, "deferred": [ "update_id" ] },
  "outcome": "NO_UPDATES" | "UPDATES" | "COLLECTION_FAILED",
  "counts": { "candidates", "new", "content_update", "unchanged", "pending", "excluded", "to_process" }
}
```

- `outcome = NO_UPDATES` は、必須情報源の `status` がすべて `OK`、`package_state = COMPLETE`、`new + content_update = 0` の場合のみ。Gate が再計算して検証する(自己申告を信じない)。
- 上限を超えた分は `PENDING`(`reason_code = SESSION_LIMIT`)として、次回に再検出される。
- Gate は `counts.to_process`、Evidence の `sources` の更新単位、Run ディレクトリの数を照合する(PR-07)。
- `plan.json` は公開しない一時データではなく、検証用 Evidence として Run に含められる。原文は含めない(Hash と識別子のみ)。

## 6. 公開データと一時データ

`plan.json` の `candidates` と Inventory は識別子と Hash だけを持つ。本文、HTML、HTTP 本文は、一時領域にのみ置く。Gate は Run ディレクトリに次を検出したら BLOCK にする: HTML 文書、200 文字を超える引用、一時領域のパス、`Authorization` らしき文字列。

## 7. サイト用 JSON(Python と Astro の境界)

- `site-data/index.json`: 公開済みレコードの一覧(`removed` を除く)。
- `site-data/updates/<update_id>.json`: 詳細。
- Astro は `site-data/` のみを読む。`schema_version`(`adp-site-data/v1`)が合わない場合、ビルドを失敗させる。
- 生成物 `site-data/` はコミットしない(Actions で生成)。M4 で確定。

## 8. 検証する契約

| 契約 | 検証 | 担当タスク |
|---|---|---|
| `adp-sources/v1` | JSON Schema と不変条件 | M2 |
| `adp-update-record/v2` | JSON Schema(`schema_lite.py` の範囲)。v1 の記録は読める | M2 |
| `adp-plan/v1` | JSON Schema と再計算の検証 | M2 |
| `adp-site-data/v1` | Python 側のエクスポートと TypeScript 側の読み込みの両方でテスト | M4 |
| `adp-metrics/v1` | JSON Schema | M2 |
