# Human fact-check checklist (AI-DLC agentic records)

Status: NOT_REVIEWED. Do not mark anything approved without doing the steps. This file records no approval.

For each record (`aidlc-release-v2.11.5`, `aidlc-release-v2.11.4`) open the upstream `CHANGELOG.md` section of that version and check:

- [ ] Every FACT claim (`run/updates/<id>.json`, `claims`) is a correct reading of its cited quote (`evidence_references`).
- [ ] Each quote exists in the upstream section at the cited line (`locator`, line numbers are offsets in the section).
- [ ] INFERENCE claims state a reasonable basis and do not read as facts in ja or en.
- [ ] `aws_developer_impact` UNKNOWN is acceptable, or the upstream section does show an AWS relation that the excerpts missed.
- [ ] The ja text carries the same meaning as the en text for each claim.
- [ ] The summary does not claim more than the claims support.
- [ ] The "breaking for scripts" statement matches the full section, not only the excerpt.
- [ ] Unknowns cover what the excerpt cut off (lines beyond 60, text beyond 200 characters).
- [ ] The release date and status match GitHub (v2.11.5 published 2026-11-25, v2.11.4 published 2026-11-13 per the bundle).

Reviewer: ______  Date: ______  Result: ______
