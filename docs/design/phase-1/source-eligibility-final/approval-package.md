# 承認パッケージ: AI-DLC 3 ソースの正式有効化に向けた規約・ライセンス確認(Source Eligibility Final)

確認日: 2026-12-11(UTC)。作成: AI エージェント。対象ブランチ `feat/phase1-autonomous-mvp`(開始時 HEAD `b0af0429d2b3529c4b0408cd12b108c8b4fc1319`)。
これは**人間の承認文書**であり、**法的助言ではなく、人間の承認でもない**。エージェントは何も有効化・承認・公開・配信していない。

ラベル: **VERIFIED**(この作業でコマンド・ファイル・ページを実際に確認し一致を見た)、**REPORTED**(他の文書や検索結果の抜粋に拠る。この作業では直接確認していない)、**INFERENCE**(推論)、**UNKNOWN**(分からない)、**NOT_EXECUTED**(実行していない)。

この文書では次の 3 つを混ぜない。
- **ライセンスの付与(license grant)**: リポジトリの MIT-0 が許すこと。対象はリポジトリ内のファイルだけである。
- **サービス規約(service terms)**: GitHub の利用規約が、自動取得(API)について定めること。GitHub や AWS から個別の許可を得たわけではない。
- **プロジェクト内の判断(project decision)**: 引用 200 文字以内、全文複製・全文翻訳なし、AI 生成の明示など、このプロジェクトが自分で決めた制限。ライセンスの制限ではなく、人間が変えられる。

## 先に結論(GO/NO-GO の要約。詳細は第 11 節)

- **正式有効化の判断は、現時点で NO-GO(人間の検証と決定が未了)**。エージェントは `sources.json` の `enabled`、`verified_by`、`enabled_by` を変更していない(VERIFIED: テスト `test_sources_json_is_untouched_and_nothing_is_enabled`)。
- 技術面の準備は整った(VERIFIED)。人間が承認した場合に何が変わり、何が変わらないかを、メモリ上の「合成の人間承認」で検証した。27 件の再 ingest は、元の Gate 結果(REVIEW と reason code)と 27/27 一致し、record も同じ時計なら 27/27 でバイト一致した。
- `aidlc-git-files`: MIT-0 の本文が、34 版すべての固定コミットで同一(1 つの blob)であることを確認した(VERIFIED)。人間が承認すれば有効化に進める(**条件付き GO を推奨**)。
- `aidlc-release-meta` と `aidlc-tags`: リポジトリの MIT-0 は API の応答には適用しない。規約に制限が見つからないことは許可の根拠にならない(INFERENCE)。提案では `CONDITIONAL` に下げた。人間の判断(HUMAN_DECISION)が記録されるまで **NO-GO**。
- 34 候補はすべて `REVIEW_REQUIRED` のままで、公開できる状態ではない。事実確認、Human Gate、配信、デプロイは NOT_EXECUTED。

## 1. 34 版のライセンス結果(WP1)

方法(VERIFIED): `scripts/source_final_license_audit.py`。Inventory スナップショット(sha256 `4bb07d97...283b`、COMPLETE、一致を確認)の固定コミット SHA ごとに、GitHub REST API の読み取りだけを使った。コミットごとに `git/trees/<commit>?recursive=1` を 1 回、ライセンス様ファイルの blob を blob SHA ごとに 1 回(同じ blob SHA は重複取得しない)読んだ。今日の main の LICENSE は過去版に使っていない。要求は 40 回、間隔 1 秒以上、終了時の残り枠 4909/5000。MIT-0 の基準本文は SPDX license-list-data(`text/MIT-0.txt`)で、著作権表示行とタイトル行を除いた本文を空白正規化して比較した。ライセンス全文は保存していない(hash と分類だけ)。

結果(VERIFIED): **MIT_0_CONFIRMED 32、SCOPE_UNCLEAR 2、DIFFERENT_LICENSE 0、LICENSE_NOT_FOUND 0、RETRIEVAL_FAILED 0**。ルートの LICENSE は 34 コミットすべてで同一の blob `09951d9f8743a65d034616e602995a40a56c5cbd`(MIT-0 本文一致、著作権者表示は「Amazon.com, Inc. or its affiliates」)。木は 34 件とも切り詰めなし。

| Version | 種別 | commit | ルート LICENSE blob | 型 | 追加の license/NOTICE | 判定 |
|---|---|---|---|---|---|---|
| v0.1.0 | Metadata-only | `d001db31de6d` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v0.1.1 | Metadata-only | `b0ebbb2e5a02` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v0.1.2 | Metadata-only | `534ad7fdd39c` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v0.1.3 | Metadata-only | `585a92a6921d` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v0.1.4 | Metadata-only | `768df566ec1e` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v0.1.5 | Metadata-only | `c86b663f3b5f` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v0.1.6 | Metadata-only | `4e3f7a06930a` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v0.1.7 | Release | `2556c5076416` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v0.1.8 | Release | `9491deae33e6` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v1.0.0 | Release | `31edd1622284` | `09951d9f` | MIT-0 本文一致 | 3 件(scripts/ 配下) | SCOPE_UNCLEAR |
| v1.0.1 | Release | `e49341dbeb8a` | `09951d9f` | MIT-0 本文一致 | 5 件(scripts/ 配下) | SCOPE_UNCLEAR |
| v2.1.1 | Tag-only | `f54cfde52f84` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.1.2 | Tag-only | `63cdd7ec5669` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.1.3 | Tag-only | `c95070e4719f` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.1.4 | Tag-only | `b61e0edbf740` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.1.5 | Tag-only | `9b77786216ff` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.1.6 | Tag-only | `d341522e1491` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.1.7 | Tag-only | `fde1e1af7aae` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.2.0 | Tag-only | `eae912e09c42` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.3.0 | Tag-only | `29a31f789973` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.6.18 | Tag-only | `fbb1460c5225` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.7.0 | Release | `96b11d390289` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.8.0 | Release | `0d399dd828b5` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.8.1 | Release | `215afe1a61cb` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.8.2 | Release | `355903d6dc8e` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.9.0 | Release | `22f5d1b15a06` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.10.0 | Release | `2a883858f548` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.11.0 | Release | `6a378b53c0a4` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.11.1 | Release | `895a35d86d20` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.11.2 | Release | `10a9bc9d8539` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.11.3 | Release | `a8721be3631e` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.11.4 | Release | `61fdb122428d` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.11.5 | Release | `30d674ed196c` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |
| v2.12.0 | Release | `a278ff752ef0` | `09951d9f` | MIT-0 本文一致 | 0 | MIT_0_CONFIRMED |

- 種別の「Metadata-only」は v0.1.0 から v0.1.6 の 7 版で、CHANGELOG の節が無いために分析できなかった版である(`NO_CHANGELOG_FILE` または `NO_SECTION`)。**ライセンスが原因ではない**。7 版ともライセンス判定は MIT_0_CONFIRMED である。
- **Metadata-only 7 版の「ライセンス結果」と「事実メタデータの利用可否」は別に扱った**(VERIFIED: 結果ファイルの `metadata_usability`)。事実メタデータ(版名、タグの commit SHA、Release の日付と URL)は GitHub が保持する事実で、その利用は GitHub の規約と人間の判断に拠り、リポジトリのライセンス結果には依存しない(INFERENCE)。ライセンス不明でも事実メタデータを使えないとは結論していない。
- **SCOPE_UNCLEAR の 2 版(v1.0.0、v1.0.1)**: ルートは MIT-0 だが、`scripts/` 配下の別ツールに別のライセンスまたは NOTICE がある。v1.0.0 は `scripts/aidlc-designreview/`(LICENSE は MIT 型、NOTICE あり)と `scripts/aidlc-traceability/`(MIT 型)。v1.0.1 はこれに `scripts/aidlc-codereview/`(LICENSE は MIT-0 本文一致、NOTICE あり)が加わる。型の判定は本文の語句による簡易判定である(INFERENCE)。**この 2 版で使ったファイルはルートの CHANGELOG.md だけで、これらのパス配下ではない**(第 2 節)ので、使用範囲には影響しない。
- 結果ファイル: `docs/evidence/phase-1/source-eligibility-final/license-audit/license-results.json` と `license-results.md`。

## 2. 使用したファイルの権利確認(WP2)

方法(VERIFIED): `scripts/source_final_used_files_audit.py`。解析済み 27 候補の最新の Input Bundle(作業ツリー。v2.1.4、v2.1.6、v2.1.7、v2.3.0 は改訂版、v2.12.0 は wp4-rev1)と候補 record の `evidence_references` から、実際に使った (commit, path) を取り出した。blob SHA は GitHub から取得した内容で再計算し、一致を確認した。再分析はしていない。

結果(VERIFIED):
- 使ったファイルは **`CHANGELOG.md` だけ**(27 組の (commit, path)、27 blob)。`README.md`、`supplement_paths` のファイル、画像、Release の本文は**分析入力にも record にも使っていない**(bundle の `supplements` は全て空、`release_notes_body_used` は全て false)。なお、収集処理は `aidlc-git-files` の endpoint として `README.md` も取得するが、メモリ内だけで bundle には入らない(INFERENCE: コードを読んだ。README の取得そのものは使用ではないが、第 7 節の注意を参照)。
- 全 27 件で、bundle の commit が Inventory の固定コミットと一致し、blob SHA の再計算も一致した。
- ルートの CHANGELOG.md は、追加ライセンスのあるパス(`scripts/aidlc-*`)の外にある。27 件とも該当なし。
- 簡易走査(正規表現。分析範囲の行とファイル先頭 15 行。行番号と件数だけを記録した): ライセンス表示、著作権表示、別ライセンス名、画像・ロゴ、商標記号、引用ブロック、外部 URL のホスト: **該当 0**。「第三者の語句」の検出が 3 件あった(v2.3.0 の 10 行目、v2.11.1 の 39 行目、v2.11.5 の 65 行目)が、目で確認したところ、すべて誤検出である(それぞれ「derived from the harness's manifest」、「a project copied from 2.11.0」、「exported from Word」の語句に反応した。第三者のコードや文章の転載ではない)。v2.11.1 の `@` 付きの語 5 件は npm のスコープ(`@aidlc-plugins`)で、個人の指名ではない。
- 引用: 27 候補の `evidence_references` の excerpt は最大 157 文字で、上限 200 文字以内(VERIFIED)。
- CHANGELOG の文中に、他社の製品名(Claude Code、Codex、Word、Confluence、Google Docs など)が出る。名前を文字で述べているだけで、ロゴや画像は無い。これらは各社の商標であり得る(UNKNOWN: 商標の扱いは確認していない。第 9 節に関連)。

| Version | commit | blob | 分析範囲(行) | 最大 excerpt 文字数 | blob SHA の再計算 |
|---|---|---|---|---|---|
| v0.1.7 | `2556c5076416` | `408ce4b4` | `4-47` | 81 | 一致 |
| v0.1.8 | `9491deae33e6` | `544b3975` | `5-32` | 54 | 一致 |
| v1.0.0 | `31edd1622284` | `1d4599de` | `5-44` | 40 | 一致 |
| v1.0.1 | `e49341dbeb8a` | `6a7c6eb0` | `5-13` | 0 | 一致 |
| v2.1.1 | `f54cfde52f84` | `05505c62` | `5-11` | 121 | 一致 |
| v2.1.2 | `63cdd7ec5669` | `e52eaf95` | `5-12` | 94 | 一致 |
| v2.1.3 | `c95070e4719f` | `0095e9de` | `5-13` | 141 | 一致 |
| v2.1.4 | `b61e0edbf740` | `1cd8fc5d` | `5-13` | 61 | 一致 |
| v2.1.5 | `9b77786216ff` | `647d98bd` | `5-9` | 44 | 一致 |
| v2.1.6 | `d341522e1491` | `e638c2eb` | `5-13` | 49 | 一致 |
| v2.1.7 | `fde1e1af7aae` | `c6c4d58a` | `5-13` | 78 | 一致 |
| v2.2.0 | `eae912e09c42` | `d4647ee8` | `5-20` | 64 | 一致 |
| v2.3.0 | `29a31f789973` | `3fab0a62` | `5-13` | 91 | 一致 |
| v2.6.18 | `fbb1460c5225` | `3c4953bf` | `4-14` | 0 | 一致 |
| v2.7.0 | `96b11d390289` | `143a039c` | `4-16` | 84 | 一致 |
| v2.8.0 | `0d399dd828b5` | `9735645e` | `4-11` | 94 | 一致 |
| v2.8.1 | `215afe1a61cb` | `ee240a87` | `4-14` | 101 | 一致 |
| v2.8.2 | `355903d6dc8e` | `f823d352` | `4-15` | 64 | 一致 |
| v2.9.0 | `22f5d1b15a06` | `fff1de0a` | `4-19` | 157 | 一致 |
| v2.10.0 | `2a883858f548` | `eb798231` | `4-15` | 97 | 一致 |
| v2.11.0 | `6a378b53c0a4` | `ef2b7294` | `4-28` | 83 | 一致 |
| v2.11.1 | `895a35d86d20` | `e4554e7c` | `4-45` | 96 | 一致 |
| v2.11.2 | `10a9bc9d8539` | `e077eb34` | `4-89` | 97 | 一致 |
| v2.11.3 | `a8721be3631e` | `d23f72d3` | `4-83` | 112 | 一致 |
| v2.11.4 | `61fdb122428d` | `44dead06` | `4-146` | 109 | 一致 |
| v2.11.5 | `30d674ed196c` | `b3c43106` | `4-102` | 71 | 一致 |
| v2.12.0 | `a278ff752ef0` | `e9ea9790` | `4-135` | 99 | 一致 |

例外: **使用したファイルに限れば、ライセンス上の例外は見つからなかった**(VERIFIED の範囲。走査は正規表現で、分析範囲と先頭 15 行に限る。ファイル全体の権利の確認ではない)。影響する候補と claim: なし。結果ファイル: `used-files/used-files-results.json`。

## 3. 例外と未確認の事項

| # | 項目 | 状態 | ラベル |
|---|---|---|---|
| E1 | v1.0.0、v1.0.1 の `scripts/` 配下に別ライセンスまたは NOTICE がある | 使用ファイル(ルート CHANGELOG.md)の外。判定は SCOPE_UNCLEAR のまま残す | VERIFIED |
| E2 | `supplement_paths`(core/ の 3 ファイル、docs/)の拡張 | 今回の 27 候補は 1 件も使っていない。有効化の範囲に含めない(提案の exclusions)。使う場合は別の人間の判断 | VERIFIED |
| E3 | MIT-0 が API 応答(タグ名、Release メタデータ)に及ぶか | **及ばない扱い**にした。リポジトリのファイルではなく GitHub が保持する事実である | INFERENCE |
| E4 | 事実メタデータが自由に使えるか(著作権の有無は法域で異なる) | 人間の判断(HUMAN_DECISION)が必要。エージェントは結論しない | UNKNOWN |
| E5 | GitHub の AUP 第 6 節(サービスの一部の複製・利用に書面の許可が要る)の読み方 | API による収集は ToS 第 H 節と AUP 第 7 節が別に扱っている(VERIFIED)。第 6 節がこの利用に及ぶかは、規約の文面からは断定できない。GitHub に個別の許可を求めてはいない | UNKNOWN |
| E6 | Inventory(スナップショット)が CHANGELOG を `raw.githubusercontent.com` から読んだ | REST API ではない。AUP 第 7 節の「scraping」の定義(API による収集を含まない)にどう当たるかは文面からは断定できない。再 ingest では pinning の `contents?ref=<commit>`(REST)を使う | UNKNOWN |
| E7 | OSI と SPDX のページ | この環境から HTTP 403 で取得できなかった。本文は SPDX list data(`raw.githubusercontent.com/spdx/license-list-data`)で確認(VERIFIED)。OSI の承認時期などは検索結果の抜粋だけ | REPORTED |
| E8 | 実行環境のエージェント(Kiro)側のデータの扱い | 第 5 節。運用者のプランとオプトアウト設定は不明。入力は公開リポジトリの CHANGELOG のみ | UNKNOWN |
| E9 | 改訂した 4 件の Integration の独立性 | NOT_GUARANTEED(closure report 第 2 節)。モデル名は UNKNOWN | REPORTED |
| E10 | AI が書いた日本語要約の著作権上の扱い、AI-DLC の商標上の位置づけ | 未確認 | UNKNOWN |

## 4. 3 ソースごとの規約と許可(WP4 の整理)

提案ファイル: `docs/evidence/phase-1/source-eligibility-final/sources.proposed.json` と `sources.proposed.diff`。**`sources.json` は変更していない。提案では 3 ソースとも `enabled: false`、`verified_by`、`verified_at`、`enabled_by`、`enabled_at` は null のまま**(人間の名前は入れていない。VERIFIED: テスト)。

| 項目 | `aidlc-git-files` | `aidlc-release-meta` | `aidlc-tags` |
|---|---|---|---|
| 内容 | 固定コミットの `CHANGELOG.md`(と README.md)。版ごとの節 | Release の `tag_name`、`name`、`published_at`、`prerelease`、`draft`、`html_url` | タグ名と `commit.sha` |
| 除外 | 別ライセンス・NOTICE のパス、`supplement_paths` の拡張、画像・ロゴ、Release 本文、Issue/PR、Pages、atom、固定されていない ref、全文複製、全文翻訳 | Release の `body`、assets、author、reactions、tarball/zipball URL、API 応答全体の公開と保存 | tarball/zipball URL、node_id、API 応答全体の公開と保存 |
| `license` | MIT-0。範囲は固定コミットのリポジトリ内ファイル(ルートの LICENSE は 34 コミットで同一) | **UNKNOWN(適用しない)**。MIT-0 は API 応答に及ばない | **UNKNOWN(適用しない)** |
| 自動取得 | GRANTED、根拠 SERVICE_TERMS(ToS 第 H 節、AUP 第 7 節。個別の許可は得ていない) | 同左 | 同左 |
| AI 処理 | GRANTED、根拠 LICENSE(MIT-0) | **CONDITIONAL**、根拠 SERVICE_TERMS。HUMAN_DECISION の記録まで GRANTED にしない | **CONDITIONAL**(同左) |
| 公開 | GRANTED、根拠 LICENSE(MIT-0)。公開するのは自分の言葉の要約、200 文字以内の引用、固定コミットの permalink | **CONDITIONAL**(同左) | **CONDITIONAL**(同左) |
| 再配布 | **CONDITIONAL**。**ライセンスの範囲**(MIT-0 は再配布を許す)と**プロジェクトの方針**(生の本文を再配布しない)を分けて書いた。後者を意図どおりと人間が確認する | UNCONFIRMED(MVP では不要。単独の事実と link だけを示し、生の応答は公開しない) | 同左 |
| eligibility | ELIGIBLE | **CONDITIONAL**(条件: 人間の判断の記録。未充足) | **CONDITIONAL**(同左) |
| 自己制限(定期実行) | 30 要求/回、間隔 1 秒、`conditional_get: false` | 同左 | 同左 |
| 再評価 | 暫定 2027-03-11(最終は人間が決める) | 同左 | 同左 |

- 「`NO_RESTRICTION_FOUND`」だけでは許可の根拠にしない(提案では `release-meta` と `tags` から根拠として外した。VERIFIED: テスト)。
- 現行の `sources.json` では 3 ソースとも ELIGIBLE かつ GRANTED だが、証拠文に「Agent-proposed ... Not verified by a human」とある。その 2 つ(release-meta、tags)の根拠は INFERENCE だった。**現行の設定は「人間が検証した許可」ではない**。
- 再評価の条件(提案の `final_eligibility.reeval_conditions`): 固定コミットで LICENSE の blob が変わる、GitHub の規約または API 制限の文書が変わる、HTTP 403/429、使用範囲に新しいパスや欄を足す、人間の判断が撤回・変更される。
- スキーマ: 既存の `sources.schema.json` は `additionalProperties` を制限していないため、提案の追加欄 `final_eligibility` は読み込める(VERIFIED: `Registry` が提案を検証)。ただし**構造化された置き場が無い**ため、使用範囲・除外・再配布の 2 層・ライセンス/規約/判断の分離・定期実行と Backfill の制限の別は、v1 では文章か追加欄でしか表せない。最小の拡張案を `schema-extension.proposal.json` に書いた(**未適用**)。拡張案には新しい検証規則(`GRANTED` の根拠が `NO_RESTRICTION_FOUND` だけの場合を拒否、など)も含む。

## 5. 公式の規約・文書(URL と確認日)

確認日はすべて **2026-12-11**。内容は言い換えである(30 語を超える引用はしない)。「更新日」は、ページに日付が見えたものだけ書いた。

| 文書 | URL | 更新日 | 読んだ内容(要旨) | ラベル |
|---|---|---|---|---|
| GitHub Terms of Service | https://docs.github.com/en/site-policy/github-terms/github-terms-of-service | 発効 2026-04-27 | 第 H 節: API の過度な頻度の要求や乱用はアカウントの API アクセス停止になり得る。トークンを共有してレート制限を超えてはならない。API で得たデータをスパム(個人情報の販売など)に使ってはならない。API 利用は規約とプライバシーステートメントに従う。第 D.9 節: 公開コンテンツへの自動アクセスを AI の開発・学習目的で行う場合の条件(学術研究、月間利用者 7 億人未満の主体は対象外)。第 J 節: GitHub 自身の AI 機能の扱い。第 G.2 節: GitHub の商標 | VERIFIED |
| GitHub Acceptable Use Policies | https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies | 不明 | 第 4 節: サーバーに過度な負荷をかける自動の大量アクセスを禁じる。第 6 節: サービスの一部の複製・利用に書面の許可を求める(E5)。第 7 節: Service の情報は API 経由でも他の方法でも一定の目的で利用でき、scraping と API による収集を区別する。スパムと個人情報の販売は禁止。第 8 節: 個人情報の扱いとプライバシー。第 9 節: 著しい過剰利用への制限 | VERIFIED |
| REST API のベストプラクティス | https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api | 不明 | 並行でなく直列に要求する。レート制限のエラーでは `retry-after` があればそれだけ待ち、`x-ratelimit-remaining` が 0 なら `x-ratelimit-reset` まで待ち、それ以外は 1 分以上待って指数的に間隔を延ばし、回数を決めて失敗にする。制限中に要求を続けると統合の停止もあり得る。`etag` と `if-none-match` の条件付き GET は、304 の場合、認証済みなら一次制限に数えない。リダイレクトに従う。URL を自前で組み立てず link ヘッダーに従う。繰り返す 4xx を無視しない | VERIFIED |
| REST API のレート制限 | https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api | 不明 | 一次: 認証済み 5,000 回/時、未認証 60 回/時。二次: 同時要求 100 まで、1 エンドポイントあたり 900 ポイント/分(通常の GET は 1 ポイント)、CPU 時間、コンテンツ作成の上限。二次制限は予告なく変わり、残量は確認できない。超過時は 403 または 429。残量は `x-ratelimit-*` ヘッダーで見る | VERIFIED |
| REST API のページネーション | https://docs.github.com/en/rest/using-the-rest-api/using-pagination-in-the-rest-api | 不明 | `link` ヘッダーの `rel="next"` に従う。`per_page` の上限は多くのエンドポイントで 100(超えても誤りにならず上限に丸められる) | VERIFIED |
| AWS Service Terms | https://aws.amazon.com/service-terms/ | ページ上の日付は未取得 | 第 50.14 節「Kiro」: Stripe 経由で購入した場合の契約主体、Amazon Bedrock の不正利用検知(入力と出力の保持と人によるレビューの可能性)、無料プランでは入力を最大 60 日保存し得る。**Kiro サービスの利用者への条項で、このプロジェクトの情報源の許可の根拠ではない** | VERIFIED |
| AWS Trademark Guidelines | https://aws.amazon.com/trademark-guidelines/ | 不明 | 第 13 節(フェアユース): 平文のみ(ロゴなし)で、事実を述べる用途に限る。提携・後援・承認を述べない。「[自分のブランド] for [AWS の標章]」の形を示す。第 7 節: 標章を組織・製品・サービスの名称に組み込まない。第 9 節: ロゴを改変しない。第 10 節: AWS のウェブサイトのトレードドレス(ブランド、配色の組み合わせ、フォント、図形、アイコン)を模倣しない。第 15 節: 第三者の出版物での AWS の資料(スクリーンショット、文書など)の利用は通常は許諾しない。非営利・教育目的の限定的なフェアユースは争わない。第 17 節の例示一覧に **「Kiro」が載っている**。AI-DLC は(非網羅の)一覧に無い | VERIFIED |
| Kiro: Data protection | https://kiro.dev/docs/privacy-and-security/data-protection/ | 不明 | 無料プランと個人の購読者は、オプトアウトしない限り入力や応答がサービス改善に使われ得る。企業利用者は使われない。不正利用検知による保持の規定がある。**エージェント実行側のデータの扱いで、情報源の許可の根拠ではない**(E8) | VERIFIED |
| MIT-0(OSI) | https://opensource.org/license/mit-0 | 不明 | 取得は HTTP 403。検索結果の抜粋で、MIT No Attribution の本文と責任免除の語句を確認しただけ | REPORTED |
| MIT-0(SPDX) | https://spdx.github.io/license-list-data/MIT-0.html と https://raw.githubusercontent.com/spdx/license-list-data/main/text/MIT-0.txt | 不明 | HTML は 403。`text/MIT-0.txt` は取得でき、34 版の LICENSE との本文比較の基準にした。HTML の抜粋は「MIT から帰属条項を除いたもの」 | 本文: VERIFIED、HTML: REPORTED |
| aws/mit-0 | https://github.com/aws/mit-0 | 不明 | 検索結果の抜粋のみ。MIT から帰属の要求を外したライセンスという説明 | REPORTED |

## 6. 提案する Registry の変更(WP4。未適用)

`sources.json` との差は 3 エントリだけ(他の 14 エントリはバイト一致。VERIFIED: テスト)。差分の全文は `sources.proposed.diff`(552 行)。

| 変更 | `git-files` | `release-meta` | `tags` | 理由 |
|---|---|---|---|---|
| `terms_urls` | ToS、AUP、レート制限、ベストプラクティス、ページネーションの 5 件。確認日 2026-12-11 | 同左 | 同左 | 現行は ToS 1 件(確認日 2026-12-08、更新日 null) |
| `license` | MIT-0、範囲を固定コミットのリポジトリ内ファイルに限定 | **MIT-0 から UNKNOWN へ**。適用しないと明記 | 同左 | API 応答にリポジトリのライセンスは及ばない |
| `processing` / `publication` | GRANTED(LICENSE)、証拠文を具体化 | **GRANTED から CONDITIONAL へ**、根拠 `NO_RESTRICTION_FOUND` から `SERVICE_TERMS` へ | 同左 | 制限が見つからないことは許可ではない |
| `redistribution` | UNCONFIRMED から **CONDITIONAL** へ(ライセンスの範囲とプロジェクトの方針を分けて記述) | UNCONFIRMED のまま。文言のみ | 同左 | 2 層の分離 |
| `eligibility_status` | ELIGIBLE のまま | **ELIGIBLE から CONDITIONAL へ**。条件 1 件(未充足) | 同左 | 人間の判断の記録を条件にする |
| `rate_limit` | `documented` を具体化。`conditional_get` を **true から false へ** | 同左 | 同左 | 第 7 節: 実装が無い |
| `evidence` | LICENSE の permalink(固定コミット)、SPDX の本文、OSI/SPDX のページ(REPORTED) | リポジトリと Release の URL、ToS | 同左 | 確認できたものとできなかったものを区別 |
| `reeval_due` | 暫定 2027-03-11 | 同左 | 同左 | 依頼どおり。トリガーに `SCOPE_EXTENDED`、`GITHUB_API_TERMS_CHANGED` を追加 |
| `final_eligibility`(追加欄) | 使用範囲、除外、3 層(ライセンス/規約/判断)、再配布の 2 層、定期実行と Backfill の制限、人間の作業 | 同左 | 同左 | スキーマ v1 に置き場が無い |

**この提案の副作用(重要)**: `release-meta` と `tags` が CONDITIONAL になるため、人間の承認前は、このレジストリでは Input Bundle を作れず(`allowed_source_ids` に入らない)、Metadata-only の機械的 Gate も `SOURCE_NOT_ELIGIBLE` と `PUBLICATION_NOT_GRANTED` で止まる(VERIFIED: 第 8 節)。これは意図した動作である。

**人間が承認する場合に変えるもの**(エージェントは行わない。人間が `sources.json` に書く): 3 ソースの `verified_by`、`verified_at`、`enabled`、`enabled_by`、`enabled_at`。`release-meta` と `tags` は加えて `eligibility_status` を ELIGIBLE、`processing_permission` と `publication_permission` を GRANTED(根拠に `HUMAN_DECISION` を追加)、条件の `satisfied` を true にする。`reeval_due` の最終日を決める。`final_eligibility.proposal_status` を `HUMAN_REVIEWED` にする(スキーマ拡張を適用した場合)。

## 7. API 取得制御の結果(WP3)

方法: コードの読解、既存テストの確認、合成データによるテストの追加(`tests/adp/test_adp_fetch_control_final.py`、13 関数)。実ネットワークでの確認は第 1、2、8 節の読み取りだけ。

| 項目 | 結果 | ラベル |
|---|---|---|
| `max_requests_per_run`=30 | **強制されている**。`EndpointGuard` がソースごと、1 回の fetch ごとに数え、超えると `REQUEST_BUDGET_EXCEEDED`。ページ送り中に上限に達すると scope は `LIMITED` | VERIFIED(既存テスト `test_request_budget_enforced`、`test_request_budget_stops_paging_as_limited`、新規テスト) |
| `min_interval_s`=1 | **これまで強制されていなかった**(宣言のみ)。**最小限の修正を入れた**: `GhApiClient.pace()` と `EndpointGuard` が前の要求の終了から 1 秒空ける。Inventory の取得(`UrllibFetch`)にも同じ間隔。トラッカーリポジトリの読み取り(`remote_state`、`get_all_pages`)にも適用。合成クライアントは待たないので既存テストは遅くならない | VERIFIED(新規テスト、偽の時計) |
| `conditional_get`=true | **実装されていない**(`If-None-Match` も `If-Modified-Since` も送るコードは無い)。修正はしていない(結果を保存する仕組み、つまり設計判断が要るため)。提案の Registry では `false` と正直に書いた。他の無効なソースも true と宣言したまま(今回の対象外)。固定コミットの読み取りは内容が不変なので条件付き取得の利点は小さい | VERIFIED。テストが「提案 Registry が、コードの無い機能を主張しない」ことを守る |
| 403/429 と `Retry-After` | 定期実行の収集は**同じ run 内で再試行も待機もしない**。`ACCESS_RESTRICTED` として失敗し、source は `INCOMPLETE`、package は `COLLECTION_PARTIAL` または `COLLECTION_FAILED`。待ち時間(`retry-after` の値)は記録していない | VERIFIED(テスト `test_http_429_with_retry_after_is_not_retried_and_is_partial` など)。ベストプラクティスの「待つ」は、次の run まで待つ形で満たす(INFERENCE) |
| ページネーション | `link` ヘッダーの `rel="next"` に従う。他のホストの next は拒否。`per_page` は 100。ページ上限は定期実行 10、Inventory 50。`x-ratelimit-remaining` が 0 なら次を取らない | VERIFIED(既存テスト) |
| 制限に達したときの状態 | **再開可能で、COMPLETE にも NO_UPDATES にもならない**。定期実行: `LIMITED`/`INCOMPLETE` から `COLLECTION_PARTIAL`、計画の outcome は NO_UPDATES にならない(`verify_plan` が拒否)。Backfill: ページ上限や失敗で Inventory は `INCOMPLETE` になり、`backfill-init` は拒否する。状態ファイルは `IN_PROGRESS` から再開する | VERIFIED(既存テスト `test_page_cap_gives_limited_scope_and_partial_package_never_no_updates`、`test_page_cap_is_incomplete`、`test_incomplete_snapshot_is_refused` など) |
| 定期実行と Historical Backfill の制限の分離 | **別物**。定期実行: 30 要求/回/ソース(ガード)、ページ 10、間隔 1 秒。Backfill(人間が開始): Inventory は REST の一覧をページ 50 まで、要求数の上限は無く、CHANGELOG を候補コミットごとに 1 回読む。間隔 1 秒は今回から強制。提案の `final_eligibility.limits` に両方を書いた | VERIFIED |
| Release の `body` | **受信するが、読まず、使わず、保存しない**。REST の一覧は body を含めて返し、除外する方法は無い。コードは必要な欄だけを取り出し、body は破棄する。Candidate、source_references、inventory、PrivateStore、分析入力のどこにも入らない。`content_sha256` は欄(メタデータ)だけの hash なので body の編集で変わらない。**注意**: `raw_sha256` は応答全体(body のバイトを含む)の hash で、source_references に残る。内容は復元できない一方向の値だが、body に依存して変わる(INFERENCE: 内容の使用ではない。人間が気にする場合は応答の hash を欄の hash に変える変更を検討する) | VERIFIED(新規テスト `test_release_body_is_never_used_hashed_into_candidates_or_stored`、`test_inventory_never_stores_release_body`、既存テスト) |
| 取得の副作用 | `aidlc-git-files` の endpoint は CHANGELOG.md と README.md の 2 つなので、収集は README.md も取得する(メモリ内、保存せず、分析には使わない) | VERIFIED(コードの読解) |
| 配信側の書き込み | `GhApiRemote` の書き込み(POST/PUT)の間隔はベストプラクティスの「変更系は 1 秒空ける」に対応していない。配信は今回実行していない | VERIFIED(読解)、NOT_EXECUTED(実書き込み) |

実際の読み取りの量: WP1 は 40 要求、WP2 は 27 要求、WP5 の bundle 再構築は 2 回(1 回目は入力上限の復元前で、差の原因の切り分けに使った)。この作業全体で、現在の 1 時間枠の `used` は 545 回、残りは 4,455/5,000(VERIFIED: `rate_limit` の読み取り)。すべて直列で、間隔は 1 秒以上。403/429 は 1 回も出ていない。

## 8. 正式設定での ingest 手順(WP5)

検証(VERIFIED): `scripts/source_final_ingest_readiness.py`、結果 `ingest-readiness/ingest-readiness.json`、テスト `test_adp_source_final_ingest_readiness.py`。すべてテンポラリのコピーとメモリ上のレジストリで実行した。名前 `synthetic-human` の承認は**検証専用**で、書き出していない(人間の名前ではない)。

### 検証の結果

| 検証 | 結果 |
|---|---|
| A. 保存済み bundle の hash(27 件) | bundle の hash、record 内の `input_sha256`、dual manifest の hash が **27/27 一致**。Agent A/B/Integration の出力はこの hash に結びついている |
| B1. 現行 `sources.json` で dual-ingest | 27 件が受理されるが Quality Gate は **27/27 BLOCK**(`permission.collect`) |
| B2. 提案(未承認)で dual-ingest | **27/27 BLOCK**(`permission.collect`、`permission.process`、`permission.publish`) |
| B3. 提案+合成の人間承認で dual-ingest | **27/27 REVIEW**。reason code は元の Gate 結果と 27/27 一致。`local_dry_run` は false(メモリ上の有効化ではないため)。**record は元の時計なら 27/27 でバイト一致** |
| B4. 後日(2026-12-12)に ingest した場合 | 変わるのは **`retrieved_at` だけ**(27/27)。`content_sha256` は変わらない(27/27)。**review digest は 27/27 で変わる** |
| C. 最新の候補の hash | 27 件の record file sha256、content_sha256、review digest が closure report 第 7 節の表と **27/27 一致**。改訂版の 4 件(v2.1.4、v2.1.6、v2.1.7、v2.3.0)は `tag-only-rev2` の record、v2.12.0 は `wp4-rev1` の record |
| D. Metadata-only 7 件 | Inventory から再構築した record の契約検査は 0 件の誤り。content_sha256 は表と一致。機械的 Gate は、未承認の提案では `SOURCE_NOT_ELIGIBLE` と `PUBLICATION_NOT_GRANTED`、承認後は通過 |
| E. 固定コミットからの bundle 再構築(27 件、実ネットワーク読み取り) | CHANGELOG の blob SHA、commit、チャンクは **27/27 一致**。ただし bundle の hash は **0/27 で同一**。原因は次の 3 つだけで、**ソース内容の変化は 0 件** |

bundle の hash が変わる原因(E、VERIFIED。時計は保存済みの `prepared_at` に固定し、入力上限は保存済み bundle の制約文から復元して比較した):
1. **API ページ依存(17 件、正式 Release)**: `source_references` の `raw_sha256`(Release 一覧ページの応答全体の hash)。一覧に新しい Release が増えたため変わる。内容の変化ではない。
2. **ツールの変更(10 件、Tag-only)**: closure の修正(`status_line` と `github_release_exists`)で、`/candidate/github_release_exists` と e2 の excerpt が変わる。保存済み bundle は修正前に作られている。
3. **実行時メタデータ**: 実際の再実行では `prepared_at` と `retrieved_at` も変わる(今回は時計を固定して除外した)。

### 再利用の条件と、再利用できない解析

- **再利用できる(27/27)**: 保存済み bundle のファイルを**そのまま**使い、固定コミットの blob SHA が GitHub と一致することを確認したうえで dual-ingest する場合。Agent A/B/Integration の出力は同じ `input_sha256` に結びついたまま有効で、検証(`verify_dual`)を通る(B3)。
- **再利用できない(27/27)**: bundle を**作り直した**場合。bundle の hash が変わり、既存の検査(`input_sha256 does not match the bundle`)が A/B/Integration の出力を拒否するため、3 者の再実行が必要になる。理由は E の 1(17 件)と、さらに 2(Tag-only 10 件)。**Tag-only の 10 件は、ツールの変更があるため、作り直した bundle を使う限り再利用できない**(改訂した 4 件を含む)。
- 注意: 保存済み bundle は生の CHANGELOG の行を含むため git に入れられず、この sandbox の作業ツリー(`/projects/sandbox/adp-backfill-work/`)にだけある。**失われると復元できず、再分析が必要になる**。保管方法の決定が要る(第 10 節)。Metadata-only 7 件には分析がないので、再利用の問題はない。

### 手順(人間が承認した後。エージェントは実行しない)

1. 人間が `sources.json` を第 6 節のとおりに書き換える(3 ソースの `enabled`、`verified_*`、`enabled_*`、`release-meta`/`tags` の `eligibility_status` と許可)。レジストリの不変条件(`ENABLED_UNVERIFIED`、`ENABLED_WITHOUT_HUMAN_RECORD`)が検証する。他のソースは有効にしない。
2. 保存済みの run ディレクトリ(版ごとの `analysis-input/`、`analysis-output-a/`、`analysis-output-b/`、`integration-*`、`dual-run-manifest.json`、`plan.json`)を新しい作業ディレクトリへコピーする(`run/`、`site-data/`、`dual-final/` は除く)。
3. 固定コミットの CHANGELOG の blob SHA が bundle と一致することを `scripts/source_final_used_files_audit.py` で確認する(一致しなければ、その版は再分析)。
4. `PYTHONPATH=src python3 -m adp.cli dual-ingest --package aidlc --out <作業ディレクトリ>`(**`--local-enable` を付けない**)。期待: `gate=REVIEW`、`local_dry_run` が false。BLOCK なら Registry の記録を確認する。
5. 後日の ingest では `retrieved_at` が変わるため、**review digest(`publish_check.review_digest`)は closure の表と一致しなくなる**。人間の承認は、再 ingest した record の digest に対して行う。Metadata-only は `reviewed_content_sha256`、`reviewed_version`、`reviewed_commit_sha`。
6. `deliver --repo <o/n> --expect-dual`(ドライラン)で `DRY_RUN_OK` を確認する。`--execute` は人間が `ADP_ENABLE_REMOTE_WRITES=1` で行う(NOT_EXECUTED)。

### `local_dry_run` と Human Gate

- 元の site-data は `local_dry_run: true` で、`deliver --execute` は `LOCAL_DRY_RUN_DATA` で拒否し、`publish-check` も拒否する(VERIFIED: テスト `test_execute_refuses_synthetic_records_and_local_dry_run_data`)。**フラグの削除による回避はしていない**。正式設定で ingest し直すと、フラグは false で生成される(B3)。
- Quality Gate は 27 件とも REVIEW までで、`HUMAN_APPROVED` は設定していない。承認は `docs/ops/publication-boundary.md` の `human_review` marker(`reviewed_content_sha256`、`reviewed_record_sha256` など)を人間が書き、`publish-check` が PASSED になることで成立する。marker は「ファイル上の主張」で、書いた人を証明しない(既存の制限)。
- 注意(VERIFIED): `publish-check` と Metadata-only の機械的 Gate は `enabled` を見ない(ELIGIBLE と `publication_permission` が GRANTED を見る)。したがって、有効化の記録がなくても、現行の `sources.json`(release-meta が ELIGIBLE/GRANTED)ではこの 2 つの検査は通る。提案では CONDITIONAL にしたので止まる。

## 9. 商標と非公式表示の確認(WP6)

方法: `site/` のコードと設定の読解、AWS Trademark Guidelines(第 5 節)との対応。**画面の確認(ブラウザ)は今回していない(NOT_EXECUTED)**。デザインの変更は提案しない。直すとすれば文言だけである。

| 確認項目 | コードから分かること | 画面の確認が要ること |
|---|---|---|
| プロジェクト名 | 「Agentic Dev Pulse」。AWS の標章を含まない。第 7 節(標章を名称に組み込まない)に抵触しない(VERIFIED: `i18n.ts`) | なし |
| ロゴ | 自作の波形マーク(紫の角丸四角)。コメントで「Kiro のロゴでも公式の標章でもない」と明記。`<img>` やロゴの画像はサイトのソースに無い(VERIFIED: `PulseLogo.astro`、grep) | Kiro のロゴ(幽霊の形)との類似は、見た目での確認が要る(UNKNOWN) |
| Kiro と AI-DLC の名称 | サイドバー、見出し、パッケージ名に平文で使う。**Kiro は AWS の標章**(VERIFIED)。第 13 節のフェアユースは、平文のみ、事実を述べる、提携を述べない、が条件で、コードの範囲では満たす(INFERENCE)。AI-DLC の標章上の位置づけは UNKNOWN | 実際の見え方での確認 |
| 公式のロゴや画像 | 使っていない。フッターに「公式ロゴは使用していません」とある(VERIFIED) | なし |
| 公式サービスとの混同 | 「非公式プロジェクト」の表示がサイドバー(Base.astro 171 行)にあり、フッター(180 行)と About に「Amazon Web Services および Kiro とは提携・承認・後援の関係にありません」(en/ja)がある。全ページの共通レイアウトにある(VERIFIED) | 各画面での目立ち方(UNKNOWN)。サブタイトル「Kiro / AI-DLC / AWS Dev Tools」は、AWS の製品群のような印象を与え得る(INFERENCE) |
| AI 生成の明示 | 詳細ページに「AI が生成した分析」と、誤りを含み得ること、モデル名(不明なら「UNKNOWN(記録なし)」)、テンプレート生成の場合はその旨がある(VERIFIED: `DetailPage.astro`、`i18n.ts`) | 一覧のカードでの表示は、コードだけでは確認していない(UNKNOWN) |
| Privacy Notice | あり(en/ja)。アカウント、フォーム、解析、Cookie なし。他サイトへのリソース要求なし。コメント欄は無効(設定で `giscus.enabled: false`。VERIFIED)。フォントは同梱で外部要求なし(REPORTED: ui-redesign の文書) | 実際の通信が 0 件か(ブラウザの記録は過去の evidence にあるが、今回は再確認していない。REPORTED) |
| 訂正・削除の経路 | 訂正ページから GitHub の Issue テンプレート `correction-request.yml`(存在: VERIFIED)へ。権利者も同じ経路で削除を依頼できる | GitHub のアカウントが無い人向けの連絡経路は無い(UNKNOWN: これで足りるか) |
| 配色とフォント | 主色 `#9146FF`、背景 `#101014` など(`tokens.css`、ダークのみ)。フォントは Inter、Noto Sans JP、JetBrains Mono(OFL-1.1、同梱。REPORTED: 設計文書)。**Kiro の公式サイトの配色・フォントとの比較はしていない**(Kiro のサイトを取得しない指示のため) | 第 10 節(トレードドレスの模倣禁止)に関わる。**Kiro のサイトと並べた人間の目視が必要**(UNKNOWN)。ダークな背景と紫のアクセントは一般的な組み合わせで、アイコンや図形は自作(INFERENCE)。類似が気になる場合は `tokens.css` の 2 つの値を変えれば済む(提案のみ) |
| README | 「Built with Kiro, powered by agents.」(関係を述べる語句は第 13 節の例の範囲)。非公式の明記は無い | 追記の判断 |

**文言の修正案(適用していない。人間が決める)**

| 場所 | 現行 | 案(英) | 案(日) |
|---|---|---|---|
| `shell.subtitle`(サブタイトル) | Kiro / AI-DLC / AWS Dev Tools | Updates for Kiro and AI-DLC (unofficial) | Kiro と AI-DLC の更新情報(非公式) |
| `footer.unofficial` に追記 | (現行の文のみ) | Kiro and AWS are trademarks of Amazon.com, Inc. or its affiliates. They are named here only to say what is tracked. | Kiro と AWS は Amazon.com, Inc. またはその関連会社の商標です。ここでは追跡対象を示すためだけに名称を使っています。 |
| `privacy.body` に追記 | (現行の 4 文) | Correction requests are public GitHub issues, and GitHub's own privacy statement applies there. Analysis text is produced from public source files; no visitor data is sent to the analysis agent. | 訂正依頼は公開の GitHub Issue で、そこでは GitHub 自身のプライバシーステートメントが適用されます。分析文は公開されたソースファイルから作成し、訪問者のデータは分析に送りません。 |
| `corrections.body` に追記 | (現行の 3 文) | (人間が、GitHub 以外の連絡先を用意する場合のみ追記) | (同左) |
| `README.md` 冒頭 | (非公式の表示なし) | Unofficial. Not affiliated with, endorsed by, or sponsored by Amazon Web Services or Kiro. | 非公式です。Amazon Web Services および Kiro とは提携・承認・後援の関係にありません。 |

## 10. 人間が承認すべき項目

エージェントは次を行わない。1 から 8 が承認、9 から 12 が決定である。

1. `aidlc-git-files` の MIT-0 の読み(第 1 節、第 2 節)と、3 つの許可(自動取得、AI 処理、公開)の確認。`verified_by`、`verified_at` の記録。
2. `aidlc-release-meta` と `aidlc-tags` の、事実メタデータの処理と公開に関する HUMAN_DECISION(第 4 節 E4)。
3. 自動取得の根拠(GitHub の規約。個別の許可は無い)を受け入れるか。AUP 第 6 節と、Inventory の raw 取得(E5、E6)を含む。
4. 再配布の方針(MIT-0 の範囲は許す、プロジェクトは生の本文を再配布しない)が意図どおりか。
5. 提案の Registry(第 6 節)の採否。`conditional_get` を false と書くこと。再評価の最終日(暫定 2027-03-11)。
6. スキーマ拡張案の採否(`schema-extension.proposal.json`)。不要なら追加欄を載せない選択もある。
7. 3 ソースの正式有効化(`enabled`、`enabled_by`、`enabled_at`)。他のソースは有効にしない。Kiro 公式サイトのソースは無効のまま。
8. 34 候補の事実確認と `human_review` marker の記入(再 ingest 後の digest に対して)。Tag-only 10 件の `review.unknown_status` は警告のまま(人間の方針どおり)。
9. v1.0.0 と v1.0.1 の SCOPE_UNCLEAR の扱い。使用ファイルは影響を受けないので、そのまま公開してよいかの判断。
10. 保存済み bundle の保管方法(git に入れられない。第 8 節)。再構築は 27 件の再分析を要する。
11. 第 9 節の文言修正案の採否と、画面の目視確認(Kiro のサイトとの配色の比較を含む)。
12. エージェント実行側(Kiro)のデータの扱い(E8)。使うプランとオプトアウトの設定。

## 11. 正式有効化の GO/NO-GO

| 対象 | 判定 | 理由 |
|---|---|---|
| 正式有効化(全体) | **NO-GO(現時点)** | 人間の検証と決定が未了。エージェントは有効化できず、していない |
| `aidlc-git-files` | **条件付き GO を推奨**(人間の承認が条件) | MIT-0 本文の同一性を 34 コミットで確認(VERIFIED)。使用ファイル(ルート CHANGELOG.md)に例外なし。自動取得の根拠は GitHub の規約(個別の許可なし)で、人間が受け入れる必要がある(E5、E6) |
| `aidlc-release-meta` | **NO-GO**(HUMAN_DECISION が記録されるまで) | MIT-0 は適用できない。制限が見つからないことは許可ではない |
| `aidlc-tags` | **NO-GO**(同上) | 同上 |
| 34 候補の公開 | **NO-GO** | 事実確認、Human Gate、再 ingest 後の承認、配信、デプロイがすべて NOT_EXECUTED |
| 技術的な ingest の準備 | **GO(検証済み)** | 第 8 節。人間が承認し、保存済み bundle を使えば、27 件は REVIEW まで進む。Metadata-only 7 件も承認後に機械的 Gate を通る |

残るリスク(要約): 第 3 節の E4 から E8 と E10。規約と商標は変わり得る(再評価)。`conditional_get` は全ソースで宣言と実装が食い違う。配信の書き込みの間隔は未対応。正規表現の走査は権利の確認ではない。bundle は git にない。承認 marker は誰が書いたかを証明しない。

## 12. 実行したテストと再現

| 項目 | 結果 | ラベル |
|---|---|---|
| Python 全体(`python3 -m pytest -q`) | 1483 passed、789 subtests passed(開始時 1448 passed) | VERIFIED |
| Source Registry(`test_adp_registry.py`、`test_adp_aidlc.py`、`test_adp_kiro.py`) | 51 passed | VERIFIED |
| API 取得制御(`test_adp_adapters.py`、`test_adp_pagination.py`、`test_adp_collection.py`、`test_adp_inventory.py`、`test_adp_fetch_control_final.py`) | 全件成功(全体の実行に含む) | VERIFIED |
| 証拠(`test_adp_technical_evidence_audit.py`、`test_adp_backfill_wp4/wp6_evidence.py`、`test_adp_backfill_gate_rerun.py`、`test_adp_closure_review_package.py`、新規 2 ファイル) | 全件成功 | VERIFIED |
| Publication Gate の回帰(`publish_check`、`withdrawal`、`gate`、`metadata_only*`、`delivery_run`、`tag_only`) | 229 passed | VERIFIED |
| 過去 evidence の不変(`test_past_evidence_is_byte_identical_to_the_baseline_commit`) | 成功。**途中で一度失敗した**: 新しい evidence ディレクトリが「新規ファイルの許可リスト」に無かったため。原因を確認し(過去ファイルの変更ではない)、許可リストに新ディレクトリ `docs/evidence/phase-1/source-eligibility-final/` を足した(前の段階と同じ方法)。バイト一致の検査(manifest と `git ls-tree`)は変えていない。期待を緩めていない。過去 evidence は変更していない | VERIFIED |
| `git diff --check` | clean | VERIFIED |
| 実リポジトリへの `publish-check` | 未実行(`data/` が無い。closure で `NO_PUBLISHED_INDEX` を確認済み) | NOT_EXECUTED |
| サイトのビルド、ブラウザ確認 | 未実行(サイトを変更していない) | NOT_EXECUTED |

再現: `scripts/source_final_license_audit.py`(WP1)、`scripts/source_final_used_files_audit.py`(WP2)、`scripts/source_final_registry_proposal.py`(WP4。オフライン)、`scripts/source_final_ingest_readiness.py [--rebuild]`(WP5)。前の 3 つと `--rebuild` は GitHub への読み取りの要求を行う。

## 付録: 変更した場所

- コード: `src/adp/adapters.py`(`GhApiClient.pace`、`pace_client`、`EndpointGuard` の間隔)、`src/adp/inventory.py`(`UrllibFetch` の間隔)、`src/adp/remote_state.py`(読み取りの間隔)。テスト: `tests/adp/test_adp_fetch_control_final.py`、`test_adp_source_final_proposal.py`、`test_adp_source_final_ingest_readiness.py`、`test_adp_technical_evidence_audit.py`(許可リストに 1 ディレクトリ)。
- 新規 evidence: `docs/evidence/phase-1/source-eligibility-final/`(`license-audit/`、`used-files/`、`ingest-readiness/`、`sources.proposed.json`、`sources.proposed.diff`、`schema-extension.proposal.json`)。
- 変更していない: `sources.json`、過去 evidence、`schemas/`、`data/`(存在しない)、`site/`、Publication Gate の規則。push、PR、デプロイ、スケジュール登録はしていない。外部 LLM API は使っていない。
