# aidlc-tag-v2.1.6 (REVIEW_REQUIRED)

Old record hash: `fc1eab7a7fe073043bce0ba6bb6f9635e29b16bba6d370bb0ec6f279e6e89cb6`
New record hash: `d21ebfd5618f125390549e9220c9182e573436dca9257a64d91636afc29f5b5d`
Old approved review digest: `d76965700736b272b9179ae03a96ae7b7db393e2ba046539464b98cc24dfc303`
New review digest: `d21ebfd5618f125390549e9220c9182e573436dca9257a64d91636afc29f5b5d`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 4 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-M5, JA P-07): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 EN 22, R2 JA O-L3): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-M5, R1-JA-P-07, R2-EN-22, R2-JA-O-L3

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 4 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1 and round 2 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (45 field changes; full list in candidates/aidlc-tag-v2.1.6/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/10/text/en`: change
  - old: "Step 3: only for synthetic CI that drives approve/answer against bare fixtures with no human turn, set AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1. It disables the approve/answer gate and the Kiro preToolUse floors, so do not set it where a person should approve."
  - new: "Step 3: only for synthetic CI that drives approve/answer against bare fixtures with no human turn, set AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1. It disables the approve/answer gate and the Kiro preToolUse enforcement, so do not set it where a person should approve."
- `/claims/11/basis_i18n/en`: add
  - new: "The CHANGELOG states that refusals exit non-zero and leave state untouched. That a given automation script should check for this is our reasoning and is not stated by the source."
- `/claims/11/basis_i18n/ja`: add
  - new: "CHANGELOG は、拒否は 0 以外の終了コードで終了し、状態に手を加えないと述べている。特定の自動化スクリプトがこれを確認すべきというのはこの分析の推論であり、ソースには書かれていない。"
- `/claims/12/text/en`: change
  - old: "The gate is enforced only once a HUMAN_TURN has been recorded. While the ledger is empty it fails open, so existing flows are unaffected until then."
  - new: "The check applies only after the first HUMAN_TURN is recorded. While the ledger is empty, nothing is refused (the check fails open), so existing flows are unaffected until then."
- `/claims/12/text/ja`: change
  - old: "ゲートは HUMAN_TURN が一度記録された後にのみ強制される。台帳が空の間はフェイルオープンになるため、それまで既存のフローは影響を受けない。"
  - new: "この確認は、最初の HUMAN_TURN が記録された後にだけ適用される。台帳が空の間は何も拒否されない(フェイルオープン)ため、それまで既存のフローは影響を受けない。"
- `/claims/15/text/en`: change
  - old: "The CHANGELOG describes the bypass as disabling the approve/answer gate and the Kiro preToolUse floors alike, so no human-presence check happens where it is set."
  - new: "The CHANGELOG describes the bypass as disabling the approve/answer gate and the Kiro preToolUse enforcement alike, so no human-presence check happens where it is set."
- `/claims/15/text/ja`: change
  - old: "CHANGELOG は、回避用環境変数が approve/answer ゲートと Kiro の preToolUse 下限の両方を無効にすると説明しており、設定した環境では人間の在席確認は行われない。"
  - new: "CHANGELOG は、回避用環境変数が approve/answer ゲートと Kiro の preToolUse による強制の両方を無効にすると説明しており、設定した環境では人間の在席確認は行われない。"
- `/claims/21/basis_i18n/en`: add
  - new: "Each path is stated in the CHANGELOG as skipping the gate. Calling them deliberate and the advice about interactive environments are our judgment and are not stated by the source."
- `/claims/21/basis_i18n/ja`: add
  - new: "それぞれの経路は、CHANGELOG でゲートを省略するものとして述べられている。それらを意図的と呼ぶことや、対話的な環境についての助言はこの分析の判断であり、ソースには書かれていない。"
- `/claims/23/text/en`: change
  - old: "It is not known whether HUMAN_TURN is recorded on harnesses other than those named in the CHANGELOG (Claude, Kiro IDE, Codex, Kiro CLI), or whether any other harness has an enforcement equivalent to the preToolUse floor."
  - new: "It is not known whether HUMAN_TURN is recorded on harnesses other than those named in the CHANGELOG (Claude, Kiro IDE, Codex, Kiro CLI), or whether any other harness has an enforcement equivalent to the preToolUse enforcement."
- `/claims/23/text/ja`: change
  - old: "CHANGELOG に挙げられたハーネス(Claude、Kiro IDE、Codex、Kiro CLI)以外で HUMAN_TURN が記録されるか、また preToolUse 下限に相当する強制が他のハーネスにあるかは不明である。"
  - new: "CHANGELOG に挙げられたハーネス(Claude、Kiro IDE、Codex、Kiro CLI)以外で HUMAN_TURN が記録されるか、また preToolUse による強制に相当する仕組みが他のハーネスにあるかは不明である。"
- `/claims/4/text/en`: change
  - old: "New bypass AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1 is for synthetic CI runs that drive transitions against bare fixtures with no human turn. It disables the approve/answer gate and the Kiro preToolUse floors alike. It mirrors the existing AIDLC_SKIP_ARTIFACT_GUARD=1."
  - new: "New bypass AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1 is for synthetic CI runs that drive transitions against bare fixtures with no human turn. It disables the approve/answer gate and the Kiro preToolUse enforcement alike. It mirrors the existing AIDLC_SKIP_ARTIFACT_GUARD=1."
- `/claims/6/basis_i18n/en`: add
  - new: "The CHANGELOG lines describe the gate, the Kiro hooks and the CI bypass without naming an AWS service. The link to AWS development is an assumption about how AI-DLC is used."
- `/claims/6/basis_i18n/ja`: add
  - new: "CHANGELOG の行は、ゲート、Kiro フック、CI 回避を説明しており、AWS サービスは挙げていない。AWS 開発との結び付きは、AI-DLC がどう使われるかについての仮定である。"
- `/claims/6/contextual/applicability_conditions/0/en`: change
  - old: "Enforced only once a HUMAN_TURN has been recorded; it fails open while the ledger is empty."
  - new: "The check applies only after the first HUMAN_TURN is recorded. While the ledger is empty, nothing is refused (the check fails open)."
- `/claims/6/contextual/applicability_conditions/0/ja`: change
  - old: "HUMAN_TURN が一度記録された後のみ強制され、台帳が空の間はフェイルオープンである。"
  - new: "最初の HUMAN_TURN が記録された後にだけ適用される。台帳が空の間は何も拒否されない(フェイルオープン)。"
- `/claims/7/basis_i18n/en`: add
  - new: "Follows from the stated motivation (a fabricated approval in an un-ended turn) and the new gate rule. The pre-deployment checkpoint is an illustration and is not stated by the source."
- `/claims/7/basis_i18n/ja`: add
  - new: "述べられている動機(終了していないターンでの偽造された承認)と、新しいゲートのルールから導かれる。デプロイ前チェックポイントは例示であり、ソースには書かれていない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/en`: change
  - old: "approve and answer are refused unless a HUMAN_TURN was recorded since the last gate resolution (non-zero exit, state untouched)."
  - new: "approve and answer are refused unless a person's turn (a HUMAN_TURN entry in the audit ledger) was recorded since the last gate resolution (non-zero exit, state untouched). Autonomous Construction and an empty ledger are exempt, so the check does not apply there."
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "直近のゲート解決以降に HUMAN_TURN が記録されていないと、approve と answer は拒否される(非ゼロ終了、状態は変更されない)。"
  - new: "直近のゲート解決以降に、人間の操作(監査台帳の HUMAN_TURN)が記録されていないと、approve と answer は拒否される(非ゼロ終了、状態は変更されない)。自律的な Construction と空の台帳は対象外であり、その場合はこの確認が働かない。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "fc1eab7a7fe073043bce0ba6bb6f9635e29b16bba6d370bb0ec6f279e6e89cb6"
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
  - new: "independent-review-round-2"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-M5"
- `/source_metadata/phase1_1_revision/round1_fixes/1`: add
  - new: "JA P-07"
- `/source_metadata/phase1_1_revision/round1_fixes/2`: add
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round2_fixes/0`: add
  - new: "R2 EN 22"
- `/source_metadata/phase1_1_revision/round2_fixes/1`: add
  - new: "R2 JA O-L3"
- `/summary/en`: change
  - old: "v2.1.6 (tag only, no GitHub Release) makes the approval and interview-answer checkpoints depend on a recorded human turn. Per the CHANGELOG, approve and answer are refused unless a HUMAN_TURN is in the audit ledger since the last gate resolution. Kiro CLI and Kiro IDE also get a preToolUse hook. Au
  - new: "v2.1.6 (tag only, no GitHub Release) makes the approval and interview-answer checkpoints depend on a recorded human turn. Per the CHANGELOG, approve and answer are refused unless a HUMAN_TURN is in the audit ledger since the last gate resolution. Kiro CLI and Kiro IDE also get a preToolUse hook. Au
- `/title/en`: change
  - old: "AI-DLC v2.1.6: Main technical changes"
  - new: "AI-DLC v2.1.6: Approve and answer need a recorded human turn"
- `/title/ja`: change
  - old: "AI-DLC v2.1.6: 主な技術的変更"
  - new: "AI-DLC v2.1.6: approve と answer に記録された人間の操作が必要"
