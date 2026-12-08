# POC-07C-2 実施レポート

> **R1 による注記(本文は元のまま保持している)**: この文書は POC-07C-2 完了時点の記録である。その後のレビューで、本文中の次の点に誤り・過大な記述が見つかった。`publication_decision` が手書きの Validation Result に公開を許可しうる点(R18)、およびネットワーク使用の記述の不正確さ。訂正、修正内容、指示違反の記録は `poc-07c-r1-report.md` を参照。ログファイルは Git の無視規則(`*.log`)を避けるため `*.log.txt` に改名した。

Repository: `nobu-13/agentic-dev-pulse`
開始時 `main` SHA: `8523e8487535314f3d36ecbf9ab9e1c8008cc322`(HEAD、origin/main、リモート main の一致と Working Tree クリーンを確認)

状態表記: **実測** = 今回テストランナーまたはコマンドで観測した値。**設計判断** = 本 PoC で決めた解釈。**未実装** = 今回の範囲外。

## 1. 位置づけ

- PoC 専用実装であり、Phase 1 の本番実装ではない。
- 実装範囲は C-2 相当(Schema と契約の正常系、構造検証、判定導出)に限る。ファイルシステム検査(C-3)、アンカーの真正性検証(C-4)、GitHub 側検証(C-5)は実装していない。
- **この Evidence は、独立した Trusted Anchor が成立したことの証明ではない。** `authenticity` は `NOT_PROVEN` のままであり、`TRUSTED_ANCHORED` を含む Validation Result は C-2 の検証器が拒否する(テスト C2-05、X-03)。

## 2. R10〜R14 への対応

| 項目 | 実装 | 主なテスト |
|---|---|---|
| R10 ステージ別の null 規則 | `manifest_sha256` と `manifest_bytes` は「両方 null か両方非 null」。S2 以降は両方必須。`head_commit_sha` は S1〜S3 で null 可、S4 以降は必須。 | R10-01〜R10-04(31 件) |
| R11 任意成果物のパス規則 | 契約の `path_regex` は `{run_id}` を 1 回含む必要がある。置換値は検証済み run_id の `re.escape` で固定し、`\Z` で完全一致させる。小文字 16 進を含む run_id に対応。他の実行の run_id、大文字 16 進、接尾辞付きは拒否。 | R11-01〜R11-03(36 件) |
| R12 検証責任の分離 | S2 は Manifest の存在、自己参照禁止、必須成果物、登録ファイルと実在ファイルの集合一致のみ。`check_s2` は変更集合の入力を受け取らず、S2 の記録に GitHub 側の検査 ID は含まれない。 | R12-01〜R12-03(40 件) |
| R13 検査結果の完全性 | 必須検査 ID の欠落、重複、未知 ID(当該ステージの必須集合に含まれない ID を含む)、不正な `result` 値、`checks_digest` 不一致、総合判定の再導出との不一致をすべて FAILED とする。 | R13-01〜R13-07(45 件) |
| R14 API 応答の完全性 | 設計の引き継ぎのみ(第 8 節)。GitHub API 検証は行っていない。 | - |

## 3. 実装ファイルと役割

詳細と全文は `implementation-and-schemas.md`。

| ファイル | 役割 |
|---|---|
| `scripts/poc-07c/strict.py` | 厳格 JSON ローダ、日時・run_id・SHA の厳格検証、Schema の事前 lint、`StrictValidator`(POC-04D の `schema_lite.Validator` を継承) |
| `scripts/poc-07c/integrity.py` | S1/S2 検査、Validation Result と anchor の構造検証、外部契約の検証、総合判定の導出、人工データ生成 |
| `scripts/poc-07c/schemas/*.schema.json`(5 件) | `adp-evidence/v1`、`adp-manifest/v1`、`adp-validation-result/v1`、`adp-contract/v1`、`adp-anchor/v1` |
| `scripts/poc-07c/contract/integrity-contract.poc.json` | PoC 用の外部契約(本番の配置先は `docs/contracts/`。今回は専用ディレクトリ内に置いた) |
| `tests/poc-07c/test_c2.py` | データ駆動テスト。ケースごとに入力、期待値、実測値、判定を記録する。 |

既存ファイルは変更していない(`git status` は新規 3 ディレクトリのみ)。

## 4. 既存実装の再利用と互換性

- 再利用: `adp_common.sha256_bytes`、`schema_lite.Validator`(継承して利用し、変更なし)、`schema_lite.SUPPORTED` / `ANNOTATIONS` / `IGNORED`(lint の基準)。
- 再利用しなかったもの: `adp_common.RUN_ID_RE`(実測で末尾改行と全角数字を受理するため。OBS-03)、`Gate.resolve()` と `check_tree()`(ファイルシステム検査は C-3)。
- 互換性: POC-04D の既存テストはすべて成功(第 6 節)。`adp-run/v1`、`adp-source/v1`、`adp-update-record/v1` は変更していない。新規スキーマは `schema_version` キーを使う(既存の `adp-run/v1` は `schema` キー)。

## 5. 設計判断(契約に明記がなく、本 PoC で決めた点)

1. S1 の `manifest_sha256` / `manifest_bytes`: null を許容する。非 null の場合は妥当な値であること、および両方が揃っていることを要求する。
2. `verifier.code_commit_sha` と `contract.commit_sha` は `target.base_commit_sha` と等しいことを要求する(検証コードと契約は Base Commit 上のものを使う、という R1 の方針)。
3. 契約に `evidence_kinds`、`allow_incomplete_collection`、`protected_paths` を追加した(R1 の契約例にはなかった)。`control_files_enabled` は空配列のみ許可(Phase 1 では無効)。
4. `max_files` の上限 20、`max_bytes_per_file` の上限 1048576 は Schema 側にも上限として埋め込んだ。契約が両者を超える値を持つことはできない。
5. S3〜S7 の検査 ID は、Validation Result を検証するための**カタログ**としてのみ定義した。それらの検査自体は未実装。
6. 日時: 正規表現(ASCII、`fullmatch`)、`datetime` の構築、文字列への往復一致の 3 段階。年は 1970〜2100。実行日時は run_id の時刻以後、かつ検証時刻 +300 秒以内。
7. Evidence の `status`、`verification`、`manifest_ref` は R1 に従って削除した。前回の C2-03 は `status` の不正値を検証していたため、現在は `evidence_kind`、`evidence_class`、`collection.status` の不正値で検証している。

## 6. テスト結果(実測)

出典: `c2-results.json`(記録)、`test-run-c2.log.txt`(unittest 生ログ。R1 で `.log` から改名、内容 SHA-256 は不変)、`regression-04d.log.txt`(既存テスト生ログ。同上)。

| 項目 | 値 |
|---|---|
| Test ID 数 | 50(C2-01〜C2-24、R10 4、R11 3、R12 3、R13 7、X 3、OBS 6) |
| 個別ケース数 | 510 |
| PASS / FAIL / SKIPPED / INCONCLUSIVE | 510 / 0 / 0 / 0 |
| 誤許可 / 誤拒否 / 例外 | 0 / 0 / 0 |
| P0 の Test ID 数と P0 ケース | 37 ID、430 件中 430 件 PASS |
| unittest | `Ran 51 tests ... OK`(50 ID + カタログ完全性の確認 1 件) |
| POC-04D 回帰 | `Ran 122 tests ... OK` |

- **POC-04D の件数差**: `test-results.txt` の記録は 112 件、今回は 122 件。テスト名を照合した結果、過去の 112 件はすべて今回も成功し、増えた 10 件は `test_collect.KiroCollapsedSections` のテストである。これらは過去の記録後にコミット `02624ae` で追加されたものである。既存コードとテストには触れていない。
- **初回実行で全件が成功したため、テストの検出力を確認した。** リポジトリ外の一時コピーで、実装を 1 か所ずつ弱体化して再実行した(`mutation-controls.log.txt`。R1 で改名)。12 件中 11 件で失敗を検出した。未検出の 1 件は等価変異である。`publication_decision` は先に `validate_validation_result` を呼び、申告値と再導出値の一致を強制するため、申告値を読むように書き換えても挙動が変わらない。
- 期待値は初回実行前に確定し、実測に合わせた変更はしていない。実行前のレビューで、テスト定義の誤り 4 点(JSON に記録できない bytes 型の説明文、タプルとリストの比較、digest 固定の指定、重複パスの入力が別の理由で拒否される問題)を修正した。これらは実行前の修正であり、失敗したテストの変更ではない。

## 7. 実測で確認できた既存実装の挙動(OBS-01〜06)

| ID | 観測 | 結果 |
|---|---|---|
| OBS-01 | `schema_lite.Validator` の `const` / `enum` は `true` を `1` と、`1.0` を `1` と同一視する | 確認(予測どおり) |
| OBS-02 | `pattern` に `$` を使うと末尾改行を許す。`\Z` なら拒否する | 確認 |
| OBS-03 | `adp_common.RUN_ID_RE` は末尾改行と全角数字を受理する | 確認 |
| OBS-04 | 未対応キーワードは `unsupported` に記録されるだけで検証は失敗しない。評価されない分岐内のキーワードは記録もされない | 確認 |
| OBS-05 | `additionalProperties` がスキーマ値のとき、適用されない | 確認 |
| OBS-06 | `datetime.strptime` は `2026-1-1T0:0:0Z` を受理する。秒 60 は拒否する | 確認。桁数の寛容さは `strptime` だけでは防げない。秒 60 は `strptime` でも拒否されるため、この点では厳格版が追加で厳しいわけではない。 |

これらは R1 で「コード読解と言語仕様に基づく推論」としていた項目を、実測で確認したものである。POC-04D のコードは変更していない。

## 8. R14: C-5 への引き継ぎ(未検証。今回 GitHub API は使っていない)

C-5 では、`truncated` の検査だけでは不十分とする。次を必須の検証項目とする。

1. ページネーション: 全ページを取得し、最終ページの判定を明示的に行う。取得途中の失敗(HTTP エラー、レート制限、タイムアウト)は FAILED とする。
2. API 上限: 使用する各 API(compare、ツリー、コミット一覧)の件数上限と返却上限を、C-5 の最初に公式ドキュメントと実測で確認し、契約の `max_files` との関係を記録する。上限に達した応答は完全とみなさない。
3. 取得件数の照合: 応答が報告する総数(コミット数、変更ファイル数)と、実際に取得した件数が一致すること。
4. 全件取得の確認: ツリーや compare の `truncated` が真なら FAILED。ページ境界で件数が欠けた場合も FAILED。
5. 重複と順序: ページ間で同一要素が重複していないこと。
6. 提案するテスト: 途中ページ欠落、最終ページ未取得、総数と取得件数の不一致、上限ちょうどの応答、`truncated` 真、レート制限応答、ページ間の重複。

具体的な上限値は本 PoC では確認しておらず、C-5 で確認する(**未確認**)。

## 9. 未実装機能

- C-3: ファイルシステム検査(シンボリックリンク、ハードリンク、通常ファイル判定、TOCTOU、パス境界の実ファイル検査)。S2 の「実在ファイル」は、呼び出し側が渡すメモリ上の辞書で代用している。
- C-4: Trusted Anchor の真正性検証、アンカーと Commit SHA の結び付けの検証(anchor は構造検証のみ)。
- C-5: GitHub 側の検証(S3〜S7 の検査本体)、API 応答の完全性。
- Manifest の生成コードは人工データ生成(`synthetic`)のみ。本番の生成処理ではない。
- Evidence の `evidence_class: PRODUCTION` の運用規則。
- GitHub Actions による独立検証(実現可能性は未検証)。

## 10. 残存課題

1. `authenticity` は `NOT_PROVEN` のまま。独立した信頼主体は未確立。
2. 検査 ID のカタログ(S3〜S7)は、実装時に増減しうる。変更する場合は `required_checks()` を契約として扱い、テストを更新する。
3. `schema_lite` の補完はラッパー方式。POC-04D の Quality Gate 自体は、今回の厳格化の恩恵を受けていない(既存の `RUN_ID_RE` など)。Phase 1 で共通化するか、旧版を維持するかは未決定。
4. 契約の `path_regex` の安全性検査は、禁止パターンのリスト方式である。正規表現の網羅的な安全性(再帰的バックトラックなど)は保証していない。
5. 変異コントロールは手動の補助確認であり、継続的な検査ではない。
6. 実行時間とクレジットは未計測。

## 11. 成果物の SHA-256

`artifact-sha256.txt` に、実装ファイルとこのディレクトリの Evidence ファイルのハッシュを記録している。このレポート自身は一覧に含まれるが、一覧ファイル(`artifact-sha256.txt`)自体は含まれない(循環を避けるため)。
