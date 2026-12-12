# Work packages v2 (WP1.1 recommendation)

Status: DESIGN_ONLY_NOT_APPROVED. No package is started. Each package needs human approval before it begins.

## 1. Comparison basis

- Original plan (Architect instruction): only the eight titles are known here. Everything below title level (detailed scope, acceptance of the original) is UNKNOWN. The titles are recorded verbatim in the column "Original (Architect, titles only)" and in the mapping table below.
- WP1 proposal: `../wp1/work-packages.md`.
- v2: this document. v2 numbering is NOT renumbered. Renumbering or realignment to the original structure needs Architect approval (open decision, section 7).

Original titles (Architect, verbatim):

| Original WP | Title |
|---|---|
| WP1 | existing implementation and source survey (既存実装・情報源調査) |
| WP2 | Source Adapter |
| WP3 | normalization and dedupe (正規化・重複排除) |
| WP4 | Evidence and common analysis foundation (Evidence・共通分析基盤) |
| WP5 | product lineup and UI (製品ラインナップ・UI) |
| WP6 | Historical Backfill |
| WP7 | independent review (独立レビュー) |
| WP8 | publication and Scheduled Task preparation (公開・Scheduled Task準備) |

Mapping from original WP to v2 WP (INFERENCE from titles only; scope below title level UNKNOWN):

| Original WP | v2 WP | Divergence |
|---|---|---|
| WP1 existing implementation and source survey | WP1 and WP1.1 (done, design only) | none by title |
| WP2 Source Adapter | v2 WP3 (adapters). v2 WP2 is the permission gate plus registry, which has no original title | v2 WP2 is new; adapters moved from number 2 to 3 |
| WP3 normalization and dedupe | v2 WP3 (canonical key, dedupe) | v2 WP3 combines adapters and dedupe |
| WP4 Evidence and common analysis foundation | v2 WP4 (pinning, inventory, division, Quality Gate), WP2b (evidence storage rule), v2 WP5 (analysis prompts) | analysis prompts are v2 WP5; evidence storage rule is WP2b, executed before WP2 by Architect instruction |
| WP5 product lineup and UI | v2 WP4 (division, taxonomy handling), v2 WP7 (UI) | v2 WP5 is analysis prompts, v2 WP7 is UI |
| WP6 Historical Backfill | v2 WP6 (machinery), v2 WP8 (first bounded window) | v2 WP6 also holds run state and the scheduled-task definition |
| WP7 independent review | no v2 WP. It becomes a mandatory step in every WP plus the cross-cutting gate XR-1 (section 2) | v2 WP7 is UI, not review |
| WP8 publication and Scheduled Task preparation | v2 WP6 (scheduled-task definition, not registered), v2 WP8 (limited live enablement) | v2 WP8 is limited live enablement, not publication and Scheduled Task preparation |

## 2. Principles

1. Nothing stops because terms are unresolved. Two tracks run in parallel (section 4).
2. Mock-data development (track A) uses only synthetic fixtures and invented text. It never fetches kiro.dev and never embeds real kiro.dev text.
3. Real fetching, AI on real text, real publishing and real backfill are gated by track B and meet at WP8.
4. Every code change that touches a protected area (`tests/`, `schemas/`, `sources.json`, `site/`) needs human approval inside its WP.
5. Independent review is a mandatory final step of every WP. The reviewer is a subagent (`subagent_semantic_reviewer`) or a human. After any fix made after the review, the review is repeated (re-review); a WP is not complete until the last review covers the final state.
6. Cross-cutting review gate XR-1: an independent review across all WPs must pass before the WP8 real-data pilot. It covers evidence protection, the permission gate, adapters, UI, the backfill budget and the terms basis. XR-1 replaces the original WP7 (independent review) as a separate package; per-WP review is the other half of that title.
7. Terms basis: a permission moves from UNCONFIRMED to PERMITTED only on recorded evidence (written confirmation from the rights holder, or a verified governing license text), see `terms-and-rights.md` section 2. H-1 is UNAPPROVED. No plan step or human risk acceptance replaces that basis.

## 3. Packages

| WP | v2 scope | Original (Architect, titles only) | WP1 proposal | Change from WP1 and reason | Depends on | Acceptance |
|---|---|---|---|---|---|---|
| WP2 | Permission gate in code, registry fields (`robots_status`, `endpoint_verified`), additive registry schema; per-stage permission check (acquire, process, publish, redistribute) | none by title (original WP2: Source Adapter; the adapter part is v2 WP3) | Source gate and registry groundwork | Gate now evaluates four stages as in `terms-and-rights.md`. Same size. Each stage value changes only on recorded rights evidence | WP1.1 approved | Gate refuses 100% of UNCONFIRMED, disabled, robots-disallowed and out-of-stage cases; 1794 existing tests still pass; no network in tests |
| WP2b | Evidence phase-2 rule: test change, ledger, negative tests N1 to N24 of `evidence-design-phase2.md`. The wp id regex is extended in the WP2b task | no equivalent title (falls under original WP4 Evidence) | none (open item in the final report) | Status: implemented in WP2b task; WP2b is executed before WP2 by Architect instruction. Small and independent. Needed before any phase-2 evidence file can exist | WP1.1 approved, human approval for a `tests/` edit | All negative tests pass; phase-1 manifest check byte-identical; no phase-2 file needed yet |
| WP2b.1 | Fail-closed strict mode in CI, `fetch-depth: 0` for the python job, Phase 0/1 freeze (legacy prefixes grant nothing), ledger history over the whole commit graph and the base tip, tests S01 to S38 and P01 to P07 (`../wp2b-1/design.md`) | no equivalent title (falls under original WP4 Evidence) | none | Added after the WP2b acceptance review (92/100). Runs before WP2 | WP2b accepted with conditions, human approval for the `build.yml` edit | 1876 existing tests and 789 subtests without regression; all new tests pass; phase-0/1 diff empty; CI python job strict and FULL |
| WP3 | Adapters (RSS and Atom from the standards, HTML adapter, feed guard lifted behind the gate), canonical key, entry key, dedupe with D1 to D22, review queue | WP2 Source Adapter; WP3 normalization and dedupe (正規化・重複排除) | Adapters and normalization | Dedupe is the new design (`dedupe-design.md`). Fixtures only synthetic | WP2 | 22 of 22 dedupe fixtures pass; 34 of 34 AI-DLC IDs and hashes identical; no live request; coverage of new code at least 90% |
| WP4 | Non-Git pinning and manifest, inventory, Division with `unclassified` and `related_items`, label mapping file, Quality Gate scoped declaration (`completeness-design.md`) | WP4 Evidence and common analysis foundation (Evidence・共通分析基盤) | Pinning, manifest, inventory, division | Adds the scoped declaration (Quality Gate is EXTEND) and taxonomy v2 handling | WP3 | Declaration tests of `completeness-design.md` section 6 pass; AI-DLC gate result unchanged; package never COMPLETE with an uncovered division |
| WP5 | Kiro analysis axes, data-driven Agent A/B and Integration prompts, fact and insight typing | none by title (original WP5 is product lineup and UI; v2 WP5 is analysis prompts, part of original WP4) | Analysis axes and prompts | Integration now named as extended. No change otherwise | WP4 | Unanchored fact fails 100%; AI-DLC prompt output golden-identical; injection and quote-limit tests pass |
| WP6 | Run state layout, dry-run on synthetic data, Backfill machinery (budget, checkpoint, resume per `backfill-design.md`), 403/429 simulation, scheduled-task definition (not registered) | WP6 Historical Backfill | Scheduled run, run state, operations | Backfill machinery moves here from WP8 because it is code that can be tested with synthetic servers; WP8 only executes it | WP3 (not WP5), so it can run in parallel with WP4 and WP5 | Interrupt and resume test; over-budget request refused; 403 and 429 stop 2 of 2; Kiro run writes zero AI-DLC state files |
| WP7 | UI: division filter, coverage banner, declared-unsupported statement, fact/insight labels; record schema additive change; publication contract unchanged | none by title (original WP5 product lineup and UI (製品ラインナップ・UI) is split: UI here, division and taxonomy in v2 WP4; original WP7 is independent review) | UI and publication | Adds the declared-scope statement. Can start after WP4 with synthetic data, finishes after WP5 | WP4 (start), WP5 (finish) | Site tests and Astro build pass; AI-DLC pages unchanged; Kiro page without the statement fails a test |
| WP8 | Limited live enablement: one source, one run, human review, first bounded backfill window | none by title (original WP8: publication and Scheduled Task preparation; v2 WP8 is limited live enablement. Original WP7 independent review is a step in every WP plus XR-1) | Limited live enablement | Gated explicitly by track B results and approved budget | WP6, WP7, track B complete | Run with 0 gate failures; human review recorded; items equal approved cap; terms record attached |

Track B (not a code package, listed so dependencies are visible):

| Step | Content | Who | Gates |
|---|---|---|---|
| B1 | Decide the investigation-only single read (`endpoint-investigation.md`) | human owner | none |
| B2 | Run the human single-GET procedure; fill the result record | human operator | B1 |
| B3 | Contact the rights holder per `terms-and-rights.md` section 7; record the scope granted | human owner | none (can start at once) |
| B4 | Record the rights basis evidence per stage (written confirmation, or a verified governing license text). Recording only; risk acceptance changes no value. H-1 stays UNAPPROVED until a basis is recorded | human owner | B3 |
| B5 | Reviewed `sources.json` edit for the approved source | human, WP2 gate in place | B4, WP2 |

## 4. Parallel plan

```
WP1.1 approved
   |-- WP2b (executed first, by Architect instruction) -> WP2b.1 -> WP2
   |-- Track A: WP2 -> WP3 -> WP4 -> WP5 -> WP7(finish)
   |                    \-> WP6 (parallel with WP4, WP5)
   `-- Track B: B1 -> B2, B3 -> B4 -> B5
                       join: WP8 needs WP6, WP7, B5 and XR-1
Every WP ends with an independent review (re-review after any later fix).
XR-1 (cross-cutting independent review) must pass before the WP8 real-data pilot.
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

Any WP closed without its independent review (or without re-review after a later fix), a WP8 pilot started before XR-1 passed, any failing existing test, any change to an AI-DLC ID, any request to an unconfirmed-terms source, any file outside the approved targets. WP1 prohibitions remain: no merge, no deploy, no source enabled, no Scheduled Task registered by an agent, no push to main, no em dashes in documents.

## 7. Human decisions

1. Approve this structure or choose another.
2. Provide the original detailed WP text (below title level) for a verified comparison. Open.
3. Approve renumbering or realignment of v2 to the original eight-title structure, or keep v2 numbering. Needs Architect approval. Open.
4. Name the owner of track B.
