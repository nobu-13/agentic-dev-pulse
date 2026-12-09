# AI-DLC v2.11.5 and v2.11.4: content quality improvement (prompt v3), run 2

Date: 2026-12-09. Labels: VERIFIED (a command ran in this task), REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED. **Nothing here is human-approved and nothing is independently verified.** Fact accuracy stays `UNCONFIRMED_PENDING_HUMAN_REVIEW`. For a human: [`review-table.md`](review-table.md). Self-evaluation and before/after: [`self-evaluation.md`](self-evaluation.md) (83 of 100 for both versions, target 90 not reached).

This supersedes `../../operational-readiness/aidlc-final/` for review. That directory, its tests and the older `../../pre-acceptance/aidlc-final/` stay as history.

## What was done

- The Kiro agent of this session (model name **UNKNOWN**, not exposed) read the full CHANGELOG sections (v2.11.5: 75 lines, 64 item units; v2.11.4: 107 lines, 92 item units) and, for each version, three documentation ranges at the version's own commit, then wrote both analyses under `agentic-analysis-prompt/v3`. No model was called by Python; the analysis files were written by the agent through a helper script kept in a temp directory outside the repository.
- Upstream pinned by commit: v2.11.5 `30d674ed196c7051222130ce344bf513c82eff2b`, v2.11.4 `61fdb122428d86b56b7e8d598787095f2c97d3e1`. Reads were `gh api` GET of tags, `git/trees` (path existence) and `contents/<path>?ref=<commit>` only (eligible sources `aidlc-tags`, `aidlc-git-files`). No Release Notes body, no kiro.dev, no Issues or Pull Requests.
- Supplements (`--supplement`, `input-manifest.json`): v2.11.5 `docs/guide/harnesses/kiro.md` L640-680, `docs/guide/12-cli-commands.md` L958-975, `docs/guide/18-install-and-lifecycle.md` L1120-1152; v2.11.4 `docs/guide/05-scopes-and-depth.md` L69-230, `docs/guide/13-customization.md` L296-412, `docs/harness-engineering/10-authoring-a-plugin.md` L226-246.
- `core/scopes/aidlc-infra.md` and `core/aidlc-common/stages/operation/environment-provisioning.md` exist at the v2.11.4 commit (VERIFIED in the git tree) but `analyze-prepare` refused them: `core/` is outside the eligible path allowlist (`CHANGELOG.md`, `README.md`, `docs/`). They are recorded as `SOURCE_UNAVAILABLE` and their content was not guessed. Widening the allowlist is a human decision and was not done.
- Behavior is described **as documented**. aidlc was not run (NOT_EXECUTED).

## Results (VERIFIED by the commands below)

| Step | v2.11.5 | v2.11.4 |
|---|---|---|
| `analyze-ingest` | ACCEPTED | ACCEPTED |
| Quality Gate | REVIEW (only `review.unknowns`); same run | same |
| Mechanical quality flags (`quality_flags`) | 0 | 0 |
| Claims (FACT / INFERENCE / UNKNOWN) | 75 (64 / 5 / 6) | 86 (71 / 7 / 8) |
| Quotes | 11, 795 characters | 18, 1,394 characters (limit 1,500) |
| Reference links | 32 | 57 |
| Item units: cited / MINOR / NOT_ANALYZED | 33 / 2 / 29 | 45 / 2 / 45 |
| DIRECT_IMPACT / CONTEXTUAL_IMPACT | 0 / 1 | 1 / 1 |
| `verify-refs` against the pinned commits | 43 of 43 MATCH | 75 of 75 MATCH |

`verify-refs.json`: 118 references, all `MATCH`, with the own-commit line numbers (VERIFIED, read-only GET).

## Files

| File | Content |
|---|---|
| `analysis-output/*.json` | the two prompt v3 outputs (agent-written) |
| `input-manifest.json` | pins, bundle hashes, supplement ranges (no upstream text), files not read |
| `ingest-summary.json`, `gate-result.json` | `analyze-ingest` and Gate results |
| `site-data/` | preview export (`preview_not_published` true, `published` false, `local_dry_run` true); `publish-check` refuses it by design |
| `verify-refs.json` | re-verification of every stored reference against the file at its pinned commit |
| `review-table.md` | bilingual per-claim table with permalinks, label and an empty human column, plus the "Crew P1 mapping" |
| `self-evaluation.md` | 100-point self-score, residual items, before/after |

## Reproduce

```
# two prepare runs (analyze-prepare accepts at most 3 supplement files per run), then one out directory with both inputs
PYTHONPATH=src python3 -m adp.cli analyze-prepare --package aidlc --out <TEMP> --local-enable --select aidlc-release-v2.11.5 --max-input-chars 40000 \
  --supplement docs/guide/harnesses/kiro.md@release:640-680 --supplement docs/guide/12-cli-commands.md@release:958-975 \
  --supplement docs/guide/18-install-and-lifecycle.md@release:1120-1152
PYTHONPATH=src python3 -m adp.cli analyze-prepare --package aidlc --out <TEMP2> --local-enable --select aidlc-release-v2.11.4 --max-input-chars 40000 \
  --supplement docs/guide/05-scopes-and-depth.md@release:69-230 --supplement docs/guide/13-customization.md@release:296-412 \
  --supplement docs/harness-engineering/10-authoring-a-plugin.md@release:225-246
# the agent writes <dir>/analysis-output/<update_id>.json; merge both analysis-input files and plan candidates into one dir, then
PYTHONPATH=src python3 -m adp.cli analyze-ingest --package aidlc --out <dir> --local-enable
PYTHONPATH=src python3 -m adp.cli verify-refs --package aidlc --site-data <dir>/site-data --out verify-refs.json
```

## Not done

No human fact check, no independent (other-model) review, no AWS environment run. Item units marked NOT_ANALYZED were not analyzed (see `self-evaluation.md`, R1). `HUMAN_APPROVED` is not set.
