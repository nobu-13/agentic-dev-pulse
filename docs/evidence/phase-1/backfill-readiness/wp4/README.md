# wp4: first-pass evidence for v2.12.0 (NO-GO, defect evidence)

This directory holds the first-pass dual-agent run for v2.12.0. It is **defect evidence, not a publication candidate**.

- In the first pass, 21 of 94 FACT claims repeated more than 200 consecutive source characters (over-limit verbatim runs), and one ja/en mismatch existed. The Quality Gate verdict was REVIEW with 0 BLOCK, so the Gate did not catch it; the measurement led to the NO-GO verdict for the full backfill (REPORTED in `docs/design/phase-1/backfill-readiness/final-report.md`, independent review `../review/review-1.md`).
- The files are kept unchanged as evidence of that defect and of the check that caught it. Do not quote them as article text and do not publish from them.
- The publication candidate for v2.12.0 is the revised record in `../wp4-rev1/record/aidlc-release-v2.12.0.json` (Integration revision, 0 FACT claims over 200 characters).
- Nothing here is approved. Review state of v2.12.0 is REVIEW_REQUIRED; see `../review-package/v2.12.0.md`.
