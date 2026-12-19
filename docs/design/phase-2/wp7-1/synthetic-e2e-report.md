# WP7.1-E Synthetic end-to-end dry run report

Commits: `0e23de7` (runner), `6ac5255` (Retry-After kept in the block record). Synthetic only. Not wired into `adp.cli`, any Scheduled Task or any workflow. No publication path.

## Entry point

`adp.kiro_dryrun.run_dry(fixtures_dir, out_dir, *, now, run_id, registry=None, state=None)` runs the pipeline once on `tests/adp/fixtures/kiro_synthetic/e2e/` and returns `adp-kiro-dryrun-result/v1` (outcome COMPLETED, REFUSED or INTERRUPTED, stop, 17-entry step log, artifact digests, counts, record ids, decisions, analysed and suppressed keys, transport calls, evidence path and digest). `python3 -m adp.kiro_dryrun --fixtures <dir> --out <tmpdir>` is a local entry point (exit 0 completed, 1 refused or interrupted, 2 usage error); it has no publish option.

## Boundaries

- Output only strictly below `tempfile.gettempdir()` and outside the repository (symlinks resolved). `data/`, `docs/`, `site/` and `packages/` are never written. `ADP_KIRO_VIEW` pointing into the repository is refused.
- Every fixture file needs `"synthetic": true`. Source ids must not exist in `sources.json` and must not start with `kiro-`. Endpoints must be on reserved hosts.
- Only `kiro_transport.synthetic_transport`. The real permission gate is used; the scope test hook is never used.

## Steps and enforcement

| # | Step | Enforced | Refusal stops at |
| --- | --- | --- | --- |
| 1 | Registry load | synthetic markers, fixture paths, no repository or `kiro-` id, reserved endpoints, budgets valid | 1 |
| 2 | Permission gate | `plan_acquire` (ACQUIRE) per source, budget pages equal plan endpoints, approval bound to budget digest and ACQUIRE evidence, approver separation | 2, zero transport calls |
| 3 | Synthetic transport | reserved hosts only | 3 |
| 4 | Adapter | ACQUIRE and transport rechecked per request; request limits, retries, batch size; 5xx/timeout INTERRUPTED; 403/429 BLOCKED_ACCESS with status, Retry-After and time kept | 4, before the extra request |
| 5 | Normalization | PROCESS for every acquired source | 5 |
| 6 | Deduplication | open review pair or provisional id refuses | 6 |
| 7 | Identity map | transition rules | 7 |
| 8 | Pinning | previous manifest verified (invalid, tampered) | 8 |
| 9 | Inventory | `kiro-inventory.schema.json`, persistent ids | 9 |
| 10 | Input manifest | schema and read-back | 10 |
| 11 | Quality Gate | scope evaluation bound to the registry, publication contract, `run_gate_scoped`; BLOCK refuses | 11 |
| 12 | Agent A/B stubs | PROCESS; only NEW or CONTENT_UPDATE records; analysis cap | 12 |
| 13 | Integration | `validate_analysis` findings refuse | 13 |
| 14 | JA/EN view | REDISTRIBUTE per member source, render, `check_rendered_pair`, `build_view` with the same registry | 14 |
| 15 | Preview artifact | PUBLISH per member and quoted source, SYNTHETIC origin, under `out_dir` | 15 |
| 16 | Run state | lock (DUPLICATE_RUN), completed run id, human decision after 403/429, `seen` and `analysed` only on success, consistency check | always recorded |
| 17 | Evidence | step log and digests under `out_dir/evidence/` | always recorded |

A refusal stops the run at the refusing step, no later artifact is written for that run, and the outcome is never COMPLETED.

## Scenarios (`tests/adp/test_adp_wp71_e2e.py`, 52 collected test cases at `6ac5255`, all pass)

| Scenario | Result |
| --- | --- |
| First collection | 17 steps OK, 2 records, 3 transport calls |
| Re-run identical | inventory, manifest, preview, identity map and analysis byte-identical; agents not called |
| No update (ETag changed only) | nothing analysed, same ids |
| New record added | old ids kept, only the new record analysed |
| Existing record updated | same id, CONTENT_UPDATE, re-analysed |
| Duplicates | RSS + Atom + HTML of each entry merge to one record (6 entries, 2 records) |
| Unapproved source | stop at 2, zero calls, no artifacts |
| Mid-run failure (503, exception, timeout) then resume | INTERRUPTED at 4; resume requests only the missing page; ids and preview bytes equal an uninterrupted run |
| Budget exceeded | session limit after 1 call; total limit with 0 calls; changed budget gives APPROVAL_DIGEST_MISMATCH |
| Permission revoked between runs | ACQUIRE stop 2; PROCESS stop 5; PUBLISH stop 11; REDISTRIBUTE stop 14; later artifacts absent |
| Malformed manifest | PREVIOUS_MANIFEST_INVALID / PREVIOUS_MANIFEST_TAMPERED at 8 |
| Quality Gate refusal | BLOCK at 11, no analysis, no preview |
| JA/EN consistency | tampered JA view refused |
| Publication refused | PUBLISH not permitted: stop at 11, no preview |
| 429 with Retry-After 999999 or invalid | acknowledgement refused until the delay passes / indefinitely (XR-2 v1 fix) |
| Out dir in repo, symlink into repo, non-temp dir, real ids, missing synthetic marker, non-reserved host | refused, nothing created |
| Static | no network import, no test hook, not referenced by `cli.py` or scheduled tasks, `git status` unchanged after a run |

## Known limits

The Quality Gate sees collection-level records because it runs before the agents (defined step order); analysis content is checked by `validate_analysis`, `check_rendered_pair` and `build_view`. A gate verdict REVIEW still completes with a synthetic preview (only BLOCK stops). Adapters' `fetch()` methods are not called (the runner uses the same public functions: `plan_acquire`, `request`, `parse_*`); the GitHub adapter path is not connected. `min_delay_seconds` is not applied (synthetic clock). Japanese titles are marked untranslated. The identity map is saved at step 7, so a run refused later can leave new confirmed ids. Unexpected transport exceptions propagate (state stays resumable). Agents are deterministic stubs.
