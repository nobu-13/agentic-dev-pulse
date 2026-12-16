# Audit input recovery (C6.2)

Collected during FEAT-001 with read-only calls (`git ls-remote`, `gh api` REST GET). Nothing was copied into this repository and nothing was written to the private repository. Non-public audit originals stay out of this repository.

## 1. Access result

| Item | Result |
|---|---|
| `git ls-remote https://github.com/nobu-13/agentic-dev-pulse-private.git` | **Found.** `HEAD` and `refs/heads/main` = `cd658ef556f1d330857010f81e036d2e3a9190b5` |
| `gh api repos/nobu-13/agentic-dev-pulse-private` | **Found.** Private repository, default branch `main`, no other branch checked. |
| Tree of `main` (`git/trees/main?recursive=1`) | 226 entries. Top level: `README.md`, `audits/`, `final-acceptance/` |
| `/projects/sandbox/adp-p11-ops-integration-impl/` | **Missing.** The directory does not exist in this environment. It is not reconstructed. |
| `/Users/no-isa/workplace/adp-p11-final-audit-45f7323/` (previous audit originals directory) | **Missing** here (recorded as NOT_AVAILABLE by the private audit's own inventory). The private repository copy is the only source. |

The briefing for this task said the private repository returned "not found" at the start of the session. At collection time it was readable through both `git ls-remote` and `gh api`. This is recorded as observed. The earlier failure was not reproduced.

## 2. Inputs

Blob ids are git blob SHAs in the private repository at `cd658ef`. SHA-256 and bytes were computed here by downloading the blob in memory and, where the audit's own `input-inventory.json` lists the same file, they agree with it.

| Input | Status | Where | Source commit | Bytes | SHA-256 |
|---|---|---|---|---|---|
| Original 530 findings, JA report (310 findings) | **Found** | `audits/phase-1.1/FINAL_REPORT_JA.md` | `cd658ef` (blob `28d478ef358c0c1cfe9eb9ba280224f215d389c4`) | 427864 | `32e5b3bd29ff4967faad9c98e2cee0e6db26dfc36f4f6bb767d79802d748b01b` |
| Original 530 findings, EN report (220 findings) | **Found** | `audits/phase-1.1/adp-en-audit-2026-12-12.md` | `cd658ef` (blob `c97034d1cade9972641a24f3b8dd2caafee8794b`) | 265234 | `97c017d8ce7eb31899f222ad1e5e1437640e5c801ffe47c7067e23d25834167d` |
| Original 530 findings, derived map | **Found in this repository** | `docs/ops/phase-1.1-crew-candidates/finding-map-530.crew.json` | this branch | 128823 | `ca334b928947056c22c2c02fa7380058c5902019b3c78d62cfbe4dfc46b7f64f` (as listed by the private inventory at `45f7323`) |
| Prior final audit 68 findings (summary) | **Found** (PARTIAL, see note) | `final-acceptance/FINAL_ACCEPTANCE_SUMMARY.md` (+ `session-a` to `session-d`, `lead`) | `cd658ef` (blob `0a8761ede8bb51f20fd4014b33df2bc0d7e12665`) | 15792 | `ee491189e74244a022d6a5db63396e651ddcd425098e0b320afbef5e1bf71a24` |
| Prior 68, derived status map | **Found in this repository** | `docs/ops/phase-1.1-crew-candidates/finding-status.crew.json` | this branch | 36479 | `3167cb0c0cc511082f534a7a0575bf1f28482877defbf059a384f188e3e939ad` (private inventory at `45f7323`) |
| Final 39 findings (ids `NA-`, `NB-`, `NC-`) | **Missing** | none | n/a | n/a | n/a |
| Independent verification of the 12 FAIL | **Missing** (only crew-internal reviews exist) | `docs/ops/phase-1.1-crew-candidates/<update_id>/review.json` and `review.pre-tdc.json` (27 each) are the crew's own reviews, same model family, not independent | this branch | n/a | n/a |
| `incremental-acceptance-45f7323/` | **Found** | `audits/phase-1.1/incremental-acceptance-45f7323/` (tree `4d9ab7681f04102538b7f7b4e84c7e97bc0e2b7b`, 84 entries below it) | `cd658ef` | see rows below | see rows below |
| `incremental-acceptance-45f7323/FINAL_INCREMENTAL_ACCEPTANCE.md` | **Found** | same directory | `cd658ef` (blob `769cf8361ed3d10f62be5acb09fb06fa7eb5d097`) | 24285 | `c75fd3fa41493ae98fdb0f0f5b19a7f0d84fdb53d0ec33bd79cc43adcde86ac8` |
| `incremental-acceptance-45f7323/SHA256SUMS` | **Found** | same directory | `cd658ef` (blob `0bba3f976273032e8e97729912b5642e39e21f8e`) | 6941 | `b447a50186cdb9a6aeb15430e3e38e6e0d6c32ac8cc298388ba7f768c7e36200` |
| `final-acceptance/` | **Found** | `final-acceptance/` (tree `4e7b1a255cc6c4da60e252898358565f98181090`, 135 entries below it) | `cd658ef` | see the summary row above | see the summary row above |

The task text names the last two directories as `incremental-acceptance-45f7323/` and `final-acceptance-45f7323/`. In the private repository the first is `audits/phase-1.1/incremental-acceptance-45f7323/`. The second is named `final-acceptance/` (no `-45f7323` suffix). No directory called `final-acceptance-45f7323` exists in the tree. This is recorded as a name difference, not as a missing directory.

## 3. Notes on what the found material says

These statements come from `FINAL_INCREMENTAL_ACCEPTANCE.md` and the audit's `input-inventory.json` and are recorded here only as what the private audit says, not as a verification by this task.

- The private incremental audit's verdict is FAIL (content), with TECHNICAL, SECURITY, EVIDENCE, GOVERNANCE and PHASE2 sub-verdicts INCOMPLETE. This task does not change or re-derive it.
- Its inventory records the 530 originals as COMPLETE (310 JA headings + 220 EN headings, 530 map entries) and notes the two reports are copies from the private repository at `970d2a3`, not the original local files.
- Its inventory records the prior 68 as PARTIAL: 68 entries exist, 0 independently verified, and the original session output files exist only as the private repository copy.
- Its inventory records the latest 39 findings as NOT_AVAILABLE: no file in the target tree or the private repository contains `NA-`, `NB-`, `NC-` ids.
- Its inventory records independent results of the 12 FAIL as PARTIAL: only crew-internal reviews exist.
- The private repository HEAD `cd658ef` is newer than the `970d2a3` snapshot named in the inventory. This task did not compare the two trees.

## 4. Conclusion

- Found: original 530 (both reports), prior 68 summary and session material, incremental-acceptance-45f7323, final-acceptance (under that shorter name).
- Missing: the final 39 findings, any independent verification of the 12 FAIL, and `/projects/sandbox/adp-p11-ops-integration-impl/`.
- Nothing missing was reconstructed or guessed. Units that depend on a missing input stay NOT_EXECUTED, never PASS.
