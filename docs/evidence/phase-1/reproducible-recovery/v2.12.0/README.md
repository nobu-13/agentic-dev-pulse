# WP4: recovery of v2.12.0 (`aidlc-release-v2.12.0`)

Route: REUSE Agent A and B, NEW Integration output, new Reproducible Input Manifest, formal ingest. Produced with `scripts/recovery_batch.py` (stages `manifest`, `diagnose`, `prepare`, `finish`). Pinned commit `a278ff752ef08068e491adaebd191767e4e203d9`, Input Bundle hash `e04cfa85...` (VERIFIED equal to the original).

## Cause of the Integration input hash mismatch (VERIFIED, offline, no brute force)

| Item | Value |
|---|---|
| hash the committed Integration output is bound to | `8ab24260...` |
| integration input of the current generator | `5a29b1e3...` (mismatch) |
| integration input of the generator at `e125e2c^` (same bundle, same A and B outputs) | `8ab24260...` (match) |
| fields that differ between the two generators | only `semantic_checklist[9]` (SC10): `text`, `answers`, `note_required`, `no_with_note_accepted` |

Commit `e125e2c` turned SC10 into an answerable question (answer wording and note rule changed). Nothing else in the integration input changed: bundle, Agent A output and Agent B output are identical. Details: `diagnosis.json`.

## Decision

- The old Integration output answers the old SC10 question. Its hash binding cannot be restored under the current generator, and the hash check is not relaxed, so it cannot be reused as is.
- Agent A and B outputs are reused: the validator accepts both against the rebuilt bundle, each `input_sha256` equals the bundle hash `e04cfa85...`, and the output hashes equal those recorded in the original run manifest (`dual-run-manifest.json`, same `dual_run_id` `dual-8972cff6f6a1`). The pairing is confirmed, so A and B were not re-analyzed.
- A new Integration run was registered on the current integration input (`5a29b1e3...`) in a role-isolated workspace (`dual-workspace` style integration directory, `agent-check`, `dual-collect`, `dual-register-run`).

## Honest limits of the new Integration run (REPORTED)

- The Integration output was NOT written by a separate, independent agent session. It was produced by the sub-agent that also wrote the tooling. It starts from the committed earlier Integration output (same A and B, same bundle), with `integration_input_sha256` set to the new value. Every other part (comparison, new facts, final analysis, quotes, references) is the earlier content, re-validated by the current validator (`agent-check` ok, 84 of 87 units cited, 3 MINOR, no errors).
- The changed question SC10 was re-read against the final FACT claims by this agent: the FACT items state what the CHANGELOG lines state; the analysis carries an UNKNOWN that the behavior was not run or observed; no FACT claims that code or AWS behavior was executed or verified. Answer YES. This is a self-review, not a blind review.
- Model name is `UNKNOWN`. `session_ref` is an operator label (`kiro-subagent-feat003-integration-v2.12.0`). Not a separate Kiro Web session. Because of the reuse, the final record is byte-equal in content to the earlier one (`content_sha256` `0c2cd722...` in both).

## Result (VERIFIED)

`dual_ingest` accepted with the manifest required, Quality Gate `REVIEW` (not BLOCK), record status `REVIEW_REQUIRED`, no manifest or binding problem, `manifest-verify --dual-out` PASSED. The manifest is bound to the Agent A, B, Integration input and Integration output hashes. No `HUMAN_APPROVED`, no `data/` write, no push. Old evidence under `backfill-readiness/` is unchanged.

Files: `manifests/aidlc-release-v2.12.0.input-manifest.json`, `rebuild-report.json`, `diagnosis.json`, `dual-run-manifest.json`, `integration-output.json`, `record.json`, `ingest-result.json`.
