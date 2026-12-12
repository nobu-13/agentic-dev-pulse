# Dual-agent optimization: cause analysis and design (WP1 to WP3)

Labels: VERIFIED (checked by code, test or command), REPORTED (stated by an AI run or the orchestrator, not platform-verified), INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

Scope: analysis quality, coverage and operating cost of the dual-agent flow (`docs/design/phase-1/dual-agent/`). Nothing here approves a full backfill, publishes anything, sets `HUMAN_APPROVED`, changes the Publication Gate or the Quality Gate rules, or touches the UI. Result of the first independent evaluation, as given: 76/100 CONDITIONAL PASS, full backfill NO-GO.

## 1. WP1: why 13 and 42 CHANGELOG units were NOT_ANALYZED

Source: `docs/evidence/phase-1/dual-agent/wp5/`, recomputed with `src/adp/coverage.py` (VERIFIED, see `metrics.json` in the evidence directory).

| Fact | Value | Status |
|---|---|---|
| Units in the bundles | 64 (v2.11.5), 92 (v2.11.4) | VERIFIED |
| Final output, units cited by a claim / total | 45 / 64 and 44 / 92 | VERIFIED |
| Final output NOT_ANALYZED / MINOR | 13 / 6 and 42 / 6 | VERIFIED (matches the 13 + 42 = 55 of the task) |
| Reference links written by Agent A and Agent B | 0 and 0 (all support by quotes) | VERIFIED |
| Quote characters used by A / B | 1,280 / 1,378 (v2.11.5), 1,490 / 1,330 (v2.11.4) of the 1,500 record budget | VERIFIED |
| Reference links in the Integration output | 45 and 44 | VERIFIED |
| Coverage reasons that name the quote budget | 0 in the final output. The wording is "does not analyze item by item" | VERIFIED |

Cause (INFERENCE from the files, consistent with the WP5 comparison section 5):

1. The instructions describe quotes and reference links, but nothing steers an agent to references. Both agents spent the 1,500-character quote budget and then grouped the remaining units as NOT_ANALYZED with a generic reason. The reason text does not say "budget"; the WP5 report links the two by the numbers. Whether the agents reasoned that way is UNKNOWN (no reasoning trace).
2. The validator accepts a verified reference link as support for a claim and as coverage of the units inside its range (`agentic.covered_units`). The route existed. Computing `range_sha256` by hand and choosing a range cost effort, and no tool listed ranges.
3. The Integration agent used references (45 and 44) and could cover more units, but could not recover the units neither A nor B had analyzed.

Design (all in `src/adp/coverage.py` and the instructions, section M):

| Requirement | Change | Enforced by |
|---|---|---|
| Decouple quote budget from coverage | Instructions section M rules 1 to 4: references carry coverage, quotes only where wording matters. The cap stays: 200 characters per quote, 1,500 per record (`RECORD_QUOTE_BUDGET`, unchanged and tested) | Instruction. The cap itself is a validator rule |
| Use commit-pinned references actively | `WORKSHEET.json` per role lists every unit and ready reference ranges with `range_sha256` (`coverage.reference_plan`, at most 60 lines, inside one heading). `agent-check` prints coverage numbers | Tooling (worksheet and check), instruction (use) |
| Never omit important changes for budget reasons | A `change_coverage` reason that blames the quote budget, quote length or "no room" is a validation error (`coverage.budget_excuse`, patterns in English and Japanese) | Validator (VERIFIED by tests) |
| Prioritize important changes | `coverage.unit_priority`: keyword heuristic (breaking, removed, now fails, exit code, default change, security, migration, AWS terms, heading). HIGH units listed first in the worksheet | Heuristic, not a judgment |
| Distinguish MINOR from NOT_ANALYZED | Instructions rule 5. A HIGH unit that is MINOR or NOT_ANALYZED raises `IMPORTANT_UNIT_MARKED_MINOR` or `IMPORTANT_UNIT_NOT_ANALYZED` (non-blocking, Gate REVIEW) | Flag (VERIFIED by tests). Whether a MINOR is right stays a reader's judgment |
| Do not inflate length or claim count | Rule 8. `BROAD_REFERENCE_COVERAGE` flags units cited only through a reference range of more than 6 units (a range credits every unit inside it, also units its claim does not discuss). `VERBATIM_RUN_OVER_QUOTE_LIMIT` flags FACT claims that repeat more than 200 consecutive characters of their cited lines. Both are non-blocking flags | Flags (VERIFIED by tests) |

Known gaps of the checks (review round 2): the budget-excuse rule is a regex and a blocking rule. It can refuse a legitimate reason that happens to contain words such as limit and quote (for example "Changed default limit for the cap parameter; quotes unaffected.") and it misses paraphrases ("Quote allowance exhausted."). The pilot never exercised it. `agent-check` does not warn about broad references or long verbatim runs, so agents learn of those flags only at ingest.

Limits. A cited unit is a mechanical fact (a claim cites a line or a range that includes it). It does not show that the claim is right or that it discusses the unit. The priority list can miss an important change and mark an unimportant one HIGH (on the WP5 bundles it marks 41 of 64 and 49 of 92 units HIGH, so it ranks poorly: INFERENCE that it helps ordering only a little). Recall of important changes is NOT_MEASURED: no ground truth exists.

## 2. WP2: Integration Agent and human review load

Observed in WP5 (VERIFIED counts from files): 18 and 27 review items by the WP5 definition (UNKNOWN + INFERENCE + NOT_ANALYZED groups); the Gate raised 20 quality flags per version. Two problems are visible in the files: merged claims lose condition words, and the comparison calls claims AGREEMENT whose code or number tokens differ (see below).

Changes:

| Requirement | Change | Enforced by |
|---|---|---|
| Merge semantically duplicate claims | Instructions section N.1; `DUPLICATE_FINAL_CLAIMS` flag for near-identical final claims (word-set Jaccard 0.8 or more); checklist item SC11 | Flag, checklist (an answer YES is an assertion, not a check) |
| Preserve applicability and exceptions | Section N.2; `CONDITION_DROPPED` flag when a strong condition word (only, unless, except, require) of a mapped A or B claim is absent from the merged final claims | Flag (heuristic) |
| Material contradiction against wording difference | Section N.3, requirement text, checklist item SC12; `AGREEMENT_DETAIL_MISMATCH` flags an AGREEMENT whose A and B claims differ in code spans, numbers or negation; `CONTRADICTION_POSSIBLY_WORDING_ONLY` flags a MINOR contradiction between near-identical wording | Flags (heuristic) |
| Exclude unsupported claims | Unchanged rule (UNSUPPORTED is dropped). The queue lists every dropped claim so a human can check the drop | Existing validator |
| ja/en consistency | `JA_EN_TOKEN_MISMATCH` flags code spans or numbers that differ between ja and en of one claim; existing parity flags stay | Flag (heuristic) |
| Prioritize items for human judgment | `integration_checks.review_queue`: every item, grouped by reference (claim id, comparison id or section), ordered P1 (facts, conditions, contradictions, new facts) to P4 (form). Stored in the record under `source_metadata.dual_analysis.integration_checks` and re-verified at delivery | Deterministic |

Not done on purpose: no flag was turned into a blocker, no Gate threshold changed, no item is removed from review because it is minor. The queue length is the number of things to judge. It is **not comparable** with the WP5 count (18 and 27), which counted fewer kinds of item. On the WP5 outputs the new definition gives 70 and 61 entries (VERIFIED, `metrics.json`), the same files counted the old way give 18 and 27. Any claim that the Integration Agent now needs fewer review items must compare like with like; the pilot does not show that (see `pilot-report.md`).

Records ingested before this change have no `integration_checks` block (and, by the same rule, a new record whose block was deleted passes the delivery comparison for that block; a version marker on new records would close this gap and was not added, so a deleted block is detectable only by comparing against a fresh ingest). Delivery verification still compares everything else for them (hashes, agents, comparison counts, attestation, revisions) and does not invent the block; a record that carries the block must match it (VERIFIED by a test). Old integration outputs stay valid: the checklist the Integration agent must answer is the one carried by its own integration input (SC1 to SC10 for old inputs, SC1 to SC12 for new ones; VERIFIED by a test).

## 3. WP3: agent workspaces

Module `src/adp/workspace.py`; CLI `dual-workspace`, `agent-check`, `dual-collect`. No new sandbox infrastructure.

| Constraint | Technically enforced | Instruction only |
|---|---|---|
| Analysis agents get the input bundle and instructions only | Yes: the builder copies only the bundle, the instruction file, the schema and a worksheet derived from the bundle (VERIFIED by `test_workspaces_hold_only_the_bundle_and_instructions`) | Reading anything else the platform lets the agent read |
| The other agent's output is not given | Yes for what is handed over: A and B directories never contain it; the audit rejects unknown files and any input file holding another role's run id or output hash. The Integration directory is built from the integration input only after both runs are registered | Not opening the sibling directory (it exists on the same file system) |
| Separate working directory per agent | Yes: `agent-A`, `agent-B`, `integration` under a root outside the shared `--out`; the root inside `--out` is refused | The agent staying in it |
| Outputs enter the shared directory only after an audit | Yes: `dual-collect` audits (unknown files, changed inputs, markers; an `output/` entry that is a link, a directory or not named `<update_id>.json` is refused) and copies the single output file | That the agent wrote nowhere else |
| Validator returns only necessary error info | Yes: `agent-check` prints at most 25 errors of at most 240 characters, replaces absolute paths, prints no source text, validator code, manifest or other role's run id | An agent can still read `src/adp` if it chooses |
| Do not list `/tmp` | No | Yes (brief and prompt) |
| Do not probe credentials or environment variables; never open a file that looks like a credential (for example `access_token`) | No | Yes. A file named `access_token` exists in the sandbox `/tmp` (REPORTED by the orchestrator from one directory listing and one process list, not re-checkable by a reviewer; its content was not read). Nothing prevents an agent from opening it |
| Do not view validator source unnecessarily | No (the source is in the repository the agents run from) | Yes. `agent-check` makes it unnecessary |
| Independence of model, context, agent | No | Not claimed |

Full isolation is not claimed. All roles run on one machine, one file system and one OS user. A sub-agent run inherits whatever file access the platform gives it. The audit shows what the operator handed over, not what the agent read.

Finding about the shared platform (VERIFIED): every bash call of this orchestrator ran inside a fresh sandbox whose `/tmp` is empty except a read-only `access_token` mount (the process list of one call showed the mount; its content was not read). A file written to `/tmp` in one call was gone in the next call and was not visible to a sub-agent either. Only `/projects/sandbox` persists. The work directories were therefore placed under `/projects/sandbox/adp-work/`. They are visible to every run that lists `/projects/sandbox`.

Another finding (REPORTED by the agent, v2.12.0 Agent B): the platform saved an oversized command output under `/projects/.kiro/sessions/.../tool-outputs/` and the agent opened that file. It was the agent's own command output, not another role's. The path is outside the workspace and shows that platform files outside the directory are reachable.
