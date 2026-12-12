# aidlc-release-v2.8.1 (REVIEW_REQUIRED)

Old record hash: `c7fab8211c3753c12c9dbbf621298ffe03a7d213d4c1e36eabc26b8eabbf7edc`
New record hash: `e6b46a37f0311c58a38a2f914249807e9b747ecc7a8678d1ad027f7d6dc24186`
Old approved review digest: `879b8f11ec71364c6804bf4e8287ca870f08cabc6da7ef4556c4829bf3f03a50`
New review digest: `e6b46a37f0311c58a38a2f914249807e9b747ecc7a8678d1ad027f7d6dc24186`

Classification: renderer_fix, common_content, language_field_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 3 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 3 machine-drafted Japanese basis translation(s) (not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (18 field changes; full list in candidates/aidlc-release-v2.8.1/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/21/basis_i18n/en`: add
  - new: "The CHANGELOG says every native Copilot and Cursor hook was dead and lists guard among the delegated Copilot hooks. It does not say what happened to individual tool calls, so what was or was not checked in that period is an inference."
- `/claims/21/basis_i18n/ja`: add
  - new: "CHANGELOG は、ネイティブの Copilot と Cursor のフックがすべて動作しておらず、委任された Copilot フックに guard が含まれると述べている。個々のツール呼び出しがどうなったかは書かれていないため、その期間に何が確認され何が確認されなかったかは推論である。"
- `/claims/7/basis_i18n/en`: add
  - new: "The CHANGELOG describes the umask-dependent exit 4 failure of aidlc update and its fix. It does not mention AWS or any pipeline. That a team runs aidlc update from AWS-related automation is an assumption made here."
- `/claims/7/basis_i18n/ja`: add
  - new: "CHANGELOG は、umask に依存する aidlc update の exit 4 失敗とその修正を説明している。AWS やパイプラインには言及していない。チームが AWS 関連の自動化から aidlc update を実行しているというのは、ここでの仮定である。"
- `/claims/9/basis_i18n/en`: add
  - new: "The CHANGELOG says the native Copilot and Cursor hooks were dead in 2.8.0 and now run, and it names the delegated Copilot hooks. That these hooks provide the controls a team relies on is inferred from the hook names."
- `/claims/9/basis_i18n/ja`: add
  - new: "CHANGELOG は、2.8.0 ではネイティブの Copilot と Cursor のフックが動作しておらず、現在は動作すると述べ、委任された Copilot フックを挙げている。これらのフックがチームの頼るコントロールを提供しているというのは、フック名からの推論である。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "c7fab8211c3753c12c9dbbf621298ffe03a7d213d4c1e36eabc26b8eabbf7edc"
- `/source_metadata/phase1_1_revision/human_approved`: add
  - new: false
- `/source_metadata/phase1_1_revision/is_new_analysis`: add
  - new: false
- `/source_metadata/phase1_1_revision/kind`: add
  - new: "REMEDIATION_CANDIDATE"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/0`: add
  - new: "claims[].basis_i18n.ja"
- `/source_metadata/phase1_1_revision/reanalysis_run`: add
  - new: false
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
