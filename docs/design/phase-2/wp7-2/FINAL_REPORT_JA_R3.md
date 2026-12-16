# WP7.2 最終報告 R3 (最終ハードニング後、合成データのみ)

状態ラベル: VERIFIED / NOT_EXECUTED / OPEN。この文書は承認ではなく、Architect の承認でもありません。H-1: UNAPPROVED。H6、D18、D-004、trust anchor、新しい品質評価契約、実 Transport、正式統合、公開: すべて UNAPPROVED。WP7.2: 最終受入待ち。WP8: NOT_APPROVED (着手しません)。PR #18: Draft / Open。何も push していません。

`FINAL_REPORT_JA.md` と `FINAL_REPORT_JA_R2.md` は変更していません。過去の Evidence も変更していません。新しい Evidence は新規ファイルとして追加し、台帳 (`docs/evidence/phase-2/ledger.json`) には追記のみ行いました。この R3 は台帳に登録する Evidence ではなく設計文書なので、台帳への追記はありません (R2 も未登録)。

## 1. HEAD の区別

| 項目 | 値 |
|---|---|
| 開始 HEAD (最終ハードニングの起点) | `3a44211b8124f9638935e5ea80aab5f558e9f247` |
| 最終コード HEAD | `af25226997a34720dbef303a5a0bbbd743888e48` |
| 独立レビューの対象 HEAD | `af25226997a34720dbef303a5a0bbbd743888e48` (レビュー v2、APPROVED) |
| 再実行 Evidence コミット (文書と証跡のみ、コード変更なし) | `53fa0be187b81bb2f0bc840936d338e8aa30f53f` |
| 最終 docs HEAD | この文書を含むコミット。文書は自分のコミット ID を書けないため、`git log -1` と PR #18 のコメントで確認すること |

`af25226` と `53fa0be` の間、および `53fa0be` と最終 docs HEAD の間にコードの変更はありません (文書、Evidence、台帳のみ)。

## 2. CI

最終コード HEAD、再実行 Evidence コミット、最終 docs HEAD のいずれも CI 結果は未取得です (NOT_EXECUTED)。push していないためです。この報告書は CI より前に作成したので、CI 結果は push 後に PR #18 のコメントへ対象 SHA を付けて SHA ごとに記録します。ローカル結果は CI の代わりになりません。macOS と Windows の CI も NOT_EXECUTED です。

## 3. コミット

| コミット | 内容 |
|---|---|
| `3a44211` | 開始 |
| `309ce70` | リクエスト予算の事前確保 |
| `434c036` | run_dry への revision 検証の配線 |
| `a9a2af5`, `645ef22` | 可用性の矛盾検出、更新なし時の preview の再利用 |
| `bfd0e2a`, `2c6a67a`, `60bef2d` | Track E (I-1 ガード)、F、G (ミューテーション r4) と Evidence |
| `af25226` | 最終コード: release 単位の可用性文を release の主語として扱う、I-1 の write spy を拡大、step 13 の prompt 制限を文書化 |
| `53fa0be` | r4 ミューテーションと隔離統合 r5 の再実行 Evidence (文書のみ) |

`2b78fb6..53fa0be` は 23 コミット、94 ファイル変更。`origin/main..53fa0be` は 59 コミット、295 ファイル変更 (測定時点、この文書のコミットは含まない)。

## 4. 検証結果

| 対象 | 結果 | 備考 |
|---|---|---|
| Python 全体 (この branch 単体) | 3692 合格、スキップ 1、サブテスト 789、失敗 0 | 開始時 3587 から +105。スキップ 1 は WP6 のバンドル未コミット |
| 厳格な Evidence ガード | 95 合格 | |
| Site Vitest (この branch 単体) | 499 合格 | サイトは変更していない |
| Astro Check | 0 エラー | `53fa0be` で再確認 |
| build | 19 ページ成功 | `53fa0be` で再確認 |
| publish-check / approval-check | PASS | `2c6a67a` と `af25226` の Evidence のとおり |
| 隔離統合 r5 (Phase 1.1 を取り込んだ隔離ツリー) | Python 4218 合格、スキップ 1、Vitest 685 | Evidence: `feat007-isolated-integration-r5-evidence.json` |
| ミューテーション r4 (新ハーネス) | 84 件中 84 件 KILLED | 旧 19 件のハーネスは 17 KILLED、2 NOT_APPLIED。対応は `mutation-mapping-r4.md`。19/19 とは主張しません |
| ブラウザ受入 (Playwright MCP) | 461/461 合格 | 日本語フォントを確認済み |
| 公式 build verify | PASS (オフライン) | |

## 5. 独立レビュー

- v1 (`2026-12-15-000001-review.md`): NEEDS_CHANGES。Major 1 件。修正済みです。
- v2 (`2026-12-15-000002-review.md`): APPROVED。Critical 0、Major 0。対象は `af25226`。Minor 2 件と情報 1 件が未解決です (第 8 節)。

これはコードレビューの判定であり、人の承認でも Architect の承認でもありません。

## 6. 技術的判断 (人間判断事項 18 から 20)

`human-decision-package.md` の項目 18 から 20 に記録しました。これらは技術的判断であり、人の承認ではありません。

1. Release status の固定形式 (`Release status: <label>`) は、唯一の公式形式としては採用しません。合成の 1 形式として残します。実ソースの規則は H-1 の後の WP8 で決めます (項目 18)。
2. AST ガードは、動的検証 (書き込みの記録、ツリー hash、import 済みモジュール集合) を条件に採用します。静的解析だけでは書き込み禁止を証明できません (項目 19)。
3. 残余リスクの包括的な受容はしません。各リスクを個別に未解決として残します (項目 20a)。
4. Resume で最初のページから再走査することは、再 Request が発生しない間に限り暫定的に許容します (項目 20b)。
5. GitHub の自動 Retry が無いことは許容できます (項目 20c)。

## 7. 未実施 (NOT_EXECUTED)

- 公式 68 URL の実ネットワーク確認 (68 = 承認済み 34 件 x 2 言語)。ローカルのルートは 68 件すべて存在します。
- 実 GA4 タグ。
- 実 URL へのアクセス (ライブ)。
- CI (Linux、macOS、Windows) の全 SHA。
- 実 Transport による収集。

## 8. 残余リスク (修正していません)

- 製品のみの preview 文 (例: `Kiro IDE is in preview mode.`) は矛盾として検出されません (レビュー v2 Minor)。
- キーワードを含まない `spec editor` の REVIEW ケースを固定するテストがありません (レビュー v2 Minor)。
- 情報事項 1 件 (レビュー v2)。
- 静的な AST ガードは書き込み禁止を証明しません。動的テストと併せて読むこと。
- 再分析の独立性は trust anchor が無いため証明できません。
- 散文の矛盾は検出しません。`Release status:` の文が無い実ソースの多くは REVIEW になります。
- Resume は最初のページから再走査します (再 Request が無い間のみ許容)。GitHub に自動 Retry はありません。
- 旧ミューテーションハーネスの 2 件は NOT_APPLIED です。

## 9. 維持する未承認状態

H-1、H6、D18、D-004、trust anchor、新しい品質評価契約、実 Transport、正式統合、公開は、すべて未承認のままです。WP7.2 は最終受入待ちで、WP8 には進みません。

## 10. 追記: CI 失敗 (55c4bab) と修正

- 事象: 55c4bab の CI python ジョブで `test_synthetic_pipeline_run_writes_only_below_its_output_directory` が `OSError: [Errno 39] Directory not empty` で失敗しました。
- 原因: テストの書き込みスパイ (`write_log`) が `os.rmdir` / `os.unlink` を包み、相対パスに `os.path.realpath` を使っていました。テストは cwd を一時ディレクトリ内の sentinel に変更したまま `TemporaryDirectory` の後始末に入ります。`shutil.rmtree` が sentinel を先に削除すると cwd が消え、以降の相対パスで `os.getcwd()` が例外を出し、実際の削除が実行されず、最後に `Directory not empty` になります。発生は `scandir` の順序に依存し、CI のファイルシステムでのみ顕在化しました。
- 修正 (コミット 0abea6c86ca768e1689fa944eca55616ed9c5691): スパイは `realpath` が失敗しても生の値を記録して実呼び出しを必ず行います。テスト側は後始末の前に cwd をリポジトリへ戻します。write-spy、tree-hash、ネットワーク禁止の検査は変更していません。Phase 0/1 の証跡、登録済み証跡、承認済み 34 件は変更していません。
- 検証 (ローカル): 当該ファイルを 20 回連続実行して全件成功。全 Python 回帰は 3692 passed, 1 skipped, 789 subtests passed (strict 証跡ガードを含む)。
- 新コミットの CI は未確認です (保留)。
