# WP7.2-E: synthetic pipeline integration and E2E scenarios

Status labels: VERIFIED / INFERENCE / UNKNOWN / NOT_EXECUTED. Synthetic data only. No real source, no model, no network, no production CLI, no scheduler. H-1 stays UNAPPROVED and WP8 stays NOT_APPROVED. Nothing here is a human approval.

Tests: `tests/adp/test_adp_wp72_e2e.py` (36 tests). The WP7.1 E2E file `tests/adp/test_adp_wp71_e2e.py` (52 tests) is unchanged and passes. Every new test creates its own directory with `tempfile.TemporaryDirectory` outside the repository; a test checks that `git status` is identical before and after a run.

## 1. What was connected

The A-D interfaces were already wired into the pipeline by FEAT-002 and FEAT-003 (steps 11 and 15 of `kiro_dryrun`). FEAT-004 adds one function:

- `kiro_dryrun.run_publication_candidate(fixtures_dir, out_dir, **kw)`: the same pipeline as `run_dry`, with `strict_preview` always on. Passing `strict_preview=False` raises `DryRunError("STRICT_PREVIEW_REQUIRED")`. It is not reachable from the CLI, the scheduler or a workflow (checked by a test).

`kiro_collect` (GitHub collection, conditional GET, update detection, trace), `kiro_revision_compat` (revision scenarios, JA/EN parity stub) and `kiro_review` (eligibility, binding, review package) are exercised by the scenarios below through their public interfaces. `kiro_collect` is not an input of `run_dry` (the dry run reads its own fixture transport), so GitHub scenarios run through `kiro_collect` directly. That is a stated limit, not a hidden gap.

## 2. Decision on the REVIEW default (open issue from FEAT-003)

Chosen: a separate default-strict entry point, `run_publication_candidate`. `run_dry` keeps its WP7.1 default.

Why not evaluate the gate on the post-analysis record: the REVIEW reason is `review.unknown_status` (`release_status` is `unknown`). Analysis does not produce a release status, so a post-analysis record would carry the same value, and setting it to a released value would only silence the gate. That would weaken the gate, so it was not done.

Result (VERIFIED, tests 22, 22b, 23, 26):

| Entry point | Gate REVIEW | Gate BLOCK | Preview written |
|---|---|---|---|
| `run_publication_candidate` | stops at step 11, `GATE_REVIEW_REFUSED` | stops, `GATE_BLOCK` | never on REVIEW or BLOCK |
| `run_dry` (default) | continues (WP7.1 behaviour) | stops, `GATE_BLOCK` | yes on REVIEW |

Consequence: on the synthetic fixtures the candidate path never writes a preview, because the collection level gate is always REVIEW. The mission acceptance "zero previews on REVIEW or BLOCK" holds for the candidate path. It does not hold for `run_dry`'s default. That is a residual risk (section 5).

Human decisions that remain: where a real `release_status` comes from (source field or reviewer), whether `run_dry`'s default may change (it requires changing WP7.1 test expectations), and any approval of a preview.

## 3. Scenario matrix (VERIFIED, all pass)

| # | Scenario | Test | Path | Result |
|---|---|---|---|---|
| 1 | first collection | 01 | run_dry | 17 steps OK, digests match, private package written |
| 2 | feed update | 02 | run_dry | CONTENT_UPDATE for the changed record, id unchanged |
| 3 | html update | 03 | run_dry | manifest sees the change; record not re-analysed (limit 5.3); all copies changed gives re-analysis |
| 4 | github update | 04 | kiro_collect | new tag is NEW, rerun is NO_UPDATES |
| 5 | no update | 05 | run_dry | NO_UPDATES, validator change alone is not an update |
| 6 | 304 | 06 | kiro_collect | cache reused after pin check; forged 304 refused |
| 7 | same version duplicate | 07 | kiro_collect | one NEW, rerun NO_UPDATES |
| 8 | versionless update | 08 | kiro_collect | detected by content, order stays UNKNOWN |
| 9 | content revision | 09, 03b | run_dry, revision_compat | awaiting independent re-analysis, never approved |
| 10 | identity ambiguity | 10 | kiro_collect | IDENTITY_AMBIGUOUS, nothing learned, no agent |
| 11 | pagination | 11 | kiro_collect | 3 pages complete, trace verifies and round-trips |
| 12 | partial collection | 12 | kiro_collect | COLLECTION_INCOMPLETE, trace not complete, forged flag fails |
| 13 | 403 / 429 | 13 | run_dry | stop, BLOCKED_ACCESS, next run needs a human decision |
| 14 | timeout | 14 | run_dry | INTERRUPTED, no artifacts |
| 15 | budget exceeded | 15 | run_dry | stops before the extra request |
| 16 | resume | 16 | run_dry, kiro_collect | same ids and preview as an uninterrupted run |
| 17 | permission revocation | 17 | run_dry, binding | stops at steps 5, 11, 14; binding says PERMISSION_REVOKED |
| 18 | invalid manifest | 18 | run_dry | PREVIOUS_MANIFEST_INVALID / TAMPERED |
| 19 | evidence tamper | 19 | digests, trace | recorded sha256 no longer matches; trace check fails |
| 20 | prompt generation mismatch | 20 | run_dry, binding | step 15 refuses |
| 21 | JA/EN mismatch | 21 | run_dry, parity stub | step 14 refuses; stub names the mismatch (structure only) |
| 22 | gate REVIEW | 22, 22b | candidate, run_dry | candidate refuses; run_dry default keeps WP7.1 behaviour |
| 23 | gate BLOCK | 23 | both | stops, package written, no preview |
| 24 | artifact change | 24 | run_dry | step 15 refuses (`ARTIFACT_HASH_MISMATCH`) |
| 25 | stale approval | 25 | kiro_review | `APPROVAL_STALE`; binding holds no approval fields |
| 26 | human review package | 26 | candidate | private, PENDING_HUMAN_REVIEW, approval keys rejected |
| 27 | idempotent rerun | 27 | run_dry | byte identical, no agent called |

## 4. Not wired: availability `product=`

`assess_availability(..., product="Kiro")` stays opt-in. The synthetic fixtures state "The feature is in public preview", whose subject is a feature, not the product. A product subject check rejects such a claim, which changes the analysis of the WP7.1 fixtures and their expected outputs. Wiring it would need a decision on how product-wide availability should be sourced. (VERIFIED by reading the fixtures; not tried against the full suite.)

## 5. Residual risks and findings

1. `run_dry` default still writes a preview on REVIEW (section 2).
2. The strict path produces no preview on the synthetic fixtures (REVIEW is permanent until a release status source exists).
3. Content of a merged record comes from the Atom copy only. A change seen only in the RSS or HTML copy is reported by the manifest (`CONTENT_CHANGED_VALIDATORS_SAME`) but gives `NO_UPDATES` and no re-analysis (test 03). Existing WP7.1 behaviour; not changed.
4. An update in two of three copies (RSS and Atom) stops at step 13 with `ANALYSIS_INVALID` (`QUOTE_DUPLICATED`, test 03b). The stop is safe, the run is FAILED, no preview. Not fixed.
5. `kiro_collect` is not an input of `run_dry`. GitHub collection and the HTML/feed pipeline are two separate synthetic paths.
6. JA/EN parity is a structural stub. A translation review is NOT_EXECUTED.
7. Real sources, real transport, real models, production CLI and scheduler: NOT_EXECUTED. Phase 1.1 ledger v2: NOT_EXECUTED.

## 6. Verification

- `python3 -m pytest -q -p no:cacheprovider`: 3398 passed, 1 skipped, 789 subtests (baseline 3362 passed; 36 new tests). VERIFIED
- `tests/adp/test_adp_wp71_e2e.py`: 52 tests, unchanged, pass. VERIFIED
- `tests/adp/test_adp_evidence_guard_strict.py`: passes with the appended ledger entries. VERIFIED
- Site: `npm test` 29 files, 499 tests passed. No site change. VERIFIED
- Evidence: `docs/evidence/phase-2/wp7-2/feat004-e2e-evidence.json`.
