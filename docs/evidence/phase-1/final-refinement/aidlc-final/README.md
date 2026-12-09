# AI-DLC v2.11.5 and v2.11.4: final content refinement (prompt v3), run B

Date: 2026-12-09. Labels: VERIFIED (a command ran in this task), REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED. **Nothing here is human-approved and nothing is independently verified.** Fact accuracy stays `UNCONFIRMED_PENDING_HUMAN_REVIEW`. For a human: [`review-table.md`](review-table.md) (it starts with the N-1 to N-9 mapping and has an important-changes checklist per version). Self-evaluation and before/after: [`self-evaluation.md`](self-evaluation.md) (v2.11.5 87 of 100, v2.11.4 89 of 100; previous self-score 85 and 89; no attempt was made to reach 90).

This regeneration supersedes `../../content-quality/aidlc-final/` for review. That directory (run 3) and the older ones stay as history.

## What was done

- The Kiro agent of this session (model name **UNKNOWN**, not exposed) re-read both full CHANGELOG sections (v2.11.5: 75 lines, 64 item units; v2.11.4: 107 lines, 92 item units) and the supplements below, and **rewrote both analyses from scratch as consolidated three-layer outputs** (`quick_summary` of 8 items = Layer 1; the existing fields = Layer 2; quotes, reference links and commit-pinned permalinks = Layer 3). Each fact is told once in the field that fits; applicability conditions stay; low-importance items are grouped as MINOR with a reason. No model was called by Python; the files were written by the agent with a helper script in a temp directory outside the repository.
- Upstream pinned by commit: v2.11.5 `30d674ed196c7051222130ce344bf513c82eff2b`, v2.11.4 `61fdb122428d86b56b7e8d598787095f2c97d3e1`. Reads were `gh api` GET of `contents/<path>?ref=<commit>` and `git/trees` only (eligible sources `aidlc-git-files`, `aidlc-tags`); no Release Notes body, no kiro.dev, no Issues or Pull Requests.
- New supplements: `core/tools/aidlc-doctor.ts` lines 584-739 at `30d674e` for v2.11.5 (the whole file is 31,288 bytes and 739 lines, blob `afd7834ed1fc7a353481356179a7e6db74ae4c25`; the slice is 5,949 characters), and `CHANGELOG.md` lines 370-382 at `61fdb12` for v2.11.4 (the 2.11.0 entry; line 379 is the Guard Policy default). The v2.11.4 `core/` files are the same two as in run 3. Each bundle used 4 of the 5 allowed supplement files.
- Behavior is described **as documented, or as implemented in the code at the pinned commit**. aidlc was not run (NOT_EXECUTED).

## Results (VERIFIED by the commands below)

| Step | v2.11.5 | v2.11.4 |
|---|---|---|
| `analyze-ingest` | ACCEPTED | ACCEPTED |
| Quality Gate | REVIEW (only `review.unknowns`) | same |
| Mechanical quality flags (`quality_flags`) | 0 | 0 |
| Claims (FACT / INFERENCE / UNKNOWN), run 3 in brackets | 53 (45 / 3 / 5) [99] | 68 (56 / 8 / 4) [124] |
| Quotes | 6, 205 characters [11, 795] | 10, 497 characters [21, 1,451] |
| Reference links | 55 [56] | 100 [101] |
| Item units: cited / MINOR / NOT_ANALYZED | 52 / 12 / 0 [57 / 2 / 5] | 86 / 8* / 0 [84 / 2 / 6] |
| `quick_summary` items | 8 | 8 |
| `scope` markers | CHANGED_IN_VERSION 22, EXISTING_CONTEXT 1 | CHANGED_IN_VERSION 27, EXISTING_CONTEXT 3 |
| Analysis body, EN (ratio to the CHANGELOG section), run 3 in brackets | 22,276 chars (76.8%, ABOVE) [34,284, 118.3%] | 31,768 chars (84.2%, ABOVE) [45,573, 120.8%] |
| Analysis body, JA | 14,578 chars (50.3%, WITHIN) [21,448, 74.0%] | 21,257 chars (56.4%, WITHIN) [29,269, 77.6%] |
| Repeated sentences (EN / JA) | 0 / 0 [0 / 0] | 0 / 0 [0 / 9] |
| `verify-refs` against the pinned commits | 61 of 61 MATCH | 110 of 110 MATCH |

\* MINOR for v2.11.4 is 8 units: `change_coverage` lists u15, u16, u17, u18, u78, u80, u85 and u87 as MINOR (5 entries). Two of them are also cited by a claim, so the change-unit mapping in the ingest record, which counts each unit once, reads cited 86, minor 6 (86 + 6 = 92). An earlier version of this table gave 6; corrected after the final content check (WP1). v2.11.5 is 12 in both counts.

`verify-refs.json`: 171 references and quotes, all `MATCH`, with each version's own-commit line numbers (read-only GET). The size figures are from `adp.cli analysis-size` (a metric, not a gate; the "before" reports are `size-report-before-*.json`, computed from the run 3 outputs against the same bundles). The ratio uses the English CHANGELOG characters for both languages, so Japanese is naturally lower.

## Files

| File | Content |
|---|---|
| `analysis-output/*.json` | the two prompt v3 outputs (agent-written, with `quick_summary` and `scope`) |
| `input-manifest.json` | pins, bundle hashes, supplement ranges (no upstream text), the exact-path allowlist and its basis |
| `ingest-summary.json`, `gate-result.json` | `analyze-ingest` and Gate results |
| `site-data/` | preview export (`preview_not_published` true, `published` false, `local_dry_run` true); `publish-check` refuses it by design |
| `verify-refs.json` | re-verification of every stored reference and quote against the file at its pinned commit |
| `size-report-v2.11.*.json`, `size-report-before-v2.11.*.json` | `analysis-size` reports for the new and the run 3 outputs |
| `review-table.md` | bilingual review table: N-1 to N-9 mapping, quick summary, important-changes checklist, every claim with permalinks and an empty human column |
| `self-evaluation.md` | 100-point self-score, run 3 shown as previous, residual items |

## Reproduce

```
# prepare, one run per release (4 supplement files each; aidlc allows 5)
PYTHONPATH=src python3 -m adp.cli analyze-prepare --package aidlc --out <TEMP4> --local-enable --select aidlc-release-v2.11.4 --max-input-chars 40000 \
  --supplement core/scopes/aidlc-infra.md@release --supplement core/aidlc-common/stages/operation/environment-provisioning.md@release \
  --supplement docs/guide/05-scopes-and-depth.md@release:69-230 --supplement CHANGELOG.md@release:370-382
PYTHONPATH=src python3 -m adp.cli analyze-prepare --package aidlc --out <TEMP5> --local-enable --select aidlc-release-v2.11.5 --max-input-chars 40000 \
  --supplement docs/guide/harnesses/kiro.md@release:640-680 --supplement docs/guide/12-cli-commands.md@release:958-975 \
  --supplement docs/guide/18-install-and-lifecycle.md@release:1120-1152 --supplement core/tools/aidlc-doctor.ts@release:584-739
# the agent writes <dir>/analysis-output/<update_id>.json; put both analysis-input files and a plan.json with both candidates into one dir, then
PYTHONPATH=src python3 -m adp.cli analyze-ingest --package aidlc --out <dir> --local-enable
PYTHONPATH=src python3 -m adp.cli verify-refs --package aidlc --site-data <dir>/site-data --out verify-refs.json
PYTHONPATH=src python3 -m adp.cli analysis-size --package aidlc --output <dir>/analysis-output/<update_id>.json --bundle <dir>/analysis-input/<update_id>.json --out size-report.json
```

## Crew final content check (REPORTED, not human approval)

The Crew's final content check returned `READY_FOR_HUMAN_ACCEPTANCE` (P0 0, P1 0, N-1, N-2 and N-4 resolved, evidence 171 of 171 matched, MINOR classification and quick summary content judged reasonable, no material information loss from the size reduction). It was a single-agent review, not a line-by-line check of all 121 claims, with no real-command execution. **This is REPORTED (the review text is not in the repository) and is not human approval.** Details and the post-publication improvement candidates (N-5 to N-9, text UNKNOWN): [`final-report.md` section 11](../../../../design/phase-1/final-content-refinement/final-report.md). After that check, quick-summary item 3 of both versions was edited (deny-tool note, `invalid-config` exit 2) and the v2.11.4 MINOR count corrected to 8; `verify-refs` stays 171 of 171 MATCH.

## Not done

No human fact check, no independent (other-model) review, no AWS environment run, no execution of aidlc, no browser viewport check (NOT_EXECUTED). The exact-path allowlist (now three files) and the supplement count of 5 need a human decision. The text of the Crew's N-3 and N-5 to N-9 is not in the repository (UNKNOWN). `HUMAN_APPROVED` is not set.
