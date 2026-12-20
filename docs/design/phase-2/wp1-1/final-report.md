# WP1.1 final report

Status: DESIGN_ONLY_NOT_APPROVED. Date: 2026-12-12 (sandbox clock). WP1 was scored 86/100 by the Architect with formal approval on hold. This report covers the WP1.1 additions and corrections. Labels: VERIFIED, INFERENCE, UNKNOWN, NOT_EXECUTED.

## 1. Start and head

- Branch `feat/phase2-kiro-information-pipeline`, Draft PR #18. Start HEAD `622deefe5a3ba1759fbb6f3d0d9c63ea50302581` (VERIFIED with `git rev-parse HEAD`). Base `origin/main` e2aea21c.
- Final HEAD: the commit that contains this file. The exact SHA is reported by the coder in its hand-off message, because a commit cannot contain its own hash.
- Push: not done by this work. The orchestrator pushes and updates PR #18.

## 2. Changed files

New in `docs/design/phase-2/wp1-1/`: endpoint-investigation.md, terms-and-rights.md, product-taxonomy-v2.md, dedupe-design.md, reuse-consistency-audit.md, completeness-design.md, backfill-design.md, evidence-design-phase2.md, work-packages-v2.md, final-report.md.

Corrected in place in `docs/design/phase-2/wp1/`: reuse-matrix.json, architecture.md, work-packages.md, acceptance-criteria.md, normalization-design.md, product-taxonomy.md, backfill-design.md, fetch-log.md, source-inventory.md, final-report.md.

Not changed: tests, src, site, sources.json, data, schemas, .github, docs/ops, docs/evidence (no phase-2 directory exists).

## 3. What was done, by instruction item

| Item | Result |
|---|---|
| 2 Endpoints | Link existence, content type, body retrieval and internal spec are kept apart; body and structure UNKNOWN; human single-GET procedure with stop rules and a result record template |
| 3 Terms | Staged rights matrix (acquire, process, publish, redistribute), NOT_APPLICABLE rules, permission scope, contact candidates (unverified), mock-data and real-source tracks separated, H-1 UNAPPROVED |
| 4 Taxonomy | Nine items classified as product, cross-product feature, source or UNKNOWN; official versus UI categories separated |
| 5 Dedupe | AND/OR contradiction replaced by a ranked signal ladder, review queue, nine new cases D14 to D22 |
| 5 Reuse | Integration and Quality Gate reclassified to EXTEND; 21 capabilities tabulated across four documents; counts then 4 / 16 / 1; WP2b moved Plan to UNKNOWN, now 3 / 16 / 1 / 1 |
| 5 Completeness | Scope completeness separated from product coverage; scoped declaration with nine conditions; existing gate unchanged |
| 5 Backfill | Daily cap kept; separate approved budget, checkpoint, multi-session resume; not executed |
| 6 Evidence | Phase-2 rule with append-only ledger and 24 negative tests; no test edited |
| 7 Work packages | v2 with parallel tracks A and B, WP2b for evidence, comparison and reasons |
| 8 Stale statements | Push, review and test-count statements corrected in wp1/final-report.md and acceptance-criteria.md |

## 4. Tests run

- Start: `python3 -m pytest -q` gave 1794 passed, 2 skipped, 789 subtests passed (66 s), equal to the baseline (VERIFIED).
- End: re-run after all edits: 1794 passed, 2 skipped, 789 subtests passed (65 s), identical to the baseline (VERIFIED).
- Checks on the documents: no em dash character in any changed file, no file under `docs/evidence`, `git diff --name-only` limited to `docs/design/phase-2/`.
- Site tests (vitest) and Astro build: NOT_EXECUTED. No file under `site/` changed, so those results cannot differ from the baseline.

## 5. Independent review

Status: PENDING. The orchestrator runs the independent Reviewer after the push and records the result here or in the task notes. WP1.1 is not complete until that re-review is done. The coder's own check is not a review.

## 6. Residual risks

1. The AWS Site Terms may not govern kiro.dev, and kiro.dev may have other terms. UNCONFIRMED.
2. Feed structure, GUID form, date format and pagination are UNKNOWN until the human result record exists.
3. The original WP2 to WP8 text was not available, so the three-way comparison in `work-packages-v2.md` is verified only against the WP1 proposal.
4. Nav presence of IDE, CLI, Web, Crew, Extensions, Models and Powers is not recorded in the Architect facts. Classification of Mobile, Extensions, Powers and Agents is UNKNOWN.
5. The evidence design needs a `tests/` change that was not tried. The base-ref availability in CI is UNKNOWN.
6. Plan is UNKNOWN (changed from REUSE_AS_IS in WP2b): `plan.py` has no versionless unknown branch and no test covers it.
7. WP1.1 paraphrases the Site Terms; a lawyer should read the original.
8. Product names and structural notes from the WP1 single read remain as short paraphrase (open owner decision from WP1, issue 8).

## 7. Human decisions needed

1. Keep H-1 open (UNAPPROVED; only a recorded rights basis can resolve it) and choose the track B owner and the contact channel (`terms-and-rights.md`).
2. Approve the investigation-only single read of the RSS and Atom links and who performs it.
3. Classify Mobile, Extensions, Models, Powers and Agents; say whether Agents overlaps Web.
4. Adopt or reject the scoped declaration mechanism.
5. Approve the work package structure v2 and WP2b (the test edit for evidence).
6. Provide the original WP2 to WP8 text.
7. Approve the lifting of the FeedAdapter synthetic-only guard (WP3), as before.
8. Decide the prerelease policy (UNDECIDED since WP1).

## 8. Production impact

None. No source enabled, no request to kiro.dev, no data, schema, code, test, site, workflow or ops change, no Scheduled Task, no merge, no deploy.

## 9. Stop

WP1.1 stops here. WP2 is not started and must not start without human approval.
