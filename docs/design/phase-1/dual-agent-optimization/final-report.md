# Dual-agent quality optimization and backfill pilot: final report

Labels: VERIFIED (checked by code, test, command or file), REPORTED (stated by a sub-agent run or the orchestrator, not platform-verified), INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

**Full backfill is NO-GO. Nothing here approves it.** No push, merge, approval, publication, delivery, Scheduled Task registration, deployment, UI change, `data/site-data/` write, external LLM API call or new AWS resource happened. `HUMAN_APPROVED` was not set. Past evidence was not modified (a test checks the bytes). Documents: `design.md`, `pilot-report.md`, `credits-procedure.md`, `publication-targets.md` in this directory. Evidence: `docs/evidence/phase-1/dual-agent-optimization/`.

## 1. Coverage improvement result

- Cause (INFERENCE from the WP5 files, VERIFIED numbers): Agents A and B wrote 0 reference links, spent 1,280 to 1,490 of the 1,500 quote characters and left 18 to 56 units each as NOT_ANALYZED; the final output kept 13 of 64 and 42 of 92 (55 total). The reference route existed in the validator but no instruction or tool pointed to it.
- The pilot ran earlier instruction versions than the final ones (v2.10.0: before the "narrowest range" sentence; v2.12.0: before the verbatim rule), so the pilot does not test the final instructions.
- Changes: quote cap unchanged (200 per quote, 1,500 per record). Per-role worksheet with ready reference ranges and hashes; `agent-check` prints coverage numbers; a coverage reason that blames quote budget or "no room" is now a validation error; HIGH-priority units that end MINOR or NOT_ANALYZED, broad references over more than 6 units and claims that repeat more than 200 consecutive source characters raise non-blocking Gate REVIEW flags (VERIFIED by tests).
- Pilot result (VERIFIED numbers, one run each, different versions from the baseline): final units cited / total 87/87 (v2.12.0) and 9/9 (v2.10.0), NOT_ANALYZED 0 and 0, against 45/64 with 13 NOT_ANALYZED and 44/92 with 42 NOT_ANALYZED in WP5. Cited counts are upper bounds: a reference credits every unit in its range (v2.10.0: 5 of 9 units only via one 9-unit range; v2.12.0 final: 0).
- Not shown: recall of important changes (NOT_MEASURED, no ground truth); that claims discuss the units they cite (16-claim spot check found 0 unsupported, INFERENCE). The budget-excuse rule was not exercised by the pilot (no NOT_ANALYZED unit).
- Costs found: the v2.12.0 final text is 66% longer in total and 22% longer per unit than WP5 v2.11.5 (VERIFIED, indicative); en body is 0.82 of the CHANGELOG characters (guideline 0.5 to 0.7); 9 of 68 FACT claims repeat more than 200 source characters (baseline 3 of 53 and 4 of 51). The task asked not to inflate length; the pilot did not meet that. Response: flag and instruction rule 7, not re-tested with agents.

## 2. Integration Agent improvement result

- Implemented (VERIFIED by tests): instructions section N; checklist items SC11 and SC12 (old integration inputs keep SC1 to SC10); flags `CONDITION_DROPPED`, `AGREEMENT_DETAIL_MISMATCH`, `CONTRADICTION_POSSIBLY_WORDING_ONLY`, `DUPLICATE_FINAL_CLAIMS`, `JA_EN_TOKEN_MISMATCH`; a deterministic review queue (P1 to P4) that lists every item and hides none, stored in the record and re-verified at delivery. Gates and thresholds unchanged; no flag became a blocker; nothing was removed to reduce review count.
- Pilot result: **improvement not shown.** Queue entries (one per reference): 79 (v2.12.0) and 20 (v2.10.0); the same function gives 70 and 61 on the WP5 finals (VERIFIED). By the WP5 definition (UNKNOWN + INFERENCE + NOT_ANALYZED groups) the pilot has 6 and 11 against 18 and 27, only because no unit is NOT_ANALYZED. `CONDITION_WITHOUT_APPLICABILITY` rose to 54 for v2.12.0 (baseline 30 and 25), probably because wider coverage cites more condition lines (INFERENCE). The flags the new checks look for still occur in the pilot: `AGREEMENT_DETAIL_MISMATCH` 13 and 1, `JA_EN_TOKEN_MISMATCH` 12 and 3, `CONDITION_DROPPED` 2 and 0. The ja/en token proxy is lower for v2.12.0 (73.0% against 86.6% and 83.1%). No run used the old Integration instructions on the same input, so any effect of the new instructions is NOT_MEASURED.
- Pilot Integration runs: 1 MINOR contradiction in v2.12.0 and 0 in v2.10.0; 0 items classified UNSUPPORTED (REPORTED, Integration judgment, not checked by a second reader).

## 3. Workspace constraints: enforced and instruction-only

| Technically enforced (`workspace.py`, VERIFIED by tests) | Instruction only (not enforced) |
|---|---|
| One directory per role outside the shared `--out`; only bundle, instructions, schema and a worksheet derived from the bundle are copied | Not listing `/tmp` or other directories |
| A and B directories never contain the other output, integration files, manifest, r2 or earlier evidence; the audit rejects unknown files, changed inputs and files holding another role's run id or output hash | Not opening sibling directories, repository source files, validator or engine source |
| The Integration directory is built only from the integration input after both runs are registered | Not reading environment variables or credentials; never opening a file that looks like a credential (for example `access_token`) |
| `dual-collect` audits before copying one regular output file per update (links, directories and extra files in `output/` are refused) | Keeping context apart (same machine, same file system, same OS user) |
| `agent-check` returns at most 25 errors of 240 characters, no absolute paths, no manifest, no other run id | Staying inside the working directory |

Full isolation is not claimed. The post-hoc audit of the six pilot directories shows no problem (VERIFIED), which says what was handed over, not what the agents read. Agent statements (REPORTED): no one listed `/tmp` or touched credentials; v2.12.0 Agent B opened a platform spill file of its own command output under `/projects/.kiro/sessions/`, and ran `inspect.signature` on `adp.pinning.range_sha256`; all agents ran `agent-check` from the repository directory. The orchestrator listed `/tmp` once (read-only; it showed a file named `access_token`) and never opened that file. The rule against reading repository source stayed instruction-only and the commands the agents must run sit in that repository.

## 4. Pilot targets and selection reason

v2.12.0: latest formal Release, re-confirmed at run time by a fresh COMPLETE snapshot (2026-12-10T08:51:05Z) and the Releases API (VERIFIED); tier DETAILED; 87 units, pinned `a278ff752ef08068e491adaebd191767e4e203d9`. v2.10.0: the largest and most recent of the four STANDARD formal Releases (2, 7, 7, 8 bullets); tier STANDARD; 9 units, pinned `2a883858f5483bce3b48f43b8f6d3ca2c042d6ae`. v2.10.0 is small, so it says little about STANDARD releases of other sizes. Only the three ELIGIBLE sources were used. No STOP was needed.

## 5. Pilot execution result

Executed with the real commands (VERIFIED unless marked): `inventory`; `backfill-init`, `backfill-run` with target selection; `analyze-prepare` with pinned commits equal to the snapshot; `dual-prepare`; `dual-workspace`; six separate sub-agent invocations (A, B, Integration per version; REPORTED, same type `context-gatherer`, model names UNKNOWN); `dual-collect`, `dual-register-run`, `dual-integration-prepare`, `dual-ingest`; Quality Gate verdict REVIEW for both; `backfill-complete` DONE for both; `deliver --expect-dual` dry run `DRY_RUN_OK` with no remote write. 2 further sub-agent invocations were capability probes. A and B ran in parallel in separate invocations. Neither was handed the other's output or any r2 result (VERIFIED for the directories), and both agents reported reading nothing else (REPORTED). Nothing prevented them from reading sibling directories, and Agent A finished about 33 s before Agent B (v2.12.0), so the outputs did not fully coexist in time with the other's work. Process independence only. The first completion pass FAILED for both items because of a backfill defect (see 7); it is kept as evidence. NOT_EXECUTED: real delivery, publication, Human Gate, Publication Gate on this data, a real killed process (the interruption was simulated).

## 6. Quality, runtime and credits

- Quality: see items 1 and 2. Gate quality flags in the records: 68 (v2.12.0) and 9 (v2.10.0). Semantic support: 16 FACT claims checked by me against cited text, 0 unsupported (INFERENCE; 6 read in full, 10 in the first 260 characters; ja not checked; cannot detect an error rate below about 15 to 20%). Human fact checking: NOT_DONE.
- Runtime (REPORTED by agent `date -u`): v2.12.0 A 200 s, B 228 s, Integration 217 s (645 s); v2.10.0 A 75 s, B 51 s, Integration 136 s (262 s); total 907 s. Orchestrator-stamped blocks (VERIFIED): v2.12.0 A and B in parallel 252 s, Integration 238 s; v2.10.0 95 s and 160 s. Agent runs: 3 per version, validator revisions 0 (REPORTED), against 5 invocations for two versions in WP5 (1,829 s, not comparable: other versions, sequential, revision loop).
- Credits: **NOT_MEASURED.** No platform report. A human procedure for reading the Usage Dashboard before and after is in `credits-procedure.md`.

## 7. Backfill resume and duplicate prevention

- Resume (VERIFIED for the code path): an interruption was simulated by writing IN_PROGRESS into the state; the next `backfill-run` resumed it first (attempts 2). A real killed process: NOT_EXECUTED.
- Duplicate prevention (VERIFIED): a `backfill-run` after DONE processed 0 items; DONE keys are never selected; a second `backfill-init` over an existing state is now refused.
- Two real defects found by the pilot and fixed with tests: (1) `backfill-complete` compared two unrelated hashes, so every real item failed; now it checks the fixed commit and the CHANGELOG section hash recomputed from the bundle; (2) `backfill-init` over an existing state reset DONE items to PENDING. Also: the wall-time estimate was a replay artifact; `--agent-seconds` records reported agent time.

## 8. Initial publication target classification

(VERIFIED from the snapshot; `publication-targets.md`.) 34 candidates: 24 formal Releases and 10 tag-only; 27 analyzable (DETAILED 16, STANDARD 11) and 7 metadata-only (v0.1.0 to v0.1.6, formal Releases without a usable CHANGELOG section). The 10 tag-only versions have no Release object; the dated CHANGELOG heading at the tag commit, its position as newest heading and its unchanged presence in v2.12.0 are the only in-scope signals and all come from one author, so all ten are classified **Tag-only / Release status unknown** (evidence grade `CHANGELOG_CORROBORATED`) and need a human decision before publication. Prereleases (76) and drafts (0 visible, a lower bound) are out of scope. Proposal for metadata-only entries (not implemented, UI untouched): a separate record kind with `analysis_state NOT_ANALYZED`, no analysis fields, fixed non-AI wording, a separate display label, and a Gate rule that such a record carries no analysis content. The Publication Gate is unchanged.

## 9. Regression results

(VERIFIED at `e68b956`; `docs/evidence/phase-1/dual-agent-optimization/regression-results.md`.) Python full 1,242 passed (789 subtests), baseline 1,192; dual 65; new optimization tests 42; pilot evidence 8; WP5 evidence 3; backfill 20; inventory 16; Quality Gate 58; Publication Gate 37; Scheduled Task 31; agentic 41, injection 34, HTTPS 118; past-evidence checks 63; `git diff --check` clean. Site tests not run (UI unchanged).

## 10. Independent review result

A separate review run (`semantic_reviewer`, not one of the six analysis runs):

- Round 1 (`review/review-1.md`): NEEDS_CHANGES, no BLOCKER, 10 findings: 2 MAJOR, 7 MINOR, 1 NOTE. MAJOR 1: records ingested before the change would fail delivery verification (`DUAL_SUMMARY_MISMATCH`). Fixed: an older record without the new block is verified on everything else, a present block must match (test added). MAJOR 2: report said coverage "works in practice" as VERIFIED. Fixed: relabeled, with the unexercised budget rule stated. MINOR/NOTE fixed: run labels, headline coverage row, queue wording, contradictory brief on repository commands, `output/` link or extra file in collection (now refused), budget-excuse regex negative tests, priority of the two coverage-inflation flags, a dangling reference and a `/tmp` label. The reviewer found no forbidden action and no credential access, and recomputed the report numbers against `metrics.json`.
- Round 2 (`review/review-2.md`, a fresh review run on HEAD `dc57760`): **APPROVED**, no BLOCKER or MAJOR. Round 1 fixes confirmed in code, tests and documents; the full suite (1,242 passed) and `git diff --check` re-run by the reviewer; report numbers re-checked against `metrics.json`; no forbidden action and no credential access found. Open MINOR and NOTE items (addressed in documents or accepted): `agent-check` does not warn about broad references or long verbatim runs (agents learn of them at ingest); a record without the new block skips that block's comparison (see `design.md` section 2); the budget-excuse regex is a loose blocking rule with known gaps (`design.md` section 1). Reviewer and author are both AI runs of unknown model; this is not human approval.

## 11. Updated estimate for a full backfill (INFERENCE)

27 analyzable versions need 81 agent runs (3 each; the pilot had 0 revisions, WP5 had 2 per 2 versions). From a two-point linear fit of the pilot (218 s + 4.9 s per CHANGELOG unit; 543 bullets in the 27 versions) agent time is about 8,500 s (2.4 h), without orchestration, retries or human time. The same fit on the review queue (13 + 0.76 per unit) gives about 770 queue entries to judge across the 27 versions, which is the dominant cost and is not smaller than before. 7 metadata-only entries need a contract decision; 10 tag-only versions need a human classification decision. Credits: NOT_MEASURED, so no credit estimate exists. Several queue entries bundle many units, so the 770 figure is a lower bound. Fit quality: two points, one run each, one product; do not treat as a forecast.

## 12. Final HEAD SHA

Reported in the final message of the task (a commit cannot contain its own SHA). Code and tests were last changed in `e68b956`; later commits change documents and review files only.

## 13. GO / NO-GO for full backfill

**NO-GO.** Reasons: credits NOT_MEASURED; human review load not shown to fall (79-entry queue for one release); coverage gain came with longer text and more near-verbatim claims; Integration Agent improvement not shown; two pilot versions, one run each, AI-only judgment, no human fact check; independence is process-level and agents read at least one platform file outside their directory; sub-agent delegation in a Kiro Web Scheduled Task is UNVERIFIED; two backfill defects only surfaced in real use, so more may exist. Conditions to reconsider: a repeated, controlled measurement with credits read from the Usage Dashboard; a re-run of v2.12.0 with the final instructions to test the verbatim and broad-range rules; a human fact check of a sample; human decisions on tag-only versions, metadata-only publication and review capacity; and an explicit human approval of batch size and order.
