# Source Registry 調査: SOURCE_DISABLED の差分と、34 候補の公開に必要な人間の判断

ラベルは VERIFIED / REPORTED / INFERENCE / UNKNOWN / NOT_EXECUTED / NOT_MEASURED。
**この調査では `sources.json` を変更していない。どの未承認ソースも有効化していない**(VERIFIED: `git diff` と、`tests/adp/test_adp_backfill_gate_rerun.py` の `sources.json` バイト比較テスト)。

## 1. 差分の正体

Quality Gate を `scripts/backfill_gate_rerun.py` で再実行すると、27 件すべてで `permission.collect` が `SOURCE_DISABLED` になる。原因は記録ではなく、使う Registry の違いである。

| 設定 | 内容 | 27 件の結果 | ラベル |
|---|---|---|---|
| 一時的な検証設定(元の実行) | `dual-ingest --local-enable` と `deliver --local-enable`。`adp.pipeline.local_enable` が、パッケージの ELIGIBLE な GitHub ソースを**メモリ上だけ**で有効にする(`enabled_by`/`verified_by` は `adp-local-dry-run`)。ファイルには書かない | コミット済み Gate 結果と判定・reason code が 27/27 一致、`SOURCE_DISABLED` 0 件 | VERIFIED(`--local-enable-in-memory` で再現。`scripts/backfill_gate_rerun.py`、テスト追加) |
| リポジトリの正式設定(`sources.json`) | aidlc の全 7 ソースが `enabled: false`。有効化の記録(`enabled_by`, `enabled_at`, `verified_by`, `verified_at`)は全て null | 27 件すべて `permission.collect` が BLOCK(`SOURCE_DISABLED`)になり、生の判定は 27 件とも BLOCK。BLOCK を除いた他の reason code と判定はコミット済みと一致 | VERIFIED(再実行) |

つまり、元の 27 件の「REVIEW」は、検証用のメモリ上の有効化の下での結果である。正式設定のままでは Gate は BLOCK になる。これはコードの不具合ではなく、「ソースを有効にする人間の判断がまだない」ことの表れである(INFERENCE: 設計意図の読み)。

関連して、次を確認した(VERIFIED: コードを読んだ)。

- 元の実行で作った site-data は `local_dry_run: true` を持つ。`deliver --execute` は `LOCAL_DRY_RUN_DATA` で拒否する(`src/adp/delivery_run.py`)。`publish-check` も `local_dry_run` のデータを拒否する。したがって、コミット済みの dry run 結果を実配信に使うことはできない。
- `publish-check` は、各ソースが「登録済み、ELIGIBLE、`publication_permission` が GRANTED」であることを見る。`enabled` は見ない。`permission.collect` を見るのは Quality Gate である。

## 2. 3 つの許可と、設定の層を分けて見る

「自動取得の許可」「AI 処理の許可」「分析結果の公開許可」は別の項目で、互いから推定しない(`registry.check_stage`、`docs/design/phase-1/m1/source-eligibility.md`)。

使っているソースと件数(VERIFIED: 候補の `source_references` と Metadata-only 候補の `official_source`):

| source_id | 使用する候補 | eligibility | enabled | 自動取得(automation) | AI 処理(processing) | 公開(publication) | 再配布(redistribution) |
|---|---|---|---|---|---|---|---|
| `aidlc-git-files`(CHANGELOG と README、MIT-0 のリポジトリ内ファイル) | 解析済み 27 件すべて | ELIGIBLE | false | GRANTED(根拠 SERVICE_TERMS) | GRANTED(LICENSE) | GRANTED(LICENSE) | UNCONFIRMED(MVP では不要。生の本文を再配布しない) |
| `aidlc-release-meta`(Release のメタデータ) | 正式 Release の解析済み 17 件と Metadata-only 7 件(計 24 件) | ELIGIBLE | false | GRANTED(SERVICE_TERMS) | GRANTED(NO_RESTRICTION_FOUND) | GRANTED(NO_RESTRICTION_FOUND) | UNCONFIRMED |
| `aidlc-tags`(タグのメタデータ) | Tag-only の解析済み 10 件 | ELIGIBLE | false | GRANTED(SERVICE_TERMS) | GRANTED(NO_RESTRICTION_FOUND) | GRANTED(NO_RESTRICTION_FOUND) | UNCONFIRMED |

注意(VERIFIED: `sources.json` の文言):

- 上の GRANTED は 3 ソースともすべて「Agent-proposed ... Not verified by a human」である。人間が検証した許可ではない。`verified_by` と `verified_at` は null。
- `NO_RESTRICTION_FOUND` を根拠にする 2 ソース(release-meta、tags)は、証拠文に「INFERENCE: no restriction found」とある。制限が見つからないことは許可の証明ではない。
- `aidlc-release-notes`(Release Notes 本文)は CONDITIONAL かつ未確認で、無効のまま使っていない(bundle の `release_notes_body_used` は false)。`aidlc-pages` は PENDING、`aidlc-github-atom` と `aidlc-third-party` は EXCLUDED。いずれも有効化しない。
- Metadata-only 候補 7 件の公式 URL は `aidlc-release-meta` に属する。Tag-only の Metadata-only 化は今回の対象にない。

## 3. 34 候補の公開に必要な人間の判断

エージェントは次のいずれも行わない。番号は closure report 第 9 節の手順と対応する。

| # | 判断 | 内容 | 現状 |
|---|---|---|---|
| D1 | ソース規約と許可の人間による検証 | 3 ソースについて、GitHub の利用規約、リポジトリの MIT-0 ライセンス、メタデータの扱いを人間が確認し、自動取得、AI 処理、公開の 3 つの許可を、根拠つきで確定する(または改める)。`NO_RESTRICTION_FOUND` の 2 ソースは、根拠を LICENSE または明示の判断に置き換えるかを決める | 未実施(NOT_EXECUTED) |
| D2 | `sources.json` での正式な有効化 | D1 の後に、3 ソース(`aidlc-git-files`, `aidlc-release-meta`, `aidlc-tags`)を `enabled: true` にし、`verified_by`, `verified_at`, `enabled_by`, `enabled_at`, `reeval_due` を人間の名前と日付で記録する。レジストリの不変条件(`ENABLED_UNVERIFIED`, `ENABLED_WITHOUT_HUMAN_RECORD`)がこれを要求する。これをしないと Quality Gate は BLOCK になり、配信も進まない。他のソースは有効にしない | 未実施(NOT_EXECUTED)。エージェントは行わない |
| D3 | 正式設定での再 ingest の方法 | 元の site-data は `local_dry_run` なので配信に使えない。D2 の後に、メモリ上の有効化なしで ingest し直す必要がある。そのための bundle は生の本文を含むため git に無く、作業ツリー(`/projects/sandbox/adp-backfill-work/`)にある。作業ツリーを使うか、bundle を取得し直すかを決める。取得し直す場合、固定コミットの内容が同じか(blob SHA の一致)を確認する | 未決定。再 ingest は NOT_EXECUTED |
| D4 | 再配布の扱い | `redistribution_permission` は UNCONFIRMED のまま。サイトが載せるのは、200 文字以内の短い引用、固定コミットへのリンク、AI が自分の言葉で書いた ja/en の説明であり、生の本文は載せない。この範囲で足りるかを人間が確認する | 未確認(UNKNOWN) |
| D5 | Tag-only 10 件を載せるか | `aidlc-tags` の許可の確認(D1)に加え、Release の無いタグ項目を載せる方針、文言(第 2 節の修正後の文言を含む)を決める | 未決定 |
| D6 | Metadata-only 7 件を載せるか | 事実だけの項目を載せるか、承認 marker の必須項目(`reviewed_content_sha256`, `reviewed_version`, `reviewed_commit_sha`)で承認するか | 未決定 |
| D7 | 候補ごとの事実確認と承認 | 事実確認(第 6 節の review package)、人間による `human_review` の記入、`publish-check` の実行。承認 marker には、`reviewed_content_sha256` に加え `reviewed_record_sha256`(`review_digest`)を記録する。**改訂した 4 件は `content_sha256` が改訂前と同じなので、版の区別は `reviewed_record_sha256` かファイル sha256 で行う** | 未実施(NOT_EXECUTED)。`HUMAN_APPROVED` は設定しない |
| D8 | 公開の判断 | `data/site-data/` に載せる候補の選択、`ADP_ENABLE_REMOTE_WRITES=1` と `deliver --execute` による配信、PR のレビューとマージ、デプロイ | 未実施(NOT_EXECUTED) |

## 4. 再現手順

```
python3 scripts/backfill_gate_rerun.py                       # 正式設定: 27 件で permission.collect の SOURCE_DISABLED を別に報告
python3 scripts/backfill_gate_rerun.py --local-enable-in-memory   # 検証設定: 27/27 一致、SOURCE_DISABLED 0
```

どちらも読み取り専用で、`sources.json` を変更しない。
