# WP1 final report

WP1.1 note (2026-12-12): this report is the WP1 record. Statements about push, review and tests were current when written and are updated below. Corrections after the Architect review (86/100, approval on hold) are in `../wp1-1/final-report.md`.

Status: DESIGN_ONLY_NOT_APPROVED. Labels: VERIFIED, INFERENCE, UNKNOWN, NOT_EXECUTED.

## 1. Start main SHA
`e2aea21c420b76867e6718f86115508d95a11359` (VERIFIED).

## 2. Branch
`feat/phase2-kiro-information-pipeline` (VERIFIED). WP1 itself did not push. The orchestrator later pushed the branch and opened Draft PR #18 (WP1.1 start HEAD `622deefe5a3ba1759fbb6f3d0d9c63ea50302581`).

## 3. Findings summary
- FeedAdapter refuses non-synthetic hosts; there is no HTML adapter for PERMITTED_WEB (VERIFIED).
- Pinning, input manifest and backfill assume a Git commit and CHANGELOG.md (VERIFIED).
- `agentic.py:60` forbids sources containing kiro.dev; `dual.py:89` fixes the AI-DLC title form (VERIFIED).
- The Kiro package cannot be COMPLETE: divisions ide, cli, web, powers have no source (VERIFIED).
- `evidence/runs/` does not exist (VERIFIED).
- kiro.dev robots.txt allows `/` and does not disallow `/changelog/` or `/blog/` (VERIFIED). The changelog page is readable; its top entry is a Kiro Crew release (VERIFIED). Feed existence, fields and terms text are UNKNOWN or NOT_EXECUTED. `kiro.dev/terms/` is 404 (VERIFIED).

## 4. Reuse matrix
Full detail: `reuse-matrix.json` (21 capabilities).
- REUSE_AS_IS (3, corrected in WP1.1 from 6 to 4 and in WP2b to 3): Collection, Publication Contract, Run State.
- EXTEND (16, corrected in WP1.1 from 14): Source Registry, Schema, Division, Canonical Key, UI, Inventory, Update ID, Content Hash, Evidence, Input Manifest, Agent A/B, Human Review Package, Backfill, Scheduled Task, Integration, Quality Gate.
- NEW_REQUIRED (1): Adapter.
- UNKNOWN (1, WP2b): Plan. `plan.py` has no branch for a versionless entry with `release_status` unknown; behavior is NOT_EXECUTED and untested until a WP4 test.

## 5. Sources and terms list
See `source-inventory.md`, `source-eligibility.md`, `fetch-log.md`. kiro.dev changelog feed, page and blog feed: CONDITIONAL, permissions UNCONFIRMED (H-1 open). Docs, Kiro issues, powers repo: EXCLUDED. KiroCrew tags, release metadata, files: ELIGIBLE (Apache-2.0). KiroCrew release notes: CONDITIONAL.

## 6. Key design decisions and alternatives
| Decision | Alternative rejected | Reason |
|---|---|---|
| Code-level permission gate before any fetch | prompt-only rule | cannot be skipped |
| Start with KiroCrew GitHub sources, keep kiro.dev disabled | enable kiro.dev now | H-1 unresolved |
| `unclassified` division and multi-division records | force one division | avoids guessed classification |
| Additive ID change with golden test over 34 AI-DLC records | new ID scheme for all | AI-DLC IDs and URLs must not change |
| Fact versus insight typed fields | single free text | prevents insight shown as fact |
| Backfill: manual URL windows, feed never proves completeness | crawl pagination | no crawling, RSS shows recent items only |
| Per-package run state | shared state | avoids AI-DLC races |

## 7. Differences from existing design
Phase 1 treated Kiro as Kiro Crew only with synthetic verification. Phase 2 design adds an HTML adapter, non-Git pinning, a data-driven title, a per-source permission gate replacing the kiro.dev marker block, the `unclassified` division, fact/insight sections and per-package run state. Everything else is reused.

## 8. WP2 to WP8 plans
See `work-packages.md` and `acceptance-criteria.md`. WP2 source gate, WP3 adapters and normalization, WP4 pinning and division mapping, WP5 analysis prompts, WP6 operations and run state, WP7 UI, WP8 limited live enablement. None started.

## 9. Open issues
H-1 UNAPPROVED. Feed URL and fields UNKNOWN. Per-product changelogs UNKNOWN. Terms text for kiro.dev not found or read (NOT_EXECUTED). Mapping of "Kiro Agent" to a division UNKNOWN. Dedup similarity threshold UNKNOWN. AI-DLC schedule offset UNKNOWN. Prerelease policy UNDECIDED.

## 10. Test results
`python3 -m pytest -q`: 1794 passed, 2 skipped, 789 subtests passed (65 s), equal to baseline (VERIFIED). A first run with a file under `docs/evidence/phase-2/` failed `test_past_evidence_is_byte_identical_to_the_baseline_commit`, which allows new files under `docs/evidence` only in listed phase-1 directories. The evidence log was moved to `docs/design/phase-2/wp1/fetch-log.md` and no `docs/evidence/phase-2` path exists. The site tests and Astro build were NOT_EXECUTED (no site change).

## 11. Independent review result
Independent reviews of WP1 were run by the orchestrator (two rounds, see the task review notes), and the Architect then scored WP1 at 86/100 with formal approval on hold. WP1.1 addresses that review. The WP1 files are not approved.

## 12. Changed files
All new, under `docs/design/phase-2/wp1/`: baseline.md, existing-implementation-audit.md, reuse-matrix.json, fetch-log.md, source-inventory.md, source-eligibility.md, registry-proposal.md, product-taxonomy.md, normalization-design.md, architecture.md, backfill-design.md, ui-design.md, operational-design.md, work-packages.md, acceptance-criteria.md, risk-register.md, final-report.md. Nothing outside that directory.

## 13. Final HEAD SHA
WP1 head before WP1.1: `622deefe5a3ba1759fbb6f3d0d9c63ea50302581`. The WP1.1 head is in `../wp1-1/final-report.md`.

## 14. Production impact
None. No source enabled, no data, schema, code, site, workflow or ops change, no push, no Scheduled Task registered.

## 15. Human decisions needed
1. H-1 for kiro.dev changelog and blog sources (UNAPPROVED): record a rights basis (written confirmation from the rights holder, or a verified governing license text). Risk acceptance alone is not a basis.
2. Supply or confirm the Kiro/AWS terms that govern automated access, and confirm official feed links in a browser.
3. Approve lifting the FeedAdapter synthetic-only guard (WP3).
4. Decide the division for "Kiro Agent" and the prerelease policy.
5. Approve WP2 start, credit budget and AI-DLC schedule offset.
6. Decide whether `docs/evidence/phase-2/` should be allowed by the past-evidence test in a later WP.

## Review follow-up (v1 review)

- Fixed: stale acceptance criteria and baseline scope, Division, Canonical Key and UI reclassified to EXTEND, Schema row added (21 capabilities at that time: 6 REUSE_AS_IS, 14 EXTEND, 1 NEW_REQUIRED; now 3, 16, 1 and 1 UNKNOWN after WP1.1 and WP2b), dedup rule and case 5 now keep per-entry identity, WP4, WP7 and WP3 targets updated, permission gate states four separate permissions with per-permission H-1 decisions, registry proposal for `robots_status` needs human approval, WP purposes rewritten, duplicate prohibition removed.
- Not changed, needs owner decision (issue 8): product names, version and layout notes in `source-inventory.md`, `product-taxonomy.md` and `risk-register.md` are short paraphrase of structure from one manual read, logged in `fetch-log.md`. They contain no raw page text. The owner should confirm they may stay or ask for structure-only wording.
- Re-run after fixes: `python3 -m pytest -q`: 1794 passed, 2 skipped, 789 subtests passed (VERIFIED), equal to baseline.
