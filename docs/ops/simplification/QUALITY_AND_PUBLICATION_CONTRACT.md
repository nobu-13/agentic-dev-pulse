# Quality and publication contract (Option B)

Design basis: the human decision "Option B" of the architecture simplification study (retire the Verification Receipt, the Ledger and the Trust Anchor as runtime dependencies, reduce the prompt contract to Git history plus a minimal version, publication approval is a GitHub PR review followed by a human merge, keep the session cap 3 and the input validation of `run-targets-verify`). This file records that decision as the design basis. It is not a GitHub approval and no approval comment is implied or recorded here.

## 1. Mandatory acceptance (a PR cannot merge, a build cannot deploy)

Deterministic checks. Every one runs in CI (`build.yml`) or in the pipeline command named.

| Check | Where it runs |
|---|---|
| Schema validity and required fields (ja and en, FACT / INFERENCE / UNKNOWN) | `analyze-ingest`, Quality Gate, `publish-check` (record validation) |
| Version and source commit present and consistent | Quality Gate, `publish-check`, `verify-refs` |
| Duplicates (same package and version, same update id) | `run-state-decide`, `run-targets-verify`, `publish-check` (DUPLICATE_UPDATE_ID, DUPLICATE_VERSION) |
| Evidence references resolve (commit, line ranges) | Quality Gate, `verify-refs` |
| Allowed sources only | registry check in `publish-check` (UNKNOWN_SOURCE, SOURCE_NOT_ELIGIBLE, PUBLICATION_NOT_GRANTED) and the Candidate Gate scope findings |
| Internal links and https URLs | `publish-check`, site build, `astro check`, Vitest |
| Secret and personal data scan | Gate raw-text check on run directories; `publish-check` scans every published `site-data` JSON (SECRET_OR_PII: token patterns and e-mail addresses) |
| Unauthorized file writes | `build.yml` job `publication-check`: no modification, rename or deletion of `docs/evidence/phase-0`, `docs/evidence/phase-1` or `docs/approvals/registry.json`; `analyze-ingest` accepts only files of the fixed targets |
| Publication target consistency | `publish-check`, `approval-check`: index and detail agree, record store equals the site record |
| Session cap 3, cumulative ANALYZE plus RESUME cap, ANALYZE and RESUME disjoint, targets equal the decision | `run-state-decide`, `analyze-prepare --run-decision`, `run-targets-verify` |
| Site build, `astro check`, Vitest, core pytest | `build.yml` jobs `site` and `python` |

Publication boundary: nothing becomes public unless the PR was reviewed and merged by a human. The approval is the merged PR on main. `approval-check` still verifies every item that names a registered approval (the 34 approved records and the existing registry entry are unchanged). A new item whose marker has no `approval_ref` needs no registry entry; an item that names an unregistered reference is refused. An item covered by a registered approval manifest may not carry a `PR_MERGE` or ref-less marker (`REGISTERED_ITEM_RELABELLED`), and CI refuses a PR that modifies or deletes `data/site-data/updates` or `data/updates` files that already exist on the base. The auto-deploy workflow runs no `approval-check` itself; it relies on `build` (which does) being green, and `deploy-pages.yml` and `build.yml` triggers stay pinned by tests (a delivery PR branch carries `published: true` and must never be deployed).

Not mandatory any more: Verification Receipt, Evidence Ledger, Trust Anchor, hash pins of the run prompt, the instruction text and the scheduled task definitions, a new prompt contract generation per prompt edit, a mutation run of every validator on every change.

## 2. Continuous improvement (tracked, never blocks by itself)

Scores (the 90 and 95 reference values), independent re-verification of every claim, wording and style findings, ja and en polish, extra browser and width coverage, closure of individual LOW findings. They are recorded as GitHub issues or PR comments. A PR may merge when no finding is MUST_FIX. A claim that was not verified is shown as NOT_VERIFIED and is never presented as verified.

## 3. Technical analysis and metadata-only records

| | Technical analysis record | Metadata-only record |
|---|---|---|
| Content | analysis with claims, evidence, FACT / INFERENCE / UNKNOWN, ja and en | release metadata only, no source analysis |
| Mandatory checks | all of section 1 | schema, source allowlist, inventory snapshot consistency, internal links, secret scan, publication boundary |
| Semantic review | AI check recorded in the PR; independent re-check only for high-risk claims (security, destructive commands, authentication) | not applicable; the page says that only metadata is available |
| Human gate | PR review and merge | PR review and merge |

## 4. Prompt and revision contract after the change

- Wire identifier `agentic-analysis-prompt/v3` is kept. The CURRENT generation `prompt-contract-v3-u` is a frozen stamp label that candidates carry. Its hashes are not compared with the files on disk.
- Editing `docs/ops/scheduled-tasks/run-prompt.md`, `docs/ops/agentic-analysis-instructions.md` or a scheduled task definition is an ordinary Git change. It needs no new generation, no re-stamp and no pin edit. A test only checks that these files parse.
- Old generations (v3, v3-s, v3-t) stay readable. `verify_historical_generation` still verifies them against git.
- `revision_contract.py`, `candidate_lineage.py` and `legacy_verification.py` are read-only legacy tooling for the stored historical candidates. No production module imports them (`tests/adp/test_adp_architecture_boundaries.py`).
- Provenance of new work is the Git commit and the PR. A content hash is kept where `publish-check` needs it: reviewed content equals built content.

## 5. Limits that remain (not hidden)

- The scheduled task cannot be wrapped from inside the repository. Python does not start or stop an AI role. The prompt order and exit codes of the commands are the control.
- If the agent and the human use the same GitHub identity, GitHub cannot prove human intent. Branch protection, required status checks `python`, `publication-check` and `site` (see HUMAN_ACTIVATION_CHECKLIST.md step 4) and the agent token scope are human settings (status NOT_MEASURED). This work changes no GitHub setting.
- Lifecycle of `review_status` for new items (who moves REVIEW_REQUIRED to APPROVED at merge) is not changed here. `publish-check` still requires an APPROVED human_review marker and a publishable review_status. Dropping that marker is a Stage 2 deployment design item.

## 6. Updating a published article (content update)

A published article is corrected by a reviewed PR, never by an in-place edit of an approved record. The rules are enforced by `publish-check --base-ref <base>` (build.yml passes it):

- The new record carries the merge-gated marker (`approval_mode: PR_MERGE`) and `supersedes_content_sha256` equal to the content hash of the record currently published. The parent stays in `data/updates/<id>/<hash8>/data.json`. The new record is stored next to it at `data/updates/<id>/<newhash8>/data.json` and equals the detail `data/site-data/updates/<id>.json`.
- `source_metadata.content_revision` names the reason (`kind` and `finding_ids`).
- The reader-visible content must change, the identity (update id, version, commit) must not, and the Candidate Gate runs on the new record as a content update against its parent (evidence, quotes, EN/JA).
- Sources may be added, never dropped or replaced.
- Metadata-only records cannot be updated this way (`UPDATE_UNSUPPORTED`). The schema `adp-metadata-only-record/v1` has no field for the proposed text.
- The cap of 3 articles per scheduled run applies to new analysis only. Content updates are a human-prepared PR and are not counted against it.

A PR that updates articles is not an approval. The approval is the human review and merge of that PR. Until then the update is only prepared. State at the time of writing: the 27 technical updates of the Phase 1.1 candidates are prepared for human review in PR #19 and are NOT formally published or approved. The 7 metadata-only candidates were left unchanged on purpose (schema decision, HD-MO-SCHEMA). Issue #192 was left unchanged (no approved primary source says more than the CHANGELOG line).
