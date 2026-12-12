# Before and after: AI-DLC v2.11.5 and v2.11.4 re-analysis

Labels: VERIFIED (counted from the files), INFERENCE, UNKNOWN, NOT_EXECUTED.

Fact accuracy of both analyses: **UNCONFIRMED_PENDING_HUMAN_REVIEW**. The AI cross-check is in `verification.md` (same agent family, model identity UNKNOWN, not an independent-model check). Human fact check: **NOT_DONE**. This file contains the analyst's own comparison, so it is a review aid, not a measurement of accuracy.

## Setup

| Item | Before | After |
|---|---|---|
| Evidence | `docs/evidence/phase-1/functional/aidlc-agentic/` (unchanged) | `docs/evidence/phase-1/quality-integration/aidlc-reanalysis/` |
| Prompt | `agentic-analysis-prompt/v1` | `agentic-analysis-prompt/v2` |
| Input | 60 non-blank lines, each cut at 200 characters | Whole lines in 6 chunks per version, 6000 characters per chunk, 30000 per bundle |
| v2.11.5 input read | 60 of 100 lines (VERIFIED, old README) | 75 of 75 non-blank lines (lines 4 to 102), no unanalyzed range |
| v2.11.4 input read | 60 of 144 lines | 78 of 107 non-blank lines (lines 104 to 209). Lines 211 to 246 (29 lines) outside the budget, recorded as unanalyzed |
| Chunk coverage and integration | none | 6 of 6 ANALYZED, integration performed (both versions) |
| Model | UNKNOWN | UNKNOWN |
| Author | Kiro agent | Kiro agent. No script wrote analysis text. |

## Counts (VERIFIED from the output files)

| Field | v2.11.5 before | v2.11.5 after | v2.11.4 before | v2.11.4 after |
|---|---|---|---|---|
| specific_changes | 7 | 21 | 5 | 19 |
| aws_developer_impact | 1 (UNKNOWN) | 3 (CONTEXTUAL_IMPACT) | 1 (UNKNOWN) | 3 (CONTEXTUAL_IMPACT) |
| compatibility | 2 | 8 | 2 | 5 |
| security_considerations | 2 | 4 | 1 | 5 |
| evidence quotes | 11 | 34 | 10 | 34 |
| unknowns | 3 | 4 | 3 | 5 |

More items are not better by themselves. The table in the next section shows what the extra items add.

## Comparison by item

| Item | v2.11.5 before | v2.11.5 after | v2.11.4 before | v2.11.4 after |
|---|---|---|---|---|
| **Major changes detected** | Plan question, approve once, `unit pin` merge test, `aidlc config` guard, Refined Mockups, version string | Those, plus Guard Policy under strict, multi-stage open findings, read-command wait, failed-check approval, `git pull` file handling, sibling-repository paths, `workspace-sync`, `worktree purge`, pinned-check speed, HTML knowledge pages, Kiro model warning | Kiro single harness, two Kiro harness names, skill in two files, Copilot CLI engine path | Those, plus fewer Kiro approval cards, shell characters through a file, 30,000-character requests, `infra` plan code generation, team hand-over questions, Word/Excel/PDF reading, issue report, package-install wait |
| **Important changes missed** | The Script compatibility list (lines after the first 60) was not visible. Exit-code changes for `workspace-sync`, `worktree`, plugin sync and `doctor` were missed. | None known from the read lines. The full section was read. | The `infra` plan change, team Unit rework, knowledge base formats, security-relevant guards were missed (lines past 60). | Lines 211 to 246 were not read. The Script compatibility bullets are probably there (hedged guess). |
| **Compatibility impact** | Line "breaking for scripts" and two triggers. Scope "only partly visible" (UNKNOWN). | Six breaking behaviors with the new exit code or message and the previous behavior (CP2 to CP7 in `verification.md`). | Line "breaking for scripts" and the `--harness kiro` rename. | Rename, plus `infra` unattended runs, package-install wait, `--yes` switching risk (INFERENCE). Full script list still UNKNOWN. |
| **Technical specificity** | Mostly feature-level sentences. | Concrete commands, flags, exit codes, error messages and conditions (for example exit 5 with `action-needed` under `--json`). | Harness names and file path only. | Concrete flags, limits (8,000 and 50,000 characters), the deny rule string, plan stages. |
| **AWS applicability** | UNKNOWN. No mention in excerpts. | 3 CONTEXTUAL_IMPACT items (INFERENCE): CI jobs and exit codes, shared-repo version pin, early merge conflict on shared IaC. Two of them are weak links (see `verification.md`). | UNKNOWN | 3 CONTEXTUAL_IMPACT items (INFERENCE): `infra` plan with CDK or Terraform, Terraform folders as existing code, install and deny guards with credentials. One strong, one moderate, one weak. |
| **Evidence clarity** | 11 quotes cut at 200 characters of a line, quotes could miss conditions | 34 verbatim quotes of whole lines, 32 of 75 lines cited, no unconfirmed claim without a quote | 10 quotes | 34 quotes, 31 of 78 lines cited |
| **ja/en consistency** | Not checked beyond validator | Token check (commands, numbers) and manual read found no semantic gap. One garbled English sentence was corrected. | Not checked | Same check. One unsupported clause removed in both languages. |
| **Unknowns** | Two entries state that only 60 lines were seen. Part of the list was the excerpt limit. | Unknowns now concern accuracy, publisher figures and AWS effect. No unread lines. | Same limit | Unread lines 211 to 246, publisher figures, AWS effect, sources not used. |

## What improved and what did not

Improved (VERIFIED from counts, INFERENCE for usefulness):
- The analysis now reads whole sections. Breaking changes that were hidden by the 60-line cut are visible, with the exit code and the previous behavior.
- A developer can find the command and the condition in the text, so they can check their own scripts. That is the main gain for use.
- AWS applicability moved from a flat UNKNOWN to labeled inferences with assumptions and unverified items. They do not claim AWS verification.

Not improved or new risk:
- v2.11.4 is still partly unread (29 lines). The budget (30,000 characters) is a proxy for context use and a hard stop.
- More claims means more to fact-check by hand. Human fact check is NOT_DONE.
- Two or three CONTEXTUAL items are weak links. A reviewer should decide whether to keep them or to switch them to UNKNOWN.
- The AI cross-check shares the author's model family and session memory, so a repeated misreading would not be caught.

## Items for the human reviewer

1. Compare all PARTIAL items and the weak CONTEXTUAL items in `verification.md` with the upstream CHANGELOG. Confirm or reject.
2. Decide on the two weak AWS links (v2.11.5 shared IaC merge, v2.11.4 credentials guard).
3. Decide whether to raise the input budget so v2.11.4 can be read to the end, or to add a second analysis pass for the remaining 29 lines.
4. Retention (open item from the retention review): committed `analysis-input` bundles of the first run (`docs/evidence/phase-1/functional/aidlc-agentic/analysis-input/`) still hold cut upstream lines. Option C (replace them with a manifest) is recommended. Nothing was deleted in this task. The new bundles are not committed.

---

**Superseded for review (pre-acceptance finalization).** The final analysis of both versions, with a bilingual review table, a 1,500 character quote budget and v2.11.4 lines 211 to 246 read, is in `../../pre-acceptance/aidlc-final/`. This file and its outputs are kept unchanged above as history; their quote volume (3.2 to 3.8 KB per record) is over the new budget.
