# Source Registry Activation and Production Ingest: final report (DRAFT)

Labels: VERIFIED (computed or run in this task), REPORTED (stated in committed evidence or by an agent), INFERENCE, UNKNOWN, NOT_EXECUTED.
The orchestrator's list of "section 4, items 1 to 20" was not available to the author. The 20 items below are the author's reading of the task scope. Rename or reorder them if the intended list differs.

## 4. Report items

1. **Scope and branch.** VERIFIED: work on `feat/phase1-autonomous-mvp`; commits are local; nothing was pushed.
2. **Baseline.** VERIFIED: 1481 passed, 2 skipped at 52f4c81 (`wp1/README.md`).
3. **Input Bundle reuse.** VERIFIED: only the v2.12.0 bundle is in the tree. The other 26 bundles are gone with `/projects/sandbox/adp-backfill-work` (`wp1/reuse-matrix.json`).
4. **Formal registry.** VERIFIED: `aidlc-git-files`, `aidlc-release-meta` and `aidlc-tags` are enabled, ELIGIBLE and GRANTED. No other source is enabled.
5. **Approver identity.** REPORTED: `verified_by` and `enabled_by` hold the role label `ROLE:project-lead (chat approval 2026-12-11)`. The individual identity is not recorded or verifiable. HUMAN ACTION REQUIRED: record a named, verifiable approver.
6. **Fetch restriction.** VERIFIED (tests): fetching goes only through the GitHub REST Contents API, limited to `CHANGELOG.md` for `aidlc-git-files`, with the blob SHA mandatory; the first 403/429 stops later requests.
7. **Candidates.** VERIFIED: 34 unique candidates, none missing (`wp6/wp6-completeness.json`).
8. **Analyzed re-ingest result.** VERIFIED: 27 analyzed candidates, 0 INGESTED, 27 REINGEST_BLOCKED. 26 are `MISSING_ARTIFACT`; v2.12.0 is `BUNDLE_GENERATOR_CHANGE` (its recomputed `integration_input_sha256` differs because a later change to SC10 altered the generator, so a new Integration run is needed).
9. **Metadata-only result.** VERIFIED: 7 of 7 INGESTED (v0.1.0 to v0.1.6): contract check, Metadata-only Gate and refusal without human review. Snapshot cross-check is NOT_EXECUTED (the inventory snapshot was in the removed work directory).
10. **Hash checks.** VERIFIED: no hash check was bypassed and `local_dry_run` was not stripped to make a candidate pass.
11. **Live evidence check.** VERIFIED (WP4): 27 requests, no 403/429; section hashes and all stored evidence references match at the pinned commits. This does not make blocked candidates ingestible.
12. **Quality Gate.** VERIFIED: no BLOCK and no SOURCE_DISABLED under the formal registry (rebuilt minimal plan). Verdicts remain REVIEW.
13. **Publication Gate.** VERIFIED: refuses all 34 candidates without a human approval record. The gate was not relaxed.
14. **Hashes.** VERIFIED: Record Hash and Review Digest per candidate are in `wp6/README.md` and the review package index. For the 27 analyzed candidates they are the ORIGINAL candidate hashes, not new formal ingest results. No earlier approval hash is reused.
15. **Brand.** VERIFIED: site subtitle EN "Independent insights on agentic development", JA "Agentic開発のための独立した技術情報" in `site/src/lib/i18n.ts`. Design, unofficial and AI-generated notices and official source links are unchanged. 312 site tests, astro check and build pass.
16. **Human Review Package.** VERIFIED: `review-package/` has `index.md` plus 34 per-version files, all REVIEW_REQUIRED. The 27 analyzed entries state that they are NOT re-ingested and show the latest existing candidate revision. The 7 Metadata-only entries are fact sheets with no analysis claims. Built by `scripts/source_registry_review_package.py`. No raw source body, no credentials, no `data/site-data` registration.
17. **Regression.** VERIFIED: 1531 passed, 1 skipped; grouped suites pass; past evidence has only additions; `git diff --check` clean (`regression-results.md`).
18. **Reanalysis needed.** VERIFIED (`wp4/README.md`): all 27 analyzed candidates need new analysis before they can be re-ingested under the formal registry.
    - 26 need a full new dual run (new Input Bundle at the pinned commit, Agent A, Agent B, Integration): v0.1.7, v0.1.8, v1.0.0, v1.0.1, v2.1.1, v2.1.2, v2.1.3, v2.1.4, v2.1.5, v2.1.6, v2.1.7, v2.2.0, v2.3.0, v2.6.18, v2.7.0, v2.8.0, v2.8.1, v2.8.2, v2.9.0, v2.10.0, v2.11.0, v2.11.1, v2.11.2, v2.11.3, v2.11.4, v2.11.5. Reason: the Input Bundle is gone, so the manifest `input_sha256` cannot be recomputed and the outputs cannot be bound to an input.
    - v2.12.0 needs a new Integration run only. Reason: Agent inputs and bundle still verify, but the integration input generator changed.
    - Whether a different route is acceptable (for example, accepting the original outputs as evidence with a human decision) is a human decision. It is not taken here.
19. **Not done.** NOT_EXECUTED: preview deployment, external LLM calls, real GitHub delivery, push, PR. UNKNOWN: identity of the approver; the cause of the skipped-test count dropping from 2 to 1.
20. **GO / NO-GO for human article review.**
    - **GO for human fact-check review of the existing 34 candidates as drafts.** Reason: the package is complete, every entry is REVIEW_REQUIRED, hashes are traceable to committed files, and the live check showed the stored evidence references match the pinned sources. The review reads the ORIGINAL candidates and says so.
    - **NO-GO for publication, and NO-GO for treating any analyzed candidate as formally ingested.** Reason: no analyzed candidate was re-ingested under the formal registry (0 of 27), so none of them is bound to an Input Bundle under the activated registry. Only the 7 Metadata-only facts sheets are formally ingested, and those carry no analysis. No human approval exists, and approver identity for source enablement is unverified.
    - Conditions to move toward GO for publication: (a) a human records a named approver for source enablement; (b) the 27 candidates are re-analyzed per item 18, or a human explicitly accepts the original outputs as evidence; (c) a human fact-checks each candidate and records an approval for a hash computed from the candidate that is published.

## Commits

See `git log 52f4c81..HEAD` on the branch. The final HEAD SHA is reported by the orchestrator after this report is committed (a document cannot contain the hash of its own commit).
