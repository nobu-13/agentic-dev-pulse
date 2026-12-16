# aidlc-metadata-only-v0.1.4 (REVIEW_REQUIRED)

Old record hash: `c90dbead988132347f17ca9ab8515043329acddc78d3c41a2427ad66d77a5414`
New record hash: `0fe2517690ee80241eacba406bf34d54fbff27dc23c1c9a2f7cd2ab8a9b27e70`
Old approved review digest: `0fe2517690ee80241eacba406bf34d54fbff27dc23c1c9a2f7cd2ab8a9b27e70`
New review digest: `0fe2517690ee80241eacba406bf34d54fbff27dc23c1c9a2f7cd2ab8a9b27e70`

Classification: renderer_fix, common_content

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- Metadata-only record: no claims, no English-only analysis text. The record body is unchanged; the candidate differs only in review status.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (4 field changes; full list in candidates/aidlc-metadata-only-v0.1.4/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
