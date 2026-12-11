# WP3: session-loss reproducibility gate (pilot v0.1.7)

Pilot: `v0.1.7` (`aidlc-release-v0.1.7`, commit `2556c507641656290e66399d1b52e676e28c44c0`). Chosen because the original Agent A and B outputs bind to its bundle (hash `42bbb0fb...`, restorable in WP1), so only a new Integration run was needed. v2.12.0 stays reserved for FEAT-003.

## Same-session simulation, not a Kiro Web session

This was a workspace-loss simulation inside one sub-agent session. The dedicated directory `/projects/sandbox/adp-repro-verify/phase1` was deleted and `/phase2` was created in the same session, on the same machine, by the same agent. It shows that the persisted manifest plus the official source rebuild the bundle without any file from the deleted directory. It does NOT show behaviour across a separate Kiro Web session with a fresh checkout (NOT_EXECUTED). Process independence of the new Integration run is not shown either: it was written by the agent that also wrote the tooling and was not run in a role-isolated workspace session (session label `kiro-subagent-feat002-integration-v0.1.7`, an operator label only). The Agent A and B outputs are the original, independent outputs of the earlier backfill run (REPORTED in `docs/evidence/phase-1/backfill-readiness/`), reused after the input binding was confirmed.

## Steps and results (all VERIFIED unless noted)

| Step | Result | File |
|---|---|---|
| 1 Build the bundle from the pinned commit (restore script, live official read) | rebuilt hash equals the original `42bbb0fb...` | `phase1/bundle-build.json` |
| 2 Persist the manifest, verify offline | `manifest-verify` PASSED | `manifests/aidlc-release-v0.1.7.input-manifest.json` |
| 3 Agent A and B (reused, input binding confirmed by `input_sha256`), new Integration run, outputs hashed and bound into the manifest | `validate_integration` accepted; `agent-check` ok | `phase1/integration-output.json`, `phase1/dual-run-manifest.json` |
| 4 Ingest through the formal registry (`dual_ingest`, manifest required) | accepted, Quality Gate `REVIEW` (not BLOCK), record status `REVIEW_REQUIRED` | `phase1/phase1-result.json`, `phase1/record.json` |
| 5 Delete ONLY the dedicated directory `phase1` | done | `destroy-record-phase1.json` |
| 6 New directory `phase2`: rebuild from manifest and live official source only | `MATCH`, rebuilt hash equals the original | `phase2/rebuild-report.json` |
| 7 Re-ingest reusing the persisted Agent A, B and Integration outputs (manifest required, bindings verified) | accepted, Gate `REVIEW`, `REVIEW_REQUIRED`, no binding problem | `phase2/phase2-result.json` |
| 8 Compare with phase 1 | record content hash equal; the records differ only in `retrieved_at` (the ingest run time of each run, not forged), so the whole-record Review Digest differs by that field alone and equals ignoring it | `phase2/phase2-result.json` |
| 9 Delete the phase 2, negative-case and survey directories and the empty dedicated root | done | `destroy-record-*.json` |

Rebuild metadata (`rebuilt_at`, fetch status) is in the report and is separate from `original_fetch.fetched_at` in the manifest.

## Abnormal cases (VERIFIED, `negative-cases.json`)

All fail closed against the real manifest: commit mismatch (real commit of v0.1.8, and a nonexistent commit), blob SHA mismatch, extraction range change (and section hash change), generator version mismatch (fingerprint and label), manifest tampering (not resealed, and resealed with another fetch time), swapped Agent outputs (files and manifest hashes), Integration input hash mismatch. The control case (untouched run) binds without error.

## Not done

Separate Kiro Web session test (NOT_EXECUTED). Tag-only versions (see `../wp2/README.md`). No full re-analysis was started; no `data/site-data` write, no HUMAN_APPROVED, no push.

## Gate

PASSED for the pilot. FEAT-003 may proceed for versions whose bundle the current generator reproduces; Tag-only versions need a decision first.
