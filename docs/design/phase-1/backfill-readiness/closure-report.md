# Closure report: 公開ブロッカーの限定的な修正(Backfill readiness の締め)

対象ブランチ `feat/phase1-autonomous-mvp`(開始時の HEAD `bfe817eb2bf1be5a76949e6cc2ba8ebe7d917c29`)。前回の作業は `final-report.md` に記録されている。
今回の範囲は WP1 から WP7 に限る。完全な再 backfill、分析アーキテクチャの再設計、外部 LLM API、大きな UI 変更は行っていない。

ラベル: **VERIFIED**(コマンド、テスト、ファイルを実際に読んで一致を確認した)、**REPORTED**(エージェントまたは operator の申告で、プラットフォームでは確認していない)、**INFERENCE**(推論)、**UNKNOWN**、**NOT_EXECUTED**、**NOT_MEASURED**。

先に結論を書く。

- 何も公開、配信、マージ、承認していない。`HUMAN_APPROVED` はどこにも設定していない。`data/site-data/` は書いていない(`data/` は存在しない)。push していない。main には触れていない。外部 LLM API は使っていない。34 候補はすべて `REVIEW_REQUIRED` のままである。
- 事実の確認(Human fact check)は NOT_EXECUTED。分析内容が正しいかは UNKNOWN。Gate の REVIEW は「人間が見る」の意味であり、正しさの証明ではない。
- 文書の言語: この文書と `docs/evidence/phase-1/backfill-closure/` の調査メモは日本語で書いた。前回までの `final-report.md` などは英語中心(一部日本語)で、「前回に揃える」と「日本語で書く」が食い違うため、指示の「日本語で書く」を優先した。生成物(review package)と運用文書(`docs/ops/`)は既存ファイルの言語(英語)に揃えた。

## 1. Metadata-only 公開条件(WP1)

`publish-check` が Metadata-only 項目を正式に判定するようになった(VERIFIED: `src/adp/publish_check.py`、`src/adp/metadata_only.py`、`tests/adp/test_adp_metadata_only_publication.py` 48 件、`tests/adp/test_adp_metadata_only.py` 48 件)。

| 要件 | 実装 | 拒否コード(例) |
|---|---|---|
| Metadata-only 専用 schema | `schemas/metadata-only-record.schema.json`。解析内容(summary、claims など)を任意の深さで拒否 | `MO_SCHEMA`, `MO_ANALYSIS_CONTENT_PRESENT` |
| 許可された(ライセンス承認済み)ソース | 登録済み、ELIGIBLE、`publication_permission` が GRANTED、パッケージが一致 | `MO_UNKNOWN_SOURCE`, `MO_SOURCE_NOT_ELIGIBLE`, `MO_PUBLICATION_NOT_GRANTED`, `MO_SOURCE_PACKAGE_MISMATCH` |
| 正確な version と commit | 承認 marker に `reviewed_version` と `reviewed_commit_sha` を必須とし、record と一致を要求。`--inventory-snapshot` を渡すと snapshot と突き合わせる | `MO_VERSION_NOT_ATTESTED`, `MO_COMMIT_NOT_ATTESTED`, `SNAPSHOT_*` |
| HTTPS の公式ソース URL | https、host は `github.com`、登録ソースのリポジトリ内、commit または version を名指す | `MO_OFFICIAL_URL`, `MO_OFFICIAL_URL_VERSION_COMMIT` |
| 分析不能の理由 | `reason_not_analyzable`(code と detail)が schema 上必須 | `MO_SCHEMA` |
| 分析内容がないこと | index、detail、label が record から作られる固定文言と一致し、余計なキーも拒否 | `MO_INDEX_DIFFERS_FROM_RECORD`, `MO_DETAIL_DIFFERS_FROM_RECORD`, `MO_DETAIL_EXTRA_KEYS` |
| 人間の承認 | index と detail の APPROVED marker が同一で、`review_status` が PUBLISHED | `NO_HUMAN_REVIEW`, `MO_NO_HUMAN_REVIEW`, `MARKER_MISMATCH`, `MO_REVIEW_STATUS` |
| 承認対象 hash の一致 | marker の `reviewed_content_sha256` が record の公開 hash(`review_status` を含む)と一致 | `MO_STALE_REVIEW`, `MO_CONTENT_HASH` |

- 分析済み record の既存ルールは緩めていない(VERIFIED: 既存の `test_adp_publish_check.py`、`test_adp_withdrawal.py`、`test_adp_gate.py` が全件成功し、`LOCKED_BLOCK` の確認テストもある)。Metadata-only らしい item や detail は必ず Metadata-only ルートに回り、分析済みルートでは通らない(`test_metadata_only_cannot_pass_as_analyzed`)。
- 否定テスト(未承認では公開できないことの証明): 未承認、`REVIEW_REQUIRED`、marker なし、pending と rejected の marker、別 version と別 commit の marker、古い hash、承認後の編集(再 hash した場合も)、ソース権限なし、別リポジトリの URL、http、分析内容の混入(5 か所)、record 欠落、2 重公開、CLI の拒否。コミット済みの 7 候補(v0.1.0 から v0.1.6)は実 registry で `NO_HUMAN_REVIEW` と `REVIEW_STATUS` により公開不可(VERIFIED)。
- Tag-only 公開管理との整合(VERIFIED): Tag-only の Metadata-only は `github_release_exists` が false、日付が UNKNOWN で、サイトの固定文言が「GitHub Release は存在しない」旨を言う。分析済みの Tag-only record には、record、index item、detail label の `release_classification` の一致、`github_release_exists` が false、`published_date` が null、stable などの Release として見せないことを追加で要求する(`TAG_ONLY_INCONSISTENT`、引き締めのみ)。
- 限界: marker は「ファイル上の主張」で、誰が書いたかは証明しない(既存の marker と同じ)。version と commit が真かどうかは、snapshot を渡さない限り人間の marker の attestation に依る。実 registry の GRANTED は agent-proposed で人間検証済みではない(第 6 節)。サイトの build に Metadata-only の公開ツリーを通す確認は NOT_EXECUTED(loader は未知の detail キーを無視するコードだと読んだが、build は実行していない、INFERENCE)。
- 文書: `docs/ops/publication-boundary.md` に表を追加した。

## 2. Tag-only 修正結果(WP2)

対象: v2.1.4、v2.1.6、v2.1.7、v2.3.0 だけ。他の版は再分析していない。

- 原因(VERIFIED: コードと record): bundle の証拠行 e2 が `release_status=unknown; published=unknown` で、同じ bundle の `release_classification.github_release_exists=false` と食い違って見えた。v2.1.4 では Integration が A の「GitHub Release なし」を、この行と矛盾するとして落とした(REPORTED: `AGENT-NOTES.md`)。
- ツール修正(VERIFIED: `src/adp/agentic.py` の `status_line`、`tests/adp/test_adp_agentic.py` に 2 件追加): 今後の Tag-only bundle の行は `github_release_exists=false (tag only, no GitHub Release); release_status=unknown (not a formal release classification); published=none ...` になり、`candidate.github_release_exists` も false を持つ。正式 Release の行は変えていない。
- 4 件の bundle は作り直していない。作り直すと `input_sha256` が変わり、Agent A と B の出力が無効になって 3 者の再実行が必要になるためである。代わりに、Integration の改訂依頼(`REVISION_REQUEST.md`)に構造化された事実(classification、`github_release_exists`、日付)を載せた。
- 新しい候補 revision(新ディレクトリ `docs/evidence/phase-1/backfill-closure/tag-only-rev2/<version>/`、過去 evidence は未変更): 各 version で、状態と日付の UNKNOWN 1 件を、次の 2 つを分けて述べる文に置き換えた(en と ja)。(1) その tag の GitHub Release は存在しないので Release の公開日もない。(2) その tag が正式リリースにあたるかは、確認したソースには明記されていない。v2.1.6 だけは要約の「タグのみのリリース」の 1 文も同じ 2 点に直した。A、B、bundle、その他の claim、evidence、coverage は同一(VERIFIED: `revision-summary.json` の差分。record の claim 差分は該当 1 件のみ)。
- やり方の事実(REPORTED、orchestrator の申告): この session には separate な Integration agent を起動する手段がなく、Integration 出力の決定的な文言置換を orchestrator が `scripts/closure_tagonly_revision.py` で行い、既存の `dual-collect`、`dual-register-run --revision`、`dual-ingest`、deliver dry run を通した。Integration revision の独立性は **NOT_GUARANTEED**(ラベル `orchestrator-closure-wp2-<version>` は独立した agent の run ではない)。
- 結果(VERIFIED): `agent-check` ok、Gate は 4 件とも REVIEW(改訂前と同じ reason code)、BLOCK 0、delivery dry run `DRY_RUN_OK`、`verify-refs` は 4 件の 39 参照がすべて MATCH(`tag-only-rev2/verify-refs.json`)。品質フラグは改訂前と同一。`review.unknown_status` は、Tag-only では `release_status` が `unknown` のままなので残る(人間の判断事項)。
- 注意(VERIFIED): record の `content_sha256` は **改訂前と同じ**(ソース内容の hash であり、分析文では変わらない)。改訂版かどうかは record ファイル sha256 と review digest で区別する(第 7 節)。
- 新しい文言が正しいか(特に「GitHub Release は存在しない」)は、GitHub 上で人間が確認する必要がある(NOT_EXECUTED)。

## 3. v2.8.1 の再確認(WP3)

詳細: `docs/evidence/phase-1/backfill-closure/v2.8.1-recheck.md`。

- 対象は HIGH 優先で MINOR にした 1 件、CHANGELOG の u6(11 行目、README の古い注記の削除)。
- 固定コミット `215afe1a61cb06e43002f5ace9ede10dfad80ed4` の `CHANGELOG.md` の blob SHA は bundle と GitHub の取得結果が一致(`ee240a87...`)。節 12 行の不一致は 0(VERIFIED)。
- 判断: **MINOR は妥当**(INFERENCE。1 行の記載が文書の変更だけを述べ、コマンド、動作、終了コード、互換性を変えると書いていない)。優先度が HIGH になったのは `removed` というキーワード判定のためである。既存の MINOR 理由は具体的で `MINOR_REASON_WEAK` も出ていない。他の HIGH 5 件はすべて引用されている。
- 新しい revision は作っていない。候補 `7a6da165d975...` が最新。
- 残る点: `v2.8.0...215afe1` の比較で README の変更が 543 行ある。2.8.1 に属するかは UNKNOWN、CHANGELOG 範囲外で NOT_MEASURED。

## 4. SC10 の修正(WP4)

- 旧文言「Is anything stated as FACT that rests on ...」は、正直な答えが NO なのに NO が拒否されるため、YES が「確認した」の意味になったり NOT_APPLICABLE にされたりした(REPORTED: `AGENT-NOTES.md`)。
- 新しい問い(`src/adp/dual.py` の `SEMANTIC_CHECKLIST`、VERIFIED): 「コードや AWS の挙動に依存する FACT は、すべて、ソースが述べていること(CHANGELOG の文、または固定コミットのコード文で未実行と明記したもの)だけを述べていて、未実行のコードや未検証の AWS の挙動を観測済み、検証済みとして示していないか」。YES が良い答えである。
- 答えの意味と扱い(入力にも載る。`docs/ops/agentic-analysis-instructions.md` 節 P.1):

| 答え | 意味 | 扱い |
|---|---|---|
| YES | 該当する FACT をすべて読み直し、未実行や未検証を検証済みとして示すものはない | note 不要 |
| NO | まだ 1 件以上ある | まず直す(ソースが述べる範囲に言い換える、INFERENCE か UNKNOWN にする)。直せないときは、claim id を書いた note つきの NO を答える。note つきの NO は受理され、review queue の P1 `CHECKLIST_NO` に載る。note なしの NO は拒否。**問題が残るのに YES を要求しない** |
| NOT_APPLICABLE | 該当する FACT がない | 確認した内容の note が必須(なければ拒否) |

- 他の項目(SC1 など)は従来どおり NO を拒否する。古い入力は古い SC10 の文言とルールのまま検証される(互換性。`tests/adp/test_adp_closure_sc10_workspace.py` 9 件)。27 件の解析済み候補の SC10 の答えは旧文言の下のもので、比較できない(review package に明記)。
- 効果の測定(新文言で答えの質が上がるか)は NOT_MEASURED。新しい run をしていないため。

## 5. 残る agent workspace のリスク(WP4)

実施したこと(VERIFIED: `src/adp/workspace.py` の `DEVIATION_RULES`、brief への追加、`agentic-analysis-instructions.md` 節 P.2、テスト): 既存機能の範囲で、探索しない、自分のディレクトリ外に scratch を作らない、credential らしい名前のファイルは開かない、という制約に加え、逸脱時の扱いを明記した。新しい sandbox は作っていない。

- **STOP して報告**: credential らしいファイルや環境変数を開いた、他の role のファイルや sibling の作業ディレクトリを読んだ場合。出力は使わず、operator が破棄を判断し記録する。
- **記録して続行**: 自分の外のディレクトリを一覧した、別の場所に scratch を書いた、広い検索をした(他 role の内容や credential は読んでいない)場合。最終返信で報告する。
- すべての最終返信は `DEVIATIONS:` 行(`none known` または 1 逸脱 1 行: したこと、外の内容を読んだか、見たもの)で終える。自分がしたこと、見たことだけを書く。

残るリスク(解消していない。完全な技術的隔離は主張しない):

1. 全 role が同じ機械、同じファイルシステム、同じ OS ユーザーで動く。他 role の出力、兄弟ディレクトリ、リポジトリ、過去の evidence、`/tmp` は技術的に読める(VERIFIED: `workspace.py` の docstring)。
2. 制約は指示のみで、逸脱を検出する仕組みがない。`DEVIATIONS:` 行は agent の自己申告(REPORTED)で、報告されなかった逸脱は見えない。行の欠落も機械では検出していない。
3. 過去の逸脱(REPORTED): `/tmp` の一覧(v2.11.1。`access_token` という名前のファイルが見えたが開いていない)、作業ツリー全体の grep(v1.0.1。他 workspace の schema 行を目にした)、多数の `/tmp` の scratch ファイル。他 role の出力を読んだという報告はないが、プラットフォームでは検証していないので、漏えいがなかったとは言えない(UNKNOWN)。
4. この session の orchestrator の逸脱(自己申告): `ls /projects/.kiro` でディレクトリ名を一覧した。ファイルは開いておらず、credential らしい名前のファイルの内容は見ていない。それ以外の作業は指示された `/projects/sandbox/` 配下で行った。
5. ここで出した制約が実際の run で守られるかは未確認である(新しい agent run をしていない)。NOT_EXECUTED。

## 6. Source Registry の状態(WP5)

詳細: `docs/evidence/phase-1/backfill-closure/source-registry-investigation.md`。`sources.json` は変更していない。未承認のソースは有効化していない。

- `SOURCE_DISABLED` の正体(VERIFIED): 元の実行は `--local-enable` で、ELIGIBLE な GitHub ソース 3 つ(`aidlc-git-files`、`aidlc-release-meta`、`aidlc-tags`)を**メモリ上だけ**で有効にしていた(一時的な検証設定)。リポジトリの正式設定では aidlc の 7 ソースすべてが `enabled: false` で、`verified_by`、`enabled_by` は null。`scripts/backfill_gate_rerun.py --local-enable-in-memory` で、27/27 が判定と reason code とも一致し `SOURCE_DISABLED` が 0 になることを再現した。正式設定のままでは、27 件すべてで `permission.collect` が BLOCK になり、生の Gate 判定は 27 件とも BLOCK である。
- 帰結(VERIFIED: コード): 元の site-data は `local_dry_run: true` で、`deliver --execute` は `LOCAL_DRY_RUN_DATA` で拒否し、`publish-check` も拒否する。コミット済みの dry run を実配信に使うことはできない。
- 3 つの許可は別項目: 自動取得(`check_stage collect`。`enabled` も必要)、AI 処理(processing)、公開(publication)。3 ソースとも 3 つが GRANTED だが、すべて「agent-proposed、人間未検証」である。release-meta と tags の 2 つは根拠が `NO_RESTRICTION_FOUND`(制限が見つからないだけで許可の証明ではない、INFERENCE)。再配布(redistribution)は UNCONFIRMED。
- 使用ソース: 解析済み 27 件が `aidlc-git-files`、正式 Release の 17 件と Metadata-only 7 件が `aidlc-release-meta`、Tag-only 10 件が `aidlc-tags`。`aidlc-release-notes`(CONDITIONAL)、`aidlc-pages`(PENDING)、`aidlc-github-atom` と `aidlc-third-party`(EXCLUDED)は無効のままで、使っていない。
- 34 候補の公開に必要な人間の判断(D1 から D8): ソース規約と 3 つの許可の人間による検証、`sources.json` での正式な有効化(`verified_by`、`enabled_by` などを人間が記録)、正式設定での再 ingest の方法(bundle は git にない)、再配布の範囲、Tag-only 10 件を載せるか、Metadata-only 7 件を載せるか、候補ごとの事実確認と承認、公開と配信。内容は調査メモの第 3 節の表のとおり。

## 7. 最新の候補 hash(WP6)

34 版のリストは維持した。内訳は解析済み 27(うち Tag-only 10)と Metadata-only 7。`content_sha256` はソース内容の hash で、改訂した 4 件でも変わらない。区別には record ファイル sha256 を使い、承認 marker には `reviewed_content_sha256` と `reviewed_record_sha256`(review digest)を書く(Metadata-only は `reviewed_content_sha256`、`reviewed_version`、`reviewed_commit_sha`)。表の hash は `REVIEW_REQUIRED` の現状のもので、人間が `review_status` などを編集すると record が変わるので、最後の編集の後に digest を再計算する(`docs/ops/publication-boundary.md`)。
v2.12.0 のファイルは site-data の wrapper で、digest は内側の `record` のもの。生成元: `docs/evidence/phase-1/backfill-closure/review-package/index.md`(VERIFIED: テストが record から再計算して一致を確認)。

| Version | Kind | Revision | content_sha256 | record file sha256 | review digest (record) |
|---|---|---|---|---|---|
| v0.1.7 | Formal Release | earlier candidate | `19d9e93d673b7ce7bc60d88a68edc9c5f0001e09ab907994791accbbf30b7414` | `98139783a81c5f3392dd5234e798e5e3151e754e06c24c9fd624e2ce1b8d5b9e` | `4914535fc35dd87d91468fa624582e5dbf8c13588b1aa4739ed0d7fa01652984` |
| v0.1.8 | Formal Release | earlier candidate | `f9f5983fc1a9faadb1b5ea1dc3da37e8e0e98b5ede6f6bb756e840e8c4d56067` | `19de4f3750cc6340e0c195bf9f972a7ea6e91f46004ed92b53b8c10bafc53447` | `7c5d681ee6bab6f3c6d7adaa52ba36cdeb02b31d5b78a7ed3377ef23034a15a6` |
| v1.0.0 | Formal Release | earlier candidate | `2da679fbe4eaa93bf7bdc5dd5c4cdeefb19f9c3ce58fd622fab4b7e8889abc14` | `3fed4ce1234391222808c4de648fd44d889ff329815ca1c1a69272d0783f353a` | `40b1abcd41a2ab402e5d67b16c2ed06f06b183c809ae07a941ac5dfb852fe005` |
| v1.0.1 | Formal Release | earlier candidate | `321390c20cb692ed32930ce2842af334e50e7dc33a49a8ce82257b3434b31892` | `b2e04a51ecd34caf5f4c5d18953ecbf8e0bbffc12f3e24e372b6cb19ed290da0` | `cf65a12b3a1bf0fe3fa1bb0f0e79de90b00a40534c4fb909d862fd0e1dc956d9` |
| v2.1.1 | Tag-only | earlier candidate | `85d4aaefc2e67f8bcec269910affcb6946c40e41583d2f85e68b89255b3a6b32` | `dc37db8736b3cfaf545f3db053dbcb0ecc427ee2ca5e12955c5b6570fca4f487` | `639aa4b476b3b66c50e2f4c99bbd4fb52aaa5b7aed209db3701c719009a2d045` |
| v2.1.2 | Tag-only | earlier candidate | `715829131a3b43d7aa63b5ff58d97c4c0620e4ec76eca76c897c4d1861576be5` | `6fad6c1a526b5ee9ca68ee89a7340eca839193894c03e9d2bf968de0f815b6dd` | `eee5d5b14cf758a442a3eff856da86e16cccfa6e52c4b1109a79349cb5ce6fea` |
| v2.1.3 | Tag-only | earlier candidate | `9cb6cef0597a458ff0b3de6b83019a51abac401045f19b3f38e36b90e59d72d9` | `9b32b8c862fa62a301148bf5731f44ba1ab915f474a7640fa04597701ae9e1a6` | `71f03637c14884f7e9766000cdcbb4869a37078438409c2a508cbd15749ce079` |
| v2.1.4 | Tag-only | closure rev2 (wording) | `857bac4d280142f02d0b1cfdfde7d31ee07a532d89d19e74aac34150069ebb02` | `a06674bb3917dd798a5bb609a234abd2f6a3fff9e6289dd7732ac02a51cff738` | `e64f8231f30f2f46ba1ba69c12fd3b817fe54ee8786b29193a6de5a927eb78d0` |
| v2.1.5 | Tag-only | earlier candidate | `760294163be35e4c99d1490c5e67e942f81b452dce974eb9ce97db9e13ae6bb9` | `2ac8c23f9409b243f8d5471a16d01205787c32d2ec9c91eb826d51185dadd69d` | `0d7c4a50089d04733e1a17d85c81dd3df0f195315bff3e6c8d282388da493cd7` |
| v2.1.6 | Tag-only | closure rev2 (wording) | `a99bcfe5f053c5ad82805f9a57d1736b47d8d4d7966623d5014e48afa9ec3dc6` | `ac9e4497a3eed02c41182897a7d3ec5fca4dbeef5c06a5fb980ec8ab5ee63406` | `bc910979b0f531c12be157bca8446e16ee4f17b84b77e1dc77f343f187021624` |
| v2.1.7 | Tag-only | closure rev2 (wording) | `7492c1cf9ebf578e439acd12a722a6b6f8aaa6117661daf384befb5329361c44` | `01e442e2db8646c7bd76aefc764600bb744d6b1860a04333258d852375f87df9` | `88677e5ae8101edbc8904be0d14aa8600df4fe842d0c6c89cb71a07341750096` |
| v2.2.0 | Tag-only | earlier candidate | `5cc9b6cbeb3d8c05c03e16bbbcf4014f98d345820295b30b28aac8e54fde642b` | `90f859abd46c14454ec59896d21319e29d360a4bdf20b87d7cb9d8b34e4f775f` | `f7d49e83473fa32c88906ec57d76822ccf21b675ccda688b135c7223037d85bc` |
| v2.3.0 | Tag-only | closure rev2 (wording) | `23ff349de643408d20185530adc21e05f14ed164ba923bd75e6143ef6c789044` | `77da5e63df955a7a6dc46f0d82e840826a705ca834ab797be04fa0e70a1e71a3` | `76a3167cc3661ffb75a2db2b724bde1fb6586f9d72c5078e9f18e6f65fe075ef` |
| v2.6.18 | Tag-only | earlier candidate | `bf8f769bce9bcd5700c134146b1ef227bef00f115f0a4505185686f4d73e5f14` | `3b653eb183c89b4cbd4db334a6aec45c5411880227f69fcd2934ba400d421ac2` | `3e1b140c47f9b1096b61c980ea04c9395e65f288dd0391e86ee8e76885542cff` |
| v2.7.0 | Formal Release | earlier candidate | `4eb94ad21cc2de7f2c78312315093b9cb8c863d537ed9c7898b7b19056948af2` | `6a9383a970eff056c9e7d08747f346a0a6d3940c743f2bd19cbe841481e92a00` | `72ba6915204340bfde9b4679965e030ba3062456e2842a0c4d5d5125c50d4944` |
| v2.8.0 | Formal Release | earlier candidate | `ece1f1f72b3714d9f36b872d957ea8244c9a12959836a3d9ffef1644cfd90417` | `37f198d2a645282d81dd0d0cf79c83afcdd03e8389af17e38b597587c316cae4` | `50a4e5f8c32170a51dd763cbbf120dfb92bb7cfc69411de59afb56af5b27c57a` |
| v2.8.1 | Formal Release | earlier candidate | `7a6da165d97542fff603dc88a10338676329ef98fab516cd699c2d8fe10e1550` | `a4cfb508ad2ea07605289bc0725ad6c0e13004538376ac30f1b34710aba668b4` | `f0f0a8a06c7bfda8bb4f48d54a15c41dd74e1377684401f5e1053d0363e99fc1` |
| v2.8.2 | Formal Release | earlier candidate | `8c1f39c54f48eedd09ff9494c3f8c24bfccfc3c9d75404757cb17a215dd570b2` | `50cc940077c919161d4e4456201cdf68300faa849c00509ed60fccad331e66e9` | `9febd24f7f929a38c5559d49aa1d2a87190dd9de2c25afaaf02de023cf3dacbc` |
| v2.9.0 | Formal Release | earlier candidate | `8cd3d9c920f583e846dc6f8015f4333476d46dfca61878538e095a0f9d23ac3d` | `558f1c78ae75047d8e93798cf1ec2d08e4da864d10ad6e40d1efeb6621de857d` | `331c1de7faa8b62f6fcb253cd7e2ea768413a0974729c576787c13950be2854d` |
| v2.10.0 | Formal Release | earlier candidate | `a4e24f0d6519ada017af1f81b2671ebab2484076eac1ba1bbfead15976aa0071` | `99c85b30ed56b46bbb1bdfd38e4d651cd2a4f26f7c1e4a6ada5bcac715ccdc13` | `c4b706722581ff633b335092c6cff2f6aca83512e68bba64e9d08dd4ee94d99a` |
| v2.11.0 | Formal Release | earlier candidate | `160dc98f3f0e7534899ab0601ec81fc264c7434691fb4781e93e177b787d939e` | `92e34a86e8f6f6c038e87c4076c973847c266582a17c4f58a924b2fd4e091ba2` | `316493743e939c82c1c484b1575361cf828c84075d86ee6566fdb42564cf2501` |
| v2.11.1 | Formal Release | earlier candidate | `a6cb0d83d61b1d10cae7724c7f9ebd368282260948a07eb2131346e5a837b47b` | `7f0b254c1acf797f1a043651aafa362afd4d56db548a0332f80ab9419623942b` | `f717c3a69aeb61a0dd9a6e5fc0e2308b18d8bff224fcb1ff1d687badf63939e8` |
| v2.11.2 | Formal Release | earlier candidate | `6a158b0bd8a6e7a3328e1281db87c2396e5846da7b2b657d379202b42eaca095` | `965ad8a7d3bbcabba37b6d28b2d34210608a451f98f2547eb5334288b7d0395b` | `7c6bc1c702bb2d75c51b6c2e58822a764841b2f650e120b816a7b3ffaf7ce050` |
| v2.11.3 | Formal Release | earlier candidate | `0ebdfa717f83cfe1aad68e2b54c7ed748366339dec52c8e0511195d6188204ee` | `da9dd3f427c2fdb1a53ea724d7a34ea01adeb92b44244d4bbe4eac340e9e8c9d` | `06ad016aa7ef7450e9c108f89c1a192ef9854e38e1a2b67502b7aac6d3310fbb` |
| v2.11.4 | Formal Release | earlier candidate | `d9f9242a6a25dadafbe3ecf22c65633e200152104c92e1ea12ec390c67f94f13` | `a6e259dcf7eb3cd3cbe43f2875826cc20671dbcc488e217fd4759eae16c00e50` | `ef3f90cb0182f2c7afc0e822d6c268bb33f853e1348729bb5701a7fda9e8cfbe` |
| v2.11.5 | Formal Release | earlier candidate | `2c5a37741c95d3e05ab25b5fcececd0f5815a7b499822cab722cd55db53e62ac` | `1877525fcedf36c04a668ca37c03cd94f6581d59d3e0b4f1690996e1d5f6357c` | `eb44bd30c1111b75900dc0440046f319fedb33c0ae0eedd43e576b98e4730cc7` |
| v2.12.0 | Formal Release | earlier candidate | `0c2cd722620e1219b678f896e8b6624829a99d28bfebf3d5845fba28b0f442c0` | `2f03beef394114f0f77518908352773fd7bc2bf2a86205c9e0b94bbca68b1377` | `2d2d9b96db5324702e6e61b46e79432c3a47b0bb12b509e2cf040a4216b8deae` |
| v0.1.0 | Metadata-only | earlier candidate | `cfcc2fe5a93427e44b864981ebaeacaff25a7683e96cd91339b40447d9861c3f` | `9f271943dac18f4d8300d9823a028373c0197d34fd1935bcca2b1f246d2bb38e` | n/a (approval target is `content_sha256`, which covers `review_status`) |
| v0.1.1 | Metadata-only | earlier candidate | `e073318f4c0d5b70c631951249ca1c7db6743b644958c1a16175c58ba6de8f57` | `4923fd4bfa0fbeff5ae0603e7730e8e7fe38394610f986e254ced0835d6cb2cc` | n/a (approval target is `content_sha256`, which covers `review_status`) |
| v0.1.2 | Metadata-only | earlier candidate | `d6fa413111369ac13217eecf7b8fa17f6437077105b689f93d8f88aa1770f31f` | `5f38d059f86d66907e1b71b2de28f8709a97f4c3ee1c4b2660bb7150745dd5f5` | n/a (approval target is `content_sha256`, which covers `review_status`) |
| v0.1.3 | Metadata-only | earlier candidate | `d75516bf4932ec22d765cd876110df7fea8e3d3a8693edffd71a91d7bd761a69` | `ba6e168b804b51b3d678adb568ab94fef0875bcfdfa598674c4142c20f137216` | n/a (approval target is `content_sha256`, which covers `review_status`) |
| v0.1.4 | Metadata-only | earlier candidate | `9f5f0c2b0eaf53ddcf27151f7c6ad6b399e1cf4db499a86d53b2830ec52e67b5` | `2cfddc2721a506d0dfec63f94fb3a334cd2912c441647a985d31d5c5cce8a444` | n/a (approval target is `content_sha256`, which covers `review_status`) |
| v0.1.5 | Metadata-only | earlier candidate | `db3f298d7a06882617349c8f7321e241f5363893e7c5f4b6d04e9e81386c4f06` | `909378929da2249f68e3b7c4f573b6b39c51305669d1eb97e663091e98e49340` | n/a (approval target is `content_sha256`, which covers `review_status`) |
| v0.1.6 | Metadata-only | earlier candidate | `dcd747dab2772acaad0a7cd47bbd9646fcba11702db5855dc6db5779dc1028c5` | `1ed979ef4756ce9eaeeb305135480049fd498b7a6d93f47bc1ff162c00869820` | n/a (approval target is `content_sha256`, which covers `review_status`) |

Human Review Package(`docs/evidence/phase-1/backfill-closure/review-package/`、新ディレクトリ。前回の `backfill-readiness/review-package/` は未変更で、生成テストが今も一致する)は、既存の review 項目をひとつも消さず、次の 6 群に分けた一覧を index に追加した: (1) 事実確認が必要な claim、(2) ja/en 整合の確認、(3) 機械的な警告、(4) エージェント間の矛盾、(5) ソース規約、(6) 公開承認。改訂した 4 件の entry には、改訂の説明と確認項目 C1 から C4 を追加した。

## 8. テスト結果(WP7)

| 項目 | 結果 | ラベル |
|---|---|---|
| Python 全体(`python3 -m pytest -q`) | 1448 passed、789 subtests passed(開始時 1375 passed、789 subtests) | VERIFIED |
| Metadata-only(契約 48 件と公開 gate、Tag-only 整合 48 件) | 96 passed(`test_adp_metadata_only*.py`) | VERIFIED |
| Tag-only(`test_adp_tag_only.py`、`test_adp_agentic.py`) | 4 passed、47 passed(Tag-only bundle の 2 件を追加) | VERIFIED |
| Dual-agent(`test_adp_dual*.py`、integration evidence、SC10) | 139 passed | VERIFIED |
| Publication gate(`publish-check`、withdrawal、gate) | 109 passed | VERIFIED |
| 証拠検証(過去 evidence の不変、wp4 と wp6 の evidence、gate 再実行、review package) | 53 passed。過去 evidence は 1 件も変更されていない(新規ファイルは `backfill-closure/` だけ) | VERIFIED |
| Quality Gate の再実行(正式設定) | 27/27 一致、`SOURCE_DISABLED` は別報告で 27 | VERIFIED |
| Quality Gate の再実行(メモリ上の有効化) | 27/27 一致、`SOURCE_DISABLED` 0 | VERIFIED |
| `verify-refs`(改訂した 4 件) | 39 参照すべて MATCH | VERIFIED(ネットワーク取得) |
| 実リポジトリへの `publish-check` | `NO_PUBLISHED_INDEX` で拒否(想定どおり) | VERIFIED |
| `git diff --check` | clean(作業ツリー、コミット列) | VERIFIED |
| UI の Vitest、Astro check、build | UI を変更していないため実行していない | NOT_EXECUTED(必要なし) |
| ブラウザ確認、Metadata-only 公開ツリーのサイト build | 未実行 | NOT_EXECUTED |
| 27 件全体の `verify-refs` の再実行 | evidence を変更していないので再実行していない(前回は 638 参照 MATCH) | NOT_EXECUTED |

## 9. 人間の承認手順

エージェントは以下のどれも行わない。

1. `docs/evidence/phase-1/backfill-closure/review-package/index.md` を開く。先頭の「Explicit human check items」、「Latest candidate hashes」、6 群の一覧、残る課題を読む。
2. ソース規約(D1、D2): `source-registry-investigation.md` の判断 D1 から D4 を行う。3 ソースの規約とライセンスを確認し、3 つの許可を確定し、`sources.json` で `enabled`、`verified_by`、`verified_at`、`enabled_by`、`enabled_at` を人間の名前と日付で記録する。これをしないと Gate は BLOCK で、配信もできない。
3. 候補ごとの事実確認: 各 entry で CHANGELOG の節を読み、FACT と Evidence の表の URL を開いて確認し、ja と en を比べる。改訂した 4 件(v2.1.4、v2.1.6、v2.1.7、v2.3.0)は、GitHub 上で該当 tag に Release がないことを確認する(C1 から C4)。v2.8.1 は `v2.8.1-recheck.md` を踏まえ MINOR の妥当性を確認する。
4. 公開方針: Tag-only 10 件と Metadata-only 7 件を載せるかを決める。
5. 承認の記入: `human_review` marker を、分析済みでは `reviewed_content_sha256` と `reviewed_record_sha256`、Metadata-only では `reviewed_content_sha256`、`reviewed_version`、`reviewed_commit_sha` つきで、最後の編集の後に計算して書く。承認(`HUMAN_APPROVED`)を設定できるのは人間だけで、`docs/ops/publication-boundary.md` の Human Gate に従う。
6. `PYTHONPATH=src python3 -m adp.cli publish-check`(Metadata-only がある場合は `--inventory-snapshot` も推奨)を実 `data/` で実行し、PASSED を確認する。
7. 正式設定(メモリ上の有効化なし)で再 ingest してから、`ADP_ENABLE_REMOTE_WRITES=1` と `deliver --execute`、PR のレビューとマージ、デプロイを人間が行う。

エージェントに禁止されていること: `HUMAN_APPROVED` の設定、`data/site-data/` への書き込み、push、PR 作成(orchestrator の指示がない限り)、デプロイ、スケジュール登録、GitHub 設定の変更、外部 LLM API の呼び出し、過去 evidence の編集、Gate の REVIEW を承認として扱うこと。

## 10. 最終 HEAD SHA

コミットは自分自身の SHA を含められないため、ここには書かない。最終 HEAD の SHA は、この run の最後のメッセージに書く(`git rev-parse HEAD`)。

## 実施しなかったこと、未解決の点

- Integration の separate agent による revision と、A/B の再実行: NOT_EXECUTED(この session にその手段がなかった)。改訂 4 件の独立性は NOT_GUARANTEED。
- 4 件の bundle の作り直し: NOT_EXECUTED(A/B 出力が無効になるため)。ツールの修正は今後の bundle に効く。
- 新しい SC10 文言と `DEVIATIONS:` 規則の実効性の測定: NOT_MEASURED。
- 事実確認、Human Gate、公開、配信、デプロイ、Source Registry の人間による検証と有効化: NOT_EXECUTED。
- credit の消費量: NOT_MEASURED。モデル名: UNKNOWN。
- 未決の判断: 第 6 節の D1 から D8、および「`release_status` が `unknown` のままの Tag-only に対する Gate 項目 `review.unknown_status` を許容するか」。
