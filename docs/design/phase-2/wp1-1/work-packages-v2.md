# Work packages v2 (WP1.1 recommendation)

Status: DESIGN_ONLY_NOT_APPROVED. No package is started. Each package needs human approval before it begins.

## 1. Comparison basis

- Original WP2 to WP8: the original plan text is not stored in this repository or in the task files available to WP1.1, so its wording is UNKNOWN here. The orchestrator or human should attach it to PR #18 so this comparison can be checked. The column "Original" below records only what the WP1 final report states it kept (same WP numbers and eight-package shape) and is marked accordingly.
- WP1 proposal: `../wp1/work-packages.md`.
- v2: this document.

## 2. Principles

1. Nothing stops because terms are unresolved. Two tracks run in parallel (section 4).
2. Mock-data development (track A) uses only synthetic fixtures and invented text. It never fetches kiro.dev and never embeds real kiro.dev text.
3. Real fetching, AI on real text, real publishing and real backfill are gated by track B and meet at WP8.
4. Every code change that touches a protected area (`tests/`, `schemas/`, `sources.json`, `site/`) needs human approval inside its WP.

## 3. Packages

| WP | v2 scope | Original (UNKNOWN verbatim) | WP1 proposal | Change from WP1 and reason | Depends on | Acceptance |
|---|---|---|---|---|---|---|
| WP2 | Permission gate in code, registry fields (`robots_status`, `endpoint_verified`), additive registry schema; per-stage permission check (acquire, process, publish, redistribute) | same number | Source gate and registry groundwork | Gate now evaluates four stages as in `terms-and-rights.md`. Same size | WP1.1 approved | Gate refuses 100% of UNCONFIRMED, disabled, robots-disallowed and out-of-stage cases; 1794 existing tests still pass; no network in tests |
| WP2b | Evidence phase-2 rule: test change, ledger, negative tests N1 to N24 of `evidence-design-phase2.md` | no equivalent | none (open item in the final report) | New, small, independent. Needed before any phase-2 evidence file can exist | WP1.1 approved, human approval for a `tests/` edit | All negative tests pass; phase-1 manifest check byte-identical; no phase-2 file needed yet |
| WP3 | Adapters (RSS and Atom from the standards, HTML adapter, feed guard lifted behind the gate), canonical key, entry key, dedupe with D1 to D22, review queue | same | Adapters and normalization | Dedupe is the new design (`dedupe-design.md`). Fixtures only synthetic | WP2 | 22 of 22 dedupe fixtures pass; 34 of 34 AI-DLC IDs and hashes identical; no live request; coverage of new code at least 90% |
| WP4 | Non-Git pinning and manifest, inventory, Division with `unclassified` and `related_items`, label mapping file, Quality Gate scoped declaration (`completeness-design.md`) | same | Pinning, manifest, inventory, division | Adds the scoped declaration (Quality Gate is EXTEND) and taxonomy v2 handling | WP3 | Declaration tests of `completeness-design.md` section 6 pass; AI-DLC gate result unchanged; package never COMPLETE with an uncovered division |
| WP5 | Kiro analysis axes, data-driven Agent A/B and Integration prompts, fact and insight typing | same | Analysis axes and prompts | Integration now named as extended. No change otherwise | WP4 | Unanchored fact fails 100%; AI-DLC prompt output golden-identical; injection and quote-limit tests pass |
| WP6 | Run state layout, dry-run on synthetic data, Backfill machinery (budget, checkpoint, resume per `backfill-design.md`), 403/429 simulation, scheduled-task definition (not registered) | same | Scheduled run, run state, operations | Backfill machinery moves here from WP8 because it is code that can be tested with synthetic servers; WP8 only executes it | WP3 (not WP5), so it can run in parallel with WP4 and WP5 | Interrupt and resume test; over-budget request refused; 403 and 429 stop 2 of 2; Kiro run writes zero AI-DLC state files |
| WP7 | UI: division filter, coverage banner, declared-unsupported statement, fact/insight labels; record schema additive change; publication contract unchanged | same | UI and publication | Adds the declared-scope statement. Can start after WP4 with synthetic data, finishes after WP5 | WP4 (start), WP5 (finish) | Site tests and Astro build pass; AI-DLC pages unchanged; Kiro page without the statement fails a test |
| WP8 | Limited live enablement: one source, one run, human review, first bounded backfill window | same | Limited live enablement | Gated explicitly by track B results and approved budget | WP6, WP7, track B complete | Run with 0 gate failures; human review recorded; items equal approved cap; terms record attached |

Track B (not a code package, listed so dependencies are visible):

| Step | Content | Who | Gates |
|---|---|---|---|
| B1 | Decide the investigation-only single read (`endpoint-investigation.md`) | human owner | none |
| B2 | Run the human single-GET procedure; fill the result record | human operator | B1 |
| B3 | Contact the rights holder per `terms-and-rights.md` section 7; record the scope granted | human owner | none (can start at once) |
| B4 | Record per-stage decisions and, if used, an H-1 record that names its permission | human owner | B3 or documented risk acceptance |
| B5 | Reviewed `sources.json` edit for the approved source | human, WP2 gate in place | B4, WP2 |

## 4. Parallel plan

```
WP1.1 approved
   |-- Track A: WP2 -> WP3 -> WP4 -> WP5 -> WP7(finish)
   |                    \-> WP6 (parallel with WP4, WP5)
   |-- WP2b (independent, small)
   `-- Track B: B1 -> B2, B3 -> B4 -> B5
                       join: WP8 needs WP6, WP7 and B5
```

Nothing in track A waits for track B. If track B never completes, track A still ends with a working pipeline tested on synthetic data and the Crew GitHub sources (which are on a separate, license-based basis). The product then publishes nothing from kiro.dev, and the site says so.

## 5. Why this structure

| Decision | Reason |
|---|---|
| Split rights work into track B | The unresolved terms are a human and legal question, not a coding dependency. Coding tasks that need no real data should not wait |
| Evidence rule as WP2b | WP1 could not store evidence in the proper place; later WPs need a safe home, and a test edit needs its own review |
| Quality Gate change in WP4 | The scoped declaration depends on division and taxonomy decisions made there |
| Backfill machinery in WP6 | It is code and can be proven with synthetic servers. Running it is WP8 |
| WP6 after WP3 not WP5 | Run state and backfill do not need analysis prompts |
| WP7 may start after WP4 | UI work on synthetic data does not need real text |

## 6. Stop rules (all WPs)

Any failing existing test, any change to an AI-DLC ID, any request to an unconfirmed-terms source, any file outside the approved targets. WP1 prohibitions remain: no merge, no deploy, no source enabled, no Scheduled Task registered by an agent, no push to main, no em dashes in documents.

## 7. Human decisions

1. Approve this structure or choose another.
2. Provide the original WP2 to WP8 text for a verified comparison.
3. Approve WP2b as a separate package.
4. Name the owner of track B.
