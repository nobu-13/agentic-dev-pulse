# Backfill resume record (WP6)

State at the end of WP6 (VERIFIED from `backfill-state-final.json`):

- Inventory snapshot sha256: `4bb07d976a7f1cc4528866f8fbf90075d6294684a93aba0b76eac6341a4b283b`
- Targets: 34. DONE 34 (27 analyzed, 7 Metadata-only). FAILED 0. PENDING 0.
- Next targets: none. Nothing is left to resume for this snapshot.
- No candidate is published. `HUMAN_APPROVED` is not set anywhere. Every analyzed record has review_status `REVIEW_REQUIRED` and every Gate verdict is REVIEW.

Completed versions are never prepared again. If a later session must continue (a new snapshot, or a version reset after a defect):

```
cd <repo>
python3 scripts/backfill_batch.py status                      # backfill-status plus PROGRESS.md
python3 scripts/backfill_batch.py prepare                     # next batch of at most 3 versions in the required order
python3 scripts/backfill_batch.py integrate                   # collect and register A and B, prepare Integration
python3 scripts/backfill_batch.py finish                      # collect Integration, Quality Gate, deliver dry run, backfill-complete
python3 scripts/backfill_batch.py metadata --record-state     # Metadata-only candidates without AI
python3 scripts/backfill_batch.py reset-failed --version V --fixed TEXT   # only after the cause of a FAILED version is fixed
```

Required order: latest formal, other formal newest first, Tag-only, Metadata-only. A and B and Integration are separate agent runs that
the orchestrator starts from the generated prompts; the scripts call no model. The work tree (`/projects/sandbox/adp-backfill-work`) is
outside git; the committed copy of everything needed to verify the run is in this directory (see `index.json`).

Not committed on purpose: input bundles (raw source text; their sha256 are in `index.json`), the work tree's site-data (derived), the run plan, workspaces and temp files.
