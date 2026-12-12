# aidlc-release-v2.8.2 (REVIEW_REQUIRED)

Old record hash: `4c4f5ddb78b38946d42bf791154971b33a021ad4d596ea1647b4ddde511891fa`
New record hash: `ffb879f884f8aada8bda2b26ee9dcbe7695a33310b235178c090268a0dd7351b`
Old approved review digest: `15de75c713d1fb958f07672419deb3e4e6be027a5357d5fd2070fe343172799f`
New review digest: `ffb879f884f8aada8bda2b26ee9dcbe7695a33310b235178c090268a0dd7351b`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 3 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 EN S-10, R4 EN S-14, R4 EN S-3): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C8, R3 JA S-M2): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R3-EN-C8, R3-JA-S-M2, R4-EN-S-10, R4-EN-S-14, R4-EN-S-3

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 3 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (44 field changes; full list in candidates/aidlc-release-v2.8.2/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/1/text/ja`: change
  - old: "CHANGELOG によると、`aidlc-state.ts unit start|pause|resume` は、エンジンがそのステージをウェーブとして扱う間は実行を拒否する。状態と監査記録は変更されず、拒否時には `unit complete --wave` の使用が案内される。"
  - new: "CHANGELOG によると、`aidlc-state.ts unit start|pause|resume` は、エンジンがそのステージをウェーブ(複数の Unit をまとめて扱う単位。CHANGELOG は定義していない)として扱う間は実行を拒否する。状態と監査記録は変更されず、拒否時には `unit complete --wave` の使用が案内される。"
- `/claims/10/text/en`: change
  - old: "On a stage routed as a wave, `unit start|pause|resume` is refused without changing state or audit, and the message directs callers to `unit complete --wave`; a procedure that calls these commands on such a stage needs to use `unit complete --wave` instead."
  - new: "On a stage routed as a wave, `unit start|pause|resume` is refused without changing state or audit, and the message directs callers to `unit complete --wave`."
- `/claims/10/text/ja`: change
  - old: "ウェーブとして扱われるステージでは、`unit start|pause|resume` は状態も監査も変えずに拒否され、メッセージは `unit complete --wave` を案内する。そのようなステージでこれらを呼ぶ手順は、`unit complete --wave` を使う必要がある。"
  - new: "ウェーブとして扱われるステージでは、`unit start|pause|resume` は状態も監査も変えずに拒否され、メッセージは `unit complete --wave` を案内する。"
- `/claims/12/basis`: change
  - old: "Line 6 says a receipt may need one fresh confirmation after upgrading. Reading that as a single step to expect is our interpretation."
  - new: "Line 6 says a receipt may need one fresh confirmation after upgrading. Reading that as a single step to expect is the interpretation of this analysis."
- `/claims/12/basis_i18n/en`: add
  - new: "Line 6 says a receipt may need one fresh confirmation after upgrading. Reading that as a single step to expect is the interpretation of this analysis."
- `/claims/12/basis_i18n/ja`: add
  - new: "CHANGELOG の 6 行目は、アップグレード後に receipt が新たに 1 回の確認を必要とする場合があると述べている。これを期待すべき 1 つの手順として読むのは、この分析の解釈である。"
- `/claims/13/basis`: change
  - old: "Line 10 states that the version command reports 2.8.2. Using it as a post-upgrade check is our suggestion, not a step in the CHANGELOG."
  - new: "Line 10 states that the version command reports 2.8.2. Using it as a post-upgrade check is the suggestion of this analysis, not a step in the CHANGELOG."
- `/claims/13/basis_i18n/en`: add
  - new: "Line 10 states that the version command reports 2.8.2. Using it as a post-upgrade check is the suggestion of this analysis, not a step in the CHANGELOG."
- `/claims/13/basis_i18n/ja`: add
  - new: "CHANGELOG の 10 行目は、version コマンドが 2.8.2 を報告すると述べている。これをアップグレード後の確認に使うのはこの分析の提案であり、CHANGELOG の手順ではない。"
- `/claims/21/text/en`: change
  - old: "Apart from the possible one-time summary re-confirmation, the CHANGELOG states that no other migration is required."
  - new: "Apart from the possible one-time summary re-confirmation (only for a receipt recorded before the fix over a body that already contained the newly excluded divider), the CHANGELOG states that no other migration is required."
- `/claims/21/text/ja`: change
  - old: "一度限りのサマリー再確認が必要になる可能性を除き、他の移行作業は不要と CHANGELOG に記載されている。"
  - new: "一度限りのサマリー再確認が必要になる可能性(修正前に、すでに新たに除外対象となった区切り線を含む本文に対して記録されたサマリーレシートに限る)を除き、他の移行作業は不要と CHANGELOG に記載されている。"
- `/claims/8/basis_i18n/en`: add
  - new: "The CHANGELOG names no use case. This is a reading of the divider entry (line 11) and the unit refusal entry (line 14)."
- `/claims/8/basis_i18n/ja`: add
  - new: "CHANGELOG はユースケースを挙げていない。これは、divider の項目(CHANGELOG の 11 行目)と unit refusal の項目(CHANGELOG の 14 行目)の解釈である。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/en`: change
  - old: "On a stage routed as a wave, unit start, pause and resume are refused without changing state or audit, and the refusal points to `unit complete --wave`. Check any automation that calls these commands on such stages."
  - new: "On a stage routed as a wave, unit start, pause and resume are refused without changing state or audit, and the refusal points to `unit complete --wave`. Automation that calls these commands on such stages gets this refusal."
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "ステージがウェーブとして扱われる間は、unit start、pause、resume は状態も監査も変えずに拒否され、`unit complete --wave` が案内される。そのようなステージでこれらを呼ぶ自動化を確認する。"
  - new: "ステージがウェーブとして扱われる間は、unit start、pause、resume は状態も監査も変えずに拒否され、`unit complete --wave` が案内される。そのようなステージでこれらを呼ぶ自動化は、この拒否を受ける。"
- `/source_metadata/analysis/quick_summary/2/text/en`: change
  - old: "A receipt recorded before the fix may need one fresh confirmation after upgrading. No other migration is stated."
  - new: "A summary receipt recorded before the fix, over a body that already contained the newly excluded divider, may need one fresh confirmation after upgrading. No other migration is stated."
- `/source_metadata/analysis/quick_summary/2/text/ja`: change
  - old: "修正前に記録されたレシートは、アップグレード後に再確認が一度必要になる場合がある。他の移行は記載されていない。"
  - new: "修正前に、すでに新たに除外対象となった区切り線を含む本文に対して記録されたサマリーレシートは、アップグレード後に再確認が一度必要になる場合がある。他の移行は記載されていない。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "4c4f5ddb78b38946d42bf791154971b33a021ad4d596ea1647b4ddde511891fa"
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
  - new: "R3 JA S-M2"
- `/source_metadata/phase1_1_revision/round4_fixes/0`: add
  - new: "R4 EN S-10"
- `/source_metadata/phase1_1_revision/round4_fixes/1`: add
  - new: "R4 EN S-14"
- `/source_metadata/phase1_1_revision/round4_fixes/2`: add
  - new: "R4 EN S-3"
- `/summary/en`: change
  - old: "AI-DLC 2.8.2 is a fix release. According to the CHANGELOG, an Assumption Confirmation section appended behind a divider no longer makes a confirmed summary stale, review-findings rows with the wrong cell count get better diagnostics, and unit start, pause and resume are refused while a stage is rou
  - new: "AI-DLC 2.8.2 is a fix release. According to the CHANGELOG, an Assumption Confirmation section appended behind a divider no longer makes a confirmed summary stale, review-findings rows with the wrong cell count get better diagnostics, and unit start, pause and resume are refused while a stage is rou
- `/summary/ja`: change
  - old: "AI-DLC 2.8.2 は不具合修正リリースである。CHANGELOG によると、区切り線の後に Assumption Confirmation を追記しても確認済みサマリーが失効しなくなり、セル数が合わない review-findings の行の診断が改善され、ステージがウェーブとして扱われる間は unit start、pause、resume が拒否される。アップグレード後にサマリーの再確認が一度必要になる場合があり、他の移行は記載されていない。"
  - new: "AI-DLC 2.8.2 は不具合修正リリースである。CHANGELOG によると、区切り線の後に Assumption Confirmation を追記しても確認済みサマリーが失効しなくなり、セル数が合わない review-findings の行の診断が改善され、ステージがウェーブとして扱われる間は unit start、pause、resume が拒否される。アップグレード後にサマリーの再確認が一度必要になる場合があるのは、修正前に、すでに新たに除外対象となった区切り線を含む本文に対して記録されたサマリーレシートに限られ、他の移行は記載されていない。"
- `/title/en`: change
  - old: "AI-DLC v2.8.2: Main technical changes"
  - new: "AI-DLC v2.8.2: Summary, review-findings and unit-command fixes"
- `/title/ja`: change
  - old: "AI-DLC v2.8.2: 主な技術的変更"
  - new: "AI-DLC v2.8.2: 要約、レビュー所見、ユニットコマンドの修正"
