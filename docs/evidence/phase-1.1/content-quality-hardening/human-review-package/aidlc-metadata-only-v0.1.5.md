# aidlc-metadata-only-v0.1.5 (REVIEW_REQUIRED)

Old record hash: `42cc64cf52904e6c719bbd60ba403de2a8878f763012cc97a5e79bbdacd5c4eb`
New record hash: `06a1d71eafe4d846081b841f6e451d5a8cd4266faed65915607d5ec3aa99339d`
Old approved review digest: `06a1d71eafe4d846081b841f6e451d5a8cd4266faed65915607d5ec3aa99339d`
New review digest: `06a1d71eafe4d846081b841f6e451d5a8cd4266faed65915607d5ec3aa99339d`

Classification: renderer_fix, common_content

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- Metadata-only record: no claims, no English-only analysis text. The record body is unchanged; the candidate differs only in review status.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (4 field changes; full list in candidates/aidlc-metadata-only-v0.1.5/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
