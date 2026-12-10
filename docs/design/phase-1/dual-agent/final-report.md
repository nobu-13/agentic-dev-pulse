# Dual-agent analysis and historical backfill: final report (WP9)

Labels: VERIFIED (checked by code or command), REPORTED (stated by the orchestrator or an AI run, not platform-verified), INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

**Full backfill execution is not approved.** Nothing in this report approves it. The work stops here and waits for human review and approval. No Scheduled Task was registered, nothing was published, `HUMAN_APPROVED` was never set, `data/site-data/` was not written, and no configuration, source or package setting was changed.

Sources of numbers: `docs/design/phase-1/dual-agent/wp5-comparison.md`, `docs/evidence/phase-1/dual-agent/inventory/aidlc-inventory-report.md`, `docs/design/phase-1/dual-agent/backfill.md`, `docs/evidence/phase-1/dual-agent/regression-results.md`. No number below is new.

## 1. Implementation result per work package

| WP | Content | Result | Status |
|---|---|---|---|
| Baseline | Record of the single-agent state and the sub-agent capability check (`docs/evidence/phase-1/dual-agent/baseline.md`) | Done | VERIFIED (document exists) |
| Engine | `src/adp/dual.py`, `schemas/dual-integration.schema.json`, CLI `dual-prepare`, `dual-register-run`, `dual-integration-prepare`, `dual-ingest`; delivery guard; agent instructions sections I to L (`docs/design/phase-1/dual-agent/architecture.md`, `requirements.md`, `docs/evidence/phase-1/dual-agent/engine-verification.md`) | Implemented, 61 tests in `test_adp_dual.py` pass | VERIFIED |
| Validator-feedback revision | Audited revision path for A and B after validation errors | Implemented and used in WP5 | VERIFIED (code and tests); REPORTED (the real revisions) |
| WP5 | Real dual run on AI-DLC v2.11.5 and v2.11.4 and comparison with r2 | Run once, evidence committed | REPORTED (runs); VERIFIED (metrics recomputed from files) |
| WP6 | Read-only historical inventory (`src/adp/inventory.py`) and one real run | Snapshot COMPLETE | VERIFIED (code, tests); REPORTED (the run output is the snapshot itself) |
| WP7 | Backfill foundation (`src/adp/backfill.py`, CLI `backfill-init`, `backfill-run`, `backfill-complete`, `backfill-status`) | Implemented, tested with synthetic data only | VERIFIED (tests); full backfill NOT_EXECUTED |
| WP8 | Scheduled Task definitions (`aidlc.json`, `kiro.json`, `run-prompt.md`, `README.md`) | Updated to the dual flow, definition only | VERIFIED (consistency tests); real run NOT_EXECUTED |
| WP9 | Full regression and this report | Done, see section 12 | VERIFIED |

## 2. Old and new architecture

Old (single agent, still supported): Collection, Bundle, Agent, Validation, Quality Gate, Delivery, Human Gate, Publication.

New: Collection, immutable Bundle, then Agent A and Agent B as separate runs (in the WP5 run B started when A had ended, so they ran one after the other), then an Integration Agent that compares both outputs against the official sources, then deterministic Validation, Quality Gate, Delivery (DRY_RUN by default), Human Gate, Publication. Python performs only the deterministic steps (bundle, hash freeze of each output, validation, record build, gate). The agents are separate runs started by the orchestrator, not by Python. A manifest (`dual-run-manifest.json`) records per role the run id, status, session reference, output hash and model name as written by the agent. The Publication Gate and Quality Gate are unchanged (VERIFIED by their test groups). Source: `architecture.md` (VERIFIED against code by tests).

## 3. Independence between the agents and the real constraints

Only process independence is claimed, and it is attested by the operator, not technically verified (REPORTED). The manifest records `independence.process = ATTESTED_BY_OPERATOR_NOT_TECHNICALLY_VERIFIED`; `agent`, `context` and `model` are `NOT_GUARANTEED` (VERIFIED in `dual-run-manifest.json`). Facts from WP5:

- A, B and Integration were separate sub-agent runs started by the orchestrator with only their role prompt (REPORTED).
- B did not see A's output because A's output was moved out of the work dir while B ran (REPORTED). No technical isolation exists (NOT_EXECUTED).
- Model names of all runs are UNKNOWN. Whether they share a model family is UNKNOWN. Model independence is not claimed.
- Side channels (REPORTED): B read validator source (`_claims_verification` in `src/adp/agentic.py`) while revising wording; A left a scratch file in `/tmp`; B saw a `/tmp` listing with a file named `access_token` and did not open it. All runs share one machine and file system.
- A and B first failed validation because they had not run the validator (REPORTED, section 5 of the WP5 comparison).
- Shared inputs (VERIFIED): same bundle, same prompt text (identical size 2554 bytes), same validator. Agreement between A and B is therefore weak evidence of correctness.
- Scheduled Task: whether a Kiro Web Scheduled Task can delegate to sub-agents is UNVERIFIED and NOT_EXECUTED. The definition stops with `FAILED_SUBAGENT_UNAVAILABLE` if it cannot, with no fallback to one agent writing two analyses.

## 4. How analysis and integration results were verified

- Deterministic (VERIFIED): schema and structure validation of A, B and the integration output, hash freezing, evidence references resolving to entries, quote budget, label rules, comparison coverage (every A and B claim appears in a comparison item: A 57/57 and 54/54, B 53/53 and 50/50), final record build, Quality Gate. Evidence attachment is 100% everywhere, but the validator already enforces it so it carries little information.
- Semantic (REPORTED): agreement classification, contradictions, drops and corrections come from one AI Integration run that also wrote the final text, with no second reader. 98 of 99 items are marked `OFFICIAL_SOURCE_REVERIFIED` by that run; the re-reading is not independently checked.
- Spot check (INFERENCE): I (an AI agent) read 12 of 104 final FACT claims against the cited CHANGELOG lines. 12 of 12 were supported by the cited CHANGELOG line. For 1 of those 12 the quoted excerpt alone does not show the support, which sits in the same line (see `wp5-comparison.md` section 4). The sample cannot detect an error rate below about 20%.
- Human fact checking: NOT_DONE.

## 5. v2.11.5 compared with v2.11.4

Both were analyzed in one dual run (`dual-0624857991f1`) and both were accepted by dual-ingest with 0 refused (VERIFIED). Figures (11.5 / 11.4) from the WP5 comparison:

| Item | v2.11.5 | v2.11.4 | Status |
|---|---|---|---|
| Claims A / B | 54 / 50 | 57 / 53 | VERIFIED |
| FACT A / B | 47 / 43 | 50 / 46 | VERIFIED |
| Strict agreement items | 17 of 53 (32.1%) | 19 of 46 (41.3%) | REPORTED |
| Agreement incl. partial | 33 of 53 (62.3%) | 31 of 46 (67.4%) | REPORTED |
| A_ONLY / B_ONLY | 10 / 9 | 9 / 6 | REPORTED |
| Contradictions | 0 | 0 | REPORTED |
| Final claims rewritten or merged | 13 of 67 | 20 of 65 | VERIFIED (counts); correctness of edits NOT_MEASURED |
| Final units left NOT_ANALYZED | 13 | 42 | VERIFIED |
| Items for human review | 18 | 27 | VERIFIED |

Totals: strict agreement 36 of 99 (36.4%), with partial 64 of 99 (64.6%), A_ONLY 19, B_ONLY 15, 1 item dropped as unsupported, 0 contradictions (REPORTED). Gate verdict REVIEW with `quality.certainty_parity`, `quality.conditions`, `review.unknowns`; 20 quality flags per version (VERIFIED). Two articles of one product do not generalize.

## 6. Quality difference, single agent and two agents

Quality gain: **not confirmed**. The comparison with r2 is not like for like: r2 is a single-agent output plus an AI audit and manual correction rounds, while the dual final is an uncorrected first integration (VERIFIED from the design documents). Observed facts: dual found 0 contradictions, dropped 1 unsupported claim, added 8 facts both agents skipped (REPORTED; I checked 1), and left 55 units NOT_ANALYZED (13 plus 42, VERIFIED) where r2 left 0. The dual final needs more human review items than r2 (18 and 27 against 7 and 12, VERIFIED counts). In r2, 17 of 56 reviewed FACT claims (30.4%) were PARTIALLY_SUPPORTED before correction (REPORTED, AI verification); no equivalent rate exists for the dual final (NOT_MEASURED). No rate comparison is valid. Recall of important changes is NOT_MEASURED (no ground truth).

## 7. Execution time and credits

- Run time per role (REPORTED, orchestrator stamps): A 445 s, B 440 s, A revision 68 s, B revision 64 s, Integration 812 s; sum 1,829 s (30.5 min); prepare to ingest about 34 min for two versions. The Integration start stamp was overwritten, so its duration is approximate.
- Agent invocations: 5 for the dual run against 1 for a single-agent run (VERIFIED by count).
- Kiro credits: NOT_MEASURED. The platform did not report them. No r2 time or credit figure exists (NOT_MEASURED).
- Model names: UNKNOWN.

## 8. Historical Inventory totals

From `aidlc-inventory-report.md` (fetched 2026-12-10T07:26:46Z, unauthenticated, snapshot status COMPLETE; REPORTED by the run, with the code VERIFIED by tests):

| Item | Value |
|---|---|
| Total releases listed | 100 |
| Total tags listed | 110 |
| Formal releases | 24 |
| Prereleases | 76 |
| Tag-only formal candidates | 10 |
| Analyzable versions | 27 |
| Metadata-only versions | 7 |
| Unobtainable versions | 0 |
| Latest formal version | v2.12.0 |
| Oldest obtainable version | v0.1.0 |

Caveats: the Releases count of exactly 100 equals the page size; the response had no `rel="next"` link and a manual page 2 returned an empty list, so it is not a truncation (REPORTED). Drafts are visible only to authenticated callers, so 0 drafts is a lower bound (NOT_MEASURED beyond that). Tag-only formality rests on the tag name alone, and tag-only versions have no publication date (UNKNOWN). Release Notes bodies were not used.

## 9. Backfill implementation and verification

Implemented (VERIFIED by `test_adp_backfill.py`, 20 passed, and `test_adp_inventory.py`, 16 passed): backfill-init refuses an INCOMPLETE snapshot; every backfill command exits 2 unless `--i-am-a-human-starting-a-historical-backfill` is given; targets are formal releases and tag-only formal candidates only; item key `version@commit@input-hash`; DONE items are never selected again; resume of IN_PROGRESS first; FAILED retried only with `--retry-failed`; `COMMIT_MISMATCH` and `SNAPSHOT_MISMATCH` fail an item; state file is replaced atomically after each version; `backfill-complete` marks DONE only if the dual manifest, fixed commit, accepted update and Gate verdict (PASS or REVIEW) all hold. Tiers on the real snapshot, computed offline: DETAILED 16, STANDARD 11, METADATA_ONLY 7, for 34 targets (VERIFIED computation, heuristic over text, not importance). Metadata-only candidates are `publishable: false` with `human_approval: NOT_GRANTED`.

NOT_EXECUTED: a full backfill, and any backfill with real data. Only synthetic data was used in tests. No historical version has been analyzed beyond v2.11.5 and v2.11.4 from WP5.

## 10. Estimated effort and cost of a full backfill

INFERENCE only, from `backfill-status` logic: 27 analyzed versions x 3 runs (A, B, Integration) = 81 agent runs; 7 metadata-only entries; 34 human review items. Wall time reference: about 34 minutes for two versions in WP5 (REPORTED), which if scaled linearly would be about 7.6 hours for 27 versions; this scaling is INFERENCE and ignores tier differences and revision loops. Credits: NOT_MEASURED, so no credit estimate is given. The WP5 versions were DETAILED, so STANDARD versions may be cheaper (INFERENCE). Before any estimate is trusted, measure a small batch with reported credits across both tiers. Human review load is the larger unknown: WP5 produced 18 and 27 review items per version (VERIFIED), so 27 versions could mean several hundred review items (INFERENCE).

## 11. Scheduled Task changes

(VERIFIED by `test_adp_scheduled_task.py`, 31 passed; definition only.) Run sequence grew from 14 to 17 steps (4 preflight plus a 12-step dual flow marked by `flow_step`): collect, detect, analyze_prepare plus `dual-prepare`, agent_a, agent_b, verify_agents, integration, dual_ingest, quality_gate, delivery, human_gate, log and credit record. New failure codes: `FAILED_SUBAGENT_UNAVAILABLE`, `FAILED_AGENT_A`, `FAILED_AGENT_B`, `FAILED_VERIFICATION`, `FAILED_INTEGRATION`, `FAILED_VALIDATION`. NO_UPDATES runs no agent. No fallback to a single agent. `session_cap` stays 3 and `packages/*/package.json` is unchanged. `DELIVERY_MODE` stays DRY_RUN. The task is not registered. Sub-agent delegation on Kiro Web: UNVERIFIED, NOT_EXECUTED.

## 12. Regression test results

Full table in `docs/evidence/phase-1/dual-agent/regression-results.md` (VERIFIED, tested at `d8b7ff82cbd6156644051abda1561a0777b985e2`): Python 1192 passed (789 subtests); Vitest 22 files, 305 tests passed; Astro Check 0 errors, 0 warnings, 0 hints; Astro Build 19 pages (these three were run before the review fixes and not rerun, since no site code changed); dual 65 and WP5 evidence 3; HTTPS 118; prompt injection 34; inventory 16; pagination 36; backfill 20; Quality Gate 58; Publication Gate 37; Scheduled Task consistency 31; `git diff --check` clean. Browser tests were not rerun (no UI change).

## 13. Independent review result

First review: NEEDS_CHANGES (8 items). Handled in code commit `d8b7ff8`:

- Attestation at ingest (fixed): `dual-ingest` refuses all updates of an unattested run. Backfill completion (fixed): DONE needs an ATTESTED record and a successful re-verification of the evidence files, not only the summary JSON, and the bundle `input_sha256` must equal the item's.
- Paraphrased copy (partly fixed): a claim text overlap of 0.8 or more sets `high_text_overlap_review`. It is a flag, not a refusal; a paraphrase still passes. Nothing downstream reads the flag; it only records it for the reviewer. OPEN (residual risk, to be kept in the Human Gate instructions).
- Dual-only delivery (fixed): `deliver --expect-dual` refuses records without verified dual evidence; both Scheduled Task definitions use it.
- `backfill-run` (fixed): checks the snapshot sha256 and COMPLETE status.
- Report wording (fixed in sections 2 and 4). PREPARED retry (not changed, intended): documented in `backfill.md`; complete the item as FAILED, then use `--retry-failed`.

Second review (v2): APPROVED, with three non-blocking notes, on `python3 -m pytest -q` giving 1192 passed (789 subtests):

1. `high_text_overlap_review` has no consumer. The misleading code comment ("forces a human check") is reworded in a comment-only commit to say the flag is only recorded for the reviewer. No behavior change.
2. A paraphrased copy still passes. It stays OPEN as a documented residual risk.
3. This section said the second review was PENDING. It is updated with this result.

## 14. Unverified items and residual risks

- Independence is process-only and attested. Model, agent and context independence are not guaranteed; model names are UNKNOWN (REPORTED).
- Semantic results of WP5 (agreement, contradictions, drops, re-verification) come from one AI run with no human fact check (REPORTED, NOT_MEASURED).
- Spot check covers 12 of 104 FACT claims (INFERENCE).
- Credits are NOT_MEASURED. Time stamps are approximate.
- Sub-agent delegation in a Kiro Web Scheduled Task is UNVERIFIED (NOT_EXECUTED).
- Agents skip the validator unless told; B read validator source. A tight quote budget (1,500 characters per record) led to many NOT_ANALYZED units (13 and 42). One sampled quote did not show its support.
- Integration is a single point of judgment and the final output still raises 20 quality flags per version.
- Inventory: draft count is a lower bound; tag-only formality rests on names; Release dates are UNKNOWN for tag-only versions. The inventory is a point-in-time snapshot (2026-12-10) and v2.12.0 and later changes need a refresh.
- Backfill is tested on synthetic data only; a real run may reveal problems (NOT_EXECUTED).
- Metadata-only entries need a publication contract check and a human decision (NOT_EXECUTED).

## 15. Final test target SHA

`d8b7ff82cbd6156644051abda1561a0777b985e2` (commit tested for section 12). `d8b7ff8` is the code commit made after the first review round. The later commits add only documents under `docs/`, plus one comment-only change in `src/adp/dual.py` (no behavior change). The tested behavior remains `d8b7ff8`.

## 16. Final HEAD SHA

See git log; the commit that updates this section for the v2 review is the last commit; the exact SHA is reported by the orchestrator. The test target stays `d8b7ff8` (code behavior). A commit cannot contain its own SHA.

## 17. Self evaluation

70 out of 100. Engine, inventory, backfill foundation and task definitions are implemented and covered by passing tests, and the claims are labeled conservatively. Points are lost because the quality gain is unconfirmed, the real run covers two articles with AI-only judgment, independence is process-level only, credits are NOT_MEASURED, sub-agent delegation on the platform is UNVERIFIED, and no human review has occurred. This is a self assessment (INFERENCE) and not a substitute for the independent review.

## 18. GO / NO-GO for full backfill execution

**NO-GO.** Full backfill execution is not approved by this report. Conditions before reconsidering: human review of the WP5 dual final, a measured small batch with reported credits and time across a DETAILED and a STANDARD version, the independent review result (section 13), a decision on the quote budget and review load, and an explicit human approval of batch size and tier order. The work stops here awaiting human review and approval.
