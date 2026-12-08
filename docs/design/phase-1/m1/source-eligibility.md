# Phase 1 M1-WP1: Source Eligibility & Collection Strategy

- 確認日: 2026-12-08(本書の「確認日」はすべてこの日)
- 基準: `main` = `444bfaaae9e6de36bc451eef3fc5502b78ebd408`(POC-07E 最終設計、`operational-design.md` §27、`phase1-handoff.md`)
- 範囲: 情報源の利用条件の調査と、収集方式・Source Registry の**設計案**。実装、クローラー、自動収集の有効化、外部への問い合わせの送信は行っていない。
- 位置づけ: 本書は法的助言ではない。法的な最終判断と、個別許諾の取得・受理は人間が行う。
- R1(独立レビュー後の限定修正、確認日同じ): Kiro Crew の情報源を種類ごとに再評価(§2.5)、AI-DLC の Release メタデータと本文を分離(§2.4)、Feed の個別許諾の扱いを「法的必須とは断定しない」形に修正(§2.1(c))、問い合わせ窓口と文案の修正(§7)、四つの許諾の独立と段階ごとの確認(§6)、Phase 1 を止めない方針と選択肢(§9.3)。

## ラベル

| ラベル | 意味 |
|---|---|
| VERIFIED | 確認日に、本書に記した公式 URL または API の応答で直接確認した事実 |
| REPORTED | 既存文書(Phase 0 の引き継ぎなど)から引き継いだ記述。本作業では再確認していない |
| INFERENCE | VERIFIED の事実からの推論。事実ではない |
| UNKNOWN | 確認できなかった事項。推測で補っていない |

---

## 1. 調査結果の要約

### 1.1 結論

| 項目 | 結論 |
|---|---|
| Kiro 公式サイトの自動収集 | **許諾を確認できない。** フッターの Site Terms は `https://aws.amazon.com/terms/` を指し(VERIFIED)、規約は、データマイニング、ロボット等の収集・抽出ツールの使用を、一般に付与する利用許諾に含めていない(VERIFIED)。この規定が公式 RSS の機械取得に及ぶかは、規約に明記がない(UNKNOWN)。個別許諾が法的に必須かは**確定していない**。本プロジェクトは、明示的な確認が済むまで有効化しない、という**自主的な条件**を置く(§2.1)。 |
| Kiro 公式の Feed | Changelog と Blog に RSS と Atom がある(VERIFIED)。Feed 自身が「Site Terms に従う」と表示している(VERIFIED)。Feed の存在だけを根拠に有効化しない。CONDITIONAL を維持する。 |
| Kiro の GitHub | `kirodotdev/Kiro` は Issue の窓口でライセンスなし、Release と Tag なし(VERIFIED)。**`kirodotdev/KiroCrew`(Apache-2.0)は、AI-DLC と同じ基準で、情報の種類ごとに分けて評価した(§2.5)。** Tag、Release のメタデータ、リポジトリ内のコードと文書は ELIGIBLE の候補。Release Notes の本文は CONDITIONAL。ただし Crew は Kiro の一製品であり、Kiro IDE、CLI、Web 全体の情報収集の成立を意味しない。 |
| AI-DLC 公式リポジトリ | MIT-0。Git 上のファイル、タグ、**Release のメタデータ**(バージョン、日時、URL、プレリリース区分)は ELIGIBLE の候補。Release Notes の本文のみ、MIT-0 の対象かが明記されていない(UNKNOWN)ため CONDITIONAL とし、メタデータとは分離した(§2.4)。 |
| Kiro パッケージ | **Kiro の公式サイト(IDE、CLI、Web を含む製品全体の変更履歴)の自動収集方式は、現時点で成立していない。** 不成立が確定したわけではなく、確認の結果で決まる。Crew の GitHub 情報源が成立しても、これは変わらない。 |
| AI-DLC パッケージ | GitHub REST API を使う方式で、収集経路は成立し得る。M5 まで有効化しない。 |
| 問い合わせ | **推奨。** 英語の文案を §7 に用意した(送信していない)。 |

### 1.2 判定を分ける

| 判定 | 結果 |
|---|---|
| 調査成果物(M1-WP1)の完了 | 人間のレビューを待つ(自己評価は最終報告) |
| Kiro 公式サイトの自動収集方式の成立 | **未成立(NOT ESTABLISHED)。** 明示的な確認(許諾、または人間による文書化された判断)が済むまで有効化しない |
| Kiro Crew の GitHub 情報源の成立 | 成立し得る(ELIGIBLE の候補)。Kiro IDE、CLI、Web 全体の成立は意味しない |

### 1.3 今回の調査アクセスの記録

調査に必要な最小限の取得のみを行った。繰り返しの取得、クローラー、アクセス制限の回避は行っていない。取得した本文はリポジトリに保存していない(一時領域のみ)。

| 対象 | 回数の目安 | 備考 |
|---|---|---|
| `kiro.dev` | 約 14 リクエスト | `robots.txt`、トップ、`/license/`、`/support/`、`/changelog/`、`/blog/`、`/docs/`、Feed 4 本(Changelog と Blog の RSS、Atom)、存在しない `/blog/rss.xml`(404)、`sitemap.xml` 1 回。User-Agent で本プロジェクトを名乗り、リクエスト間に待ち時間を置いた。`sitemap.xml` は調査に不要だった(取得したが使っていない) |
| `aws.amazon.com` | 3 リクエスト | `/terms/`、`/robots.txt`、`/legal/aws-ip-license-terms/` |
| GitHub | REST API 数十回、`github.com` の Atom 3 本の存在確認 | 認証済みの 5,000 回/時の枠の範囲 |
| `docs.github.com` | 2 リクエスト | 1 件は本文が取得できなかった |
| `awslabs.github.io` | 1 リクエスト | サンドボックスの経路で拒否(403)。内容は未確認 |

R1(独立レビュー後の限定修正)で追加した取得: `kiro.dev/support/` 1 回(窓口の用途の確認)。GitHub REST API で `kirodotdev/KiroCrew` のメタデータ、`LICENSE`、`NOTICE`、`CHANGELOG.md`、Tag、Release の確認(十数回)。

これらの取得は、情報源の有効化や、本番運用の許諾を意味しない(`operational-design.md` §27.3 と同じ扱い)。

---

## 2. 情報源別の利用条件と採否

### 2.1 Kiro 公式サイト(`kiro.dev`)の規約の整理

「規約に記載された事実」「Kiro 公式サイトへの適用の判断」「個別許諾の必要性」「確認できない事項」を分ける。

#### (a) 規約に実際に記載されている事実(VERIFIED)

| # | 事実 | 根拠 URL |
|---|---|---|
| F1 | `kiro.dev` のフッター(トップ、`/license/`、`/support/` で確認)の「Site Terms」のリンク先は `https://aws.amazon.com/terms/`。 | https://kiro.dev/ 、https://kiro.dev/license/ |
| F2 | 同規約の最終更新日は 2025-06-04。冒頭で「AWS Site」(Amazon Web Services のサイト)の利用条件として書かれている。 | https://aws.amazon.com/terms/ |
| F3 | LICENSE AND SITE ACCESS: AWS は、AWS Site へのアクセスと個人的な利用についての限定的なライセンスを付与する。AWS Site やその一部を、AWS の明示の書面同意なしに、ダウンロード(ページのキャッシュを除く)または改変しないこと。このライセンスには、再販・商業利用、派生的な利用、および「data mining, robots, or similar data gathering and extraction tools」(データマイニング、ロボット、同様の収集・抽出ツール)の使用が含まれない。 | 同上 |
| F4 | 同条は、AWS Site の複製、コピー、商業目的での利用などを、AWS の書面同意またはライセンスなしに行えないとも述べる。許可なき利用は許諾を終了させる。 | 同上 |
| F5 | COPYRIGHT: テキスト、図、ロゴ、画像、データの集合(data compilations)を含む AWS Site のコンテンツは、AWS またはその提供者の財産で、著作権法で保護される。サイト全体の編集物は AWS の独占的な財産。 | 同上 |
| F6 | TRADEMARKS: AWS の商標は、AWS 以外の製品・サービスに、顧客の混同を招く方法で使えない。 | 同上 |
| F7 | `docs.aws.amazon.com` に置かれた資料は、文書が CC-BY-SA-4.0、コードが MIT-0 でライセンスされる、と規約は述べる。**名指しされているのは `docs.aws.amazon.com` のみで、`kiro.dev` は含まれない。** | 同上 |
| F8 | 規約の取得できた本文に、AI による加工、要約、翻訳、機械学習への利用についての条項はない。 | 同上 |
| F9 | Changelog の RSS と Atom、Blog の RSS の権利表示は、「© 2026, Amazon Web Services, Inc. or its affiliates. All rights reserved. Subject to Site Terms: https://aws.amazon.com/terms/」(Blog の Atom の権利表示は未確認)。 | https://kiro.dev/changelog/feed.rss 、https://kiro.dev/changelog/feed.atom 、https://kiro.dev/blog/feed.rss |
| F10 | `kiro.dev/license/` が扱うのは Kiro IDE と Kiro CLI(ソフトウェア)で、「AWS Content」として AWS Customer Agreement と AWS Intellectual Property License に従う。サイトのテキスト(Changelog、Blog)への言及はない。 | https://kiro.dev/license/ |
| F11 | AWS Intellectual Property License(最終更新 2025-10-27)は、AWS Content の複製と使用を、サービスの許可された利用に関連する範囲に限り、サブライセンス不可で許諾する。AWS Content の派生物の作成と配布を、別のライセンスがない限り禁じる。 | https://aws.amazon.com/legal/aws-ip-license-terms/ |
| F12 | `kiro.dev/robots.txt`: 全 User-agent に `Allow: /`。`Disallow` は `/docs/*.md`、`/llms.txt`、申込み完了ページ、決済、`/redeem`、`/index` など。`Algolia Crawler` は `Allow: /*`。`Sitemap: https://kiro.dev/sitemap.xml`。`/changelog/`、`/blog/`、Feed のパスは `Disallow` ではない。 | https://kiro.dev/robots.txt |
| F13 | Changelog と Blog のページの `<link rel="alternate">` に、RSS(`/changelog/feed.rss`、`/blog/feed.rss`)と Atom(`/changelog/feed.atom`、`/blog/feed.atom`)が宣言されている。 | https://kiro.dev/changelog/ 、https://kiro.dev/blog/ |
| F14 | Feed の応答ヘッダー(Changelog と Blog の RSS で確認): `cache-control: public, max-age=3600`、`etag`、`last-modified` あり。Rate Limit を示すヘッダーはなし。 | 同 F9 の Feed |
| F15 | Changelog の RSS の構造: 25 件。各件に `title`、`link`、`guid`、`pubDate`、`category`、`description`(短い要約)。`content:encoded` はない。Atom も 25 件。 | https://kiro.dev/changelog/feed.rss |
| F16 | AWS Site から入手するソフトウェア、データ、文書などの利用は、AWS が別のライセンスで指定しない限り Site Terms に従う(別のライセンスが指定されている場合のみ、その条件による)。 | https://aws.amazon.com/terms/ |

#### (b) Kiro 公式サイトへの適用についての判断(INFERENCE)

| # | 判断 | 根拠 |
|---|---|---|
| J1 | Site Terms は `kiro.dev` のサイトに適用されると扱う。 | F1(フッターのリンク)と F9(Kiro 自身が Feed に「Site Terms に従う」と表示)。ただし、規約本文の「AWS Site」の定義が `kiro.dev` を含むかは、規約本文には明示されていない(UNKNOWN)。Kiro 自身の表示を根拠に、適用されるものとして安全側に扱う。 |
| J2 | ページのクローリングなどの自動収集は、F3 の文言上、一般に付与された利用許諾に含まれていないと読める。**Feed の定期取得が F3 の「ロボット等」に当たるかは、規約に明記がなく、判断できない**(UNKNOWN)。 | F3。Feed 自体が Site Terms の下にある(F9)ため、「Feed は取得を想定した提供だから許諾がある」とも、「Feed の取得は禁止されている」とも、断定できない。 |
| J3 | AI による加工は、規約に条項がない(F8)ため、規約上の明示的な許可も禁止もない。ただし F3 の「派生的な利用」(derivative use)が、独自に書いた要約や分析に及ぶかは不明。 | F3、F8 |
| J4 | サマリと分析を GitHub Pages で公開する行為は、「個人的な利用」(F3)の範囲を超えると解する余地がある。 | F3。プロジェクトが非商用でも、F3 は「個人的な利用」を許諾の中心に置く。事実や考え方を独自の文章で表現する行為が著作権法上どう扱われるか(日本、各国)は、法的な判断が必要で、本書では行っていない。 |
| J5 | 非商用であること、`robots.txt` が許可していること、公開ページへのアクセスが成功したこと、Feed が存在することは、いずれも自動収集と再配布の許諾の根拠にしない。 | 指示、`operational-design.md` §27.2、F3、F9 |

#### (c) 個別許諾の必要性と、本プロジェクトの有効化条件

次の四つを区別する。

| 区分 | 内容 | ラベル |
|---|---|---|
| ① 規約の実際の記載 | F3、F4、F9。ダウンロードと改変に AWS の書面同意を求め、一般の許諾にロボット等の収集ツールを含めない。AI による加工の条項はない(F8)。 | VERIFIED |
| ② RSS の機械取得への適用についての推論 | Feed の定期取得が F3 の「ロボット等」に当たるかは、規約に書かれていない。当たる読み方も、当たらない読み方も成り立つ。Feed に「Site Terms に従う」と表示がある(F9)ことは、Feed が Site Terms の外にある(無条件の提供)とは読めない、という限度でのみ根拠になる。 | UNKNOWN(どちらとも断定しない) |
| ③ 本プロジェクトの自主的な有効化条件 | 上記が確定しないため、本プロジェクトは、**次のいずれかが記録されるまで、Kiro 公式サイトの自動収集を有効にしない**。(a) AWS または Kiro チームからの、取得、加工、公開に関する明示的な回答(許諾、または推奨される利用条件)。(b) 人間が、不確実性を理解した上で、有効化を判断し、その根拠を記録したもの(Phase 0 の `risk-acceptance.md` のような形式)。これは本プロジェクトの方針であり、法的な要件ではない。 | 方針(INFERENCE に基づく) |
| ④ 個別許諾が法的に必須か | **確定していない。** 本書は、必須とも不要とも断定しない。法的な判断は人間(必要なら専門家)が行う。 | UNKNOWN |

- 許諾を確認する範囲は、取得だけでなく、**加工と公開(日英サマリ、分析、出典の表示方法、引用)**を含める(J3、J4)。
- RSS が存在することだけを根拠に有効化することは、しない。
- 許諾の窓口と手続きは、公式情報から確定できない(UNKNOWN)。§7 に問い合わせの案を用意した。
- したがって `kiro-changelog-feed` などの `eligibility_status` は、条件(上記 ③ の (a) または (b))が記録されるまで CONDITIONAL とする。

#### (d) 確認できない事項(UNKNOWN)

| # | 事項 |
|---|---|
| U0 | 個別許諾が法的に必須か(上記 ④)。 |
| U1 | 「AWS Site」の定義に `kiro.dev` が含まれるかの、規約本文での明示。 |
| U2 | Feed を取得するプログラム(RSS リーダーに相当)が、F3 の「ロボット等」に当たるか。AWS または Kiro が Feed の機械取得を許容する意図を示した文書。 |
| U3 | `kiro.dev/docs`、Changelog、Blog の本文に、Site Terms とは別のライセンスがあるか(F7 は `docs.aws.amazon.com` のみ)。 |
| U4 | サマリ、分析、短い引用、画像、図の公開が許容される条件。 |
| U5 | 許諾の窓口、手続き、回答の期限、書面の形式。 |
| U6 | 推奨される取得頻度、Rate Limit、User-Agent の指定。`kiro.dev` に公開された Rate Limit は、確認したページに記載がなかった。 |
| U7 | 「Kiro」の名称、ロゴ、商標の利用条件(F6 は AWS の商標について述べるのみ)。M1 の別作業(R59)で確認する。 |
| U8 | Changelog と Blog の Feed が、公式サイトの全更新を網羅するか。Feed は 25 件で、25 件の期間(日付範囲)は本作業で記録していない。 |
| U9 | `kiro.dev/docs` の更新を知る Feed や API の有無(確認したページに宣言がなかったが、存在しないことの証明ではない)。 |

### 2.2 情報源の一覧と採否

「状態」は利用条件の判定、「MVP での採否」は本 MVP で採用するか、を表す。**状態が ELIGIBLE 以外の情報源は、自動収集を有効にしない。** パッケージでの必須・補助の区分は、利用可否とは別に §3、§4、§6 で扱う。

| ID(案) | 情報源 | 取得方式 | 状態 | MVP での採否 | 主な理由 |
|---|---|---|---|---|---|
| `kiro-changelog-feed` | Kiro Changelog の RSS / Atom | A | **CONDITIONAL** | 条件充足後に採用候補(推奨) | 公式が提供する取得手段(VERIFIED)。ただし Site Terms の下にあり(F9)、機械取得への適用は不明(UNKNOWN)。条件は §2.1(c) ③ |
| `kiro-changelog-page` | Kiro Changelog の各エントリのページ(HTML) | C | **CONDITIONAL** | 条件充足後に採用候補 | Feed の `description` は短い(F15)。分析の本文はページにある。許諾が条件。`robots.txt` は許可(F12)だが根拠にしない |
| `kiro-blog-feed` | Kiro Blog の RSS / Atom と記事のページ | A / C | **CONDITIONAL** | 見送り(補助情報源の候補。MVP の必須にしない) | 条件は Changelog と同じ。MVP に必要な範囲を超えるため、候補を増やさない |
| `kiro-docs` | `kiro.dev/docs` | C | **EXCLUDED** | MVP 対象外 | 更新を知る公式 Feed が確認できない(U9)。`robots.txt` が `/docs/*.md` を `Disallow` にしており、機械取得の意図が見えない(F12)。ライセンス不明(U3)。更新の検知コストが高い |
| `kiro-github-issues` | `kirodotdev/Kiro`(Issue 窓口) | B | **EXCLUDED** | MVP 対象外 | 公式の Issue 窓口で、第三者の投稿が中心。Release と Tag はなし。リポジトリのライセンスなし(VERIFIED)。第三者コンテンツは原則対象外 |
| `kiro-crew-git-tags` | `kirodotdev/KiroCrew` の Git Tag | B | **ELIGIBLE の候補** | M3 の対象候補(§9.3)。有効化は未判断 | 事実情報。Apache-2.0 のリポジトリ。API 規約を守る(§2.5) |
| `kiro-crew-release-meta` | 同 Release のメタデータ(バージョン、公開日、URL、プレリリース区分) | B | **ELIGIBLE の候補** | M3 の対象候補。有効化は未判断 | 事実情報。Release Notes 本文とは分離(§2.5) |
| `kiro-crew-git-files` | 同リポジトリの `CHANGELOG.md`、`README.md`、`docs/`、`LICENSE`、`NOTICE` | B | **ELIGIBLE の候補** | M3 の対象候補。有効化は未判断 | Apache-2.0。`NOTICE` と `THIRD-PARTY-NOTICES` で第三者の部分を確認(§2.5) |
| `kiro-crew-release-notes` | 同 Release の Release Notes 本文 | B | **CONDITIONAL** | 条件充足まで、本文は使わない | GitHub の Release オブジェクトで、リポジトリのファイルではない。Apache-2.0 の対象かは明記がない(UNKNOWN)。他の情報を巻き込まない |
| `kiro-github-other` | `kirodotdev` のその他のリポジトリ(`powers`、`Kiro` など) | B | **EXCLUDED** | MVP 対象外 | `powers` と `Kiro` はライセンスなし(VERIFIED)。`kiro-reviewer-action` などは変更履歴の情報源ではない |
| `aidlc-git-files` | `awslabs/aidlc-workflows` のファイル(`CHANGELOG.md`、`README.md`、`docs/`、`LICENSE`) | B | **ELIGIBLE** | 採用(M5 で実装) | MIT-0(VERIFIED)。GitHub の API 規約(§2.4) |
| `aidlc-tags` | 同リポジトリのタグ | B | **ELIGIBLE** | 採用(M5 で実装) | タグ名、コミット、日時は事実情報。API 規約を守る |
| `aidlc-release-meta` | 同 Release のメタデータ(バージョン、公開日、URL、プレリリース区分) | B | **ELIGIBLE** | 採用(M5 で実装。M3 への前倒しは §9.3) | 事実情報。API 規約を守る。Release Notes 本文とは分離(§2.4) |
| `aidlc-release-notes` | 同 Release の Release Notes 本文 | B | **CONDITIONAL** | 条件充足まで、本文は使わない | MIT-0 の対象かは明記がない(UNKNOWN)。メタデータなど他の情報を巻き込まない。条件は §2.4 |
| `aidlc-pages` | `awslabs.github.io/aidlc-workflows/`(公式ドキュメントサイト) | C | **PENDING** | 見送り | サンドボックスから取得できず(403)、サイトの利用条件を確認できていない。リポジトリの `docs/` で足りる(INFERENCE) |
| `aidlc-github-atom` | `github.com` の releases / tags / commits の Atom | A | **EXCLUDED** | 採用しない | REST API(Rate Limit が文書化されている)を優先する。Atom の存在(VERIFIED)は許諾の根拠にしない |
| `aidlc-third-party` | Issue、PR のコメント、Discussions | B | **EXCLUDED** | MVP 対象外 | 第三者コンテンツ。原則として対象外とする指示 |

### 2.3 Kiro 系情報源の詳細(15 項目)

Kiro の 3 件(Changelog の Feed とページ、Blog)は、サイトの共通事項が多いため、共通欄と差分欄に分ける。

| # | 項目 | 共通(`kiro.dev`) | `kiro-changelog-feed` | `kiro-changelog-page` | `kiro-blog-feed` |
|---|---|---|---|---|---|
| 1 | URL と提供主体 | 提供主体: Amazon Web Services, Inc. または関連会社(F9)。フッターの AWS ロゴ、Site Terms | `https://kiro.dev/changelog/feed.rss`、`https://kiro.dev/changelog/feed.atom` | `https://kiro.dev/changelog/<surface>/<version>` など | `https://kiro.dev/blog/feed.rss`、`https://kiro.dev/blog/feed.atom` |
| 2 | 情報の種類 | - | リリースの題名、日付、カテゴリ(例: Crew、Extensions)、短い説明(F15) | リリースの本文(詳細) | 発表の題名、短い説明 |
| 3 | 適用される規約 | AWS Site Terms(J1)。Kiro のソフトウェア用ライセンス(F10)は別 | 同左 | 同左 | 同左 |
| 4 | ライセンスと適用範囲 | サイトの文書のライセンスの記載は確認できず(U3)。F7 は `docs.aws.amazon.com` のみ | 権利表示は All rights reserved(F9) | 同左 | 同左(RSS で確認) |
| 5 | `robots.txt` | `Allow: /`、対象パスは `Disallow` ではない(F12)。許諾の根拠にしない | 該当なし | 該当なし | 該当なし |
| 6 | 公式 API・RSS・Atom | 公式の REST API は確認できず(UNKNOWN)。`sitemap.xml` はある | RSS、Atom あり(F13) | (Feed の `link` から到達) | RSS、Atom あり(F13) |
| 7 | 自動収集の許諾状態 | **未確認**(機械取得への適用は UNKNOWN、§2.1(c)) | 未確認 | 未確認 | 未確認 |
| 8 | AI による加工・分析の条件 | 規約に条項なし(F8)。「派生的な利用」の範囲は不明(J3、U4) | 同左 | 同左 | 同左 |
| 9 | サマリ・分析結果の公開条件 | 「個人的な利用」の範囲を超える可能性(J4)。条件は未確認(U4) | 同左 | 同左 | 同左 |
| 10 | Rate Limit とアクセス制限 | 公開された Rate Limit は確認できず(U6) | `max-age=3600`、ETag、Last-Modified あり(F14)。自主上限は §6.2 | 自主上限は §6.2 | 同左(Feed) |
| 11 | 出典表示の条件 | 規約に出典表示の定めはない。権利者表示(F9)の扱いは未確認 | 方針: 公式 URL へのリンクを必ず付ける(R58) | 同左 | 同左 |
| 12 | 原文・画像・引用 | 引用、転載の条件は未確認(U4)。方針: 全文転載、全文翻訳、画像の転載、HTML の保存をしない(§28) | 同左 | 同左 | 同左 |
| 13 | 判断根拠の公式 URL | `https://aws.amazon.com/terms/`、`https://kiro.dev/robots.txt`、`https://kiro.dev/license/` | `https://kiro.dev/changelog/feed.rss`、`.../feed.atom` | `https://kiro.dev/changelog/` | `https://kiro.dev/blog/feed.rss` |
| 14 | 確認日 | 2026-12-08 | 同左 | 同左 | 同左 |
| 15 | MVP での採否 | - | CONDITIONAL。§2.1(c) ③ の条件の記録後に採用候補 | 同左 | CONDITIONAL。見送り |

`kiro-docs`、`kiro-github-issues`、`kiro-github-other` は、§2.2 の理由で MVP の対象としないため、15 項目の詳細表は作成しない。`kirodotdev/KiroCrew` は §2.5 で評価する。

- `kiro-docs`: Site Terms が適用される(J1)。ライセンスは不明(U3)。`robots.txt` は `/docs/*.md` と `/llms.txt` を `Disallow` にしている(F12)。
- `kirodotdev/Kiro`: リポジトリの README は「公開の Issue とフィードバックの窓口で、製品のソースコードはここにない」と説明する(VERIFIED)。Release は 0 件、Tag は 0 件、ライセンスなし(VERIFIED)。
- `kirodotdev` の `powers` ほか: `powers` はライセンスなし(README に、Kiro ユーザー向けの個別の許諾の説明がある)。変更履歴の情報源ではない。

### 2.4 AI-DLC 系情報源の詳細(15 項目)

リポジトリのライセンス(MIT-0)と、GitHub のサービス利用条件(GitHub Terms of Service、API Terms、Acceptable Use Policies)は、別の層として判断する。

#### リポジトリのライセンス(VERIFIED)

| # | 事実 | 根拠 |
|---|---|---|
| A1 | `LICENSE` は MIT No Attribution(MIT-0)、著作権者は Amazon.com, Inc. またはその関連会社。ソフトウェアと関連文書ファイル(the Software and associated documentation files)を、制限なく使用、複製、改変、結合、公開、頒布、サブライセンス、販売できる。**帰属表示の義務も条件もない。** 無保証。 | https://github.com/awslabs/aidlc-workflows/blob/main/LICENSE |
| A2 | GitHub の API は、リポジトリのライセンスを `MIT-0` と返す。 | `GET /repos/awslabs/aidlc-workflows` |
| A3 | ルートに `NOTICE` や第三者のコンテンツの一覧はない。`README.md` はライセンスを `LICENSE` に委ねる。 | リポジトリのルート |
| A4 | `CONTRIBUTING.md` の Licensing は `LICENSE` を指し、貢献時にライセンスの確認を求める。 | `CONTRIBUTING.md` |
| A5 | GitHub Terms of Service D.6(Contributions Under Repository License): ライセンス表示のあるリポジトリに追加したコンテンツは、同じ条件でライセンスされる(inbound=outbound)。 | https://docs.github.com/en/site-policy/github-terms/github-terms-of-service |
| A6 | リリースは 98 件で、うち 23 件が正式版(`prerelease: false`、最新は `v2.11.5`)、残りはプレリリース(`v2.11.6-preview.YYYYMMDD.N`)。直近 6 件が 2026-12-03〜2026-12-08 の約 6 日間に公開されている(ほぼ毎日)。Release は `github-actions[bot]` が作成する。Tag は Release と同名。 | `GET /repos/awslabs/aidlc-workflows/releases`、`/tags` |
| A7 | プレリリースの Release Notes の本文は、「Merged commits since…」の形式のコミット件名の一覧(PR 番号つき)と、夜間テストの結果。 | 同 Release |
| A8 | `CHANGELOG.md`(リポジトリ内のファイル)の最新の項目は `2.11.5`(2026-11-25)。正式版の全件を網羅するかは未確認。 | `CHANGELOG.md` |

#### GitHub のサービス利用条件(VERIFIED)

| # | 事実 | 根拠 |
|---|---|---|
| G1 | API Terms(ToS H): 過度に頻繁なリクエストは API アクセスの停止につながる。API トークンを共有して Rate Limit を超えない。スパム目的でのデータ取得は禁止。API の利用は ToS とプライバシーステートメントに従う。 | ToS H |
| G2 | Public リポジトリのコンテンツは、公開を選んだことで誰でもアクセスできる。ToS は、公開リポジトリの内容への第三者の合法なアクセスと利用を、ToS として制限しない(「Unless specifically set forth herein」)。 | ToS D.8 |
| G3 | Acceptable Use Policies: 過度な自動化による一括操作でサーバーに過度な負荷をかけない。スクレイピング(自動プロセスによるサービスからの抽出)は、API による収集とは区別される。API の規約は ToS H。 | https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies |
| G4 | REST API の Rate Limit: 認証なし 60 回/時(IP 単位)、認証あり 5,000 回/時、Actions の `GITHUB_TOKEN` は 1,000 回/時/リポジトリ。ほかに二次的な制限(同時 100 リクエスト、REST は 1 分あたり 900 ポイントなど)があり、予告なく変わり得る。 | https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api |

#### 判断(INFERENCE)

| # | 判断 |
|---|---|
| AJ1 | `CHANGELOG.md`、`README.md`、`docs/` は、MIT-0 の「関連文書ファイル」に当たる(A1、A3)。使用、加工、公開は許諾されている。第三者の貢献は A5 により同じ条件。 |
| AJ2 | タグ名、コミット、日時は事実情報で、API 規約と Rate Limit を守る限り採用できる。 |
| AJ3 | Release Notes の本文は、GitHub の Release オブジェクトに保存される文章で、リポジトリのファイルではない。`LICENSE` の「関連文書ファイル」に当たるかは、明記がない(UNKNOWN)。内容は、公式のボットがリポジトリのコミット件名から生成した一覧である(A7)ため、MIT-0 の範囲にあると考える余地は大きいが、推論にとどまる。 |
| AJ4 | MIT-0 は GitHub の利用条件とは別の層である。MIT-0 が使用を許しても、API の Rate Limit と API Terms は守る必要がある(G1、G4)。逆に、GitHub の ToS が公開リポジトリへの合法なアクセスを制限しない(G2)としても、コンテンツの権利は `LICENSE` で決まる。 |

#### 15 項目(Release のメタデータと Release Notes 本文を分離)

| # | 項目 | `aidlc-git-files` / `aidlc-tags` | `aidlc-release-meta` | `aidlc-release-notes` |
|---|---|---|---|---|
| 1 | URL と提供主体 | `https://github.com/awslabs/aidlc-workflows`(AWS Labs) | `https://github.com/awslabs/aidlc-workflows/releases`(REST: `/releases`) | 同左 |
| 2 | 情報の種類 | ファイル(`CHANGELOG.md` など)、タグ名、コミット | タグ名(バージョン)、公開日時、URL、プレリリース区分。添付ファイルの有無(添付は収集しない) | Release Notes の本文 |
| 3 | 適用される規約 | MIT-0(A1)、GitHub ToS | GitHub ToS(API Terms)。事実情報で、著作物性が低い(INFERENCE) | GitHub ToS、MIT-0 の対象かは不明 |
| 4 | ライセンスと適用範囲 | MIT-0。ソフトウェアと関連文書ファイル(A1)。第三者のコンテンツの一覧はなし(A3) | 事実情報のため、ライセンスの適用範囲に左右されない(INFERENCE) | リポジトリのファイルではなく、MIT-0 の対象か不明(AJ3) |
| 5 | `robots.txt` | 取得は REST API。参考にもしない | 同左 | 同左 |
| 6 | 公式 API・Feed | REST API(contents、tags) | REST API(releases) | 同左 |
| 7 | 自動収集の許諾状態 | API の利用は ToS H に従う限り可。ライセンス上の制限はない | 同左 | 同左(取得自体は API 規約の範囲。本文の利用が条件) |
| 8 | AI による加工 | MIT-0 に制限なし | 制限は確認できない | 未確認(AJ3) |
| 9 | サマリ・分析の公開 | MIT-0 に制限なし。出典は任意(A1)だが、方針として明示(R58) | 事実の記載として問題は確認できない | 未確認 |
| 10 | Rate Limit | G4。自主上限は §6.2 | 同左 | 同左 |
| 11 | 出典表示 | MIT-0 は不要。方針としてリポジトリ URL と Release URL を表示 | 同左 | 同左 |
| 12 | 原文・画像・引用 | 引用の取扱いは §6.4。方針として全文を転載しない | (本文なし) | 本文は条件充足まで使わない |
| 13 | 根拠の公式 URL | `LICENSE`、ToS(H、D.6、D.8)、AUP、Rate Limit の文書 | ToS(H)、Rate Limit の文書 | 同左 |
| 14 | 確認日 | 2026-12-08 | 同左 | 同左 |
| 15 | MVP での採否 | ELIGIBLE。採用(M5 で実装) | ELIGIBLE。採用(M5 で実装。前倒しは §9.3) | CONDITIONAL。条件充足まで本文を使わない |

**`aidlc-release-notes` の条件(案):** 人間が、(1) Release Notes の本文を MIT-0 の対象として扱う、または、対象でなくても事実の抽出と独自の要約のみに使う、と判断してその根拠を Registry に記録する。または、(2) リポジトリの管理者(awslabs)に確認する。条件を満たすまでは、**本文だけを使わない**。Tag、Release のメタデータ、`CHANGELOG.md` の利用には影響しない。

**Release メタデータだけでも、更新の検知(新しいバージョンの公開)と、バージョン、公開日、URL、プレリリース区分の記録はできる**(INFERENCE)。分析の深さは、`CHANGELOG.md`(正式版)に依存する(U11)。

**Issues、PR のコメント、Discussions、Community の投稿**は、第三者コンテンツのため対象外(`aidlc-third-party`、EXCLUDED)。Release Notes に含まれるコミット件名や PR 番号は、貢献者の文章を含み得るが、A5 により同じ条件でライセンスされると推論する(INFERENCE)。PR のコメントや Issue の本文は取得しない。

### 2.5 Kiro Crew(`kirodotdev/KiroCrew`)の再評価

AI-DLC と同じ基準(リポジトリのライセンス、GitHub のサービス利用条件、対象ファイルの例外、NOTICE、第三者コンテンツ)を適用し、情報の種類ごとに分けて評価する。Release Notes の本文のライセンスが不明であることを理由に、他の情報を除外しない。

#### 事実(VERIFIED、確認日 2026-12-08)

| # | 事実 | 根拠 |
|---|---|---|
| C1 | `LICENSE` は Apache License 2.0。GitHub API も `Apache-2.0` を返す。著作権表示は Amazon.com, Inc. またはその関連会社(`NOTICE`)。 | `LICENSE`、`NOTICE`、`GET /repos/kirodotdev/KiroCrew` |
| C2 | `NOTICE` は、Apache-2.0 の下の製品であることと、第三者のコンポーネントが `THIRD-PARTY-NOTICES` に記載されていることを述べる。同梱の OpenDyslexic フォント(`website/public/fonts/opendyslexic/`)は SIL Open Font License 1.1 で、Apache-2.0 の例外にあたる。 | `NOTICE` |
| C3 | `CONTRIBUTING.md`: 貢献は、プロジェクトと同じライセンスで受け付ける。第三者の依存関係は `THIRD-PARTY-NOTICES` に記録する。GitHub ToS D.6(A5)も同旨。 | `CONTRIBUTING.md` |
| C4 | Apache-2.0 の条文: §2 は複製、派生物の作成、公開表示、頒布を許諾する。§4 は、コピーを頒布する場合に、ライセンスの写し、著作権表示、`NOTICE` の内容の保持、変更の表示を求める。§6 は、名称や商標の使用許諾を含まない(Licensor の名称は、出所の説明と `NOTICE` の複製のための合理的で慣習的な使用を除く)。 | `LICENSE` §2、§4、§6 |
| C5 | Tag: `v0.15.0-rc.6` から続く rc の系列と、`v0.14.x`。Tag と Release は対応する。 | `GET /repos/kirodotdev/KiroCrew/tags` |
| C6 | Release: 取得した 100 件(1 ページの上限)のうち、正式版が 21 件(最新は `v0.14.3`、2026-12-07)、プレリリースが 79 件(最新は `v0.15.0-rc.6`、2026-12-07)。100 件を超えるかは未確認。作成者は `github-actions[bot]`。添付ファイルは 25 件(収集しない)。 | `GET /repos/kirodotdev/KiroCrew/releases` |
| C7 | `CHANGELOG.md` はリポジトリ内のファイルで、最新の項目は `0.15.0`(2026-11-30)。一方、正式版の最新は `v0.14.3`(2026-12-07)で、`CHANGELOG.md` の先頭の項目と一致しない。 | `CHANGELOG.md`、Release |
| C8 | Release Notes の本文の長さは Release により大きく異なる(例: `v0.14.3` は約 2,500 文字、`v0.15.0-rc.6` は約 54,000 文字)。 | Release |
| C9 | `docs/`(`blog`、`reference` など)、`website/`、`site/`、`THIRD-PARTY-NOTICES` などのディレクトリがある。ファイルごとのライセンスは確認していない。 | リポジトリのルート |

#### 情報の種類ごとの評価

| 情報の種類 | `source_id`(案) | 利用条件(ライセンス、GitHub API 規約) | 例外、NOTICE、第三者 | 状態 | MVP での採否と有効化 |
|---|---|---|---|---|---|
| Git Tag | `kiro-crew-git-tags` | 名称、コミットは事実情報。API 規約(G1、G4)を守る | なし | **ELIGIBLE の候補** | 採否は M3 の判断(§9.3)。有効化は `false` |
| Release のメタデータ(バージョン、公開日、URL、プレリリース区分) | `kiro-crew-release-meta` | 事実情報。API 規約を守る。本文とは別に扱う | なし | **ELIGIBLE の候補** | 同上 |
| リポジトリ内のコード | (収集しない) | Apache-2.0 の対象(C1)。使用、複製、派生物の作成は許諾されている(C4) | 同梱フォントなど第三者の部分は別ライセンス(C2)。コードを再頒布する場合は §4 の条件 | ライセンス上は問題を確認できない | **MVP で収集しない**(更新の情報源として不要)。`source_id` を設けない |
| 文書と変更履歴(`CHANGELOG.md`、`README.md`、`docs/`) | `kiro-crew-git-files` | Apache-2.0 の対象と推論する(C1、C3)。引用や複製を公開する場合は、§4 の条件(ライセンスの写し、`NOTICE` の保持)を満たす必要がある(INFERENCE) | `THIRD-PARTY-NOTICES`、フォント、画像、`website/` は対象に含めない。対象パスを `endpoints` で限定する(§6)。`docs/` のファイルごとのライセンスは未確認(UNKNOWN) | **ELIGIBLE の候補**(対象パスを限定した場合) | 同上。`CHANGELOG.md` の網羅性は未確認(C7) |
| Release Notes の本文 | `kiro-crew-release-notes` | Release オブジェクトの文章で、リポジトリのファイルではない。Apache-2.0 の「Work」に当たるかは明記がない(UNKNOWN) | 作成者は公式のボット。貢献者の文章を含み得る(A5 と同様に INFERENCE) | **CONDITIONAL** | 条件(AI-DLC の `aidlc-release-notes` と同じ。§2.4)の充足まで本文を使わない |

条件は AI-DLC と同じ基準を適用する。`kiro-crew-release-notes` が CONDITIONAL でも、他の 3 件は影響を受けない。

#### Kiro 全体の収集との関係

- `kirodotdev/KiroCrew` は、Kiro の製品面の一つである Crew のリポジトリである(`kirodotdev/Kiro` の README: VERIFIED)。IDE、CLI、Web の変更履歴は含まない(INFERENCE)。
- `kirodotdev/Kiro` は Release と Tag を持たない(VERIFIED)。IDE、CLI、Web の変更を公開する公式の GitHub Release を、本作業では見つけていない(`kirodotdev` の全リポジトリを網羅した確認ではない。UNKNOWN)。
- したがって、**Crew の情報源が成立しても、Kiro IDE、CLI、Web 全体の情報収集が成立したとは判断しない。** Kiro パッケージが「Kiro 全体の更新を扱う」と主張するには、Changelog の Feed など、Crew 以外の情報源が必要である(§3)。Crew のみで始める場合は、パッケージの範囲を「Kiro Crew」と明示する必要がある(人間の判断、§9.3)。

---

## 3. Kiro パッケージの成立性

### 3.1 判定

| 項目 | 判定 |
|---|---|
| Kiro 公式サイト(IDE、CLI、Web を含む製品全体の変更履歴)の自動収集経路 | **未成立(NOT ESTABLISHED)。** `kiro-changelog-feed` などは CONDITIONAL(§2.1(c) ③ の条件)。条件が記録されるまで有効化しない |
| 不成立の確定か | いいえ。確認の結果で成立し得る。個別許諾が法的に必須かも確定していない(U0) |
| Kiro Crew の GitHub 情報源 | **成立し得る**(Tag、Release メタデータ、文書は ELIGIBLE の候補。§2.5)。範囲は **Kiro Crew のみ** |
| Kiro パッケージ全体 | **成立していない。** Crew の情報源が成立しても、Kiro IDE、CLI、Web 全体の情報収集の成立を意味しない |
| 暫定の経路 | 人間による情報登録(§5 の D)。利用条件に問題がない範囲に限る。自動収集の成立や網羅性の証明にはならない |

### 3.2 成立のために必要な条件

1. `kiro-changelog-feed`(と必要なら `kiro-changelog-page`)について、§2.1(c) ③ の (a) 運営側の明示的な回答、または (b) 人間が判断して記録した有効化の根拠、を得る(§7)。
2. 同時に、加工(日英サマリ、分析)と公開(GitHub Pages)、引用、出典表示の条件を確認する。
3. 内容を Source Registry に記録し、人間が有効化する。
4. Crew のみで Kiro パッケージを始める場合は、パッケージの範囲を「Kiro Crew」と明示する(§2.5、人間の判断)。

### 3.3 許諾の結果ごとの分岐(INFERENCE)

| 結果 | Kiro パッケージ |
|---|---|
| Feed の取得のみ許諾 | `kiro-changelog-feed` で更新の検知と短い説明まで。詳細なページの分析は、人間が登録した情報で補う |
| Feed とページの取得、加工、公開を許諾 | 通常の収集経路(A + C) |
| 不許諾、または回答なし | 自動収集なし。人間による情報登録(D)のみ。「網羅」を保証しない |
| 条件付きの許諾 | 条件を Registry に記録して再判定 |

### 3.4 手動登録の公開についての注意(INFERENCE)

人間が手動で Kiro の情報を登録しても、**公開するサマリや分析が Site Terms の「個人的な利用」「派生的な利用」(F3)に当たる可能性は残る。** 手動登録は、自動取得の問題を避けるだけで、公開条件(U4)の問題は解決しない。公開前に、(1) 許諾の確認、または (2) 人間による、リスクを理解した上での受理(Phase 0 の `risk-acceptance.md` のような記録)を求める。これは人間の判断事項であり、本書では決めない。

### 3.5 Kiro Web での実行可能性

Kiro Web 上で、公式 Feed を GET する処理自体は技術的に可能と見込まれる(Phase 0 の PoC が Kiro の変更履歴のページを取得している: REPORTED)。ただし技術的に可能なことは、許諾を意味しない。

---

## 4. AI-DLC パッケージの成立性

### 4.1 判定

| 項目 | 判定 |
|---|---|
| 収集経路 | **成立し得る。** GitHub REST API(tags、contents、releases)を、Rate Limit を守って使う方式 |
| ELIGIBLE な情報源 | `aidlc-git-files`、`aidlc-tags`、`aidlc-release-meta` |
| CONDITIONAL な情報源 | `aidlc-release-notes`(Release Notes の本文のみ) |
| 有効化 | M1 では行わない。実装は M5 |

### 4.2 必須・補助の区分の提案(確定は M5)

利用可否と、パッケージでの区分は別に管理する。

| 情報源 | 状態 | 区分の案 | 補足 |
|---|---|---|---|
| `aidlc-tags` | ELIGIBLE | 必須 | 更新の検知(新しいタグ) |
| `aidlc-git-files`(`CHANGELOG.md`) | ELIGIBLE | 必須 | 正式版の説明。正式版の全件を網羅するかは未確認 |
| `aidlc-release-meta` | ELIGIBLE | 必須 | 公開日、URL、プレリリース区分。更新の検知を `aidlc-tags` と相互に確認 |
| `aidlc-release-notes` | CONDITIONAL | 補助(条件を満たすまで) | 必須にすると、条件を満たすまでパッケージが `COMPLETE` にならない |

### 4.3 AI-DLC に特有の注意(INFERENCE)

- プレリリースが**毎日**出る(A6)。更新の件数と PR の数に影響する。MVP で正式版のみを対象にするか、プレリリースも含めるかを、M1-WP2 の要件で決める必要がある(R49、`operational-design.md` §17)。
- Release の添付ファイル(バイナリなど 15 件)は収集しない。
- Release Notes に夜間テストの失敗の記録が含まれることがある(A7)。更新の事実と、テストの失敗の記録を、分析で区別する必要がある。

### 4.4 未確認

- Kiro Web の Scheduled Task から GitHub の REST API を呼ぶ認証経路と権限の範囲(REPORTED。07A の未決事項)。
- 認証なしの 60 回/時の制限に頼らず、必要な認証経路を M2 で確認する必要がある。
- `awslabs.github.io` のサイトの利用条件(PENDING)。

---

## 5. 推奨取得方式と代替方式

### 5.1 方式の比較

| 評価項目 | A. 公式 API・RSS・Atom | B. 公式 GitHub Releases 等 | C. 明示的な許諾に基づく Web 情報収集 | D. 人間による情報登録 |
|---|---|---|---|---|
| 利用条件 | Kiro の Feed: Site Terms の下(F9)。機械取得への適用は不明(UNKNOWN)。自主条件は §2.1(c) ③。GitHub の Atom: 採用しない | AI-DLC: MIT-0 と GitHub API Terms で、Git 上のファイル、タグ、Release メタデータは可。Kiro Crew: Apache-2.0 で、同様(§2.5)。Kiro IDE、CLI、Web: 該当する公式 Release を見つけていない | 許諾を得た範囲に限る。現状、許諾なし | 自動収集の問題は避けられる。公開条件(U4)は残る(§3.4) |
| 情報の網羅性 | Kiro の Feed は 25 件で、題名、日付、短い説明のみ。25 件の期間は未記録(U8) | AI-DLC: Release は 98 件を取得できた。`CHANGELOG.md` の網羅性は未確認 | 本文が得られる。範囲は許諾による | 人間の作業量に依存。**網羅性を証明できない** |
| 鮮度 | Feed は 1 時間キャッシュ(F14)。検知は日次で足りる | Release は毎日出る(A6)。日次の検知で足りる | ページの更新は Feed と同程度 | 人間の登録の頻度に依存 |
| 更新検知の可能性 | ETag、Last-Modified、`guid`、`pubDate`(F14、F15)で可能 | タグ名、Release ID、ETag で可能 | Hash(`content_sha256`)で可能。誤検知の頻度は未測定(REPORTED) | 人間が検知する。機械的な検知なし |
| 保守性 | 標準形式で、Adapter の保守が軽い | REST API は安定。API の仕様変更への追随が必要 | HTML の構造の変更に弱い。Parser の保守が重い | 仕組みの保守は軽いが、運用が人に依存 |
| Kiro Web での実行可能性 | 可能と見込まれる(REPORTED)。許諾が前提 | 可能と見込まれる。認証経路は未確認(§4.4) | 可能と見込まれる。許諾が前提 | 可能(Issue や PR で入力を受ける設計) |
| 運用コスト | 低い(1 日数リクエスト) | 低い(1 日数リクエスト) | 中(新規エントリごとにページを取得) | 低い(仕組み)。人の時間が必要 |
| 人間の作業負担 | 許諾の取得、定期的な再評価 | 同左(軽い) | 許諾の取得、再評価、Parser の保守 | **高い。** 毎回の確認と登録 |

### 5.2 Kiro パッケージ

| 区分 | 方式 | 条件 |
|---|---|---|
| **推奨(Kiro 全体)** | **A(Changelog の RSS / Atom)で更新を検知し、詳細が必要なエントリのみ C で取得する** | §2.1(c) ③ の条件が記録され、Registry に記録され、人間が有効化した後 |
| 並行して成立し得る | **B(`kirodotdev/KiroCrew` の Tag、Release メタデータ、`CHANGELOG.md`)** | **Crew のみ。** Kiro 全体の代わりにならない。Release Notes 本文は条件充足まで使わない |
| 暫定 | **D(人間による情報登録)** | 利用条件に問題がない範囲に限る。自動収集の成立、網羅性の証明として扱わない。公開は §3.4 の確認後 |
| 代替(Feed のみ可の場合) | A のみ + D で詳細を補う | 詳細の分析が浅くなる(INFERENCE) |
| 成立しない場合 | Kiro 全体の自動収集は成立しない。B(Crew)と D のみ | 事実を明記し、「網羅」を主張しない |

### 5.3 AI-DLC パッケージ

| 区分 | 方式 | 条件 |
|---|---|---|
| **推奨** | **B(GitHub REST API: tags、`CHANGELOG.md`、Release メタデータ)** | `aidlc-git-files`、`aidlc-tags`、`aidlc-release-meta` は ELIGIBLE。`aidlc-release-notes` の本文は条件充足後。実装は M5(前倒しは §9.3) |
| 代替 | D(人間による情報登録) | API が使えない場合 |
| 採用しない | A(`github.com` の Atom)、C(`awslabs.github.io`) | REST API を優先。サイトは条件が未確認(PENDING) |

---

## 6. Source Registry の設計案

R54、R55〜R62 を考慮した管理項目の案。**スキーマ(JSON Schema)は M1-WP3 で確定する。** 本書は項目の概念と不変条件までを示し、スキーマ、Adapter、収集プログラムは実装しない。

### 6.1 管理項目(概念)

| 区分 | 項目 | 内容 | 関連する要件 |
|---|---|---|---|
| 識別 | `source_id` | 情報源の識別子(例: `kiro-changelog-feed`)。不変。1 つの情報源は、ちょうど 1 つのパッケージに属する(`operational-design.md` §4) | R55 |
| | `package_id` | 所属するパッケージ(`kiro`、`aidlc`) | R55 |
| | `role` | 必須(`REQUIRED`)または補助(`AUXILIARY`)。**利用可否とは別の項目** | R49 |
| | `provider` | 提供主体(例: AWS、AWS Labs) | R55 |
| 取得 | `method` | 取得方式(`OFFICIAL_FEED`、`GITHUB_API`、`PERMITTED_WEB`、`MANUAL`) | R56 |
| | `endpoints` | 取得してよい URL またはパスの一覧(これ以外を取得しない) | R56 |
| | `content_types` | 取得する情報の種類(メタデータ、本文、ファイルなど) | R55 |
| 規約・ライセンス | `terms_urls` | 適用される規約の URL と、その規約の最終更新日、確認日 | R55 |
| | `license` | SPDX 識別子または `NONE` / `UNKNOWN`、および適用範囲の説明 | R55 |
| | `robots_status` | `robots.txt` の確認結果。**参考情報であり、許諾の根拠にしない** | R56 |
| 許諾(四つを**独立した項目**として持つ。§6.2) | `automation_permission` | **自動取得**の可否。`state`: `GRANTED`、`NOT_GRANTED`、`CONDITIONAL`、`UNCONFIRMED`、`NOT_APPLICABLE`(手動登録)。`basis`: 下記の「根拠の種類」 | R55、R56 |
| | `processing_permission` | **AI による加工**(日英サマリ、分析、翻訳の要約)の可否。`state` と `basis` は同上 | R55、R57 |
| | `publication_permission` | **生成結果の公開**(サマリ、分析、出典つきの短い引用)の可否。同上 | R54、R57 |
| | `redistribution_permission` | **原文の再配布**(全文、画像、HTML の公開)の可否。同上。**MVP の必須条件ではない**(§6.2 の 5) | R57 |
| | `permission_basis_kinds` | `basis` の種類: `LICENSE`(ライセンスの明文)、`SERVICE_TERMS`(GitHub API Terms など)、`WRITTEN_PERMISSION`(運営側の明示的な回答)、`HUMAN_DECISION`(人間が不確実性を理解して判断し、記録したもの)、`NO_RESTRICTION_FOUND`(制限を確認できない。INFERENCE として明示)、`NONE`。**`ROBOTS_TXT`、`FEED_EXISTS`、`NON_COMMERCIAL`、`ACCESS_SUCCEEDED` は根拠の種類として存在しない** | R56 |
| | `permission_evidence` | 各許諾の根拠の参照(問い合わせの ID、回答の日付、要点)。**メールの本文や個人情報は Commit しない** | R54、R55 |
| 公開の条件 | `attribution` | 出典表示の条件(文言、リンクの要否)。提供元が求める条件と、プロジェクトの方針(常に公式 URL へリンク)を分けて記録 | R58 |
| プロジェクトの方針(許諾とは別) | `project_policy` | 本プロジェクトが**自主的に**行わない、または制限すること。例: `no_full_reproduction`(全文を転載しない)、`no_full_translation`、`no_image_reproduction`、`no_raw_html_in_public_repo`、`quote_limit`(引用の自主上限と、その単位)。**ライセンスが許していても、方針で制限できる。方針は許諾の根拠にならず、許諾は方針の根拠にならない** | R57 |
| 制限 | `rate_limit` | 提供元の文書化された制限と、自主上限(1 日あたりの Run 数、1 Run あたりの最大リクエスト数、最小間隔、条件付き GET の使用) | R56 |
| 判定 | `eligibility_status` | `ELIGIBLE`、`CONDITIONAL`、`PENDING`、`EXCLUDED` | R55 |
| | `conditions` | `CONDITIONAL` の充足すべき条件の一覧と、充足状態 | R55 |
| | `mvp_adoption` | MVP での採否(`ADOPT`、`DEFER`、`OUT_OF_SCOPE`)。**利用可否とは別** | - |
| 確認 | `verified_at`、`verified_by` | 人間が確認した日と確認者 | R55 |
| | `evidence` | 判断根拠(公式 URL、取得日、ラベル: VERIFIED、INFERENCE、UNKNOWN) | R55、R62 |
| 再評価 | `reeval_due` | 次の再評価の期限 | R62 |
| | `reeval_triggers` | 再評価のきっかけ(規約の更新日の変更、HTTP 403 / 429、権利表示の変更など) | R62 |
| 運用 | `enabled` | 自動収集の有効化状態。**既定は `false`** | R56 |
| | `enabled_at`、`enabled_by` | 有効化した日と人間 | R56 |
| | `fallback_source_id` | 無効時の代替(例: `MANUAL` の入力) | R49 |
| | `manual_registration` | 手動登録の可否と、手動登録で保持する項目 | - |

### 6.2 不変条件(案)

**段階ごとの確認(収集、分析、公開)。** 四つの許諾は互いに推論しない(例: 取得できるから加工できる、加工できるから公開できる、とは扱わない)。各段階の Gate が、その段階に必要な許諾を、実行時に Registry から確認する。

| 段階 | 必要な条件(すべて満たすこと) | 満たさない場合 |
|---|---|---|
| 収集 | `enabled = true`、`eligibility_status = ELIGIBLE`、`automation_permission.state = GRANTED`(手動登録は `NOT_APPLICABLE`)、`reeval_due` が期限内、`endpoints` の範囲内 | 取得しない。失敗ではなく「無効」として記録する |
| 分析(AI による加工) | 上記の収集の条件(または手動登録の入力)に加え、`processing_permission.state = GRANTED` | 分析しない。メタデータのみ保持するか、対象外とする |
| 公開 | 上記に加え、`publication_permission.state = GRANTED`。公開前の Gate(C-5 の拡張)が、更新の `source_id` ごとに確認する | PR を作らない、または公開対象から外す。人間のレビューに回す |
| 原文の再配布 | **MVP では確認しない。必須条件にしない。** `redistribution_permission` は記録するが、`project_policy` で転載しない | 該当なし(転載しない) |

不変条件:

1. `enabled = true` にできるのは、`eligibility_status = ELIGIBLE` で、かつ `automation_permission.state = GRANTED`(または `NOT_APPLICABLE`)で、かつ `reeval_due` が期限内の場合に限る。`enabled` は収集の有効化のみを表し、分析と公開の許諾を含まない。
2. `CONDITIONAL`、`PENDING`、`EXCLUDED` の情報源は、`enabled = false`。条件を満たした場合は、人間が再判定してから ELIGIBLE にする。
3. `enabled` を `true` にする変更は、人間のレビューを経る(PR のレビューと Merge)。Agent は有効化しない。
4. `basis` に、`robots_status`、Feed の存在、非商用であること、アクセスの成功を使えない(上記の種類にない)。`HUMAN_DECISION` と `NO_RESTRICTION_FOUND` は、人間のレビューを経て、`evidence` に推論であることを明記して記録する。
5. **`redistribution_permission` は MVP の必須条件にしない。** 原文を再配布しない設計のため、`GRANTED` でなくても、収集、分析、公開は成立する。
6. **許諾と方針を混同しない。** `redistribution_permission = GRANTED`(例: MIT-0 のリポジトリ)でも、`project_policy` で全文を転載しない。逆に、`project_policy` が転載しないことは、`redistribution_permission` を `NOT_GRANTED` にする根拠にならない。
7. `role`(必須・補助)は、`eligibility_status` に影響されない。ただし、必須の情報源が有効でない場合、パッケージは `COMPLETE` にならない(R49)。
8. `endpoints` にない URL を取得しない。アクセス制限(403、429)を受けた場合は、回避せずに停止し、記録する。
9. 自主上限(案): 1 日 1 Run、Kiro の Feed は 1 Run あたり RSS または Atom の一方のみ 1 リクエスト(条件付き GET)、新規エントリのページは 1 Run あたりの件数に上限を設ける(許諾の内容による)。GitHub は、認証ありで 1 Run あたり数十リクエスト以内(上限 G4 の十分内側)。
10. 許諾の根拠(`permission_evidence`)は、要点と日付のみを Commit し、メールの本文、氏名、メールアドレスは Commit しない(R54)。

### 6.3 再評価の周期(R62、案)

| 対象 | 周期の案 | 補足 |
|---|---|---|
| Kiro(Site Terms の下の情報源) | 90 日ごと | Site Terms の最終更新日(2025-06-04)の変更を、再評価のきっかけにする。F9 の権利表示の変更も同様 |
| GitHub(AI-DLC) | 180 日ごと | `LICENSE` の変更、リポジトリの移管・アーカイブ、ToS の改定も、きっかけにする |
| 許諾を得た情報源 | 許諾の条件に従う。条件がなければ 180 日 | 許諾の取消し、条件の変更の連絡があれば、直ちに無効化 |

期限を過ぎた場合の扱い(通知のみとするか、自動収集を停止するか)は、設計上の選択肢である。**安全側の案として、期限の 14 日前に Issue で通知し、期限を過ぎたら `enabled` を `false` として扱う(停止)**を提案する。決定は M1-WP2 以降で人間が行う。高度な規約の監視システムは作らない(`operational-design.md` §27.4)。

### 6.4 R57〜R61 との関係(M1-WP1 の範囲)

| 要件 | 本書での扱い |
|---|---|
| R57 | `project_policy` と四つの許諾に反映。原文を保存しない(§28)。**引用の上限(現行スキーマの 200 文字)は、既存の設計上の自主基準であり、法的に安全な上限ではない。** 引用が適法となる条件は、情報源とその利用条件による(U4、U16)。許諾が確認できない情報源では、引用を含めて公開しない設定にできる(§28)。「サマリが原文の長い連続した表現を含まないこと」の検査は別作業 |
| R58 | `attribution` に反映。表示の設計は M1 の別作業、実装は M4 |
| R59 | 名称、ロゴ、商標は別作業。Kiro の名称の利用条件は UNKNOWN(U7)。F6 は AWS の商標について述べる |
| R60、R61 | 本書の対象外 |

---

## 7. 問い合わせ

### 7.1 問い合わせの必要性

**推奨する。** 公式情報だけでは、Kiro 公式サイトの Feed の機械取得、加工、公開の条件を確定できない(U0〜U6)。Kiro Crew、AI-DLC の GitHub 情報源は、問い合わせなしで評価できた。送信は人間が行う(本作業では送信していない)。

### 7.2 窓口の整理

`https://kiro.dev/support/`(確認日 2026-12-08)に掲載された窓口の用途は、次のとおり(VERIFIED)。**このページに、サイトの内容の利用許諾や、Feed の利用条件を相談する窓口の記載はない。** 窓口の対応表は、ページのリンクのラベルと URL から作成した。

| ページ上の項目 | リンク先 | ページが示す用途 | 許諾の相談への適否 |
|---|---|---|---|
| Billing & account | `https://support.aws.amazon.com/#/contacts/kiro`(ラベル: Billing support) | 契約、クレジット、請求書、税金の問い合わせ | 不適(用途が異なる) |
| Get help / report a bug | `https://github.com/kirodotdev/Kiro/issues/new/choose` | 不具合の報告。公開の Issue | 不適(公開の窓口。許諾の相談を載せない) |
| 同上 | AWS Support Center(`console.aws.amazon.com/support`) | AWS Support プランがある場合のケース | 不明(プランの有無による。UNKNOWN) |
| Kiro Student Program | SheerID の各フォーム、および `https://app.kiro.dev/account/usage?support_form`(ラベル: support form。「Kiro またはプラットフォームの問題は Kiro のサポートチームへ」) | 学生・教員の認証、Kiro やプラットフォームの問題 | 不明(サインインが必要か不明。許諾の相談を受けるか不明。UNKNOWN) |
| Request a feature | `https://github.com/kirodotdev/Kiro/issues/new?template=feature_request.yml` | 機能の提案。公開 | 不適 |
| Report a security issue | `https://github.com/kirodotdev/Kiro/security/policy` | 脆弱性の非公開の報告 | 不適 |
| **Talk to sales / Contact sales** | `https://pages.awscloud.com/kiro-contact-us.html` | 企業、組織への導入、調達、ボリューム価格 | **許諾相談の正式窓口とは判断しない。** 営業向けの用途で、本件を扱うかは不明(UNKNOWN)。他に適切な窓口がない場合に、担当部署への取次ぎを依頼する手段として使えるかは、人間が判断する |
| Discord | `https://kiro.dev/discord/` | Community が運営。「アカウント、請求、セキュリティの問題には、上記の窓口を使う」と案内 | 正式な許諾の窓口ではない |
| Office Hours | Discord の `#office-hours`(隔週) | Kiro の製品チームに、ライブで質問し、新しいリリースを聞く | 担当部署を尋ねる(取次ぎ先を確認する)用途には使える可能性がある(INFERENCE)。公開の場のため、許諾の可否や詳細は書かない。正式な許諾を得る手段ではない |
| フッターの Legal | `https://aws.amazon.com/legal/` | 法的情報のページ | 連絡先を確認していない(UNKNOWN) |
| AWS の Copyright Agent | `aws.amazon.com/terms/` に記載 | 著作権侵害の通知専用(規約本文: VERIFIED) | **使わない** |

#### 担当部署への取次ぎの順序(案。選択は人間が行う)

1. **Kiro サポートフォーム**(アカウントでアクセスできる場合): 窓口の案内を依頼する(「サイトの内容と Feed の利用条件を、どの担当に確認すればよいか」)。
2. **Office Hours**: 公開の場で、「Changelog の Feed の利用条件を相談する担当と窓口はどこか」とだけ質問する(取得、公開の詳細や、プロジェクトの計画の詳細は書かない)。
3. **Contact sales(取次ぎの依頼として)**: 上記で窓口が分からない場合に、本文の冒頭で「営業の問い合わせではなく、適切な担当への転送を依頼したい」と明示する。**回答がない、または不適切と言われる可能性がある**(UNKNOWN)。
4. 回答を得たら、窓口、日付、要点のみを `permission_evidence` に記録する(個人情報、メール本文は Commit しない)。

### 7.3 確認すべき事項

1. Changelog と Blog の公式 RSS / Atom を、本プロジェクトが自動で取得してよいか。その場合の推奨される頻度、User-Agent、条件付き GET の扱い。
2. 公式情報をもとに、独自の日英サマリと技術分析(AI の支援を含む)を作成し、GitHub Pages で公開してよいか。その条件。
3. 出典の表示方法。引用してよい範囲と条件(固定の文字数を前提にせず、運営側の基準を確認する)。
4. 個別ページの取得が必要な場合の条件。
5. 許諾の形式、有効期間、取消しの方法、連絡先。
6. 「Kiro」の名称とロゴの、非公式プロジェクトでの扱い。
7. Feed が、公式の全更新を網羅するか。

### 7.4 問い合わせ文案(英語、簡潔版)

> Subject: Question about using Kiro's official Changelog RSS feed in a non-commercial community project
>
> Hello,
>
> I am an individual developer running Agentic Dev Pulse, a non-commercial, open-source community project (https://github.com/nobu-13/agentic-dev-pulse). It is independent and not affiliated with or endorsed by AWS or Kiro. It aims to help developers understand Kiro and AI-DLC by publishing short English and Japanese summaries and technical notes on GitHub Pages.
>
> I would like to fetch Kiro's official Changelog RSS feed (https://kiro.dev/changelog/feed.rss) once a day. The feed states that it is subject to the AWS Site Terms, and I could not tell from the terms whether this kind of automated retrieval is covered, so I am asking before enabling anything. Nothing is enabled now.
>
> What I plan to do:
> - Fetch the feed once a day with conditional requests (ETag / Last-Modified) and a User-Agent that identifies the project and a contact URL.
> - Write my own English and Japanese summaries and technical analysis, with AI assistance and human review, labeled as AI-assisted.
> - Link to the official page for every item.
> - Not republish full articles, not translate full articles, and not copy images or diagrams.
>
> Questions:
> 1. Is automated daily retrieval of the Changelog RSS feed acceptable? If not, is there a recommended feed, API, or method?
> 2. What conditions apply to publishing original summaries and analysis based on it (attribution wording, quotation limits, use of the names "Kiro" and "AI-DLC")?
> 3. Do you recommend a different fetch frequency or User-Agent format?
> 4. If this is not the right channel, could you point me to the right team?
>
> Thank you for your time.
>
> [Name] / [Contact email]
> https://github.com/nobu-13/agentic-dev-pulse

Office Hours 用の短い質問(案): "Who is the right contact for questions about using the Kiro Changelog RSS feed in a non-commercial community project (automated daily fetch, original summaries with links)? Which channel should I use?"

注意:

- `[Name]`、`[Contact email]` は送信者(人間)が埋める。公開の場には、メールアドレスを書かない。
- 頻度(1 日 1 回)は案であり、変更してよい。引用の上限は、文案では固定していない(運営側の基準を確認する)。
- この文案は Kiro 向けである。AI-DLC と Kiro Crew は、リポジトリのライセンスと GitHub の API 規約で評価できた。Release Notes の本文の扱い(§2.4、§2.5)を、リポジトリの管理者に確認する場合は、別の文案を作る(本作業では作成しない)。

---

## 8. 未確認事項

| # | 事項 | 状況 | 影響 |
|---|---|---|---|
| U0〜U9 | 個別許諾が法的に必須か、Site Terms の適用範囲、Feed の機械取得、ライセンス、公開条件、窓口、Rate Limit、名称、Feed の網羅性、Docs の Feed | §2.1(d) | Kiro 公式サイトの自動収集の成立 |
| U10 | AI-DLC の Release Notes の本文が MIT-0 の対象か(AJ3) | 明記なし | `aidlc-release-notes` の状態(メタデータは影響なし) |
| U11 | `CHANGELOG.md` が正式版の全件を網羅するか | 未検証 | `aidlc-git-files` を必須にする条件 |
| U12 | `awslabs.github.io/aidlc-workflows/` の利用条件 | サンドボックスで取得できず(403) | `aidlc-pages`(PENDING) |
| U13 | Kiro Web の Scheduled Task から GitHub REST API を呼ぶ認証経路と権限の範囲 | REPORTED(07A の未決事項) | M2、M3、M5 |
| U14 | Kiro の Changelog の更新頻度と、Feed の 25 件の期間 | 未測定 | 手動登録の作業量、Source Inventory(R53) |
| U15 | `kirodotdev/KiroCrew` の Release Notes の本文のライセンス上の扱い | 未確認 | `kiro-crew-release-notes` の状態(他の Crew の情報源は影響なし) |
| U18 | `kirodotdev/KiroCrew` の `docs/` のファイルごとのライセンス、`CHANGELOG.md` の網羅性(最新の項目が正式版の最新と一致しない)、Release が 100 件を超えるか | 未確認 | `kiro-crew-git-files` の対象パスの確定(M3 の設計時) |
| U19 | Kiro IDE、CLI、Web の変更を公開する公式の GitHub Release の有無(`kirodotdev` の全リポジトリの網羅確認はしていない) | 未確認 | Kiro 全体の収集の代替経路 |
| U20 | サポートフォーム(`app.kiro.dev/account/usage?support_form`)のサインイン要否と、許諾の相談の可否。Contact sales が取次ぎに応じるか | 未確認 | 問い合わせの窓口の選択 |
| U16 | 著作権と引用の適用条件(日本、各国)の法的な判断 | 未判断。人間(必要なら専門家)による判断 | 引用と公開の設計 |
| U17 | GitHub の `robots.txt` と、`github.com` の Atom の利用条件 | 未確認(採用しないため) | なし |

**ブロッカー:** Kiro 公式サイトの自動収集の有効化は、§2.1(c) ③ の条件(運営側の回答、または人間の判断の記録)待ち。**これは Kiro 公式サイトの有効化だけのブロッカーであり、Phase 1 全体を止める理由にならない**(§9.3)。AI-DLC と Kiro Crew の GitHub 情報源は、このブロッカーの影響を受けない。

---

## 9. 次工程への影響

### 9.1 M1-WP2(要件・基本設計)

- Kiro 公式サイトの自動収集が未成立であることを、前提として要件に入れる。「Kiro の収集は、§2.1(c) ③ の条件が記録された後に有効化する」と「手動登録の入口を、正式な入力経路として設計する」を、両方満たす構成にする。
- 収集、分析、公開の各段階で、四つの許諾(§6.2)を別々に確認する Gate を、基本設計に含める。
- Kiro パッケージの範囲(Kiro 全体か、Kiro Crew のみか)の表示を、要件に含める(§2.5)。
- パッケージの状態(`COMPLETE`、`COLLECTION_PARTIAL`、`COLLECTION_FAILED`、R49)に、「必須の情報源が未有効」の扱いを定義する必要がある。
- AI-DLC のプレリリース(毎日出る)の扱い(正式版のみ、またはすべて)を決める(§4.3)。
- 手動登録の公開条件(§3.4)について、人間の判断(運営側の回答待ち、またはリスクの受理)の手順を定義する。
- R53 の指標(網羅率の分母)は、手動登録の場合、公式の更新を独自に列挙する手段がないため、定義できない。Feed の有効化条件が記録された場合のみ、分母(Source Inventory)を定義できる。

### 9.2 M1-WP3(スキーマと契約)

- §6 の管理項目を、`sources.json` のスキーマ案に落とす。`eligibility_status` と `enabled` と `role` と `mvp_adoption` を、別の項目として持つ。
- 四つの許諾(自動取得、AI による加工、生成結果の公開、原文の再配布)を、それぞれ `state` と `basis` を持つ独立した項目にする。`project_policy`(自主方針)は、許諾とは別の項目にする。
- 同じリポジトリでも、Tag、Release メタデータ、文書、Release Notes 本文を、別の `source_id` として登録できるようにする(§2.4、§2.5)。
- `enabled` の不変条件(§6.2)を、検証(Gate)で機械的に確認できるようにする案を検討する。
- `permission_evidence` に、個人情報を含めない規則を入れる。
- 更新レコードに、情報源が手動登録か自動収集かを示す項目の要否を検討する(R58 の透明性)。

### 9.3 M2 以降

| マイルストーン | 影響 |
|---|---|
| M2 | 共通基盤の Adapter は、GitHub REST(`aidlc`)と手動登録の入口を優先する。Feed の Adapter は、許諾の前に作り込まない(YAGNI)。作る場合は、合成データのみでテストし、`enabled = false` を維持する |
| M3 | 「実データによる最初の統合検証」の対象は、§9.3.2 の選択肢から人間が決める |
| M4 | 出典表示、AI 生成の表示、非公式の明示は、各情報源の `attribution` と `project_policy` に従う |
| M5 | `aidlc-git-files`、`aidlc-tags`、`aidlc-release-meta` を有効化できる。`aidlc-release-notes` は条件充足後 |
| M6 | Scheduled Task の設定の前に、情報源ごとの `enabled` の状態を人間が確認する |
| M7 | 許諾の再評価(R62)の運用を開始する |

#### 9.3.1 Kiro 公式サイトの確認待ちで Phase 1 全体を止めない方針

Kiro 公式サイトの有効化は、確認が済むまで行わない。**ただし、Phase 1 の他の作業(M1-WP2 以降、M2 の共通基盤、M3 の実データ検証、M4)は、この確認を待たずに進められる**(INFERENCE)。理由は、ELIGIBLE の情報源(AI-DLC、Kiro Crew の GitHub)があり、共通基盤は情報源に依存しない設計(`operational-design.md` §4)であるため。問い合わせの回答は、Registry の更新(再判定)として取り込む。

#### 9.3.2 選択肢の評価(ロードマップの最終決定は人間が行う)

| 選択肢 | 条件 | 内容 | 利点 | 注意 |
|---|---|---|---|---|
| **A. 当初のロードマップを維持** | Kiro 公式 RSS を利用できる(§2.1(c) ③ の条件が記録される) | M3 で Kiro の Feed を使った通しを行い、M5 で AI-DLC | 計画どおり。Kiro 全体を扱える | 回答の時期が M3 の開始に間に合うかが不明(U5)。間に合わない場合は B〜D |
| **B. Kiro Crew の GitHub 情報源を M3 の対象として先行** | `kiro-crew-git-tags`、`kiro-crew-release-meta`、`kiro-crew-git-files` が ELIGIBLE と確定(人間のレビュー) | M3 の「実データによる最初の統合検証」を、Kiro パッケージ(範囲: **Kiro Crew のみ**)で行う | Kiro パッケージの実データの通しを、確認待ちなしで始められる。M3 の設計(Kiro の Adapter、パッケージ設定)を検証できる | **Kiro IDE、CLI、Web 全体の収集ではない。** パッケージの範囲を明示する。Crew 固有の Parser が、Feed の Adapter の検証にならない。`CHANGELOG.md` の網羅性と Release の件数に注意(U18)。Release は rc が多く、更新の件数と PR の数に影響する |
| **C. Kiro の情報源が成立しない場合、AI-DLC の実データ統合検証を M3 へ前倒し** | Kiro の Feed が成立せず、B も採用しない | M5 の AI-DLC の GitHub Adapter とパッケージ設定のうち、通しに必要な最小限を M3 に前倒しする | 実データの通し(収集、分析、Gate、PR)を確実に検証できる。パッケージ拡張方式(`operational-design.md` §4)の確認が早まる | M5 の範囲の一部が前倒しになる。Kiro パッケージの検証は後ろにずれる。プレリリースが毎日出るため、対象(正式版のみか)を決める必要がある(§4.3) |
| **D. 手動登録を暫定経路とする** | 利用条件に問題がない範囲(§3.4) | 人間が Kiro の更新を登録する入口を、正式な入力経路として設計し、A〜C と併用する | 確認待ちでも、Kiro の情報を扱える | **自動収集の成立、網羅性の証明にならない。** 公開は §3.4 の確認後。R53 の分母を定義できない。人間の作業負担が高い |

組合せの例(INFERENCE): A が間に合うなら A。間に合わない場合は、C を基本に、B と D を併用する。M3 の対象を一つに絞る必要はなく、M3 の対象に AI-DLC と Kiro Crew の両方を含める案もある。いずれも人間が決める。

### 9.4 Phase 0 の既存 PoC との関係

04D、05B、05C の PoC が `kiro.dev` の Changelog ページや `awslabs/aidlc-workflows` の Release ページを取得したことは、本番運用の許諾を意味しない(REPORTED、`operational-design.md` §27.3)。本書も同じ扱いとする。Phase 0 の Evidence は変更していない。

---

## 付録: 本書が参照した公式 URL

- https://kiro.dev/ 、https://kiro.dev/robots.txt 、https://kiro.dev/license/ 、https://kiro.dev/support/
- https://kiro.dev/changelog/ 、https://kiro.dev/changelog/feed.rss 、https://kiro.dev/changelog/feed.atom
- https://kiro.dev/blog/ 、https://kiro.dev/blog/feed.rss 、https://kiro.dev/blog/feed.atom
- https://aws.amazon.com/terms/ 、https://aws.amazon.com/legal/aws-ip-license-terms/
- https://github.com/kirodotdev/Kiro 、https://github.com/kirodotdev/KiroCrew
- https://github.com/awslabs/aidlc-workflows(`LICENSE`、`CONTRIBUTING.md`、`CHANGELOG.md`、Releases、Tags)
- https://docs.github.com/en/site-policy/github-terms/github-terms-of-service
- https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies
- https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api
