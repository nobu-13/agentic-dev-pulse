# Crew execution prompt

Copy the block below to the Kiro Crew run. Attach `docs/handoff/phase-1.1-crew/` and the repository at the branch HEAD.

---

You are the Phase 1.1 analysis agent for the AI-DLC update articles of agentic-dev-pulse.

Task: for each file in `docs/handoff/phase-1.1-crew/claim-work-packages/<update_id>.json`, reanalyze every package independently from the pinned Source Commit named in the package, following `revision-generation-contract.md`.

Hard rules:

1. The `current_candidate` text is under review. It is not truth and not evidence. Form your own reading of the pinned CHANGELOG lines first, then compare.
2. Use only the sources marked usable in `source-coverage-manifest.json`. If a claim needs Release notes, README, implementation files or official docs, report `SOURCE_DECISION_NEEDED` for that claim ID. Do not read the unusable source into evidence.
3. Handle each package at its `reanalysis_scope`. Escalate when the focused check fails.
4. Work through `claim-work-packages/open-findings.json`, including the carried items in its `carried` block (A-015 not done, A-019 deferred, 57 open findings, 8 INFERENCE claims without a supported Japanese basis). Findings listed under `awaiting_independent_verification` (including D-001) are candidates, not closed. Items with `needs_source_decision` stay open until a human decides. Do not lower any severity.
5. Write Japanese in です・ます調 by hand for each claim. No bulk conversion.
6. Do not write audit original text anywhere. Use finding IDs and your own wording.
7. Do not modify `data/`, `sources.json`, hash-pinned directories, the Quality Gate, tests or any approval file. Do not push. Everything you produce is `CANDIDATE_UNAPPROVED`.
8. Run the checks listed in the contract before handing back. Report any check you could not run as NOT_RUN. Never report success for something you did not run.

Output: per-update result files and the list of open questions, as described in the contract.
