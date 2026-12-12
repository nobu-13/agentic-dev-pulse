# WP4 report: limited verification, AI-DLC v2.12.0 re-analysed with the final instructions

Note: sections 1 to 7 are the first-pass evaluation and are kept unchanged. Section 8 records the Integration revision run and its re-evaluation; its verdict supersedes section 1.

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

## 8. Revision 1: Integration revision run and re-evaluation

Evidence: `docs/evidence/phase-1/backfill-readiness/wp4-rev1/` (first-pass `wp4/` is unchanged). `metrics.json` is recomputed by `scripts/backfill_wp4_metrics.py` from the files there (`tests/adp/test_adp_backfill_wp4_evidence.py`). The deterministic claim check is `claim-check.py` with its output `claim-check.json`.

### 8.1 Verdict

**WP6: GO** (INFERENCE, based on the nine conditions below; all nine MET). The Quality Gate is still REVIEW (not BLOCK). Not done: human fact checking, Publication Gate, Human Gate, delivery. `HUMAN_APPROVED` is not set, `data/site-data/` was not written, no external LLM API was used, nothing was pushed. The candidate stays `fact_accuracy: UNCONFIRMED_PENDING_HUMAN_REVIEW`. GO means the instructions and flow are ready for the WP6 backfill planning, not that v2.12.0 content is approved.

### 8.2 What was executed (VERIFIED unless marked)

| Step | Result |
|---|---|
| Revision agent | One separate invocation (`subagent_coder`, model UNKNOWN). Agent-reported 2026-12-11T00:46:05Z to 00:46:54Z (49 s); orchestrator wall 00:45:49Z to 00:47:06Z (77 s). The agent reported: en text of the 21 listed claims rewritten (compatibility-16 twice), ja unchanged, the extra CI clause removed from ja of aws-developer-impact-2, no VERBATIM warning, 10 SEMANTIC_PARITY differences judged as wording or number formatting (REPORTED). It did not reopen the raw CHANGELOG lines for all 21 rewritten claims and wrote an empty stray file `/tmp/x.py` (REPORTED) |
| `agent-check` on the revision workspace | `ok: true`, no verbatim warning; coverage 84 of 87, 3 MINOR, 0 NOT_ANALYZED |
| `dual-collect` | audit "no problems" (technical audit only) |
| `dual-register-run --revision` | session `subagent_coder-INTEGRATION-v2.12.0-rev1`, reason "validator feedback: 21 verbatim runs over 200 characters and one ja/en difference in aws-developer-impact-2" |
| `dual-ingest --local-enable` | accepted=1, dual_refused=0, gate=REVIEW (same reason codes as the first pass: `quality.certainty_parity`, `quality.conditions`, `review.unknowns`); 0 BLOCK checks failed |
| `backfill-complete --revision --agent-seconds 969` | DONE; `candidate.out_dir` is `work-rev1`; the first-pass candidate, finish time and 920 s are kept in `revisions[0]`; `publishable false`, `human_approval NOT_GRANTED`; credits NOT_MEASURED |
| `backfill-status` | DONE 1, PENDING 33, FAILED 0; mean 969 s per version (INFERENCE as an estimate) |
| `deliver --expect-dual --local-enable` dry run | `DRY_RUN_OK`, `pr=None`, no remote write |
| Duplicate check | `backfill-run --version v2.12.0` after the revision: `processed=0`, state file unchanged |

Agent seconds: 289 + 244 + 387 + 49 = 969 (all REPORTED by the agents). Credits NOT_MEASURED. Transcript: `stage5-transcript.txt`.

### 8.3 Measurements (VERIFIED, `metrics.json`; first pass in brackets)

| Measure | Revision 1 |
|---|---|
| FACT claims over 200 consecutive source characters | **0 of 94** [21 of 94]; longest run 194 [527] |
| FACT claims with a run of 25 or more words | 20 [41]; longest word run 38 [94] |
| Claims (FACT / INFERENCE / UNKNOWN), units cited, MINOR, NOT_ANALYZED | 102 (94 / 4 / 4), 84 of 87, 3, 0 (unchanged) |
| Comparison classes | unchanged (75; 51 agreement, 13 partial, 5 A only, 4 B only, 2 contradiction) |
| Changed fields in `final_output` | exactly 22: en of the 21 claims, ja of aws-developer-impact-2. Everything else, including A, B, the comparison and `new_facts`, is byte-identical (tested) |
| Quality flags | 92 [91]; `VERBATIM_RUN_OVER_QUOTE_LIMIT` gone; `FACT_HEDGED` 4 [3], `HEDGE_PARITY` 3 [2] |
| `JA_EN_TOKEN_MISMATCH` / `CONDITION_DROPPED` (Integration flags) | 4 / 3 [4 / 2] |
| Review queue | P1 22, P2 62 [P1 21, P2 63] |
| Gate | REVIEW, 0 BLOCK failures |

The longest run of 194 is below the limit of 200 by 6 characters, so the margin is small. The measure is a heuristic over the cited lines (en only), not a copyright or originality judgement (INFERENCE).

Flag changes: `FACT_HEDGED`/`HEDGE_PARITY` on specific-changes-38 disappeared (the en "may not read" became "has no permission to read"). New ones on compatibility-12 (the word "appears" in "a new file therefore appears", a false positive of the hedge word list) and compatibility-15 (en "may be", source "can read", ja "なりうる"; the Japanese hedge list does not contain that form). Both are Gate REVIEW items at P3, not changes in meaning (INFERENCE).

### 8.4 Check of the 21 rewritten claims and the aws-developer-impact-2 ja

Because the revision agent did not reread the raw lines, I checked every one against its cited lines and against the first-pass claim.

Deterministic (VERIFIED, `claim-check.json`): for each of the 21 claims, the sets of numbers, code spans and `exit N` phrases of the first-pass en, the new en and the cited lines were compared, as were negation and condition words. Results: evidence refs, kind, scope and the cited line text are identical for all 21; ja is byte-identical; numbers and code spans: none lost or added relative to the first-pass en (the only differences are `exited 4` / `exited 1` becoming `exit 4` / `exit 1` in compatibility-5 and -15, and the code-span formatting of `/aidlc` in compatibility-8, which was already in the first-pass en as a code span). Negation and condition words changed in 19 claims (wording: "no longer" to "stops", "instead of" to "Before, ...", "when" to "if", and similar); they are word lists, so each was read (below). Between new en and ja the numbers and code spans agree (the only unmatched item is "1" in ja of compatibility-7 and -12, which is "1人" and "1行" for "one person" and "one more line").

Own reading, each new en against the cited lines and the ja (INFERENCE, not human fact checking): all 21 keep the numbers, versions, commands, exit codes, negations and conditions of the cited lines, and the ja says the same as the new en. Drifts that I would call minor wording, not meaning changes:

- compatibility-16: the new en groups the dropped names under labels ("Git and SSH:", "Bun and Node:", "Certificates and OpenSSL:", "Others:") that neither the source nor the ja has, and says "AI-DLC now drops these names" where the source and the ja say the names "include" these (a list that may not be complete). All names are present.
- specific-changes-34: en "rerun the installer"; the source and the ja say "run the installer".
- specific-changes-49: en "Esc ends the wait"; the source says "Esc still ends the wait" (the word "still" was dropped in the first pass of the ja too).
- specific-changes-33 and compatibility-12: "AI-DLC-managed section" where the source says "AI-DLC's part" (the ja uses the same word as the new en).
- specific-changes-38: "delete your own recorded files" where the source says "your own files it recorded" (who recorded them is less explicit; ja the same).
- compatibility-7: "AI-DLC 2.11 cannot read State Version 9" where the source says it "does not read" (ja "読めない", unchanged).

aws-developer-impact-2: the ja now reads "コピーインストールの AI-DLC を使うパイプラインでは、AWS 認証情報など、プロジェクトの `.env` だけに置いた変数が ... 届かなくなる可能性がある", which matches the en and the cited line r133 (the CI condition is gone). The example "AWS credentials" is not in r133; it is in en and ja alike and was in the first pass, so it is not a ja/en mismatch (INFERENCE; it is an inference about impact that a human reviewer should look at).

Not rechecked: the other 73 FACT claims were not changed by the revision (byte-identical); their first-pass spot check (section 5, 12 claims) stands. The 21 reading check is a single reviewer pass by an AI agent.

### 8.5 Transition conditions after revision 1

| # | Condition | Status | Evidence |
|---|---|---|---|
| 1 | No serious unresolved contradictions | **MET** | Comparisons unchanged: 2 CONTRADICTION, both RESOLVED, 0 UNRESOLVED (REPORTED by Integration; validated by `dual-ingest`) |
| 2 | Unsupported FACTs corrected, removed or turned into UNKNOWN | **MET** | 0 UNSUPPORTED; Gate `evidence.fact` PASSED; the 21 rewrites checked against their lines (section 8.4, INFERENCE); the rest is unchanged from the first pass |
| 3 | No important change unanalyzed | **MET** | Unchanged: NOT_ANALYZED 0, HIGH 46 of 46 cited, 3 MINOR with ja and en reasons, 84 of 87 cited |
| 4 | Verbatim reproduction beyond the standard fixed | **MET** | 0 of 94 FACT claims over 200 consecutive characters (longest 194), `agent-check` has no verbatim warning, the Gate flag is gone. Margin is small and 20 claims still have a run of 25 or more words |
| 5 | Serious ja/en mismatches fixed | **MET** | aws-developer-impact-2 fixed; no new mismatch found in the 21 rewritten claims (section 8.4); the heuristic `JA_EN_TOKEN_MISMATCH` count is 4 as before; minor drifts above remain |
| 6 | Quality Gate is not BLOCK | **MET** | REVIEW, 0 BLOCK checks failed |
| 7 | Backfill state management and duplicate prevention work | **MET** | `backfill-complete --revision` replaced the DONE record, kept the earlier candidate in `revisions`, agent seconds 969, credits NOT_MEASURED, `publishable false`; `backfill-run` after the revision `processed=0` |
| 8 | Required independent execution procedure satisfied | **MET (process level only)** | The revision ran as its own invocation in a fresh workspace built by `dual-workspace` from the current instructions; A and B outputs byte-identical to the first pass. Limits: same sub-agent type, model UNKNOWN; the agent did not reread all raw lines (compensated by section 8.4) and wrote a stray empty `/tmp/x.py` (REPORTED) |
| 9 | Sources and processing within the existing scope | **MET** | Same pinned CHANGELOG only; no external LLM API; dry run only; no `HUMAN_APPROVED`; no `data/site-data/` |

### 8.6 Still open for a human or later work

Human fact checking of the candidate, Publication Gate and Human Gate (NOT_EXECUTED). Credits and recall of important changes (NOT_MEASURED). Repeatability (one first pass plus one revision). Model identity (UNKNOWN). Optional: the 4 `FACT_HEDGED` flags and the 66 `CONDITION_WITHOUT_APPLICABILITY` flags.
