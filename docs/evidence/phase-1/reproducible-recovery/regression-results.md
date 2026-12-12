# WP9: regression results

Labels: VERIFIED (run in this step, 2026-12-11), REPORTED (taken from an earlier feature record or a committed evidence file, not rerun here), NOT_EXECUTED.
Environment: Python 3.11, pytest, branch `feat/phase1-autonomous-mvp`. Commands were run with `PYTHONPATH=src` after the review package was committed (the evidence immutability test reads `git status`).
No site change, so no browser or npm tests (see "Site").

## Python

| Check | Command | Result |
|---|---|---|
| Baseline before this task | `python3 -m pytest -q` | REPORTED (FEAT-001): 1531 passed, 1 skipped |
| Full suite now | `python3 -m pytest -q` | VERIFIED: 1622 passed, 1 skipped, 789 subtests passed |
| Input manifest (build, bind, verify, rebuild, 7 abnormal cases) | `pytest -q tests/adp/test_adp_input_manifest.py` | VERIFIED: 25 passed |
| Bundle rebuild from manifest | tests `test_rebuild_from_manifest_and_official_source_reproduces_the_hash`, `test_rebuild_does_not_forge_the_original_fetch_time` in the file above | VERIFIED: passed (part of the 25) |
| Session-loss simulation | `pytest -q tests/adp/test_adp_recovery_review_package.py -k session_loss` | VERIFIED: 2 passed (synthetic fake fetch, same-session simulation, see below) |
| Run state, resume, no-AI-when-unchanged (WP8) and Route N batch tooling | `pytest -q tests/adp/test_adp_run_state.py tests/adp/test_adp_recovery_batch_route_n.py` | VERIFIED: 41 passed (32 test functions, parametrized cases included) |
| Dual-agent | `pytest -q tests/adp/test_adp_dual*.py` | VERIFIED: 121 passed |
| Backfill | `pytest -q tests/adp/test_adp_backfill*.py` | VERIFIED: 85 passed, 1 skipped |
| Gate, Publication Gate, content quality, Metadata-only publication | `pytest -q tests/adp/test_adp_gate.py tests/adp/test_adp_publish_check.py tests/adp/test_adp_content_quality.py tests/adp/test_adp_metadata_only_publication.py` | VERIFIED: 178 passed |
| Retry-After HTTP-date UTC fix | `pytest -q tests/adp/test_adp_fetch_control_final.py -k http_date` | VERIFIED: 12 passed. With `src/adp/adapters.py` replaced by the 7687199 version the two `-0000` cases (Asia/Tokyo, America/Los_Angeles) FAIL (VERIFIED, then restored) |
| Evidence immutability test | `pytest -q tests/adp/test_adp_technical_evidence_audit.py` | VERIFIED: 13 passed |
| `scripts/poc-04d/tests` | `pytest -q scripts/poc-04d/tests` | VERIFIED: 122 passed, 31 subtests passed |
| `tests` outside `tests/adp` | `pytest -q tests --ignore=tests/adp` | VERIFIED: 104 passed, 758 subtests passed |

## Session-loss simulation

`scripts/recovery_wp3_verify.py` (phase 1 setup and finish, destroy, phase 2) ran the pilot v0.1.7 simulation in an earlier feature: REPORTED (FEAT-002; `wp3/` evidence). It needs the live official source and a real Integration run, so it is not rerun here (NOT_EXECUTED).
New in this step (VERIFIED): `test_session_loss_simulation_rebuild_from_persisted_manifest_only` builds a dual run on a synthetic non-fixture bundle with a fake fetch client, persists only the bound manifest, deletes the whole workspace, then rebuilds the bundle from the persisted manifest and the fake official source and checks MATCH with the original `input_bundle_sha256`. `test_session_loss_with_a_changed_official_source_is_refused` shows the rebuild fails closed when the official file changed.
This is a same-session simulation. It is not a separate Kiro Web session (that was not possible and is NOT_EXECUTED).

## Evidence references (verify-refs)

REPORTED from `wp7/README.md` and `wp7/wp7-finalization.json` (live run on 2026-12-11T09:10:20Z through the registry-scoped Contents API): 27 of 27 analyzed versions, 27 requests, 1 s spacing, no 403 or 429, all references MATCH. Not rerun in this step (NOT_EXECUTED here, to avoid a second live fetch).

## Quality Gate and Publication Gate

- Quality Gate (VERIFIED, recomputed from the committed `ingest-result.json` of each version by `scripts/recovery_review_package.py`): verdict REVIEW for all 27 analyzed versions, zero BLOCK failures. The 7 Metadata-only records have no analysis gate (Metadata-only gate with no errors, REPORTED from `source-registry-activation/wp5`).
- Publication Gate (REPORTED from `wp7/`, the existing `adp.publish_check.check_published` over a throw-away tree): every one of the 34 candidates is refused with `NO_HUMAN_REVIEW`. The rules were not relaxed: `git diff 7687199 --stat -- src/adp/publish_check.py src/adp/gate.py` is empty (VERIFIED below).
- No `human_review` marker and no HUMAN_APPROVED value exists in any of the 34 records (VERIFIED by `test_hashes_in_the_package_are_recomputed_and_equal_the_recorded_state`).

## Past evidence immutability and diffs

| Check | Result |
|---|---|
| `git diff 7687199 --name-status -- docs/evidence/phase-1` | VERIFIED: 273 entries, all `A`. No `M`, `D` or `R`. |
| `git diff 7687199 --name-status -- docs` | VERIFIED: 274 `A`, and 5 `M`, all under `docs/ops/` (the WP8 prompt, `aidlc.json`, `kiro.json`, scheduled-tasks README and agentic-analysis-instructions). None is evidence. |
| `git diff 7687199 --stat -- site data` | VERIFIED: empty. `data/site-data` is not written. |
| `git diff 7687199 --stat -- src/adp/publish_check.py src/adp/gate.py` | VERIFIED: empty. |
| `git diff --check` | VERIFIED: clean (exit 0). |

## Site

`git diff 7687199 --stat -- site` is empty (VERIFIED). The UI is unchanged, so `npm ci`, `npm test`, `astro check` and `npm run build` are NOT_EXECUTED on purpose.

## What each test file added in this task protects

Each file imports or exercises code that exists only because of this task, so reverting that code makes the file fail (import error or assertion). Where a mutation check was run it is stated.

| Test file | Tests | What it protects | Fails if the feature is reverted |
|---|---|---|---|
| `tests/adp/test_adp_input_manifest.py` | 25 | `src/adp/input_manifest.py`: manifest fields, rebuild equals original hash, original fetch time not forged, no CHANGELOG text or credentials in a manifest, the 7 abnormal cases (commit mismatch, blob mismatch, range change, generator mismatch, tampering, swapped outputs, integration input mismatch), `--input-manifest-dir` requirement on `dual-ingest` and `backfill-complete` | Yes: the module and the CLI options are gone (REPORTED FEAT-002; not mutation-run here) |
| `tests/adp/test_adp_run_state.py` | 28 | `src/adp/run_state.py` and `deliver --state-dir`: no AI when nothing is new, open PR and orphan skip, resume at the missing role, corrupt or stale state fails closed, files never overwritten with other bytes, no approval recorded | Yes: the module is gone (import error; not mutation-run here) |
| `tests/adp/test_adp_recovery_batch_route_n.py` | 4 | `recovery_batch.py prepare-new` (Route N): refuses an existing run directory, synthetic data only | Yes: the sub-command is gone (not mutation-run here) |
| `tests/adp/test_adp_fetch_control_final.py` (added test) | 12 selected cases (zones and zone spellings) | Retry-After HTTP-date with a naive or `-0000` zone is UTC, never local time | VERIFIED here: fails with the 7687199 `adapters.py` for `-0000` under Asia/Tokyo and America/Los_Angeles |
| `tests/adp/test_adp_technical_evidence_audit.py` (allowlist edit) | 13 | Past evidence is byte identical to the baseline; new files are allowed only under named directories (now including `reproducible-recovery/`) | Without the allowlist entry the test fails on the new directory |
| `tests/adp/test_adp_recovery_review_package.py` | 13 | The committed review package equals a fresh build (stale detection), 34 candidates and route counts 17/10/7, hashes equal `overall-state.json` and are recomputed from the records, no `human_review` marker, route statements, Tag-only exact (10), index approval procedure and open human items, scan finds credentials, em dashes and over-limit quotes, session-loss simulation | VERIFIED here by mutation: with the em dash and quote-limit checks of `scan()` disabled and the Review Digest column replaced by the Record Hash, `test_scan_finds_credentials_em_dash_and_over_limit_quotes` and `test_committed_package_equals_a_fresh_build` failed (2 failed), and passed again after restoring the script |

## Package scan

`python3 scripts/recovery_review_package.py` prints `scan findings: 0` (VERIFIED): no em dash, no credential pattern (`ghp_`, `github_pat_`, `AKIA`, private key block, bearer or authorization header, `access_token`), no evidence quote above 200 characters, no record whose quotes total more than the 1500 character record budget, and no FACT claim (ja or en) that repeats more than 200 consecutive characters of its own quote excerpts. The run is a lower bound: the raw CHANGELOG text is not in the repository, so the claim is compared with the stored excerpts only. The longer verbatim-run measure against the full cited lines was REPORTED by the batch agents (`agent-check`) and is not rerun here.

## Review follow-up (after the first review, VERIFIED)

Changes: run-state verification requires a fully bound manifest and the current Integration generator once an Integration output exists; the gate result is stored per update with a recomputed verdict (BLOCK refused); unlisted files are a problem; writes are temp-and-rename with `state.json` last and an interrupted persist is completed by running it again; the generator fingerprint docstring no longer overclaims; a `reuse-provenance.json` was added to each of the 17 reused versions and the review package and final report point to it.

| Check | Command | Result |
|---|---|---|
| Full suite (after commit) | `PYTHONPATH=src python3 -m pytest -q` | VERIFIED: 1632 passed, 1 skipped, 789 subtests passed |
| New tests against the previous `run_state.py` | `pytest -q tests/adp/test_adp_run_state.py` | VERIFIED: 6 of the new tests FAIL on the old code (restored afterwards) |
| Reuse provenance is current | `python3 scripts/recovery_reuse_provenance.py --check` | VERIFIED: 17 files, none stale |
| Review package is current | `python3 scripts/recovery_review_package.py --check` | VERIFIED: no stale files, 0 scan findings |

Not fixed on purpose: review item 6 (scheduled-run assumptions) stays an open human item before registration. AGENTS_DONE is not required to be bound because the manifest can only be bound after the Integration run.
