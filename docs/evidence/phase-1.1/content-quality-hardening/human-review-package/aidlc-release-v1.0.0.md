# aidlc-release-v1.0.0 (REVIEW_REQUIRED)

Old record hash: `28279caf6891e2a1f2d88d1ab0f2904d476b386caf7646f4200ec9aeb6183901`
New record hash: `783a791838cbc78f0c4690596924ae4a5be49e212605dd030eea12e855d1ec1e`
Old approved review digest: `66afc6882bf0ef89e861ec3798e14e1fd96a89242ecdbbb6334aa806ac9ea763`
New review digest: `783a791838cbc78f0c4690596924ae4a5be49e212605dd030eea12e855d1ec1e`

Classification: renderer_fix, common_content, language_field_fix, title_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 7 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 7 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1 and round 2 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (34 field changes; full list in candidates/aidlc-release-v1.0.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/13/basis_i18n/en`: add
  - new: "Inferred from the tool names only. The CHANGELOG lines do not describe the behavior of the tools."
- `/claims/13/basis_i18n/ja`: add
  - new: "ツール名のみから推測したものである。CHANGELOG の行はツールの動作を説明していない。"
- `/claims/15/basis_i18n/en`: add
  - new: "A bug-fix entry changes how these stages are reconciled. The CHANGELOG does not describe the exact new behavior, so this check is a precaution and not a documented requirement."
- `/claims/15/basis_i18n/ja`: add
  - new: "バグ修正の項目が、これらのステージの突き合わせ方法を変更している。CHANGELOG は新しい動作の詳細を説明していないため、この確認は文書化された要件ではなく予防措置である。"
- `/claims/16/basis_i18n/en`: add
  - new: "A narrower loading scope could change what a customized setup reads. The CHANGELOG does not say whether any such setup is affected."
- `/claims/16/basis_i18n/ja`: add
  - new: "読み込み範囲が狭くなると、カスタマイズされた環境が読むものが変わる可能性がある。そのような環境が影響を受けるかどうかは CHANGELOG に書かれていない。"
- `/claims/17/basis_i18n/en`: add
  - new: "A display format change can affect text-based consumers. The CHANGELOG does not say whether any consumer exists."
- `/claims/17/basis_i18n/ja`: add
  - new: "表示形式の変更は、テキストベースの利用側に影響しうる。そのような利用側があるかどうかは CHANGELOG に書かれていない。"
- `/claims/19/basis_i18n/en`: add
  - new: "The CHANGELOG lines name the features but do not state who is affected. The audience is read from the feature names."
- `/claims/19/basis_i18n/ja`: add
  - new: "CHANGELOG の行は機能名を挙げているが、誰が影響を受けるかは述べていない。対象読者は機能名から読み取ったものである。"
- `/claims/21/basis_i18n/en`: add
  - new: "The entry names the alpha version. Whether v2 later becomes stable is not stated in the CHANGELOG."
- `/claims/21/basis_i18n/ja`: add
  - new: "この項目はアルファ版に言及している。v2 が後に安定版になるかどうかは CHANGELOG に書かれていない。"
- `/claims/22/basis_i18n/en`: add
  - new: "Both lines describe workflow behavior changes, but the CHANGELOG does not state the effect on existing users."
- `/claims/22/basis_i18n/ja`: add
  - new: "どちらの行もワークフローの動作変更を説明しているが、既存ユーザーへの影響は CHANGELOG に書かれていない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "28279caf6891e2a1f2d88d1ab0f2904d476b386caf7646f4200ec9aeb6183901"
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
  - new: "EN O-L1 title"
- `/title/en`: change
  - old: "AI-DLC v1.0.0: Main technical changes"
  - new: "AI-DLC v1.0.0: AIDLC v2 alpha, Codex OpenAI support, new tools"
- `/title/ja`: change
  - old: "AI-DLC v1.0.0: 主な技術的変更"
  - new: "AI-DLC v1.0.0: AIDLC v2 alpha、Codex OpenAI 対応、新しいツール"
