# aidlc-metadata-only-v0.1.6 (REVIEW_REQUIRED)

Old record hash: `4b3a248835c8b3a2544bb5be8ff1ad29f6bc625d90ee626932c45bbb4a7c4f61`
New record hash: `93a3c4e854a10749e1969f7af43e48221cd273a2728b1403b1940524d1d01b3b`
Old approved review digest: `93a3c4e854a10749e1969f7af43e48221cd273a2728b1403b1940524d1d01b3b`
New review digest: `93a3c4e854a10749e1969f7af43e48221cd273a2728b1403b1940524d1d01b3b`

Classification: renderer_fix, common_content

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- Metadata-only record: no claims, no English-only analysis text. The record body is unchanged; the candidate differs only in review status.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (4 field changes; full list in candidates/aidlc-metadata-only-v0.1.6/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
