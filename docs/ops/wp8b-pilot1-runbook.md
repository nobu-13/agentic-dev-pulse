# WP8-B Pilot 1 Runbook（Kiro Crew 実収集の検証）

状態: **手順書のみ。実行していない。** 実行は人間が1回だけ手動で行う。実行前に `wp8b-pilot1-terms-check.md` の5節（2026-12-17 の live 確認の記録）を読む。禁止や重大な疑義が記録されていないことが前提で、個別許諾や問い合わせへの回答は前提にしない。AUP §7（公開の解釈）は Pilot 1 では停止条件ではない（未解決、人間の判断）。

## 1. 範囲（E1）

| 項目 | 値 |
|---|---|
| 対象 | Kiro Crew のみ。`kiro-crew-git-tags`、`kiro-crew-release-meta`、`kiro-crew-git-files`（`CHANGELOG.md`、`README.md`） |
| 情報源取得 Request | 最大10件（SOURCE-ACQUISITION の hard limit）。拡大しない |
| 実行 | 手動1回。自動 Retry なし |
| 記事分析、Agent A/B/Integration、Candidate PR、配送 | 0件、起動しない、なし |
| 取得しない | kiro.dev の Changelog、RSS、Atom、Blog、Docs、Release 本文 |

## 2. 隔離（E2）

- 実行は `scripts/wp8b_pilot1.py` が作る専用ディレクトリ `PILOT_DIR` の中だけで行う。`PILOT_DIR` は repository の外、かつ git work tree の外で、新規または空であること。
- `PILOT_DIR/overlay/sources.pilot.json` は実行時に生成する registry overlay。3情報源だけ `enabled: true`。repository 外にあり、commit しない。本番 `sources.json` は変更しない（開始時と終了時に sha256 と `git status` で確認する）。
- overlay を読む手段は本番コードの `Registry.load_for_package`（`registry.set_pilot_overlay`。同一プロセス内だけで有効。環境変数や CLI 引数では届かない）。overlay が `sources.json` と違ってよいのは Kiro 情報源の有効化記録（`enabled`、`enabled_by`、`enabled_at`、`verified_by`、`verified_at`）だけ。state root と overlay が repository の外でなければ拒否する。Permission Gate と `check_stage` は overlay にそのまま適用される。
- `PILOT_DIR/private/`（mode 0700）に整形済み応答（Release 本文、assets、author は Transport が落とした後のもの）と CLI ログを置く。commit しない。
- Run State は `PILOT_DIR/kiro-pilot1-state/`。

## 3. 事前確認（失敗したら Request は0件）

スクリプトが自動で確認する。

1. `--expect-head` が40桁の commit id で、現在の HEAD と一致する。
2. work tree が clean。
3. Request budget がちょうど10。
4. `PILOT_DIR` が repository の外・git work tree の外・空。
5. `ADP_ENABLE_REMOTE_WRITES=1` ではない。overlay が既に設定されていない。
6. 本番 `sources.json` で Kiro 情報源が1件も有効でない。
7. overlay が有効にするのは3情報源だけ。
8. private dir が repository 外・work tree 外・mode 0700。
9. `GITHUB_TOKEN`、`GH_TOKEN`、`GITHUB_PAT` は出力しない。本番 opener は認証 header を送らない（認証なしで取得する）。

## 4. 実行コマンド（これだけ）

```
cd <repository>
git rev-parse HEAD        # 出力を --expect-head に渡す
python3 scripts/wp8b_pilot1.py <PILOT_DIR> --expect-head <HEAD> --confirm-pilot1
```

内部では本番 CLI を使う: `python3 -m adp.cli plan --package kiro --state-root PILOT_DIR/kiro-pilot1-state --request-budget 10 --session-cap 3 --out PILOT_DIR/out/plan`（`adp.cli.main` を同一プロセスで呼ぶ）。`--confirm-pilot1` がないと何もしない。Pilot は**明示的な手動実行**で、`plan` は `--scheduled-definition` なし、`kiro-run` は `--manual-run` 付きで呼ぶ。Scheduled Task のパラメータ強制（`scheduled_params.enforce`）は掛からない。Request 予算は同じ値 10 を明示する（`docs/ops/scheduled-task-parameters/kiro.json` と一致）。Scheduled Task はこのスクリプトを使わない。

`kiro-run` は既定で実行しない。`kiro-run` は分析入力（bundle）を作るために `CHANGELOG.md` の pin 用 Request を追加する。合成実行では plan の4件に6件が加わり、10件を使い切った。E1 の10件上限を守るため、`--with-kiro-run` は人間が必要と判断したときだけ付ける（Agent は起動しない。分析入力を作るだけ）。

## 5. 停止条件（E5）

次のどれかで以後の Request を出さず、結果を `STOPPED`（または `INCOMPLETE`）として報告する。

| 条件 | 報告上の stop reason |
|---|---|
| HTTP 403 / 429 | `HTTP_403` / `HTTP_429`（Run State が `BLOCKED_ACCESS` を保存。別経路での取得はしない。人間が確認するまで再実行しない） |
| Endpoint 不一致（許可リスト外の host、path、http、redirect 先） | `ENDPOINT_MISMATCH`（Transport が Request 前に拒否、またはスクリプトが拒否） |
| TLS・Transport 失敗 | `TLS_FAILURE` / `TRANSPORT_FAILURE` |
| 不正な応答（JSON でない、形が違う） | `INVALID_RESPONSE` |
| その他 HTTP 異常（404 など） | `HTTP_<status>` |
| Budget 10 件に到達して3情報源が完了しない | `INCOMPLETE` / `BUDGET_EXHAUSTED`（Budget は拡大しない） |
| 予期しない書き込み（`PILOT_DIR` 直下の想定外、clone の変更、本番 repository や `sources.json` の変化） | `UNEXPECTED_WRITE` |

`PILOT_DIR` が空でなければ再実行を拒否する。やり直しは人間が判断し、新しい `PILOT_DIR` を使う。

## 6. 出力（commit してよいのは redacted report だけ）

`PILOT_DIR/out/pilot1-report.json` と `pilot1-report.md`。内容: 状態、stop reason、情報源ごとの件数と Request 数、合計、Pagination、Tags と Release metadata の対応（一致・不一致）、`CHANGELOG.md` と `README.md` の取得状況、Canonical Identity と Dedup の件数、Release Status、Origin Hash（件数と digest）、Crew division の Scope 判定、所要時間、`usage_report`（`agent_launches` 0、`credits` NOT_MEASURED）、E4 チェックリスト、確認済み事前条件、live で確認すること。

Redactor（`walk_redaction`）は次を出力に入れない: `body`、`assets`、`author`、`content`、`headers`、token の値、300文字を超える文字列。テストは Release 本文の目印文字列と token 値が report と `PILOT_DIR` のどこにも残らないことを確認する。

E4 チェックリストはメタデータだけから計算する。本文を読んでいないので、「開発者への影響が分析可能」と「JA/EN に十分」は `NOT_DETERMINED_NO_TEXT_REVIEW` とする。人間が private の応答を見て判断する（本文は公開しない）。

report を commit する場合は、内容を確認してから `docs/ops/` など `docs/evidence/` 以外に置く。`docs/evidence/phase-*`、`data/updates`、`docs/approvals`、ledger は変更しない。新しい Ledger、Receipt、Trust Anchor、approval list は作らない。

## 7. 実行後

- `git status` が clean で、`sources.json` の差分がないことを確認する。
- `PILOT_DIR/private` と `overlay` は commit せず、確認後に人間が削除する。
- Pilot 2 は Pilot 1 の結果を人間が読んでから別途決める。先行実行しない。

## 8. 合成検証

`ADP_FAIL_ON_SKIP=1 PYTHONPATH=src python3 -m pytest -q tests/adp/test_adp_wp8b_pilot1.py`。fake opener、fake git、fake clone を使い、network を使わない。成功、403、429、Budget 枯渇、Endpoint 不一致、TLS、不正応答、Tags と Release の不一致、overlay が repository に入らないこと、redaction、private dir、Agent・配送がないこと、事前確認の失敗を確認する。
