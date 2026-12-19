# Remaining Work

Status: list only. H-1 UNAPPROVED. WP8 NOT_APPROVED.

## WP8 blockers (from the XR-3 v2 code review, verdict APPROVED; not a human or Architect approval)

- BLOCKER: `run_dry` defaults to `strict_preview=False` and the CLI exposes it, so a preview is written on a REVIEW gate. Before WP8, flip the default to strict or forbid `run_dry` on any publication route, and add a test that fails if a non-test caller of `run_dry` appears. Only `run_publication_candidate` is strict today.
- BLOCKER: `independent_reanalysis` is self-asserted by the input. The adapter cannot tell a real independent reanalysis from a caller setting `True`. Before WP8, the consuming stage must compare the reanalysis hash or record id against `previous["current_sha256"]`. Until then nothing may use the flag to release content.
- Watch item: a first analysis with origin HAND_EDIT yields scenarios `["NEW", "HAND_EDIT"]`. A consumer that skips review on "NEW in scenarios" would mis-handle it. No such consumer exists in this diff.

## Technical (an agent may do after a human opens the work)

- Wire `kiro_collect` into `run_dry` or a successor (decision 7).
- Resume with a cursor in the collection adapter (resume restarts from page 1).
- Product subject check in availability is opt-in (`product=`) and not wired (changes WP7.1 fixture analysis).
- Same GUID with a changed URL yields a PROVISIONAL new id plus a review pair (documented limit).
- Real transport `kiro_net`: design only, forbidden until approved.
- Scheduled task definition stays NOT_REGISTERED.
- XR-2 v2 open Minor 1 to 3: accept or fix by a human.
- Phase 1.1 ledger v2 read in the Phase 2 pipeline: NOT_EXECUTED.
- Translation review: NOT_EXECUTED.

## Verification not executed

- GitHub CI on a pushed head (python, site, evidence-integrity jobs); the base copy validator.
- Browser acceptance H8; GA4 real tag verification.
- macOS, Windows, other Python versions.
- Official build workflow.
- XR-3 independent review (pending a reviewer).

## Human items

See `human-decision-package.md` (15 rows) and `reintegration-runbook.md`.
