# Verification pass: AI-DLC v2.11.5 and v2.11.4 re-analysis (prompt v2)

Labels: VERIFIED (observed in this pass), INFERENCE, UNKNOWN, NOT_EXECUTED.

## Who verified, and how far to trust it

| Item | Value |
|---|---|
| Verification type | **AI cross-check, same agent family, separate role pass.** It is NOT an independent-model verification. |
| Analyst role | Kiro agent, writing `analysis-output/*.json` from the bundles (step 1). |
| Verifier role | Kiro agent, a second step that re-read each cited full source line in the temp bundle and compared it with each claim (step 2). |
| Model identity | **UNKNOWN** for both roles. The environment does not show it. Both roles may be the same model. |
| Context isolation | None. The verifier is the same session as the analyst and remembers writing the claims. This weakens the check. |
| Human fact check | **NOT_DONE.** No human has compared these claims with the upstream CHANGELOG. No human approval is recorded anywhere in this directory. |
| Source of truth used | `changelog_section.chunks[].lines[]` of the temp bundles (whole lines, not the quotes). The bundles stay outside git. |
| Files checked | Output files as ingested before step 3 (sha256 `8bd81640...` for v2.11.4 and `610ce920...` for v2.11.5). The committed files are the corrected versions (see "Corrections"). |

## Mechanical checks (script, VERIFIED)

A script compared the output with the bundle. It wrote no analysis text.

| Check | v2.11.5 | v2.11.4 |
|---|---|---|
| Every evidence quote is verbatim in its bundle line | 34 of 34 | 34 of 34 |
| Longest quote (limit 200) | 173 | 191 |
| Evidence entries no item cites (harmless leftovers) | 2 (`e54`, `e62`) | 3 (`e30`, `e50`, `e79`) |
| Distinct CHANGELOG lines cited | 32 of 75 | 31 of 78 |
| ja/en backtick tokens and numbers equal | yes, except the `purge` spelling in one item | yes, except counters such as "1 回" |
| Validator (`analyze-ingest`) | ACCEPTED | ACCEPTED (after the first attempt was REJECTED, see below) |

First ingest of v2.11.4 was REJECTED by the validator: a CONTEXTUAL_IMPACT sentence used "run agents ... AWS", which matched the rule that blocks claims of verification in an AWS environment. The wording was changed and the file was ingested again. The validator and the bundle were not changed.

## Claim check: results

Result values: MATCH (the full source line supports the claim), PARTIAL (supported, but wording is imprecise or the claim goes a little beyond the line), UNSUPPORTED (the line does not state it), MISMATCH (the line says something different). A quote is a fragment, so many claims add context from the rest of the same line. Every such addition was found in the same line, not in a different one.

### v2.11.5

| ID | Claim (short) | Ref | Result | Note |
|---|---|---|---|---|
| SC1 | A reply in own words starts work with the typed depth, review level, Guard Policy | e9 | MATCH | "before" clause is in the line, outside the quote |
| SC2 | Locked strict Guard Policy: lower typed setting starts at strict | e14 | MATCH | |
| SC3 | A choice left to the agent needs a later user reply | e15 | MATCH | |
| SC4 | "Fix ... then go on" approves after the fix, gate not shown again | e18 | MATCH | |
| SC5 | Multi-stage question shows every stage's open findings | e19 | MATCH | |
| SC6 | Read commands that start programs or write files wait for the plan | e21 | MATCH | |
| SC7 | Units Generation review reports unexposed story or unbuilt screen as Major | e27 | MATCH | |
| SC8 | Handed-over criterion counts as built only when the receiving Unit builds it | e29 | MATCH | |
| SC9 | Developer builds from the whole approved plan; per-harness hand-over | e32 | PARTIAL | Wording of the other-harness sentence was garbled. The line says the agent is given the command whose output it passes on. Corrected after this pass. |
| SC10 | "Approve it as it is" approves a failed-check Unit in one step; strict keeps check required | e34 | MATCH | |
| SC11 | Teammate files after `git pull` not read as the build's change | e36 | MATCH | |
| SC12 | Sibling-repository code read by path from the project | e37 | MATCH | |
| SC13 | Unit test command recorded to run from the project root | e38 | MATCH | |
| SC14 | `unit pin` tries the merge with main first | e41 | MATCH | |
| SC15 | `aidlc config` no longer downgrades; two ways on | e52 | MATCH | |
| SC16 | `workspace-sync` usage and refusal; earlier ran a real sync | e57 | MATCH | |
| SC17 | `worktree purge` and `restore` refuse unread words; purge once deleted all parked attempts | e39 | MATCH | |
| SC18 | Pinned release checked in full once per session | e58 | MATCH | The measured times in the line were not reproduced (NOT_EXECUTED) |
| SC19 | HTML pages stored as text | e48 | MATCH | |
| SC20 | Kiro: unknown agent model is named by config models and doctor | e68 | MATCH | |
| SC21 | Refined Mockups runs on classic and workshop plans | e26 | MATCH | |
| HU1 | Update or pin when config says the project is newer | e52 | MATCH | |
| HU2 | Kiro plugin agents need rebuild and reinstall for the shorter start | e7 | MATCH | |
| HU3 | Printed commands run as printed (copy install, Codex CLI, Windows) | e55, e5 | MATCH | |
| AP1 | Script triggers: `config` in a newer project, `unit pin` with conflict | e6 | MATCH | The remaining triggers in the line are listed under compatibility |
| AP2 | Kiro: doctor counts warning for an unlisted model; `status` can become warning | e77 | MATCH | |
| CN1 | Team main refuses switching or changing approval timing after Build and Test | e44 | MATCH | |
| CP1 | Section line "breaking for scripts" | e4 | MATCH | |
| CP2 | `config` exits 5 (was 0) in a newer project | e72 | MATCH | |
| CP3 | `unit pin` exits 1 on a merge conflict | e73 | MATCH | |
| CP4 | `workspace-sync` exits 1 for unknown flags or words | e74 | MATCH | |
| CP5 | `engine worktree` verbs exit 1 for non-flag words | e75 | MATCH | |
| CP6 | `engine plugin sync` with no plugin exits 0 (was 1) | e76 | MATCH | |
| CP7 | `doctor --json` and `--quiet` count one more warning; `ok` and exit code unchanged | e77 | MATCH | |
| SE1 | Read-command wait while a code plan waits | e21 | MATCH | |
| SE2 | Purge deletion risk now refused | e39 | MATCH | |

Dropped by design: the git 2.38 constraint for `unit pin` was removed from `constraints` during the analysis because its quote did not cover it. It stays in the third CONTEXTUAL item as an applicability note.

### v2.11.4

| ID | Claim (short) | Ref | Result | Note |
|---|---|---|---|---|
| SC1 | `--harness kiro` serves Kiro IDE and Kiro CLI v3; `kiro-ide` still works | e7 | MATCH | |
| SC2 | Refresh keeps the project's harness; only Kiro CLI (V2) typers change to `kiro-v2` | e5, e13 | MATCH | |
| SC3 | `--harness kiro` on a V2 project asks about switching in place | e14 | MATCH | |
| SC4 | Helper listings: 3 to 12 approval cards to none (publisher's runs) | e15 | MATCH | Figure not reproduced (NOT_EXECUTED) |
| SC5 | Shell characters reach AI-DLC through a file | e16 | MATCH | |
| SC6 | Skill ships as two files for the 50,000-character limit | e17 | MATCH | |
| SC7 | Long pasted request arrives whole; 8,000-character limit before | e22 | MATCH | |
| SC8 | Status question answered from status, decision stays open | e23 | MATCH | |
| SC9 | Open-finding risk line shown once above the question at a reviewed gate | e29 | MATCH | |
| SC10 | Blocking team check runs at each Unit checkpoint | e35 | MATCH | |
| SC11 | `infra` plan writes Terraform or CDK under approval and runs static checks without applying | e39 | MATCH | |
| SC12 | Build changes pre-existing files only on request or necessity | e43 | MATCH | |
| SC13 | Each team hand-over is one question; yes runs it | e51 | MATCH | |
| SC14 | Unit lands only after its dependencies | e53 | MATCH | |
| SC15 | Add, split or drop Unit offers go-back to Units Generation | e54 | MATCH | |
| SC16 | Inception reads team documents into one first question | e61 | MATCH | |
| SC17 | Word, Excel, PDF read with nothing to install | e62 | MATCH | |
| SC18 | Unlisted repository: ask for address instead of a guessed clone URL | e72 | MATCH | |
| SC19 | `/aidlc-issue-report` replaces details with labels, never sends | e76 | MATCH | |
| HU1 to HU4 | Harness choice, Copilot deny rule, Windows execution-policy installer step, plugin rebuild | e13, e9, e10, e11 | MATCH | |
| AP1 | Unattended `infra` runs and package-installing agents are named script triggers | e6 | MATCH | |
| AP2 | Lead on 2.11.2 or earlier cannot merge a Unit from 2.11.3 or later | e8 | MATCH | |
| AP3 | Integration branch read from one line | e58 | MATCH | |
| CN1 | Same as AP2, with the pin message | e8 | MATCH | Quote extended during analysis to cover the message |
| CP1 | Section line "breaking for scripts" | e4 | MATCH | |
| CP2 | Only `--harness kiro` for Kiro CLI (V2) changes what is typed | e5 | MATCH | |
| CP3 | Script list also names unattended `infra` runs and package-installing agents | e6 | PARTIAL | The first version added "because the `infra` plan now writes code and unrequested installs now wait". The line lists the triggers and gives no reason. Clause removed after this pass. |
| SE1 | Unrequested package install waits on finished work too | e67 | MATCH | |
| SE2 | Helper record kept in `aidlc/.aidlc-sessions/` | e69 | MATCH | |
| SE3 | Decisions record git user name, no email | e77 | MATCH | |
| SE4 | Copilot CLI commands run through `.aidlc/bin/aidlc-engine` | e9 | MATCH | |

## Inference and unknown checks

| ID | Item | Result | Note |
|---|---|---|---|
| IN1 | v2.11.5 compatibility advice (review automation before upgrade) | MATCH | Follows from e6 and the compatibility bullets |
| IN2 | v2.11.4 `--yes` could switch a V2 project instead of refreshing it | MATCH | e7 says `--harness kiro` with `--yes` switches |
| IN3 | v2.11.4 unknown: unread lines 211 to 246 "probably" hold Script compatibility bullets | NOT_CHECKED | A guess from v2.11.5's layout. The lines were not in the bundle. It is stated as a hedge in an UNKNOWN item, and the human reviewer should confirm. |
| IN4 | Summaries (counts of chunks, six script bullets in v2.11.5) | MATCH | Six `Breaking for scripts` bullets, `e72` to `e77` |
| IN5 | Use cases (3 per version) | MATCH | Each is marked INFERENCE with a basis tied to cited lines |

## AWS inference basis check (6 CONTEXTUAL_IMPACT items)

Checked: kind is INFERENCE, cites at least one CHANGELOG line, has `basis`, and `contextual` has reasoning, assumed context, conditions and unverified items in ja and en. No sentence claims a test, run, deployment or confirmation in an AWS environment (validator plus a manual read). `DIRECT_IMPACT` was not used: no line of either section mentions AWS or Amazon (VERIFIED by search of the bundles; the only hit is the repository URL `awslabs`).

| Item | Link to AWS is | Judgment |
|---|---|---|
| v2.11.5 exit codes and refused arguments in CI jobs | A common pattern, not in the text | Reasonable. States the assumption (jobs call these commands). |
| v2.11.5 downgrade guard and per-session pin check | Weak. It applies to any shared repository. | Acceptable, labeled as general. A reviewer may prefer UNKNOWN. |
| v2.11.5 early merge test in `unit pin` for shared infrastructure files | Weak. Depends on the assumption that Units edit shared IaC files. | Weakest link of the six. Kept because the assumption and the git 2.38 limit are listed. A reviewer may prefer UNKNOWN. |
| v2.11.4 `infra` plan writes and statically checks Terraform or CDK | Strong. CDK is an AWS tool. | Uses outside knowledge ("CDK is the AWS Cloud Development Kit"). It is declared as reasoning, and the text does not name AWS. |
| v2.11.4 Terraform folders start as existing code | Moderate. Terraform can describe AWS resources, the text does not say so. | Acceptable. |
| v2.11.4 package-install wait and Copilot deny rule where AWS credentials are available | Weak. The text mentions no credentials. | Second weakest link. Labeled as reasoning with credentials as an assumption. |

## Corrections after this pass

| Item | Change | Re-verified by a separate pass |
|---|---|---|
| v2.11.5 SC9 | Reworded the other-harness sentence (en and ja) | No. Same-agent re-read only |
| v2.11.4 CP3 | Removed the unsupported "because" clause (en and ja) | No. Same-agent re-read only |

Both corrected files were ingested again (ACCEPTED, Gate `REVIEW` because UNKNOWN items are listed on purpose). The committed files carry the corrections. sha256 after correction: v2.11.4 `22852cb0...`, v2.11.5 `1562f3fe...`.

## What this pass does not show

- A MATCH means the same agent family found the claim in the line. It does not prove the upstream project's behavior. Fact accuracy stays `UNCONFIRMED_PENDING_HUMAN_REVIEW`.
- Human fact check: **NOT_DONE.** A human needs to compare the claims, at least all PARTIAL and weak CONTEXTUAL items, with the upstream CHANGELOG.
- v2.11.4 lines 211 to 246 were never read by the analyst or the verifier.
- Nothing was executed in an AWS environment (NOT_EXECUTED).
