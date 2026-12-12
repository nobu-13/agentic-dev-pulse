# Pilot: AI-DLC v2.12.0 and v2.10.0 (WP4 and WP5)

Labels: VERIFIED (checked by code, test, command or file), REPORTED (stated by a sub-agent or recorded by the orchestrator, not platform-verified), INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

Evidence: `docs/evidence/phase-1/dual-agent-optimization/` (`metrics.json` is recomputed by `scripts/dual_pilot_metrics.py` from the files there; `tests/adp/test_adp_dual_optimization_evidence.py` checks that). Nothing was published, delivered, merged or approved. `HUMAN_APPROVED` was not set, `data/site-data/` was not written, no Scheduled Task was registered, no external LLM API and no AWS resource was used.

## 1. Targets and selection

| | Version | Class | Tier (rule: `backfill.classify_tier`) | Why |
|---|---|---|---|
| 1 | v2.12.0 | FORMAL_RELEASE (published 2026-12-09T19:57:33Z) | DETAILED (breaking marker) | Latest formal release. Re-confirmed at run time: a fresh Inventory Snapshot at 2026-12-10T08:51:05Z (status COMPLETE) lists v2.12.0 as the latest formal version, and the Releases API shows no newer non-prerelease (VERIFIED). 87 CHANGELOG units, 8 chunks, 37,365 characters. |
| 2 | v2.10.0 | FORMAL_RELEASE (2026-09-24) | STANDARD (no breaking marker, 0 Added/Features bullets) | Representative STANDARD formal Release. The four STANDARD formal Releases have 2, 7, 7 and 8 bullets (v1.0.1, v2.8.1, v2.8.2, v2.10.0). v2.10.0 is the largest and the most recent one, so it is closest to the current product. It has 9 units, which is small next to v2.12.0. It represents the STANDARD tier, not the median size of all 27 analyzable versions. |

Only existing permitted sources were used: GitHub Releases metadata, tags and `CHANGELOG.md` of `awslabs/aidlc-workflows` (the three ELIGIBLE sources of the package). No supplement, no Release Notes body, no Kiro site, no issue or pull request. Nothing out of scope was needed, so no STOP was triggered.

## 2. What was executed and confirmed

| Step | Result | Status |
|---|---|---|
| Inventory Snapshot (`inventory`) | COMPLETE, 110 versions: 24 formal Releases, 76 prereleases, 10 tag-only candidates, 27 analyzable, 7 metadata-only, 0 draft visible (lower bound, unauthenticated). Same counts as the earlier snapshot | VERIFIED |
| Target selection (`backfill-init --version v2.12.0 --version v2.10.0`, `backfill-run`) | 2 items, tiers DETAILED and STANDARD, work items written | VERIFIED |
| Pinned commit | `analyze-prepare` bundles `pin_status PINNED`: v2.12.0 at `a278ff752ef08068e491adaebd191767e4e203d9`, v2.10.0 at `2a883858f5483bce3b48f43b8f6d3ca2c042d6ae`. Both equal the commits in the snapshot. `backfill-complete` re-checks the commit and the CHANGELOG section hash | VERIFIED |
| Agent A, Agent B, Integration | 6 separate sub-agent invocations (3 per version), each given only its prompt and its own working directory. Model names UNKNOWN. All six used the same sub-agent type (`context-gatherer`, a read-only configuration that the prompt explicitly authorized to write one output file). Same type means model independence is not claimed | REPORTED (runs); VERIFIED (outputs exist and validate) |
| Quality Gate | Both updates accepted by `dual-ingest` (0 refused). Gate verdict REVIEW for both. v2.12.0: `quality.certainty_parity`, `quality.conditions`, `review.unknowns`. v2.10.0: `quality.certainty_parity`, `review.unknowns` | VERIFIED |
| Processing state | `backfill-state.json`: PENDING, IN_PROGRESS, PREPARED, DONE per item with attempts, credits (NOT_MEASURED) and agent seconds (REPORTED) | VERIFIED |
| Resume | An interruption was **simulated** by setting an item to IN_PROGRESS in the state file. The next `backfill-run` picked it up first (attempts 2) | VERIFIED for the code path; a real killed process was NOT_EXECUTED |
| Duplicate prevention | A `backfill-run` after both items were DONE processed 0 items. `backfill-init` over an existing state is refused (see defect 2) | VERIFIED |
| Publication-candidate generation | `deliver --expect-dual` in dry-run mode reports `DRY_RUN_OK` with branch names `adp/aidlc-release-v2.10.0/a4e24f0d` and `adp/aidlc-release-v2.12.0/0c2cd722` and no pull request; no remote write. Both state entries are DONE with `publishable false`, `publication_gate NOT_EXECUTED`, `human_approval NOT_GRANTED` | VERIFIED |

Not executed: any real delivery, publication, the Publication Gate on this data, Human Gate.

### Defects the pilot found (both fixed, with tests)

1. `backfill-complete` compared the item's `input_sha256` (a hash of snapshot facts) with the bundle's `input_sha256` (a hash of the whole bundle). They can never be equal, so every real item became FAILED. The earlier synthetic tests had built both from the same value and hid it. Fix: the item stores the snapshot `section_sha256`; completion recomputes the CHANGELOG section hash from the bundle lines and checks the fixed commit. First pass evidence: `backfill/backfill-state-failed-first-pass.json`.
2. `backfill-init` over an existing state replaced every DONE item with PENDING, so the same versions would have been analyzed again. It now refuses.

A third observation, not a defect fixed here: the `backfill-status` estimate of wall time used the span between first start and completion, which is about one second when deterministic stages are re-run. `backfill-complete --agent-seconds` now records the agent-reported seconds and the estimate prefers them.

After the code changes, `dual-ingest` was re-run on both runs (deterministic, no model). The stored record check at delivery recomputes the derived checks, so a code change to those checks invalidates records ingested earlier until they are re-ingested (VERIFIED: v2.10.0 failed with `DUAL_SUMMARY_MISMATCH` after the broad-reference change until re-ingested).

## 3. Independence and side channels

REPORTED by the agents, unverifiable: every run said it read only the files of its directory. Exceptions they named: v2.12.0 Agent A and B and the Integration run imported `adp.pinning.range_sha256` (allowed by the brief); v2.12.0 Agent B ran `inspect.signature` on it and opened an oversized-output spill file that the platform wrote under `/projects/.kiro/sessions/.../tool-outputs/` (its own command output); all ran `agent-check` from the repository directory. No run reported listing `/tmp`, reading environment variables or touching a credential. The orchestrator never opened `/tmp/access_token`.

A and B ran in parallel in separate invocations. Neither was handed the other's output. Agent A finished about 33 s before Agent B (v2.12.0: 09:01:12 against 09:01:45), so A's output existed in A's directory during the end of B's run, and nothing prevented B from reading it (REPORTED: it did not). This is process independence only. Both received the same bundle and the same instruction text and used the same sub-agent type; agreement between A and B stays weak evidence of correctness. The prompt texts are in `prompts/`; each workspace records the sha256 of the instruction file it was given (`pilot/<version>/workspace/*/WORKSPACE.json`).

Instruction versions: the v2.10.0 runs used the instruction file before the "narrowest range" sentence and the verbatim rule were added. The v2.12.0 runs had the "narrowest range" sentence but not the verbatim rule (rule 7, added after the pilot because of the finding below). So the pilot does not test the final instructions.

## 4. Measurements (WP5)

Method: `scripts/dual_pilot_metrics.py`, same functions for the pilot and for the WP5 baseline files. Deterministic numbers are VERIFIED. Claim classes (agreement, contradiction, unsupported) are the Integration agent's own judgment (REPORTED).

**Comparison conditions and limits. This is not a before and after comparison of one input.** The baseline is v2.11.5 and v2.11.4 (WP5, older instructions, no worksheet, 5 invocations for two versions). The pilot is v2.12.0 and v2.10.0 (new instructions, worksheet, 3 invocations per version). Different versions, different sizes, a different run date, unknown model and unknown model version, one run each, no repetition. No statistical statement is possible. v2.10.0 has 9 units and says little about large releases.

### 4.1 CHANGELOG item coverage (numerator / denominator, final analysis)

| Run | Units cited by a claim | MINOR | NOT_ANALYZED | Unmapped |
|---|---|---|---|---|
| WP5 v2.11.5 (baseline) | 45 / 64 | 6 | 13 | 0 |
| WP5 v2.11.4 (baseline) | 44 / 92 | 6 | 42 | 0 |
| Pilot v2.12.0 | 87 / 87 | 0 | 0 | 0 |
| Pilot v2.10.0 | 9 / 9 (5 of the 9 only through one 9-unit reference range) | 0 | 0 | 0 |

NOT_ANALYZED reasons: baseline, the generic "does not analyze item by item" (VERIFIED by file); pilot, none to give (0 units). Units whose coverage reason blames the quote budget: 0 in all four finals.

Agent outputs before integration, units cited / total: A 37/64, B 39/64 (v2.11.5); A 36/92, B 36/92 (v2.11.4); pilot A 87/87 and B 85/87 (2 MINOR) for v2.12.0; A 9/9 and B 9/9 for v2.10.0. A and B wrote 42 and 61 reference links for v2.12.0 and 0 in the baseline.

**Reading the coverage number.** "Cited" means a claim cites a line or a reference range that includes the unit. A range credits every unit inside it. In the pilot, units credited only through a reference over more than 6 units: v2.12.0 A 7, B 0, final 0; v2.10.0 A 5, B 5, final 5 (the single range over all 9 units). So the pilot coverage is an upper bound, and for v2.10.0 it is mostly an upper bound. For v2.10.0 the instruction to cite the narrowest range was not yet in the instructions the agents had. Whether each claim discusses its units is NOT_MEASURED beyond the spot check in 4.4.

### 4.2 Important-change detection

Recall is NOT_MEASURED: no ground-truth list of important changes exists. Proxy only: units that the keyword heuristic marks HIGH and that a claim cites: pilot v2.12.0 46/46, v2.10.0 5/5; baseline 31/41 and 26/49. Claims that mention an exit code: 16 (v2.12.0), 0 (v2.10.0); baseline 14 and 10. The heuristic marks 41 of 64 units HIGH for v2.11.5, so it separates little. This proxy cannot show that the important changes were found, only that no HIGH unit was left out of the cited set.

### 4.3 Claims, evidence, size

| Run | FACT / INFERENCE / UNKNOWN (final) | Quote chars of 1,500 | Reference links | Body text ja+en chars | en body / CHANGELOG chars (guideline 0.5 to 0.7) |
|---|---|---|---|---|---|
| WP5 v2.11.5 | 53 / 10 / 4 | 1,461 | 45 | 26,696 | 0.657 |
| WP5 v2.11.4 | 51 / 9 / 5 | 1,325 | 44 | 25,618 | 0.510 |
| Pilot v2.12.0 | 68 / 3 / 3 | 454 | 62 | 44,301 | 0.822 |
| Pilot v2.10.0 | 20 / 8 / 3 | 401 | 1 | 7,666 | 2.715 (the section has 2,456 characters) |

The pilot final texts are longer relative to their source than the baseline (VERIFIED). Per CHANGELOG unit the increase is smaller than the raw total: 44,301 / 87 = 509 characters per unit against 26,696 / 64 = 417 (+22%). Coverage rose and so did length, which the task asked not to inflate. This is a finding, not a goal reached: the coverage gain came with 66% more ja+en characters in total for v2.12.0 than WP5 v2.11.5 had, 22% more per unit (different versions, so only indicative). The size guideline of section H of the instructions is an indicator and was not enforced.

Unsupported claims: 0 comparison items classified UNSUPPORTED in both pilot runs (baseline 1 in v2.11.5). The v2.10.0 Integration reported rewriting one A claim as unsupported ("still accepted") inside a merged item (REPORTED). Contradictions: 1 MINOR in v2.12.0 (A stated use cases from lines 8 and 20, B wrote UNKNOWN; the Integration kept A and recorded a new fact, REPORTED), 0 in v2.10.0.

### 4.4 Semantic support and closeness to source

Semantic support (INFERENCE, my reading, AI, not human fact checking): I checked 16 final FACT claims against their cited text (v2.12.0: 11 of 68, every 6th; v2.10.0: 5 of 20, every 4th). For 6 of them I read the whole cited line, for the rest the first 260 characters. 0 were unsupported by the text I read. Observations: v2.12.0 `compatibility-6` is a near-verbatim copy of its source line; v2.10.0 `specific-changes-9` cites a 9-unit range for a single bullet. ja was not checked. A sample of 16 cannot detect an error rate below about 15 to 20%.

Closeness to source (VERIFIED by `scripts/dual_pilot_metrics.py`): FACT claims whose en text repeats more than 200 consecutive characters of the cited lines: pilot v2.12.0 9 of 68 (longest 414 characters), v2.10.0 1 of 20 (209); baseline 3 of 53 (281) and 4 of 51 (452). So decoupling coverage from the quote budget did not remove the incentive to copy, and the rate is somewhat higher in the pilot. The quote cap constrains quotes only; a claim can carry long upstream text. Response: `VERBATIM_RUN_OVER_QUOTE_LIMIT` flag and instruction rule 7 (not re-tested with agents).

### 4.5 ja/en consistency

Mechanical proxy (same code spans and same numbers in ja and en per claim, VERIFIED, not a semantic check): final 54/74 = 73.0% (v2.12.0), 28/31 = 90.3% (v2.10.0); baseline 86.6% and 83.1%. The pilot v2.12.0 value is lower. The Integration run said the differences are digits against number words and did not re-read every ja sentence (REPORTED). Semantic ja/en agreement is NOT_MEASURED. The Integration reported 1 and 2 ja/en issues, both resolved.

### 4.6 Human review items

| Run | WP5 definition (UNKNOWN + INFERENCE + NOT_ANALYZED groups) | Review queue entries (new definition, one per reference) | of which P1 / P2 / P3 | Gate quality flags in the record |
|---|---|---|---|---|
| WP5 v2.11.5 | 18 | 70 | 14 / 31 / 25 | 63 |
| WP5 v2.11.4 | 27 | 61 | 19 / 23 / 19 | 45 |
| Pilot v2.12.0 | 6 | 79 | 15 / 54 / 10 | 68 |
| Pilot v2.10.0 | 11 | 20 | 1 / 2 / 17 | 9 |

The baseline rows of the queue and of the flag column are computed now by the current functions over the WP5 final files, so they include the flag kinds added by this work; the WP5 documents counted 20 flags per version because the Gate summary shows at most 20. By the old definition the pilot needs fewer items, because there are no NOT_ANALYZED groups. By the new definition the queue is not smaller: v2.12.0 has 79 entries, driven by 54 `CONDITION_WITHOUT_APPLICABILITY` flags (the baselines had 30 and 25). Each entry is one reference (a claim id, a comparison id or a section such as `change_coverage`). All codes of a reference are kept, but only the detail text of its highest-priority code is shown; the full flags stay in `integration_flags` and in the record's `quality_flags`. A plausible reason (INFERENCE) is that wider coverage brings more source lines with condition words, and the heuristic wants an applicability item that cites the same unit. Nothing in the Gate was loosened, so the flags were not reduced. **The Integration Agent improvement is not shown by the pilot:** the integration flags (`AGREEMENT_DETAIL_MISMATCH` 13 and 1, `JA_EN_TOKEN_MISMATCH` 12 and 3, `CONDITION_DROPPED` 2 and 0) show that the issues the new checks look for still occur. Whether the new instructions changed that is NOT_MEASURED (no run with the old Integration instructions on the same input).

### 4.7 Runs, time and credits

| | v2.12.0 | v2.10.0 | Status |
|---|---|---|---|
| Agent invocations (A, B, Integration) | 3 | 3 | REPORTED (the orchestrator started them; the platform gave no run record). Validator-feedback revisions: 0 (REPORTED: each agent fixed its output with `agent-check` before the first registration; `agent-check` calls are not logged) |
| Extra invocations outside the analysis | 2 capability probes of the sub-agent tool (no analysis content) | | REPORTED |
| Agent A | 200 s (08:57:52 to 09:01:12) | 75 s | REPORTED (agent `date -u`) |
| Agent B | 228 s | 51 s | REPORTED |
| Integration | 217 s | 136 s | REPORTED |
| Sum of agent time | 645 s | 262 s | REPORTED; total 907 s (15.1 min) |
| Wall clock A and B block (parallel) | 252 s | 95 s | VERIFIED (orchestrator stamps) |
| Wall clock Integration block | 238 s | 160 s | VERIFIED |
| Kiro credits | NOT_MEASURED | NOT_MEASURED | The platform reported none and no Usage Dashboard access exists in this session |

WP5 reference (REPORTED earlier): A 445 s, B 440 s, 2 revisions 68 s and 64 s, Integration 812 s, 1,829 s for two versions, 5 invocations. Not comparable: other versions, A and B ran one after the other, a revision loop, no `agent-check`. The pilot used 6 invocations for two versions (3 each) against 5 in WP5, and zero revisions. Credits per invocation are UNKNOWN, so cost cannot be compared. The credit procedure for a human is in `credits-procedure.md`.

## 5. What this pilot does and does not show

- It shows (VERIFIED): the real commands run end to end on real data; the agents wrote verified reference links (62 in the v2.12.0 final) and the validator accepted them as support, so mechanical citation of every unit works. Two backfill defects existed and are fixed; processing state, resume (simulated interruption) and duplicate prevention behave as designed.
- It does not show: that the coverage is meaningful (NOT_MEASURED beyond a 16-claim spot check; cited counts are upper bounds), and it did not exercise the budget-excuse rule, because no unit ended NOT_ANALYZED, so there was nothing to refuse (NOT_EXERCISED by the pilot; covered by unit tests only).
- It also does not show: that the analysis is more accurate, that review load fell, that the Integration instructions improved the merge, or that the result generalizes. One run each, two versions, AI-only judgment, unknown models.
- New risks found: reference-based coverage can be inflated by broad ranges; claims copy long source runs; condition flags grew with coverage; ja/en token parity was lower.
