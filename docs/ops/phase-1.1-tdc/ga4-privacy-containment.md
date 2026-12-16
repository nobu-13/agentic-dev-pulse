# GA4 プライバシー欠陥の封じ込め (Targeted Defect Closure WP1)

状態: Phase 1.1 候補コードで GA4 を **一時停止** した。**現行本番は停止していない。** 本番の停止は 3 節の手順を人が実行するまで行われない。
この文書は GitHub Repository Variables、GA 管理設定、Deployment のいずれも変更していない。

## 1. 現行本番の検証 (WP1.1)

- 対象: `https://nobu-13.github.io/agentic-dev-pulse/` (deploy-pages run 48923907162、main `e2aea21`、2026-12-12 デプロイ)。
- 方法: playwright-core (Chromium、WebKit)。本番ページと gtag.js は実物を読み込み、Google の計測送信 (`/g/collect`、`googletagmanager.com/td`、`/a`、doubleclick) はすべて捕捉して **送信前に中断** した。検索語、utm、referrer はすべて合成値 (`synthetic+private+query`、`ref+secret` など)。
- 実行日時: 2026-12-14 21:0x JST。ハーネスと生ログは公開リポジトリ外 (Crew 作業領域 `bw/ga4-check.mjs`、`logs/tdc/ga4-prod.json`)。

| シナリオ | Chromium | WebKit |
| --- | --- | --- |
| 新規訪問 (同意前、Query 付き URL、外部 referrer) | Google 通信 0 | Google 通信 0 |
| 拒否 | 0 | 0 |
| 拒否済みの状態で再訪 | 0 | 0 |
| 同意直後 | 自動 page_view の `dl` に Query String と utm (`?q=synthetic+private+query&utm_source=test&utm_campaign=synthetic`) | 同左 |
| 同一オリジンの Query 付き referrer | 自動 page_view の `dr` に referrer の Query (`/updates/?q=ref+secret`) | 同左 |
| サイト内検索 | 自動 page_view の `dl` に検索語 (`?q=synthetic-search-term`) | 同左 |
| 同意済みの状態で再訪 (外部 referrer に Query) | `dl` に Query、`dr` に外部 referrer の Query (`https://referrer.example/x?q=ref+secret`) | `dl` に Query (`dr` はオリジンのみ) |
| 同意撤回 | 撤回クリックの後に、送信待ちだった手動 page_view が 1 件ずつ (2 送信先) 送られた | 同左 |

観察:

1. Query String を含むのは、`ep.adp_*` パラメーターを持たない `_s=1` の page_view (以下「自動 page_view」) である。コードの `gtag("config", id, { send_page_view: false, page_location: <sanitized> })` を指定しているのに送られ、`page_location` の上書きも反映されていない。サイトのコードが送る手動 page_view (`ep.adp_lang` 等を持つ) の `dl` / `dr` は Query を含まなかった。
2. 自動 page_view は `www.google-analytics.com/g/collect` と `www.google.com/g/collect` の 2 送信先へ同じ内容で送られる。別送信先への複製か二重計上かは、GA プロパティ側のレポートを見ないと確定できない (**未確定**)。
3. 撤回後の送信は Chromium と WebKit の両方で再現した (前回は WebKit のみ観察)。原因は、手動 page_view が gtag.js の送信待ち列に入ったまま撤回されると、`consent update denied` より先に送られることと推定する (INFERENCE、コード上の確認のみ)。

欠陥の切り分け:

| 欠陥 | 現行本番 | Phase 1.1 候補 (停止前 a73655e) | 原因の所在 |
| --- | --- | --- | --- |
| 自動 page_view の `dl` に Query / utm | あり (今回確認) | あり (前回 a73655e で確認) | コード側の前提 (`send_page_view:false` で自動送信が止まる) が実タグで成立していない。GA 管理画面の Google タグ設定 (タグの構成、拡張計測機能) に依存する可能性があり、管理画面を見ていないため **どちらか確定していない** |
| 自動 page_view の `dr` に referrer の Query | あり | あり | 同上 |
| 撤回後の送信待ちイベント | あり (両エンジン) | あり (前回 WebKit) | コード側 (撤回時に送信待ちを破棄していない) |
| Privacy Notice の「Query を送らない」記載 | 事実と不一致 | 事実と不一致 | 文書側 |

候補の停止前コードは本番に対し referrer の扱い (`sanitizeReferrer`) を改善しているが、改善は手動 page_view だけに効き、上の欠陥は残る。

## 2. 候補コードでの停止 (WP1.2)

| 変更 | 内容 |
| --- | --- |
| `site/src/config/analytics-suspension.json` | `suspended: true`、理由、再開条件 (コード修正、実タグ検証、Privacy Notice 更新、`CONSENT_VERSION` の引き上げ、人間の判断) |
| `site/src/lib/analytics.ts` | `ANALYTICS_SUSPENDED` (`false` 以外はすべて停止扱い)。`decideAnalytics` は最初に停止を判定し、測定 ID とデータに関係なく `enabled:false, suspended:true` を返す |
| `site/astro.config.mjs` | 同じ JSON を読み、`suspended === false` でない限りクライアントバンドル `adp-analytics.js` を書き出さない |
| `site/src/components/StaticPage.astro`、`site/src/lib/i18n.ts` | 停止中の Privacy Notice (日英)。停止の理由、スクリプト・送信・Cookie 設定がないこと、以前の `_ga` Cookie と同意値が残りうることと使わないこと、再開時は通知を更新し再同意を求めること |
| `site/tests/analytics.test.ts`、`site/tests/approved-contract.test.ts` | 停止の検査を追加。有効状態のビルド検査は `describe.skipIf(ANALYTICS_SUSPENDED)` とし、停止を解くと自動的に再び実行される。有効化判定の単体検査は `suspended:false` を明示して維持 |

同意バナーと設定 UI は `analytics.enabled` のときだけ描画されるため、停止中は出ない。`data-consent-open` も付かず、本文下の余白 (14rem/9rem) も発生しない。

検証 (公式ビルド条件 `ADP_REQUIRE_PUBLISHED=1`、実データ 34 件、**本番と同じ測定 ID を環境変数に設定**、83 ページ):

- 静的 HTML に `googletagmanager`、`data-ga-id`、`adp-analytics.js` は無い。`adp-analytics.js` は出力されない。
- Chromium と WebKit で次のすべてについて、外部通信 0、Google 通信 0、gtag.js 読み込みなし: 新規訪問、拒否操作、同意操作 (ボタンが存在しない)、撤回操作 (同)、同意済みの保存値、拒否済みの保存値、Query 付き URL、同一オリジン・外部の Query 付き referrer、以前の `_ga` / `_ga_<ID>` Cookie がある状態。
- 既存 Cookie: サイトは読み書きしないため、以前の `_ga` Cookie はブラウザに残る (検証で残存を確認)。送信はされない。Privacy Notice にこの扱いを記載した。削除処理を入れる案は 5 節の判断事項。
- vitest `tests/analytics.test.ts` 48 passed / 8 skipped (有効状態の検査)、`tests/approved-contract.test.ts` 10 passed。

実タグを使った検証 (1 節と前回の a73655e) と、停止後の無通信の検証 (この節) は別物である。停止後の検証は、実タグが動かないことの確認であり、実タグの挙動が修正されたことの確認ではない。

## 3. 現行本番の緊急停止手順 (WP1.3、人が実行する)

候補コードでの停止は本番に反映されていない。Phase 1.1 の完成を待たずに本番を止める最小の手順は次のとおり。Agent は実行していない。

前提: 本番は main の `deploy-pages` (workflow_dispatch、`ADP_PAGES_DEPLOY_ENABLED == 'true'`、`refs/heads/main` のみ) で配信されている。Google への送信は訪問者のブラウザで動く Google タグが行うため、**GA 管理画面の設定変更だけでは送信を止められない**。HTML から Google タグを外す再 Build と再 Deployment が必要。

1. 設定変更 (コード変更なし): Repository Variable `PUBLIC_GA_MEASUREMENT_ID` を削除する。
   `gh variable delete PUBLIC_GA_MEASUREMENT_ID --repo nobu-13/agentic-dev-pulse`
   (値は控えておく。ロールバックに使う。値は本番 HTML の `data-ga-id` にも出ている公開値。)
2. 再 Build と Deployment: main で deploy-pages を手動実行する。
   `gh workflow run deploy-pages.yml --repo nobu-13/agentic-dev-pulse --ref main`
   publish-check と `approval-check --live` が通る必要がある (main と承認登録が変わっていなければ 2026-12-12 と同じ条件)。
3. 停止の確認:
   - `gh run watch <run-id>` が success。
   - `curl -s https://nobu-13.github.io/agentic-dev-pulse/ | grep -c 'data-ga-id'` が 0。
   - `curl -s -o /dev/null -w '%{http_code}' https://nobu-13.github.io/agentic-dev-pulse/adp-analytics.js` が 404。
   - `/privacy/` と `/ja/privacy/` に「Analytics is not active」「アクセス解析は有効ではありません」が出る (main の未設定時の文面)。
   - 合成データの通信検証 (Crew の `bw/ga4-check.mjs prod <URL>`) で全シナリオ Google 通信 0。GitHub Pages の CDN キャッシュのため、反映まで数分かかることがある。
4. 既存公開記事への影響: 記事データ (`data/site-data`) と main のコードは変わらないので、本文、URL (68 記事 URL を含む 83 ページ)、承認状態は変わらない。変わるのは、同意バナーが消えること、Privacy の解析節が main の「有効ではありません」の文面になること。main の文面は、以前に同意した訪問者の `_ga` Cookie が残ることに触れていない (Phase 1.1 の停止文面は触れている)。
5. ロールバック: 変数を元の値で作り直して再実行する (`gh variable set PUBLIC_GA_MEASUREMENT_ID --body <控えた値>`、続けて手順 2)。**ただし 1 節の欠陥が本番に戻るため推奨しない。** 欠陥を修正した版が main に入るまで、ロールバックは行わない前提とする。
6. 任意 (Google 側): 送信済みデータは本番停止では消えない。GA プロパティでのデータ削除リクエストや保持期間の短縮は管理者の判断事項 (Agent は管理画面を見ていない)。

## 4. 再有効化の条件

`analytics-suspension.json` の `reenable_requires` のとおり。停止の解除はこのファイルの変更だけでは不十分で、人の判断の記録と実タグ検証 (撤回後の送信 0、Query / utm / referrer Query 0) が要る。CODEOWNERS によるこのファイルの保護案は `docs/ops/phase-1.1-tdc/github-protection-proposal.md`。

## 5. 人間の判断事項

1. 3 節の本番緊急停止を実行するか、いつ実行するか。
2. 停止中に、以前に同意した訪問者の `_ga` Cookie をサイト側で削除する小さなスクリプトを入れるか (現状は残し、Privacy Notice で説明)。
3. GA プロパティの Google タグ設定と拡張計測機能の確認 (自動 page_view の発生源の確定)。
4. 送信済みデータの削除リクエストを行うか。
