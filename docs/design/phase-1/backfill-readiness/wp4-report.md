# WP4 report: limited verification, AI-DLC v2.12.0 re-analysed with the final instructions

Labels: VERIFIED (code, test, command or file), REPORTED (stated by a sub-agent or the orchestrator, not platform-verified), INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

Evidence: `docs/evidence/phase-1/backfill-readiness/wp4/`. `metrics.json` is recomputed by `scripts/backfill_wp4_metrics.py` from the files there (`tests/adp/test_adp_backfill_wp4_evidence.py`). The earlier pilot (`docs/evidence/phase-1/dual-agent-optimization/`) is read, never written.

## 1. Verdict

**WP6: NO-GO.** The Quality Gate is REVIEW (not BLOCK), but two transition conditions are NOT_MET because of fixable issues in the final output: condition 4 (21 of 94 FACT claims repeat more than 200 consecutive source characters, worse than the pilot's 9 of 68) and condition 5 (one ja/en semantic mismatch, `aws-developer-impact-2`). Seven conditions are MET. The orchestrator should launch a separate Integration revision run (section 6), then re-run `dual-collect`, `dual-register-run --revision`, `dual-ingest` and this evaluation.

Nothing was published, delivered, merged or approved. `HUMAN_APPROVED` was not set, `data/site-data/` was not written, no external LLM API was used, no remote write happened. The candidate has `fact_accuracy: UNCONFIRMED_PENDING_HUMAN_REVIEW`. **Human fact checking has not been done.** A REVIEW verdict allows generating a publication candidate; it is not publication approval.

## 2. What was executed (VERIFIED unless marked)

| Step | Result |
|---|---|
| `backfill-init` / `backfill-run --version v2.12.0` | 34 items; v2.12.0 PREPARED (tier DETAILED), commit `a278ff752ef08068e491adaebd191767e4e203d9` (`STAGE1.md`) |
| `analyze-prepare`, `dual-prepare`, `dual-workspace` | Bundle PINNED at the same commit, CHANGELOG lines 4 to 135, 87 units, 37,365 chars, not truncated; prompt_version `agentic-analysis-prompt/v3`; A and B workspaces outside git |
| Agent A, Agent B, Integration | Three separate `subagent_coder` invocations, model UNKNOWN (REPORTED). Outputs validate against the schema |
| `dual-collect` x3, `dual-register-run` x3 | Directory audit "no problems" for A, B and Integration (technical audit only; it does not prove an agent read nothing else) |
| `dual-ingest --local-enable` | accepted=1, dual_refused=0, gate=REVIEW; reason codes `quality.certainty_parity`, `quality.conditions`, `review.unknowns`; no BLOCK check failed |
| `backfill-complete --agent-seconds 920` | status DONE (289 + 244 + 387 s, all REPORTED by the agents); credits NOT_MEASURED |
| `backfill-status` | DONE 1, PENDING 33, FAILED 0; mean 920 s per version (INFERENCE as an estimate) |
| `deliver --expect-dual --local-enable` (dry run, as in the pilot) | `DRY_RUN_OK`, branch `adp/aidlc-release-v2.12.0/0c2cd722`, `pr=None`, no remote write (same branch name as in the pilot dry run; how the suffix is derived was not checked) |
| Duplicate checks | `backfill-run --version v2.12.0` after DONE: `processed=0`; `backfill-init` over the existing state: refused (exit 2) |

Transcripts: `stage3-transcript.txt`, `STAGE1.md`, `STAGE2.md`. Rendered prompts: `prompts/`. Stamps: `stamps.txt`. Workspace hashes: `workspace/`.

Timing (agent-reported / orchestrator wall): A 00:24:07Z to 00:28:56Z (289 s); B 00:24:15Z to 00:28:19Z (244 s); A+B block 00:23:57Z to 00:29:04Z (307 s wall); Integration 00:29:48Z to 00:36:15Z (387 s), wall 00:29:37Z to 00:36:25Z (408 s). Sum of agent seconds 920 (pilot v2.12.0: 645). Credits: NOT_MEASURED.

## 3. Measurements (VERIFIED, deterministic, `metrics.json`)

| Measure | Pilot v2.12.0 (earlier instructions) | WP4 v2.12.0 (final instructions) |
|---|---|---|
| Units / cited / MINOR / NOT_ANALYZED | 87 / 87 / 0 / 0 | 87 / 84 / 3 / 0 |
| HIGH-priority units cited / not analyzed | 46 of 46 / 0 | 46 of 46 / 0 |
| Final claims (FACT / INFERENCE / UNKNOWN) | 74 (68 / 3 / 3) | 102 (94 / 4 / 4) |
| FACT claims repeating more than 200 consecutive source chars | 9 of 68 (longest 414) | **21 of 94 (longest 527)**; A 21, B 21 |
| REFERENCE_UNIT_WITHOUT_CLAIM flags | not computed | 0 (semantic coverage 84 of 87; the other 3 are MINOR) |
| Units cited only via a broad reference | 0 | 0 |
| ja/en parity warnings (negation / condition / hedge / certainty) | 7 / 2 / 2 / 1 | 13 / 5 / 2 / 1 |
| `FACT_HEDGED` | 1 | 3 |
| `JA_EN_TOKEN_MISMATCH` (Integration flag) | 12 | 4 |
| MINOR with reasons (ja and en) | 0 | 3 of 3 (u64, u65, u74) |
| Quality flags in the record | 68 | 91 (66 are `CONDITION_WITHOUT_APPLICABILITY`) |
| Review queue entries (grouped) | 79 | 99 (P1 21, P2 63, P3 15) |
| Quotes (entries / chars of 1,500) / references | 7 / 454 / 62 | 6 / 273 / 80 |
| Integration comparisons | 34 (17 agreement) | 75 (51 agreement, 13 partial, 5 A only, 4 B only, 2 contradiction) |
| Unsupported / unresolved | 0 / 0 | 0 / 0 (REPORTED by Integration) |
| Gate | REVIEW | REVIEW |

The two runs differ in instructions, in model run and in size of the output, so the table is not a controlled before and after (one run each, no repetition). Coverage improved (3 MINOR with reasons, claims now reach 87 of 87 dispositions) while the verbatim measure got worse in absolute and relative terms (22 percent against 13 percent of FACT claims). The Gate's own flag `VERBATIM_RUN_OVER_QUOTE_LIMIT` lists the same 21 claims.

Important change detection: recall is NOT_MEASURED (no ground truth). Proxy: all 46 HIGH-priority units are cited by a claim.

## 4. Transition conditions

| # | Condition | Status | Evidence |
|---|---|---|---|
| 1 | No serious unresolved contradictions | **MET** | 2 CONTRADICTION comparisons, both MINOR and RESOLVED against the cited lines; 0 UNRESOLVED (REPORTED by Integration; resolution records validated by `dual-ingest`) |
| 2 | Unsupported FACTs corrected, removed or turned into UNKNOWN | **MET** | 0 UNSUPPORTED remain; 6 `new_facts` rewritten from A or B with re-read lines; Gate `evidence.fact` PASSED; semantic spot check (section 5, INFERENCE) found no unsupported FACT in 12 of 94 |
| 3 | No important change unanalyzed (undecidable cases state a reason) | **MET** | NOT_ANALYZED 0; 87 of 87 dispositions; HIGH 46 of 46 cited; 3 MINOR each have ja and en reasons, none HIGH; REFERENCE_UNIT_WITHOUT_CLAIM 0 |
| 4 | Verbatim reproduction beyond the project standard fixed | **NOT_MET** | 21 of 94 FACT claims exceed 200 consecutive characters (longest 527); 8 of them are wholly the source sentence. Listed in section 6 |
| 5 | Serious ja/en mismatches fixed | **NOT_MET** | Integration fixed 3 (reported). One remains in the final output: `aws-developer-impact-2` (section 6). The other parity warnings I read (section 5) are heuristic word-level differences, not meaning differences |
| 6 | Quality Gate is not BLOCK | **MET** | REVIEW; 0 BLOCK checks failed |
| 7 | Backfill state management and duplicate prevention work | **MET** | State DONE with attempts 1, agent seconds 920 (REPORTED), credits NOT_MEASURED, `publishable false`, `human_approval NOT_GRANTED`; second `backfill-run` processed 0; re-init refused; the one-version `--version` selection works (added in stage 1, tested) |
| 8 | Required independent execution procedure of the analysis agents satisfied | **MET (process level only)** | A, B and Integration were separate invocations with own workspaces; A and B ran in parallel; each Integration input came from `dual-integration-prepare`; instruction file hash identical in all three workspaces (`43f0d17e...`); directory audits clean. Limits: same sub-agent type, model UNKNOWN, so model independence is not claimed; A read a platform spill file of its own command output and B ran a stray `mkdir -p /tmp/x` (REPORTED); Integration wrote then deleted a scratch file in `/tmp` and did not check every unchanged ja sentence word by word (REPORTED) |
| 9 | Sources and processing within the existing permission and verification scope | **MET** | Only the CHANGELOG of `awslabs/aidlc-workflows` at the pinned commit; `release_notes_body_used false`; no supplement or other source; no external LLM API; no remote write; dry run only; no `HUMAN_APPROVED`; no `data/site-data/` |

## 5. Semantic spot check (INFERENCE, by the evaluating agent, not human fact checking)

Sample: 12 of 94 FACT claims (every 8th in field order: specific-changes-1, 9, 17, 25, 33, 41, 49, applicability-3, how-to-use-6, constraints-5, compatibility-7, compatibility-15), each read against its cited lines (cited text shown up to 700 characters, so the tail of specific-changes-1 and applicability-3 was not seen). All 12 agree with the source in meaning, conditions, numbers and negations, and the ja text matches the en text. Several of the 12 follow the source sentence closely or word for word (specific-changes-25, 33, 41, 49, compatibility-7, compatibility-15), which matches the condition 4 finding. I also read the claims that carry a ja/en parity warning (21 distinct claims), and the 4 `JA_EN_TOKEN_MISMATCH` items. Their warnings come from the word heuristics (for example "no longer" in en against a ja negative verb form, "2,000" against "2,000文字", a code-span parsing artifact in compatibility-16). The one real mismatch is `aws-developer-impact-2`. A sample of 12 cannot show that the other 82 claims are correct.

## 6. Findings for an Integration revision run (not fixed here; agent outputs untouched)

1. **Verbatim (condition 4).** Rewrite in own words so that no run of consecutive characters over 200 remains, keeping exact codes, numbers, versions and negations. Claim ids (longest run in characters): specific-changes-25 (222, whole claim), 33 (225), 34 (284), 38 (259), 42 (242, whole claim), 43 (266, whole claim), 48 (236, whole claim), 49 (225), applicability-1 (202), compatibility-4 (242), 5 (251, whole claim), 6 (231), 7 (201), 8 (311), 11 (230), 12 (240), 13 (267), 14 (223, whole claim), 15 (527, whole claim), 16 (487), security-considerations-1 (300). Both A and B had 21 such claims each, so the revision run cannot rely on either; the instruction rule 7 and item 10 did not stop the copying (UNKNOWN why; the prompt cites them).
2. **ja/en (condition 5).** `aws-developer-impact-2` (INFERENCE): the ja text begins "CI でチーム作業を開く、またはコピーインストールの AI-DLC を使うパイプラインでは", while the en text and the cited line r70 name only a pipeline that uses a copy install. The ja adds a condition that neither the en nor the source states. Fix the ja to match the en.
3. Optional, heuristic only: `FACT_HEDGED` on specific-changes-6, 9 and 38 (check whether a hedge word belongs in INFERENCE) and 66 `CONDITION_WITHOUT_APPLICABILITY` flags (a Gate REVIEW reason, not a defect by itself).

## 7. Not executed or not measured

Human fact checking, Publication Gate, Human Gate, real delivery (NOT_EXECUTED). Credits, recall of important changes, semantic support of all claims (NOT_MEASURED). Repeatability of the result (one run). Model identity (UNKNOWN).
