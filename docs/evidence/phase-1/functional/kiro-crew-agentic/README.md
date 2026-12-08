# Kiro Crew agentic analysis (real run, WP4)

Run date: 2026-12-08. Target: `kirodotdev/KiroCrew` (Apache-2.0, see `docs/design/phase-1/m3/kiro-crew-eligibility.md`). Labels: VERIFIED, INFERENCE, UNKNOWN, NOT_EXECUTED.

## Outcome

| Item | Value |
|---|---|
| Sources | `kiro-crew-release-meta`, `kiro-crew-git-tags`, `kiro-crew-git-files` (ELIGIBLE, enabled in memory only). Kiro official site sources stay disabled. Release Notes body not used. |
| Record | `kiro-release-v0.14.3` (latest stable; Crew release candidates stay PENDING because the package policy is UNDECIDED) |
| Analysis | Written by the Kiro agent of this session. `AGENT_INFERENCE`, model name `UNKNOWN`. Validation ACCEPTED on first ingest. |
| Gate | **BLOCK** (VERIFIED, `gate-result.json`): `completeness.failed` and `completeness.partial` with `package_state=NOT_ENABLED`, plus `review.unknowns`. |
| Delivery, site data | Not run (Gate BLOCK). No site data exported. |
| Fact accuracy | UNCONFIRMED_PENDING_HUMAN_REVIEW. |

## Why the Gate blocks (VERIFIED, INFERENCE on the remedy)

The `kiro` package lists two REQUIRED sources on `kiro.dev` (`kiro-changelog-feed`, `kiro-changelog-page`). They stay disabled, so the package state is `NOT_ENABLED` and the Gate does not let records through (a non-complete package with records is BLOCK by design). The Crew sources alone are not enough to make the package complete. Removing the block needs a human decision on the package definition (for example a separate Crew-only package or role change). That was not done here. I did not weaken the Gate and did not enable any official site source.

So the real analysis exists and validates (`run/updates/kiro-release-v0.14.3.json`), but it is not deliverable under the current package rules.

## Notes

- The excerpts mention "Amazon Ergo". The analysis states only that this is an Amazon-named model, and marks the AWS developer relation as INFERENCE with a weak basis.
- The CHANGELOG heading date (2026-12-06) differs from the release date (2026-12-07). This is listed in `unknowns`.
- No human approval is recorded. See the AI-DLC `review-checklist.md` for the review steps (same method).


## Input retention

The `analysis-input/` file of this run was removed in a new commit (retention option C) and replaced by `../../quality-integration/input-retention-manifest.json`. `input_sha256` in `analysis-output/*.json` can no longer be recomputed from this tree. The file remains in Git history (last present at `a32ab11`). No history was rewritten.
