# aidlc-tag-v2.1.2 (REVIEW_REQUIRED)

Old record hash: `4b084cd7951142f75ced995746b2a961c7bdfaed9b1a81a00afa47f1e3e4629f`
New record hash: `c3ce6420f207398b232b360ae3c095680d85e35d353868556dce4eb1b66671e5`
Old approved review digest: `9040444be67fe9365f2ef45d9797ce6b21c9457570993534f3267279f433ed6a`
New review digest: `c3ce6420f207398b232b360ae3c095680d85e35d353868556dce4eb1b66671e5`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 3 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 5 independent review text fixes (R5 EN C10): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C8, R3 JA S-L4, R3 JA S-M1): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R3-EN-C8, R3-JA-S-L4, R3-JA-S-M1, R5-EN-C10

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 3 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (36 field changes; full list in candidates/aidlc-tag-v2.1.2/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/1/text/ja`: change
  - old: "`next` のたびに、エンジンは成果物がまだディスク上にない次のユニットに対して `run-stage` ディレクティブをひとつ出す。未完了のユニットでは承認ゲートが抑止され、ステージの承認ゲートはすべてのユニットが完成した後に 一度だけ提示される。CHANGELOG はこれを、code-generation スワームが従来行っていた方式と同じと説明している。"
  - new: "`next` のたびに、エンジンは成果物がまだディスク上にない次のユニットに対して `run-stage` ディレクティブを1つ出す。未完了のユニットでは承認ゲートが抑止され、ステージの承認ゲートはすべてのユニットが完成した後に一度だけ提示される。CHANGELOG はこれを、code-generation スワームが従来行っていた方式と同じと説明している。"
- `/claims/11/text/ja`: change
  - old: "対象は、コンパイル済みユニット一覧を持つスコープの Construction における、ユニット別ステージ(functional-design、nfr-requirements、nfr-design、infrastructure-design)である。ユニット一覧を持たないスコープ(refactor、security-patch、infra、bugfix、poc)は変更なしで、ステージは従来どおり 一度だけ実行される。"
  - new: "対象は、コンパイル済みユニット一覧を持つスコープの Construction における、ユニット別ステージ(functional-design、nfr-requirements、nfr-design、infrastructure-design)である。ユニット一覧を持たないスコープ(refactor、security-patch、infra、bugfix、poc)は変更なしで、ステージは従来どおり一度だけ実行される。"
- `/claims/15/basis_i18n/en`: add
  - new: "Reasoned from the new early-approval error and the new optional directive field. The CHANGELOG does not say whether any external automation or parser exists."
- `/claims/15/basis_i18n/ja`: add
  - new: "新しい早期承認エラーと、新しい任意のディレクティブフィールドから推論したものである。外部の自動化やパーサーが存在するかどうかは、CHANGELOG に書かれていない。"
- `/claims/18/text/en`: change
  - old: "The exact error message format and the value format of `directive.unit` cannot be confirmed from the bundle."
  - new: "The exact error message format and the value format of `directive.unit` cannot be confirmed from the CHANGELOG."
- `/claims/18/text/ja`: change
  - old: "エラーメッセージの正確な形式と `directive.unit` の値の形式は、バンドルからは確認できない。"
  - new: "エラーメッセージの正確な形式と `directive.unit` の値の形式は、CHANGELOG からは確認できない。"
- `/claims/5/basis_i18n/en`: add
  - new: "The CHANGELOG lists infrastructure-design among the stages that now iterate over every unit. It does not mention AWS, so the AWS link is an assumption."
- `/claims/5/basis_i18n/ja`: add
  - new: "CHANGELOG は、infrastructure-design を、すべての unit を順に処理するようになったステージの 1 つとして挙げている。AWS には言及していないため、AWS との結び付きは仮定である。"
- `/claims/7/basis_i18n/en`: add
  - new: "Derived from the fix for issue #368, where only the first unit received artifacts."
- `/claims/7/basis_i18n/ja`: add
  - new: "最初の unit だけがアーティファクトを受け取っていた issue #368 の修正から導いたものである。"
- `/claims/8/text/ja`: change
  - old: "更新するには、プロジェクトの `dist/<harness>/` シェルを再コピーして、エンジンとスキルの変更を取り込む。"
  - new: "更新するには、プロジェクトの `dist/<harness>/` のハーネスファイル一式を再コピーして、エンジンとスキルの変更を取り込む。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "4b084cd7951142f75ced995746b2a961c7bdfaed9b1a81a00afa47f1e3e4629f"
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
  - new: "R3 EN C8"
- `/source_metadata/phase1_1_revision/round3_fixes/1`: add
  - new: "R3 JA S-L4"
- `/source_metadata/phase1_1_revision/round3_fixes/2`: add
  - new: "R3 JA S-M1"
- `/source_metadata/phase1_1_revision/round5_fixes/0`: add
  - new: "R5 EN C10"
- `/summary/en`: change
  - old: "v2.1.2 is a tag-only version (no GitHub Release). Per the CHANGELOG, it fixes issue #368: a multi-unit Construction phase now runs every Unit of Work through each per-unit design stage, and the single approval is presented only after every unit is built. Approving early now errors. Re-copying `dist
  - new: "v2.1.2 is a tag-only version (no GitHub Release). According to the CHANGELOG, it fixes issue #368: a multi-unit Construction phase now runs every Unit of Work through each per-unit design stage, and the single approval is presented only after every unit is built. Approving early now errors. Re-copy
- `/title/en`: change
  - old: "AI-DLC v2.1.2: Main technical changes"
  - new: "AI-DLC v2.1.2: Multi-unit Construction runs every unit through design stages"
- `/title/ja`: change
  - old: "AI-DLC v2.1.2: 主な技術的変更"
  - new: "AI-DLC v2.1.2: 複数ユニットの Construction で全ユニットが設計ステージを通る"
