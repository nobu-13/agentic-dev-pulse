# AI-DLC v2.11.5 and v2.11.4: content quality improvement (prompt v3), run 3

> **Superseded by** `../../final-refinement/aidlc-final/` (final content refinement, run B) for review. This directory stays as history; its numbers are the run 3 numbers.

Date: 2026-12-09. Labels: VERIFIED (a command ran in this task), REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED. **Nothing here is human-approved and nothing is independently verified.** Fact accuracy stays `UNCONFIRMED_PENDING_HUMAN_REVIEW`. For a human: [`review-table.md`](review-table.md). Self-evaluation and before/after: [`self-evaluation.md`](self-evaluation.md) (v2.11.5 85 of 100, v2.11.4 89 of 100; previous self-score 83 and 83; target 90 not reached).

This regeneration supersedes run 2 of this directory (in git history) and `../../operational-readiness/aidlc-final/` for review. The older evidence stays as history.

## What was done in run 3

- The Kiro agent of this session (model name **UNKNOWN**, not exposed) re-read the full CHANGELOG sections (v2.11.5: 75 lines, 64 item units; v2.11.4: 107 lines, 92 item units) and, for v2.11.4, **two files under `core/` that the user explicitly directed** to read at the pinned commit, then updated both analyses under `agentic-analysis-prompt/v3`. No model was called by Python; the analysis files were written by the agent with a helper script in a temp directory outside the repository.
- Upstream pinned by commit: v2.11.5 `30d674ed196c7051222130ce344bf513c82eff2b`, v2.11.4 `61fdb122428d86b56b7e8d598787095f2c97d3e1`. Reads were `gh api` GET of `contents/<path>?ref=<commit>` (eligible sources `aidlc-git-files`, `aidlc-tags`) only; no Release Notes body, no kiro.dev, no Issues or Pull Requests.
- **Two `core/` files read in full (VERIFIED, at `61fdb12`)**: `core/scopes/aidlc-infra.md` (blob `26e15a743b11c50fb23f51017b9eb7d4ab6096ca`, 2,290 bytes, 55 lines) and `core/aidlc-common/stages/operation/environment-provisioning.md` (blob `9bb970fb427c312a045b2784f05e4aab972a6216`, 3,152 bytes, 90 lines). To allow exactly these paths, `packages/aidlc/package.json` has a new `supplement_paths` list (exact file paths, not a prefix; `core/` as a whole stays refused, tested). **This widening of the allowlist is a human decision to confirm; `HUMAN_APPROVED` is not set** (see `docs/ops/agentic-analysis-instructions.md` section G). Basis: the user's explicit instruction, and the repository `LICENSE` ("MIT No Attribution", software and associated documentation files, blob `09951d9f8743a65d034616e602995a40a56c5cbd`, 947 bytes, read at `61fdb12`; the frozen `source-eligibility.md` A1 to A3 and AJ1 say the same for `CHANGELOG.md`, `README.md` and `docs/`).
- Supplements of v2.11.4 are now the two `core/` files and `docs/guide/05-scopes-and-depth.md` L69-L230. Because a bundle takes at most 3 supplement files, `docs/guide/13-customization.md` and `docs/harness-engineering/10-authoring-a-plugin.md` of run 2 were dropped; claims that rested on them were rewritten from the scope file or removed (self-evaluation R6). Supplements of v2.11.5 are unchanged (`docs/guide/harnesses/kiro.md` L640-680, `docs/guide/12-cli-commands.md` L958-975, `docs/guide/18-install-and-lifecycle.md` L1120-1152).
- Behavior is described **as documented**. aidlc was not run (NOT_EXECUTED); the difference between what a document defines and what an actual run does is not closed for any claim.

## What the core files settled

| Residual of run 2 | Result |
|---|---|
| R2: the two files were refused | Read in full. `infra` declares `guard_policy: off`, `plan_approval: on`, `summary_confirmation: on`, `skeleton: on`, `sensors: on`, `collaborators: off` (FACT, as documented). Environment Provisioning provisions target AWS environments with the IaC that Code Generation wrote and does not author it; it stops and names a gap when the IaC lacks a needed change; it asks VPC, subnet, security group, NACL, Secrets Manager / Parameter Store and cross-account questions and writes an inventory, validation report, secrets audit, stack logs and health checks (FACT, DIRECT_IMPACT). |
| R3: unattended behavior at the infra code plan approval | Still UNKNOWN (`NOT_DETERMINABLE_FROM_PRIMARY_SOURCES`; checked: CHANGELOG, both core files, the guide range). Determined: `plan_approval: on`, "human presence stays up"; the file does not define "undirected work". |
| R4: stage count "12 of 30" / "15 / 33" / 13 to 15 | INFERENCE with basis: the guide's stage matrix has 15 stages for `infra` (Initialization 3 + 12), the "12 of 30" card leaves Initialization out, and 13 to 15 is plus Code Generation and Build and Test. |
| R5: doctor `status` values and the exit code after the update offer (v2.11.5) | Still UNKNOWN. The doctor exit code is stated and recorded as FACT (0 for clean and warnings-only, 1 for a failed check). |

## Results (VERIFIED by the commands below)

| Step | v2.11.5 | v2.11.4 |
|---|---|---|
| `analyze-ingest` | ACCEPTED | ACCEPTED |
| Quality Gate | REVIEW (only `review.unknowns`); same run | same |
| Mechanical quality flags (`quality_flags`) | 0 | 0 |
| Claims (FACT / INFERENCE / UNKNOWN) | 99 (88 / 5 / 6) | 124 (107 / 10 / 7) |
| Quotes | 11, 795 characters | 21, 1,451 characters (limit 1,500) |
| Reference links | 56 | 101 |
| Item units: cited / MINOR / NOT_ANALYZED | 57 / 2 / 5 (before: 33 / 2 / 29) | 84 / 2 / 6 (before: 45 / 2 / 45) |
| DIRECT_IMPACT / CONTEXTUAL_IMPACT | 0 / 1 | 2 / 2 |
| `verify-refs` against the pinned commits | 67 of 67 MATCH | 122 of 122 MATCH |

`verify-refs.json`: 189 references, all `MATCH`, with each version's own-commit line numbers (VERIFIED, read-only GET; the two `core/` files are read through the new exact-path allowlist).

## Files

| File | Content |
|---|---|
| `analysis-output/*.json` | the two prompt v3 outputs (agent-written) |
| `input-manifest.json` | pins, bundle hashes, supplement ranges (no upstream text), the exact-path allowlist and its basis |
| `ingest-summary.json`, `gate-result.json` | `analyze-ingest` and Gate results |
| `site-data/` | preview export (`preview_not_published` true, `published` false, `local_dry_run` true); `publish-check` refuses it by design |
| `verify-refs.json` | re-verification of every stored reference against the file at its pinned commit |
| `review-table.md` | bilingual per-claim table with permalinks, label and an empty human column, plus the "Crew P1 mapping" |
| `self-evaluation.md` | 100-point self-score with run 2 kept as the previous score, residual items, before/after |

## Reproduce

```
# prepare, one run per release (at most 3 supplement files per bundle)
PYTHONPATH=src python3 -m adp.cli analyze-prepare --package aidlc --out <TEMP4> --local-enable --select aidlc-release-v2.11.4 --max-input-chars 40000 \
  --supplement core/scopes/aidlc-infra.md@release --supplement core/aidlc-common/stages/operation/environment-provisioning.md@release \
  --supplement docs/guide/05-scopes-and-depth.md@release:69-230
PYTHONPATH=src python3 -m adp.cli analyze-prepare --package aidlc --out <TEMP5> --local-enable --select aidlc-release-v2.11.5 --max-input-chars 40000 \
  --supplement docs/guide/harnesses/kiro.md@release:640-680 --supplement docs/guide/12-cli-commands.md@release:958-975 \
  --supplement docs/guide/18-install-and-lifecycle.md@release:1120-1152
# the agent writes <dir>/analysis-output/<update_id>.json; put both analysis-input files and a plan.json with both candidates into one dir, then
PYTHONPATH=src python3 -m adp.cli analyze-ingest --package aidlc --out <dir> --local-enable
PYTHONPATH=src python3 -m adp.cli verify-refs --package aidlc --site-data <dir>/site-data --out verify-refs.json
```

## Not done

No human fact check, no independent (other-model) review, no AWS environment run, no execution of aidlc. NOT_ANALYZED remains for 5 (v2.11.5) and 6 (v2.11.4) item units, each with a reason (`self-evaluation.md`, R1). The exact-path allowlist for two `core/` files needs a human decision. `HUMAN_APPROVED` is not set.
