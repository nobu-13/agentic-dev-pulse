# aidlc-tag-v2.1.4 (REVIEW_REQUIRED)

Old record hash: `be08c23b245d0ade1a044ee8bc7ebc4a2ecfd0cc66309ec7c1f246d4f7b4d4be`
New record hash: `1ceaa97b58b94b7b362e6c21a93f00fa36184d1d69ebc8dbea159e374679e2e6`
Old approved review digest: `64f04aa980360164479901bb29a2aa2b6762b0d03dcbdaf0a1fde5c05831ed18`
New review digest: `1ceaa97b58b94b7b362e6c21a93f00fa36184d1d69ebc8dbea159e374679e2e6`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 4 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 JA S-M1): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R3-JA-S-M1

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 4 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2 and 3 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (30 field changes; full list in candidates/aidlc-tag-v2.1.4/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/13/basis_i18n/en`: add
  - new: "This check follows from the stated removal of the event and field. The CHANGELOG does not itself tell users to do it."
- `/claims/13/basis_i18n/ja`: add
  - new: "この確認は、イベントとフィールドが削除されたという記述から導かれる。CHANGELOG 自体は、ユーザーにこれを行うよう指示していない。"
- `/claims/18/basis_i18n/en`: add
  - new: "The CHANGELOG states the removal of the event and fields. It does not say whether any consumer depends on them, so this is a consideration and not a stated fact."
- `/claims/18/basis_i18n/ja`: add
  - new: "CHANGELOG は、イベントとフィールドの削除を述べている。それらに依存する利用側があるかどうかは書かれていないため、これは検討事項であり、記載された事実ではない。"
- `/claims/6/basis_i18n/en`: add
  - new: "The CHANGELOG tells CI and script users of --test-run to drive gates normally and names AIDLC_SKIP_ARTIFACT_GUARD=1 as the sole remaining artifact guard bypass, for synthetic CI runs against bare fixtures. It mentions no AWS service, so the link to AWS pipelines is an assumption."
- `/claims/6/basis_i18n/ja`: add
  - new: "CHANGELOG は、--test-run を使う CI とスクリプトのユーザーに、ゲートを通常どおり動かすよう伝え、AIDLC_SKIP_ARTIFACT_GUARD=1 を、素の fixture に対する合成 CI 実行のための、残された唯一のアーティファクトガード回避手段として挙げている。AWS サービスには言及していないため、AWS パイプラインとの結び付きは仮定である。"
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
  - new: "independent-review-round-3"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 JA S-M1"
- `/title/en`: change
  - old: "AI-DLC v2.1.4: Main technical changes"
  - new: "AI-DLC v2.1.4: --test-run and Test Run Mode removed"
- `/title/ja`: change
  - old: "AI-DLC v2.1.4: 主な技術的変更"
  - new: "AI-DLC v2.1.4: --test-run とテスト実行モードを削除"
