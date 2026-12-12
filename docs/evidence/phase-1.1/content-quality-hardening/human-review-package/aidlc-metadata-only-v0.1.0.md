# aidlc-metadata-only-v0.1.0 (REVIEW_REQUIRED)

Old record hash: `19ea1aae037e3f373d121b653e92f662e41f229f73d6780082f19b6bc6e86592`
New record hash: `38ebe9d0e4f7194795ac601f73986cb3902a64e17be91f4ad4cb4a5eb3bd9515`
Old approved review digest: `38ebe9d0e4f7194795ac601f73986cb3902a64e17be91f4ad4cb4a5eb3bd9515`
New review digest: `38ebe9d0e4f7194795ac601f73986cb3902a64e17be91f4ad4cb4a5eb3bd9515`

Classification: renderer_fix, common_content

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- Metadata-only record: no claims, no English-only analysis text. The record body is unchanged; the candidate differs only in review status.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (4 field changes; full list in candidates/aidlc-metadata-only-v0.1.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
