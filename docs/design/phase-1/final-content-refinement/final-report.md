# Final Content Refinement: Final Report

Language: 日本語(英語の用語を併記)。Japanese with English key terms.
Labels: VERIFIED(この作業で実行・確認した)、REPORTED(オーケストレーターまたは既存ファイルの記述。再実行していない)、INFERENCE(推論)、UNKNOWN(確認できない)、NOT_EXECUTED(実行していない)。
Status: IMPLEMENTED(コードまたは文書がある)、VERIFIED(確認を実行した)、HUMAN_APPROVED(人間が承認した)。**HUMAN_APPROVED はこの報告のどの項目にも設定していない。** 自己評価は独立レビューでも人間の承認でもない。この報告は aidlc を実行したと主張しない(NOT_EXECUTED)。動作は「文書の記述」または「固定したコミットのコードの実装」として述べる。

この報告は 2 回に分けた作業(run A: エンジン・設定・手順書、run B: 2 つの分析の書き直しとこの報告)の最終報告である。run A の事実は `.kiro/specs/phase1-mvp/tasks.md` と git の履歴による(REPORTED)。run B で再実行したものは VERIFIED と表記する。以前の報告 `docs/design/phase-1/content-quality-improvement/final-report.md` の数値は履歴として変更していない。

## 1. 開始条件 / Starting conditions

| 項目 | 値 | ラベル |
|---|---|---|
| Branch | `feat/phase1-autonomous-mvp` | VERIFIED(`git branch --show-current`) |
| run B 開始時の HEAD | `eda21111a9b189356840fb222c8e880388faa915`(run A の最後の commit。origin の同ブランチと同じ) | VERIFIED(`git rev-parse HEAD`、`origin/feat/phase1-autonomous-mvp`) |
| 依頼文にある HEAD | `db68ec5c06f8d8e42c56b08f6449feecf0041b0e`(オーケストレーターが確認した開始時の HEAD。content quality の最終 commit で、`eda2111` の祖先) | REPORTED。祖先であることは VERIFIED(`git merge-base --is-ancestor`) |
| main | `aaa1d5e0965976c0d3adaf2cb2e2bb28bc4c965c` | VERIFIED(`git rev-parse origin/main`) |
| PR | #16 Draft / Open / 未マージ | REPORTED(オーケストレーター)。run B では PR に触れず、push もしていない |
| run A の基準 | tested SHA `173993b`: pytest 848、vitest 93、`astro build` 12 ページ、`astro check` 0 errors | REPORTED。run B の開始時は VERIFIED しなおしていない(最後に pytest 864 を実行) |
| 制約 | push しない、PR に触れない、履歴を書き換えない、Scheduled Task の登録・実行をしない、実 PR を作らない、Pages・Discussions・giscus を有効化しない、Ruleset を変更しない、`sources.json` の情報源を有効化しない、依存関係を追加しない、`docs/evidence/phase-0` を編集しない、`HUMAN_APPROVED` を設定しない。GitHub の読み取りは `awslabs/aidlc-workflows` への `gh api` の GET のみ。Release Notes 本文、Issues、PR、kiro.dev は読まない。Chromium のダウンロードは再試行しない | REPORTED(依頼文)。遵守は section 7 |

## 2. N-1〜N-9への対応結果 / Response to N-1 to N-9

Crew の N-1 から N-9 の一覧は repository にない。依頼文に内容があるのは N-1、N-2、N-4 だけで、**N-3 と N-5 から N-9 の本文は UNKNOWN**(推測で書いていない)。詳細は `docs/evidence/phase-1/final-refinement/aidlc-final/review-table.md` の先頭の表。

| # | 対応 | 分析の claim ID(v2.11.4 / v2.11.5) | 一次情報(固定コミットで実際に読んだ行) | ラベル |
|---|---|---|---|---|
| N-1 | 「`infra` のすべての実行に plan approval が適用される」を削除。通常の指示された作業では plan approval がある(`plan_approval: on`、Code Generation は人の Plan Approval の下で IaC を書く)。同じファイルは、Guard Policy off の下で plan approval を undirected work では引き下げると述べる。無人実行が undirected work に当たるかは UNKNOWN(`NOT_DETERMINABLE_FROM_PRIMARY_SOURCES`、checked_sources は changelog、s1、s2、s3)。日英とも修正 | v2.11.4 `constraints-1`(EXISTING_CONTEXT)、`applicability-7`、`unknowns-1`、`aws-developer-impact-2`(CONTEXTUAL。どちらの場合もあり得ると記述)、`how-to-use-9` | `core/scopes/aidlc-infra.md` at `61fdb12` の L14、L27、L38-L43。`CHANGELOG.md` の L10、L145 | VERIFIED(読み取り)。無人実行の動作は UNKNOWN、NOT_EXECUTED |
| N-2 | doctor の JSON `status` を実装から FACT に変更: `failed` / `warning` / `ok`、警告だけなら `ok: true`・終了コード 0、更新の状態が `invalid-config` なら終了コード 2(`ok: false`、`status` は件数に従う)、使い方の誤りは `code: 2`、`status: "usage"`。残る UNKNOWN は `status` と終了コードが常に対応するか(`withWorkflowFindings`、`collectDoctorReport` が取得した範囲の外) | v2.11.5 `compatibility-2`、`compatibility-3`、`unknowns-3`、`specific-changes-7` | `core/tools/aidlc-doctor.ts` at `30d674e`(739 行、31,288 バイト、blob `afd7834e`)の L584-L739 を取得。`code` は L703-L707、JSON 出力は L710-L723、`status` は L716-L720、使い方の誤りは L584-L597。Crew の L704-L720 付近と近いが、自分で行番号を確認した | VERIFIED(コードの読み取り)。実際のコマンドの実行結果は NOT_EXECUTED |
| N-3 | UNKNOWN(本文なし)。対応していない | - | - | UNKNOWN |
| N-4 | `infra` の `guard_policy: off` を `scope: EXISTING_CONTEXT` にし、「2.11.0 からの既存の動作」と明記。サイトの Layer 2 でも表示される | v2.11.4 `specific-changes-10`、クイックサマリー 2 | 同コミットの `CHANGELOG.md` **L379**(2.11.0 の項)を補足として取得: Guard Policy は `enterprise` を除くすべての出荷済みスコープで `off`(`security-patch` と `infra` は以前 `strict`)。Crew の記述に頼らず一次情報で確認 | VERIFIED(読み取り) |
| N-5〜N-9 | UNKNOWN(本文なし)。自分の再読で分かった事項のみ修正: 読んでいない文に依存した旧推論の削除、日英の確実性の機械チェック(`quality_flags` 0)、重複の統合(重複文 0)、承認ステップの順序は「文書の順序」と明記 | 該当する ID は UNKNOWN | - | UNKNOWN |

## 3. 分析内容の修正前後比較 / Before and after

「前」は run 3(`docs/evidence/phase-1/content-quality/aidlc-final/`)、「後」は `docs/evidence/phase-1/final-refinement/aidlc-final/`。分量は `adp.cli analysis-size`(指標であって公開条件ではない)。

| 項目 | v2.11.5 前 | v2.11.5 後 | v2.11.4 前 | v2.11.4 後 |
|---|---|---|---|---|
| 主張(FACT / INFERENCE / UNKNOWN) | 99(88 / 5 / 6) | 53(45 / 3 / 5) | 124(107 / 10 / 7) | 68(56 / 8 / 4) |
| 引用(文字数) / 参照リンク | 11(795) / 56 | 6(205) / 55 | 21(1,451) / 101 | 10(497) / 100 |
| 項目単位: 引用 / MINOR / NOT_ANALYZED(64 と 92) | 57 / 2 / 5 | 52 / 12 / 0 | 84 / 2 / 6 | 86 / 8* / 0 |
| 本文 EN(CHANGELOG 節に対する比) | 34,284(118.3%) | 22,276(76.8%、ABOVE) | 45,573(120.8%) | 31,768(84.2%、ABOVE) |
| 本文 JA(同) | 21,448(74.0%) | 14,578(50.3%、WITHIN) | 29,269(77.6%) | 21,257(56.4%、WITHIN) |
| 重複文 EN / JA | 0 / 0 | 0 / 0 | 0 / 9 | 0 / 0 |
| 重要な変更の網羅 | - | チェックリスト 31 行すべて PRESENT または MINOR(理由付き) | - | チェックリスト 34 行すべて PRESENT または MINOR(理由付き) |
| UNKNOWN の理由 | 4 NOT_DETERMINABLE、2 OUT_OF_SCOPE | 4 NOT_DETERMINABLE、1 OUT_OF_SCOPE | 5 NOT_DETERMINABLE、2 OUT_OF_SCOPE | 3 NOT_DETERMINABLE、1 OUT_OF_SCOPE |
| `verify-refs` | 67 / 67 MATCH | 61 / 61 MATCH | 122 / 122 MATCH | 110 / 110 MATCH |
| `analyze-ingest` / Gate / `quality_flags` | ACCEPTED / REVIEW(`review.unknowns` のみ)/ 0 | 同左 | 同左 | 同左 |
| `astro build` / `astro check` | 12 ページ / 0 errors(両版とも同じ site) | 同左(新しい preview data でも 12 ページ) | 同左 | 同左 |
| 自己採点(100) | 85 | **87** | 89 | **89** |

\* v2.11.4 の MINOR は **8 単位**(訂正。以前の版は 6 と記載)。`change_coverage` が MINOR として挙げる単位は u15、u16、u17、u18、u78、u80、u85、u87(5 項目)。そのうち 2 単位は claim にも引用されているため、各単位を 1 回だけ数える ingest の対応付けは cited 86、minor 6(86 + 6 = 92)になる。6 は後者の値で、依頼の 8 は前者に一致する(VERIFIED: `analysis-output/aidlc-release-v2.11.4.json` の `change_coverage` を数えた)。v2.11.5 は両方の数え方で 12。履歴: 「6」は run B の最初の報告と `README.md`、`self-evaluation.md`、`tasks.md` にあり、同時に訂正した。

- 数値の出所: `ingest-summary.json`、`gate-result.json`、`verify-refs.json`(171 件すべて MATCH)、`size-report-*.json`(VERIFIED)。依頼文の旧数値(EN 32,717 と 42,947 文字)と上の「前」の数値は、数え方が違う(`analysis-size` は同じ bundle に対して run 3 の出力を測り直した値)。
- **重要な変更の確認**: 前回の分析と CHANGELOG の節から重要な変更(breaking、移行・互換、インストール・更新、CI・無人実行、`infra`、ハーネス、AWS 関連)を挙げ、新しい分析での claim ID または MINOR にした理由を `review-table.md` の各版のチェックリストに記録した。**理由なく落とした項目はない**(INFERENCE: 同じ agent による照合)。細部が要約された長い行(例: v2.11.4 の 76-78、117、119、125、129、133 行)は、claim に要約があり、残りは CHANGELOG に任せている(自己評価 R1)。MINOR は v2.11.5 が 12 単位(表示の文言、プランの質問の周辺事例など)で、多めなので人間が確認する。
- UNKNOWN の変化: v2.11.5 の doctor `status` は FACT(実装)と残る UNKNOWN に分けた。v2.11.4 の無人実行の UNKNOWN は N-1 の訂正に合わせて書き直した。重複していた UNKNOWN は統合した。

## 4. 情報量と読みやすさの改善結果 / Layers and readability

- **Layer 1 クイックサマリー**: 各版 8 項目(`REQUIRED` / `RECOMMENDED` / `NONE`)。最重要の変更、影響を受ける利用者、更新時の注意事項、対応の必要性、AWS 関連、未確定事項の順。サイトは最初に表示し、各項目から Layer 2 の項目へ戻れる(VERIFIED: ビルドした英語・日本語の v2.11.4 詳細ページにクイックサマリーの見出しがある)。
- **Layer 2 技術分析**: 既存の `fields` をそのまま使用。同じ事実を 1 つの項目に集約し、適用条件は `applicability`、例外は `constraints`、互換性は `compatibility` に置いた。低重要度の変更は理由付きで MINOR。
- **Layer 3 根拠**: 短い引用(≤200 文字、レコード合計 ≤1,500 文字)と、固定コミットの permalink・行範囲・`range_sha256` を持つ参照リンク。引用は 6 件と 10 件に減った。
- 既存の Schema と UI を再利用した(run A で追加した `quick_summary` と `scope` のみ。run B ではコード、Schema、サイトを変更していない)。分量は指標であり、重要な適用条件や例外を削って合わせていない。EN は指標の 70% を超える(76% と 84%)。JA は 50% 付近。

## 5. 今後の自動分析への反映内容 / Reflected into future analyses

`docs/ops/agentic-analysis-instructions.md` に run B で学んだ 2 つの実用的な規則と 1 つの統合の注記を追加した(コミット `abdfe4f`):

1. 新しい変更と既存の動作を区別するために、`CHANGELOG.md` の古い項を補足として取得してよい。参照リンクで引用し、引用(quote)にはしない(`verify-refs` は CHANGELOG.md の補足からの引用を節の外の行と読んで `HASH_MISMATCH` にする。run B で実際に起きた。ツールは変更していない)。
2. ソースコードに基づく主張は「固定したコミットのコードの実装」としての FACT、実行はしていないと明記し、範囲が示さないものは UNKNOWN にする。範囲は判断の全体が入るように選ぶ。
3. 統合の注記: `CONDITION_WITHOUT_APPLICABILITY` は同じ行を引用する適用条件の項目があれば足りる(文の繰り返しは不要)。サイズの比は英語の CHANGELOG 文字数で割るため、日本語は低く出る。

## 6. 追加参照ファイルの設定変更 / Supplement configuration

- run A の設定を run B で使用した: `packages/aidlc/package.json` の `supplement_max_files` = 5(1 から 5 を検証、`adp.pinning` の上限 5)、`supplement_paths` に正確なパス `core/tools/aidlc-doctor.ts`(`core/tools/` ディレクトリも `core/` 全体も許可しない)。run B の設定変更はない(VERIFIED: `git diff eda2111 HEAD -- packages sources.json` は空)。
- run B の bundle は各版 4 ファイル: v2.11.5 は doctor の L584-L739(5,949 文字、20,000 文字の上限内)、v2.11.4 は `CHANGELOG.md` の L370-L382(7,688 文字)を追加。`sources.json` の `"enabled": true` は 0 件(VERIFIED)。
- **これらは引き続き人間が判断する項目**: 正確なパスの許可(3 ファイル。doctor は TypeScript のソースで、凍結済みの適格性文書の文言の外)と、補足の件数 5。利用者の指示に基づくが、`HUMAN_APPROVED` は設定していない(`docs/ops/agentic-analysis-instructions.md` section G)。元に戻す場合は、doctor を使った v2.11.5 の分析と、`core/` を使った v2.11.4 の分析を再生成する。

## 7. テスト結果 / Test results

| コマンド | 結果 | ラベル |
|---|---|---|
| `python3 -m pytest -q` | **864 passed、789 subtests passed**(基準 848 + run B の新規 16) | VERIFIED |
| `cd site && HOME=/tmp ASTRO_TELEMETRY_DISABLED=1 npm test`(vitest) | 7 ファイル、**93 passed**(変更なし) | VERIFIED |
| `npm run build` | 12 ページ(既定のデータ) | VERIFIED |
| `npx astro check` | 0 errors、0 warnings、0 hints | VERIFIED |
| `ADP_SITE_DATA=../docs/evidence/phase-1/final-refinement/aidlc-final/site-data npm run build` | 12 ページ。v2.11.4 の英語と日本語の詳細ページにクイックサマリーの見出し | VERIFIED |
| `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=<同上> npm run build` | 拒否、exit 1("index.preview_not_published is not false"、"no human_review marker") | VERIFIED |
| `PYTHONPATH=src python3 -m adp.cli publish-check` | `REJECTED NO_PUBLISHED_INDEX`(期待どおり) | VERIFIED |
| `sources.json` の有効な情報源 / `docs/evidence/phase-0` の差分(vs main) | 0 件 / 差分なし | VERIFIED |
| `ruff --select F,E9`(`src` と新規テスト) | 通過 | VERIFIED |
| `analyze-ingest`(`--local-enable`)/ Gate | 2 件とも ACCEPTED / REVIEW(`review.unknowns` のみ)、リモートへの書き込み 0 | VERIFIED |
| `verify-refs` | 171 件すべて MATCH | VERIFIED |
| ブラウザでの表示(360、375、768、1440 px) | Chromium が使えないため未実施。ダウンロードは再試行していない | NOT_EXECUTED |

- 追加したテスト(変更範囲のみ): `tests/adp/test_adp_final_refinement_wp1.py` の 16 件(クイックサマリー 5 から 8 件と claim ID の解決、`scope` マーカー、N-1 の訂正と UNKNOWN の維持、N-2 の doctor の主張、`verify-refs` の件数、input-manifest の doctor 範囲、サイズ報告、レビュー表、自己採点の合計、古い証跡の保持)。古い証跡のテストは変更していない。
- **tested SHA(最後のコード・テスト・サイトの変更)**: `610bb5ec7a643f61ac368bce706c4b8f09172e27`(テスト追加。run B にコードとサイトの変更はない)。この SHA で pytest 864 を実行した(VERIFIED)。それ以降の commit は文書のみ: `docs/ops/ui-browser-check.md`、`.kiro/specs/phase1-mvp/tasks.md`、前回の報告へのポインタ、この報告。
- **Crew 確認後の再実行(VERIFIED)**: commit `a27907e`(クイックサマリー 3 の修正と再 ingest)の後、`python3 -m pytest -q` 864 passed(789 subtests)、vitest 93、`astro build` 12 ページ、`astro check` 0 errors、`verify-refs` 171 件すべて MATCH、`analyze-ingest` 2 件 ACCEPTED と Gate REVIEW(`review.unknowns` のみ)、`ADP_REQUIRE_PUBLISHED=1` のビルドは拒否(exit 1)、`publish-check` は `REJECTED NO_PUBLISHED_INDEX`、`sources.json` の有効は 0 件、`docs/evidence/phase-0` の差分なし。既存のテストの期待値は変更していない(コードとサイトの変更はなく、テストは新しい文面でそのまま通った)。コード、テスト、サイトの最後の変更は引き続き `610bb5e`。証跡データの最後の変更は `a27907e`。それ以降(WP2 から WP4 と本節)は文書のみ。
- run B の commit(local のみ。push していない): `2d6f07b`(分析と証跡)、`abdfe4f`(手順書)、`610bb5e`(テスト)。以降の文書の commit は最終返信を参照。

## 8. 残存課題 / Open items

| ID | 重大度 | 内容 |
|---|---|---|
| P0 / P1 | 0 件 | 私の見方では 0 件。Crew の N 一覧に対する網羅性は UNKNOWN |
| R1 | P2 | 統合による圧縮。長い行の細部が要約または CHANGELOG 任せ。同じ agent が書き、行と突き合わせた読みは他にない |
| R2 | P2 | v2.11.4: 無人の `infra` 実行が undirected work に当たるか、コードプランの承認でどうなるか(UNKNOWN。試験実行 NOT_EXECUTED でのみ確定) |
| R3 | P2 | v2.11.4: 適用に使う AWS アカウント、認証情報、ツール(UNKNOWN) |
| R4 | P2 | v2.11.5: doctor の `status` と終了コードが常に対応するか(取得範囲の外。`invalid-config` の条件も範囲の外) |
| R5 | P2 | v2.11.5: 更新の提案に答えた後の `aidlc config` の終了コード(UNKNOWN) |
| R6 | P3 | EN の分量が指標の 50〜70% を超える(76%、84%)。条件を削ってまで合わせていない |
| R7 | P3 | N-3 と N-5〜N-9 の本文は repository になく UNKNOWN |
| R8 | P3 | 同じ agent の確認、人間と独立モデルのレビューなし、aidlc 未実行、ブラウザ確認 NOT_EXECUTED |
| R9 | P2(人間の判断) | 正確なパス 3 ファイルの許可と補足件数 5(section 6) |
| R10 | P3 | `verify-refs` が CHANGELOG.md の補足からの引用を扱えない(変更していない。手順書に回避を記載) |

## 9. 最終HEADとPR状態 / Final HEAD and PR state

- この報告は、自分を含む commit の SHA を含められない。最終の HEAD はオーケストレーターの最終返信と PR の本文に記載される。
- PR #16: Draft / Open / 未マージ(REPORTED。run B では触れていない)。origin のブランチは `eda2111` のまま(local は先行)。push していない。
- 作業ツリーに run B と無関係の未追跡ディレクトリ `.agents/` がある(環境由来。commit していない)。

## 10. 人間による受入テストの手順 / Human acceptance test procedure

詳細は `docs/ops/ui-browser-check.md`(「Acceptance check on your own machine」)。

1. 新しい preview data でサイトを起動: `cd site && npm ci`、`ADP_SITE_DATA=../docs/evidence/phase-1/final-refinement/aidlc-final/site-data ASTRO_TELEMETRY_DISABLED=1 npm run dev`(または `npm run build` と `npm run preview`)。ネットワークに公開しない。
2. **クイックサマリーの確認**: 各詳細ページ(`/updates/aidlc-release-v2.11.5/`、`/updates/aidlc-release-v2.11.4/`)の最初に 8 項目がある。ラベル(FACT / INFERENCE / UNKNOWN)と対応(REQUIRED / RECOMMENDED / NONE)を読み、2 つのリンクを開いて、指す項目と同じ内容かを確認する。v2.11.4 では `guard_policy: off` の項目が既存の動作として表示されることを確認する。
3. **`review-table.md` で比較**: 先頭の N-1、N-2、N-4 の表の一次情報の行を permalink で開き、claim の文と一致するか確認する(N-1: `core/scopes/aidlc-infra.md` L14 と L27、N-2: `core/tools/aidlc-doctor.ts` L703-L723、N-4: `CHANGELOG.md` L379)。次に各版のチェックリストで、重要な変更が新しい分析に残っているか、MINOR の理由が妥当かを確認する(特に v2.11.5 の MINOR 12 単位)。人間の確認欄に記入する。
4. **日英**: 言語を切り替え、3 つの claim で EN と JA の意味(確実性、否定、条件)が同じかを比べる。
5. **フィルター**: ホームでパッケージと分析状態のフィルターを使い、解除できることを確認する。
6. **リンク**: 根拠の permalink、関連項目、クイックサマリーからのリンクが既存のページまたは固定コミットの行を開くことを確認する。
7. 幅 360、375、768、1440 px の表示確認(横スクロールなし、読みやすさ)は **NOT_EXECUTED**(この環境では Chromium が使えない)。人間が手元で行う。
8. 公開境界: `ADP_REQUIRE_PUBLISHED=1` のビルドが拒否されること、`publish-check` が `NO_PUBLISHED_INDEX` で拒否することを確認する(手順は `ui-browser-check.md`)。

結果は日付、ブラウザ、commit SHA とともに記録し、実行しなかった手順は NOT_EXECUTED のままにする。この報告は承認を記録しない。

## 11. Crew の最終内容確認の記録 / Crew final content check (recorded after run B)

**REPORTED(オーケストレーターの伝達)。Crew のレビュー本文は repository にない(UNKNOWN)。この agent は再実行していない。** 次の内容は伝えられた結論だけを記録する。

| 項目 | 内容 |
|---|---|
| 結論 | `READY_FOR_HUMAN_ACCEPTANCE`(人間の受入テストに進める) |
| P0 / P1 | 0 件 / 0 件。公開前に必須の修正なし |
| N-1、N-2、N-4 | 解消済みと判断 |
| 根拠の照合 | evidence verification 171 件中 171 件が一致(この agent の `verify-refs` と同じ件数。WP1 の後に再実行して 171 件すべて MATCH を VERIFIED) |
| MINOR の分類 | 妥当と判断 |
| クイックサマリーの内容 | 妥当と判断 |
| サイズ削減による情報の欠落 | 重要な情報の欠落はないと判断 |
| 限界(伝えられたもの) | 単一 agent によるレビュー。121 件の claim すべてを 1 件ずつ確認したものではない。実コマンドは実行していない(aidlc は未実行) |

**この結果は人間の承認ではない。** `HUMAN_APPROVED` は設定していない。分析の事実の正確さは `UNCONFIRMED_PENDING_HUMAN_REVIEW` のままで、人間の確認(受入テスト)が必要。

この確認の後の変更(WP1、commit `a27907e`): v2.11.4 のクイックサマリー 3 に Copilot の `--deny-tool` の注意を追記、v2.11.5 のクイックサマリー 3 に `invalid-config` の終了コード 2 を追記、本報告の v2.11.4 の MINOR 件数を 6 から 8 に訂正(section 3 の注)。claim、引用、参照 ID は追加していない(v2.11.4 の項目に既存の `security-considerations-1` を指す ID を足した)。Crew は修正後の文面を見ていない(INFERENCE: 依頼文の順序から)。

### 公開後の改善候補 / Post-publication improvement candidates

N-5 から N-9 など、Crew が挙げた軽微な指摘は、公開前の修正対象にせず、公開後の改善候補として残す。**本文は repository にないため内容は UNKNOWN**(推測で書かない)。N-3 も同様に UNKNOWN。人間が Crew の記録から本文を確認し、必要なら Issue にする。他に、この報告の R1(長い行の圧縮)、R6(EN の分量)、R10(`verify-refs` が CHANGELOG.md の補足を扱えない)も公開後の候補。

## 12. 残る Human Gate(判断の時期別) / Remaining Human Gates by decision timing

表は `.kiro/specs/phase1-mvp/tasks.md` の「Human Gates by decision timing」にある(新しい文書は作っていない。表が長いため全体はそこに置いた)。すべての行が NOT_APPROVED で、推奨は既存の文書に従った RECOMMENDATION (agent) であり、決定ではない。

| 分類 | 行(Task ID。ない項目は「—」) | 推奨の一言 |
|---|---|---|
| A. PR #16 のマージ前 | T4.3 の一部(ブラウザ受入)、— AI 分析の事実確認、— 追加参照 3 パスと最大 5 ファイル、— 引用基準、— Option C、— npm audit の残存リスク、— 撤回設計の確認、T1.6、T3.2、— PR #16 のマージ | 受入のチェックリストを実施してからマージ。3 パス・5 ファイル、引用基準、Option C は残す。npm audit は条件付きの受容。撤回設計は確認 |
| B. AI-DLC 先行運用の前 | — Kiro の段階的運用、T5.4、T5.3、— Ruleset の再確認(手順 T6.4)、T6.6、— 実 PR の配送 | A を今、B を準備、C を最終形。正式版のみ。REQUIRED の 2 情報源だけ有効化。Ruleset 再確認の後に `aidlc.json` だけ登録。配送は dry run から |
| C. Public Beta の前 | T3.6、T3.8(+ Kiro パッケージの定義)、T4.6、T4.7、T6.7、M7 | 人間のレビュー後に公開。`kiro.dev` は許諾まで無効。Pages、Discussions、giscus は公開直前 |

文書間の不整合(未修正、INFERENCE): `tasks.md` の T4.6 の行は `ADP_SITE_DATA_DIR` と書くが、現在の `deploy-pages.yml` は `ADP_SITE_DATA=../data/site-data` を使う。`docs/ops/scheduled-tasks/README.md` の runbook 9 と `docs/ops/ruleset-recheck.md` は Pages を T4.7 と書くが、`tasks.md` では Pages は T4.6、T4.7 は商標。

## 13. 消費クレジットと実行時間 / Credits and execution time

UNKNOWN。この環境の agent には公開されておらず、記録していない(推測値は書かない)。
