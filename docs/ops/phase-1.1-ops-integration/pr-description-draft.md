# PR #19 description update (draft)

Draft only. The real PR description was not edited; a human copies what is useful.

---

## OPS integration (main OPS Hotfix #20 into Phase 1.1)

- Merged `origin/main` (`28a5a861`, OPS Hotfix #20) into this branch with a merge commit (`644cf37b`, no rebase, no force push).
- The merge made 130 tests fail with one root cause: the Hotfix changed `run-prompt.md` and both scheduled definitions, while the CURRENT prompt contract generation pinned the old hashes (`PROMPT_CONTRACT_STALE`).
- New prompt contract generation `prompt-contract-v3-t` (new run prompt and definitions; instructions and output schema unchanged). `prompt-contract-v3-s` is LEGACY, kept byte-identical and verified against `34fbe617`. Scheduled definition pins per generation in `src/adp/scheduled_definition_pins.json`.
- New work runs only under the CURRENT generation. Stored candidates of v3-s are verified through a closed legacy registry (73 entries) and are never treated as current.
- Candidate Migration Matrix: 7 LEGACY_CANDIDATE_REUSABLE (metadata-only), 27 REVALIDATION_REQUIRED, 39 SUPERSEDED. The ranking of the candidate sets is a human decision (HD-CANDIDATE-LINE).
- OPS negatives: all 20 mandatory negative tests mapped; mutation run 24 killed, 2 redundant survivors. Fixed: a null `session_cap` fell back to 5.
- Clean checkout (Linux, Python 3.11, Node 22): Python 2828 passed, Vitest 638 passed, Astro Check 0 errors, official build 83 pages with 34 approved records and 68 URLs. A test that needed the local `pr-19` branch was fixed to use the commit id.
- Unchanged: approved data (34 records), Approval Registry, Phase 0/1 evidence, audit-row digest, old prompt contract definitions. GA4 stays suspended. No Scheduled Task registered.

## Open

- HD-AI-LAUNCH-GATE: no Python code starts the AI roles; run-targets-verify gates the launch only through exit codes and the prompt order.
- Phase 2 (PR #18): an isolated integration patch exists outside the repository; PR #18 was not changed.
- H8 browser acceptance, remote CI and the independent review are not done yet.

Documents: `docs/ops/phase-1.1-ops-integration/README.md`.
