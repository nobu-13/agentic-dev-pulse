# aidlc-tag-v2.1.4 (REVIEW_REQUIRED)

Old record hash: `be08c23b245d0ade1a044ee8bc7ebc4a2ecfd0cc66309ec7c1f246d4f7b4d4be`
New record hash: `dcf190c5bc9df17e135943d35be8fe6e926653ae85f9e62b8f5f0bb25c17b086`
Old approved review digest: `64f04aa980360164479901bb29a2aa2b6762b0d03dcbdaf0a1fde5c05831ed18`
New review digest: `dcf190c5bc9df17e135943d35be8fe6e926653ae85f9e62b8f5f0bb25c17b086`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 4 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 6 independent review text fixes (R6 PAR C-5): literal sentence replacements and one regex (casing of a product name after a prefix), advice of the analysis relabelled from FACT to INFERENCE with a basis (v2.11.5), added key points (v2.11.3 approval spoofing fix, v2.11.5 inferred advice) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 JA C7): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 JA S-M1): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R3-JA-S-M1, R4-JA-C7, R6-PAR-C-5

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 4 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (43 field changes; full list in candidates/aidlc-tag-v2.1.4/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/12/text/en`: change
  - old: "Step 4: use `AIDLC_SKIP_ARTIFACT_GUARD=1` only for synthetic CI runs that drive transitions against bare fixtures. It skips the artifact guard; it does not approve gates."
  - new: "Step 4: use `AIDLC_SKIP_ARTIFACT_GUARD=1` only for synthetic CI runs that drive transitions against bare fixtures (minimal test data). It skips the artifact guard; it does not approve gates."
- `/claims/12/text/ja`: change
  - old: "手順 4: `AIDLC_SKIP_ARTIFACT_GUARD=1` は、空のフィクスチャに対して遷移を駆動する模擬 CI 実行にだけ使います。成果物ガードを省略するもので、ゲートは承認しません。"
  - new: "手順 4: `AIDLC_SKIP_ARTIFACT_GUARD=1` は、空のテスト用データ(fixture)に対して遷移を駆動する模擬 CI 実行にだけ使います。成果物ガードを省略するもので、ゲートは承認しません。"
- `/claims/13/basis_i18n/en`: add
  - new: "This check follows from the stated removal of the event and field. The CHANGELOG does not itself tell users to do it."
- `/claims/13/basis_i18n/ja`: add
  - new: "この確認は、イベントとフィールドが削除されたという記述から導かれる。CHANGELOG 自体は、ユーザーにこれを行うよう指示していない。"
- `/claims/15/text/en`: change
  - old: "The artifact guard is existing behavior (since 2.1.3) and remains enforced in this version. Only `AIDLC_SKIP_ARTIFACT_GUARD=1` can bypass it, and the CHANGELOG names it for synthetic CI runs that drive transitions against bare fixtures."
  - new: "The artifact guard is existing behavior (since 2.1.3) and remains enforced in this version. Only `AIDLC_SKIP_ARTIFACT_GUARD=1` can bypass it, and the CHANGELOG names it for synthetic CI runs that drive transitions against bare fixtures (minimal test data)."
- `/claims/15/text/ja`: change
  - old: "成果物ガードは 2.1.3 で導入された既存の仕組み(2.1.3 以降)で、このバージョンでも有効です。回避に使えるのは `AIDLC_SKIP_ARTIFACT_GUARD=1` だけで、変更記録はこれを、空のフィクスチャに対して遷移を駆動する模擬 CI 実行向けとして挙げています。"
  - new: "成果物ガードは 2.1.3 で導入された既存の仕組み(2.1.3 以降)で、このバージョンでも有効です。回避に使えるのは `AIDLC_SKIP_ARTIFACT_GUARD=1` だけで、変更記録はこれを、空のテスト用データ(fixture)に対して遷移を駆動する模擬 CI 実行向けとして挙げています。"
- `/claims/18/basis_i18n/en`: add
  - new: "The CHANGELOG states the removal of the event and fields. It does not say whether any consumer depends on them, so this is a consideration and not a stated fact."
- `/claims/18/basis_i18n/ja`: add
  - new: "CHANGELOG は、イベントとフィールドの削除を述べている。それらに依存する利用側があるかどうかは書かれていないため、これは検討事項であり、記載された事実ではない。"
- `/claims/6/basis`: change
  - old: "The CHANGELOG tells CI and script users of --test-run to drive gates normally and names AIDLC_SKIP_ARTIFACT_GUARD=1 as the sole remaining artifact guard bypass, for synthetic CI runs against bare fixtures. It mentions no AWS service, so the link to AWS pipelines is an assumption."
  - new: "The CHANGELOG tells CI and script users of --test-run to drive gates normally and names AIDLC_SKIP_ARTIFACT_GUARD=1 as the sole remaining artifact guard bypass, for synthetic CI runs against bare fixtures (minimal test data). It mentions no AWS service, so the link to AWS pipelines is an assumption
- `/claims/6/basis_i18n/en`: add
  - new: "The CHANGELOG tells CI and script users of --test-run to drive gates normally and names AIDLC_SKIP_ARTIFACT_GUARD=1 as the sole remaining artifact guard bypass, for synthetic CI runs against bare fixtures (minimal test data). It mentions no AWS service, so the link to AWS pipelines is an assumption
- `/claims/6/basis_i18n/ja`: add
  - new: "CHANGELOG は、--test-run を使う CI とスクリプトのユーザーに、ゲートを通常どおり動かすよう伝え、AIDLC_SKIP_ARTIFACT_GUARD=1 を、素の fixture(最小限のテストデータ)に対する合成 CI 実行のための、残された唯一のアーティファクトガード回避手段として挙げている。AWS サービスには言及していないため、AWS パイプラインとの結び付きは仮定である。"
- `/claims/6/text/en`: change
  - old: "If AI-DLC runs unattended from a CI pipeline, including one used for AWS development, a pipeline that relied on `--test-run` to auto-approve gates must now drive the gates normally; the CHANGELOG names the SDK driver and the TUI driver for this. `AIDLC_SKIP_ARTIFACT_GUARD=1` is not a substitute for
  - new: "If AI-DLC runs unattended from a CI pipeline, including one used for AWS development, a pipeline that relied on `--test-run` to auto-approve gates must now drive the gates normally; the CHANGELOG names the SDK driver and the TUI driver for this. `AIDLC_SKIP_ARTIFACT_GUARD=1` is not a substitute for
- `/claims/6/text/ja`: change
  - old: "AWS 上の開発を含め、AI-DLC を CI パイプラインから非対話で実行している場合、ゲートの自動承認を `--test-run` に頼っていたパイプラインは、これからゲートを通常どおり駆動する必要があります。変更記録はそのために SDK ドライバーと TUI ドライバーを挙げています。`AIDLC_SKIP_ARTIFACT_GUARD=1` は承認の代わりにはなりません。これは成果物ガードの唯一残る回避手段で、変更記録は、空のフィクスチャに対して遷移を駆動する模擬 CI 実行向けとしてだけ挙げています。ゲートを承認するものではありません。変更記録は AWS のサービスに言及していませ
  - new: "AWS 上の開発を含め、AI-DLC を CI パイプラインから非対話で実行している場合、ゲートの自動承認を `--test-run` に頼っていたパイプラインは、これからゲートを通常どおり駆動する必要があります。変更記録はそのために SDK ドライバーと TUI ドライバーを挙げています。`AIDLC_SKIP_ARTIFACT_GUARD=1` は承認の代わりにはなりません。これは成果物ガードの唯一残る回避手段で、変更記録は、空のテスト用データ(fixture)に対して遷移を駆動する模擬 CI 実行向けとしてだけ挙げています。ゲートを承認するものではありません。変更記録は AWS のサー
- `/claims/8/basis_i18n/en`: add
  - new: "Derived from the stated removal of the auto-approve bypass and the statement that the SDK and TUI drivers answer gates normally. The CHANGELOG lists no use cases."
- `/claims/8/basis_i18n/ja`: add
  - new: "auto-approve 回避の削除と、SDK および TUI ドライバーがゲートに通常どおり回答するという記述から導いたものである。CHANGELOG はユースケースを挙げていない。"
- `/claims/9/text/ja`: change
  - old: "手順 1: プロジェクトの `dist/<harness>/` シェルを再コピーします。"
  - new: "手順 1: プロジェクトの `dist/<harness>/` のハーネスファイル一式を再コピーします。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/1/text/en`: change
  - old: "Upgrade steps: re-copy `dist/<harness>/`, remove the flags from automation, drive gates normally, and use `AIDLC_SKIP_ARTIFACT_GUARD=1` only for synthetic CI runs that drive transitions against bare fixtures (it skips the artifact guard and does not approve gates)."
  - new: "Upgrade steps: re-copy `dist/<harness>/`, remove the flags from automation, drive gates normally, and use `AIDLC_SKIP_ARTIFACT_GUARD=1` only for synthetic CI runs that drive transitions against bare fixtures (minimal test data; it skips the artifact guard and does not approve gates)."
- `/source_metadata/analysis/quick_summary/1/text/ja`: change
  - old: "更新手順は、`dist/<harness>/` の再コピー、自動化からのフラグ削除、ゲートの通常駆動です。`AIDLC_SKIP_ARTIFACT_GUARD=1` は、空のフィクスチャに対して遷移を駆動する模擬 CI 実行にだけ使います(成果物ガードを省略するもので、ゲートは承認しません)。"
  - new: "更新手順は、`dist/<harness>/` の再コピー、自動化からのフラグ削除、ゲートの通常駆動です。`AIDLC_SKIP_ARTIFACT_GUARD=1` は、空のテスト用データ(fixture)に対して遷移を駆動する模擬 CI 実行にだけ使います(成果物ガードを省略するもので、ゲートは承認しません)。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "be08c23b245d0ade1a044ee8bc7ebc4a2ecfd0cc66309ec7c1f246d4f7b4d4be"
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
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 JA S-M1"
- `/source_metadata/phase1_1_revision/round4_fixes/0`: add
  - new: "R4 JA C7"
- `/source_metadata/phase1_1_revision/round6_fixes/0`: add
  - new: "R6 PAR C-5"
- `/summary/en`: change
  - old: "v2.1.4 (tag only) removes the `--test-run` flag and Test Run Mode entirely, as a breaking change. Gates, structured questions and the learnings ritual now always run. CI or scripts that use `--test-run` or `enable-test-run` must drop them and drive gates normally. The only remaining way around the
  - new: "v2.1.4 (tag only) removes the `--test-run` flag and Test Run Mode entirely, as a breaking change. Gates, structured questions and the learnings ritual now always run. CI or scripts that use `--test-run` or `enable-test-run` must drop them and drive gates normally. The only remaining way around the
- `/summary/ja`: change
  - old: "v2.1.4(タグのみ)は破壊的変更として `--test-run` フラグとテスト実行モードを完全に削除します。ゲート、構造化質問、学習の手順は常に実行されます。CI やスクリプトで `--test-run` や `enable-test-run` を使っている場合は、それらを取り除き、ゲートを通常どおり駆動する必要があります。成果物ガードの回避手段は `AIDLC_SKIP_ARTIFACT_GUARD=1` のみになります。変更記録はこれを、空のフィクスチャに対して遷移を駆動する模擬 CI 実行向けとしてだけ挙げており、ゲートを承認するものではなく、通常の CI 実行で使うものでもあり
  - new: "v2.1.4(タグのみ)は破壊的変更として `--test-run` フラグとテスト実行モードを完全に削除します。ゲート、構造化質問、学習の手順は常に実行されます。CI やスクリプトで `--test-run` や `enable-test-run` を使っている場合は、それらを取り除き、ゲートを通常どおり駆動する必要があります。成果物ガードの回避手段は `AIDLC_SKIP_ARTIFACT_GUARD=1` のみになります。変更記録はこれを、空のテスト用データ(fixture)に対して遷移を駆動する模擬 CI 実行向けとしてだけ挙げており、ゲートを承認するものではなく、通常の CI 実
- `/title/en`: change
  - old: "AI-DLC v2.1.4: Main technical changes"
  - new: "AI-DLC v2.1.4: --test-run and Test Run Mode removed"
- `/title/ja`: change
  - old: "AI-DLC v2.1.4: 主な技術的変更"
  - new: "AI-DLC v2.1.4: --test-run とテスト実行モードを削除"
