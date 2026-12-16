# aidlc-tag-v2.2.0 (REVIEW_REQUIRED)

Old record hash: `fc2718d30c84c512f30b5eea491d6c8886cf632c5a51f558ecc85fa637a8d76e`
New record hash: `b8c5fc79c18b3a34632e43779015a8c882f62693b918c82b2699f89ad031a384`
Old approved review digest: `67f4ae66a187433f3c2f7162a4f7804a1246310e1011b4cdb02c6775b1bb2e51`
New review digest: `b8c5fc79c18b3a34632e43779015a8c882f62693b918c82b2699f89ad031a384`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 8 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-L6, JA P-07): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.
- FEAT-004 pass 2 text fixes from the adjudication of the audit findings (F4 JA-088): literal sentence replacements, one edited claim and added claims that restate the CHANGELOG text the record already cites or say what this analysis did not read (the 2.11.3 section of the same CHANGELOG for the v2.8.1 security note). Machine drafted, not verified.
- Round 5 independent review text fixes (R5 EN C7, R5 JA C-L2, R5 JA C-L6, R5 JA C-M5, R5 JA C-M6): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 EN S-7, R4 JA C4): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C11, R3 EN C8, R3 JA S-M1): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-L6, F4-JA-088, R1-JA-P-07, R3-EN-C11, R3-EN-C8, R3-JA-S-M1, R4-EN-S-7, R4-JA-C4, R5-EN-C7, R5-JA-C-L2, R5-JA-C-L6, R5-JA-C-M5, R5-JA-C-M6

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 8 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (71 field changes; full list in candidates/aidlc-tag-v2.2.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/10/text/ja`: change
  - old: "Stop フックは、実行中の compose 提案が保留されている間(コンダクターの `aidlc/.aidlc-compose-pending` マーカー)、承認/編集/却下のゲートでターンを終えることを許す。"
  - new: "Stop フックは、実行中の compose 提案が保留されている間(Conductor(コンダクター)の `aidlc/.aidlc-compose-pending` マーカー)、承認/編集/却下のゲートでターンを終えることを許す。"
- `/claims/12/basis_i18n/en`: add
  - new: "The CHANGELOG states the grant is unscoped and wider than the CLI sandbox. Applying that to AWS workspaces is the AI's reasoning; the source names no AWS service."
- `/claims/12/basis_i18n/ja`: add
  - new: "CHANGELOG は、その権限付与にスコープがなく、CLI サンドボックスより広いと述べている。これを AWS ワークスペースに当てはめるのは、この分析の推論であり、ソースは AWS サービスを挙げていない。"
- `/claims/13/basis_i18n/en`: add
  - new: "The CHANGELOG describes the composer, the per-SKIP rationale, the approval gate and the scan-report option. The lines contain no AWS-specific term, so the link to AWS work is the AI's inference."
- `/claims/13/basis_i18n/ja`: add
  - new: "CHANGELOG は、composer、SKIP ごとの理由、承認ゲート、スキャンレポートのオプションを説明している。これらの行には AWS 固有の語はなく、AWS 作業との結び付きは、この分析の推論である。"
- `/claims/17/text/en`: change
  - old: "Step 1: upgrade by re-copying your `dist/<harness>/` shell into the project (see applicability-4 for who is affected)."
  - new: "Step 1: upgrade by re-copying your `dist/<harness>/` shell into the project (the \"Who this applies to\" section says who is affected)."
- `/claims/17/text/ja`: change
  - old: "手順 1: `dist/<harness>/` シェルをプロジェクトに再コピーしてアップグレードする(対象者は applicability-4 を参照)。"
  - new: "手順 1: `dist/<harness>/` のハーネスファイル一式をプロジェクトに再コピーしてアップグレードする(対象者は「対象となる人」の項を参照)。"
- `/claims/18/basis_i18n/en`: add
  - new: "The CHANGELOG says the confirm names the matched scope; checking it against your intent is a recommended practice and is not stated by the source."
- `/claims/18/basis_i18n/ja`: add
  - new: "CHANGELOG は、確認がマッチしたスコープを示すと述べている。それを自分の意図と照らし合わせることは推奨される実践であり、ソースには書かれていない。"
- `/claims/21/basis_i18n/en`: add
  - new: "The CHANGELOG says the composer proposes the grid with a per-SKIP rationale and authors it after approval; reading the rationale before approving is a recommended practice, not a stated requirement."
- `/claims/21/basis_i18n/ja`: add
  - new: "CHANGELOG は、composer が SKIP ごとの理由を付けたグリッドを提案し、承認後に作成すると述べている。承認前に理由を読むことは推奨される実践であり、記載された要件ではない。"
- `/claims/23/basis_i18n/en`: add
  - new: "The CHANGELOG says a maintainer compile still drops a composed grid entry and that the composer is told never to run it. The advice to maintainers is the AI's reading, not a statement of the source."
- `/claims/23/basis_i18n/ja`: add
  - new: "CHANGELOG は、メンテナーによるコンパイルが composed グリッドのエントリを引き続き削除すること、composer はそれを実行しないよう指示されていることを述べている。メンテナーへの助言は、この分析の解釈であり、ソースの記述ではない。"
- `/claims/27/text/ja`: change
  - old: "既存のプロジェクトはアップグレード手順の影響を受ける。CHANGELOG は、`dist/<harness>/` シェルをプロジェクトに再コピーするよう述べている。"
  - new: "既存のプロジェクトはアップグレード手順の影響を受ける。CHANGELOG は、`dist/<harness>/` のハーネスファイル一式をプロジェクトに再コピーするよう述べている。"
- `/claims/30/text/en`: change
  - old: "This cut does NOT declare GA. The roadmap's 2.2.0 and 2.3.0 assignments swap: adaptive workflows ships now as 2.2.0, while reviewer-as-verifier moves to 2.3.0 and carries the Full GA declaration."
  - new: "This release does NOT declare general availability (GA). The roadmap's 2.2.0 and 2.3.0 assignments swap: adaptive workflows ships now as 2.2.0, while reviewer-as-verifier moves to 2.3.0 and carries the Full GA declaration."
- `/claims/30/text/ja`: change
  - old: "このカットは GA を宣言しない。ロードマップの 2.2.0 と 2.3.0 の割り当ては入れ替わり、adaptive workflows が 2.2.0 として今回出荷され、reviewer-as-verifier は 2.3.0 に移って Full GA 宣言を伴う。"
  - new: "このタグのバージョンは GA(一般提供)を宣言しない。ロードマップの 2.2.0 と 2.3.0 の割り当ては入れ替わり、adaptive workflows が 2.2.0 として今回出荷され、reviewer-as-verifier は 2.3.0 に移って Full GA 宣言を伴う。"
- `/claims/33/basis_i18n/en`: add
  - new: "The CHANGELOG states that the old default confirm is gone and that routing changed. Whether any user procedure depends on it is not stated, so the consequence is the AI's consideration."
- `/claims/33/basis_i18n/ja`: add
  - new: "CHANGELOG は、以前のデフォルト確認がなくなり、ルーティングが変わったと述べている。ユーザーの手順がそれに依存しているかどうかは書かれていないため、その結果は、この分析の検討事項である。"
- `/claims/35/basis_i18n/en`: add
  - new: "The CHANGELOG states the new event and the count. Whether any consumer hard-codes the list is not in the sources, so this is the AI's consideration."
- `/claims/35/basis_i18n/ja`: add
  - new: "CHANGELOG は、新しいイベントとその数を述べている。その一覧をハードコードしている利用側があるかどうかはソースにないため、これは、この分析の検討事項である。"
- `/claims/37/text/ja`: change
  - old: "コンポーザーの Kiro エージェント設定は、2 つのスコープレジストリの書き込みパスを許可するサンドボックスを備える。一方、コンダクター自身のサンドボックスは、それらに今も書き込めない。"
  - new: "コンポーザーの Kiro エージェント設定は、2 つのスコープレジストリの書き込みパスを許可するサンドボックスを備える。一方、Conductor(コンダクター)自身のサンドボックスは、それらに今も書き込めない。"
- `/claims/38/text/en`: change
  - old: "According to the CHANGELOG, the Stop hook allowance for a pending compose proposal is autonomy-guarded and fail-open."
  - new: "According to the CHANGELOG, the Stop hook allowance for a pending compose proposal is \"autonomy-guarded and fail-open\". The CHANGELOG does not explain these two terms. In general usage, fail-open means that when the check itself fails, the outcome is to allow and not to block, so a failed check c
- `/claims/38/text/ja`: change
  - old: "CHANGELOG によれば、保留中の compose 提案に対する Stop フックの許可は、自律性で保護され、フェイルオープンである。"
  - new: "CHANGELOG によれば、保留中の compose 提案に対する Stop フックの許可は「autonomy-guarded and fail-open」であると述べている。CHANGELOG はこの 2 つの語を説明していない。一般に fail-open は、判定自体が失敗したときに止めず許可する側に倒れる設計を指すため、判定の失敗によってゲートでターンが終わりうる。ここでその意味かどうかは CHANGELOG からは確認できず、autonomy-guarded が何を制限するかも書かれていない。"
- `/claims/39/basis_i18n/en`: add
  - new: "The CHANGELOG says the grant is unscoped and wider than the CLI sandbox. The recommendation to review is the AI's consideration, not a statement of the source."
- `/claims/39/basis_i18n/ja`: add
  - new: "CHANGELOG は、その権限付与にスコープがなく、CLI サンドボックスより広いと述べている。確認を勧めることは、この分析の検討事項であり、ソースの記述ではない。"
- `/claims/4/text/ja`: change
  - old: "`aidlc-graph.ts` に `validate-grid` が加わり、任意の EXECUTE/SKIP グリッドを検証する。オプションは `--proposal <path>`、`--strict`、`--project-type <t>`、`--keywords <csv>` である。寛容モードは `validate-scope` と同様で、経路外の必須プロデューサーは助言扱いにとどまる。`--strict`(recompose モード)は、入力が得られない必須入力を強く拒否する。`--keywords` は、既存のスコープがすでに占有している付与キーワードを強く拒否し、既存側を
  - new: "`aidlc-graph.ts` に `validate-grid` が加わり、任意の EXECUTE/SKIP グリッドを検証する。オプションは `--proposal <path>`、`--strict`、`--project-type <t>`、`--keywords <csv>` である。寛容モードは `validate-scope` と同様で、経路外の必須プロデューサーは助言扱いにとどまる。`--strict`(recompose モード)は、必須入力を作るステージがなくなった状態(starved)の必須入力を強く拒否する。`--keywords` は、既存のスコープがすでに占有し
- `/claims/5/text/en`: change
  - old: "According to the CHANGELOG, a new `recompose --skip <slugs> --add <slugs>` utility subcommand flips the plan suffixes of PENDING stages ahead of the cursor in the live state file under the audit lock. It validates strictly against NEW starvation, rebuilds the derived state fields and audits a `RECO
  - new: "According to the CHANGELOG, a new `recompose --skip <slugs> --add <slugs>` utility subcommand flips the plan suffixes of PENDING stages ahead of the cursor in the live state file under the audit lock. It validates strictly against what the CHANGELOG calls \"NEW starvation\" (read here as a required
- `/claims/5/text/ja`: change
  - old: "CHANGELOG によれば、新しい `recompose --skip <slugs> --add <slugs>` ユーティリティサブコマンドは、監査ロックの下で稼働中の状態ファイルにある、カーソルより先の PENDING ステージのプランサフィックスを切り替える。NEW の入力不足に対して厳格に検証し、派生状態フィールドを再構築し、`RECOMPOSED` イベントを監査に記録する。再構築された Stages-to-Skip 行は、スキップ所属が変わっていないステージの注釈付きエントリを保つため、skip と add の往復でも行はバイト単位で同一になる。拒否される切り替えは制約の項に
  - new: "CHANGELOG によれば、新しい `recompose --skip <slugs> --add <slugs>` ユーティリティサブコマンドは、監査ロックの下で稼働中の状態ファイルにある、カーソルより先の PENDING ステージのプランサフィックスを切り替える。CHANGELOG の言う「NEW starvation」(ここでは、切り替えによって、必須入力を作るステージが新たになくなる状態と読む。CHANGELOG はこの語句を定義していない)がないか厳格に検証し、派生状態フィールドを再構築し、`RECOMPOSED` イベントを監査に記録する。再構築された Stages-to-Sk
- `/claims/6/text/ja`: change
  - old: "ワークフロー実行中に、実行中ワークフローのステージのスキップ、削除、追加に触れる通常のチャット(例: \"can we skip market research?\")は、コンダクターが認識し、同じ承認/編集/却下のゲートと同じ `recompose` 動詞を通る。そのため文字どおりの `compose` は不要である。依頼が具体的なステージを命令形で挙げている場合、コンダクターはコンポーザーを起動せずにゲートを直接提示することがあり、動詞の検証は両方の経路を同じように守る。範囲の広い依頼(例: \"what can we cut?\")は引き続きコンポーザーを起動する。"
  - new: "ワークフロー実行中に、実行中ワークフローのステージのスキップ、削除、追加に触れる通常のチャット(例: \"can we skip market research?\")は、Conductor(コンダクター)が認識し、同じ承認/編集/却下のゲートと同じ `recompose` 動詞を通る。そのため文字どおりの `compose` は不要である。依頼が具体的なステージを命令形で挙げている場合、コンダクターはコンポーザーを起動せずにゲートを直接提示することがあり、動詞の検証は両方の経路を同じように守る。範囲の広い依頼(例: \"what can we cut?\")は引き続きコンポーザーを起動する
- `/claims/7/text/en`: change
  - old: "According to the CHANGELOG, jump, finalize, lookup and `--status` now honour the live plan. Per-stage EXECUTE/SKIP suffix overrides from a recomposed plan win over the static scope grid in jump target validation, the forward-skip and backward-reset loops, phase targeting, the Next Stage projections
  - new: "According to the CHANGELOG, jump, finalize, lookup and `--status` now honor the live plan. Per-stage EXECUTE/SKIP suffix overrides from a recomposed plan win over the static scope grid in jump target validation, the forward-skip and backward-reset loops, phase targeting, the Next Stage projections
- `/claims/8/text/en`: change
  - old: "A new `RECOMPOSED` audit event brings the audit event taxonomy to 69 events. A new `aidlc-composer-agent` (14 agents now) is dispatched by the conductor for compose requests. Its Kiro sandbox is described under security considerations."
  - new: "A new `RECOMPOSED` audit event brings the audit event taxonomy to 69 events. A new `aidlc-composer-agent` (14 agents now) is dispatched by the conductor for compose requests. Its Kiro sandbox is described in the Security section."
- `/claims/8/text/ja`: change
  - old: "新しい `RECOMPOSED` 監査イベントにより、監査イベントの分類は 69 件になった。新しい `aidlc-composer-agent`(エージェントは 14 件になった)は、compose の依頼に対してコンダクターが起動する。その Kiro のサンドボックスについてはセキュリティの項に記載する。"
  - new: "新しい `RECOMPOSED` 監査イベントにより、監査イベントの分類は 69 件になった。新しい `aidlc-composer-agent`(エージェントは 14 件になった)は、compose の依頼に対して Conductor(コンダクター)が起動する。その Kiro のサンドボックスについてはセキュリティの項に記載する。"
- `/claims/9/text/ja`: change
  - old: "Kiro IDE: CHANGELOG によれば、委任されたサブエージェントがツールを得られるようになった。IDE は委任先のツール付与を、Kiro CLI が読む agent-v1 の JSON ではなくエージェントの `.md` フロントマターから解決するため、起動されたエージェント(とくに最初のコンポーザー)はツールなしで動作し、\"terminal tool not available\" と報告していた。kiro-ide のパッケージングは、委任先となる 5 つのエージェントファイル(レビュアーを含む)に `tools: [\"read\", \"write\", \"shell\
  - new: "Kiro IDE: CHANGELOG によれば、委任されたサブエージェントがツールを得られるようになった。IDE は委任先のツール付与を、Kiro CLI が読む agent-v1 の JSON ではなくエージェントの `.md` フロントマターから解決するため、起動されたエージェント(とくに最初のコンポーザー)はツールなしで動作し、\"terminal tool not available\" と報告していた。kiro-ide のパッケージングは、委任先となる 5 つのエージェントファイル(レビュアーを含む)に `tools: [\"read\", \"write\", \"shell\
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/1/text/ja`: change
  - old: "既存のプロジェクトにはアップグレード手順が必要で、`dist/<harness>/` シェルを再コピーする。"
  - new: "既存のプロジェクトにはアップグレード手順が必要で、`dist/<harness>/` のハーネスファイル一式を再コピーする。"
- `/source_metadata/analysis/quick_summary/2/text/en`: change
  - old: "`recompose` reshapes pending stages in the live plan with rejection rules, and jump, finalize and status honour that live plan."
  - new: "`recompose` reshapes pending stages in the live plan with rejection rules, and jump, finalize and status honor that live plan."
- `/source_metadata/analysis/quick_summary/4/action_needed`: change
  - old: "NONE"
  - new: "RECOMMENDED"
- `/source_metadata/analysis/quick_summary/4/text/en`: change
  - old: "A maintainer `compile` still drops composed grid entries, and this cut does NOT declare GA, which moves to 2.3.0."
  - new: "A maintainer `compile` still drops composed grid entries, and this release does NOT declare general availability (GA), which moves to 2.3.0."
- `/source_metadata/analysis/quick_summary/4/text/ja`: change
  - old: "メンテナーの `compile` は合成グリッドのエントリを今も削除し、このカットは GA を宣言しない。GA は 2.3.0 に移る。"
  - new: "メンテナーの `compile` は合成グリッドのエントリを今も削除し、このタグのバージョンは GA(一般提供)を宣言しない。GA は 2.3.0 に移る。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "fc2718d30c84c512f30b5eea491d6c8886cf632c5a51f558ecc85fa637a8d76e"
- `/source_metadata/phase1_1_revision/feat004_fixes/0`: add
  - new: "F4 JA-088"
- `/source_metadata/phase1_1_revision/human_approved`: add
  - new: false
- `/source_metadata/phase1_1_revision/is_new_analysis`: add
  - new: false
- `/source_metadata/phase1_1_revision/kind`: add
  - new: "REMEDIATION_CANDIDATE"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/0`: add
  - new: "claims[].basis_i18n.ja"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/1`: add
  - new: "title"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/2`: add
  - new: "summary"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/3`: add
  - new: "quick_summary"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/4`: add
  - new: "claims[].text"
- `/source_metadata/phase1_1_revision/reanalysis_run`: add
  - new: false
- `/source_metadata/phase1_1_revision/review_round`: add
  - new: "independent-review-round-6"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-L6"
- `/source_metadata/phase1_1_revision/round1_fixes/1`: add
  - new: "JA P-07"
- `/source_metadata/phase1_1_revision/round1_fixes/2`: add
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 EN C11"
- ... 11 more in diff.json
