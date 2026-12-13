# Revision generation contract (Kiro Crew)

Status: CONTRACT FOR CANDIDATES. Output is always `CANDIDATE_UNAPPROVED`. Nothing in this package approves content.

## Inputs

- `semantic-regeneration-targets.json` (27 updates) and `claim-work-packages/` (392 claims needing independent analysis plus 153 deterministic fixes promoted to an all-item evidence check, 545 packages in total, plus `open-findings.json`; the 41 style-only fixes are sampled, see `deterministic-classification.json`).
- The pinned Source Commit named in each package. Read only the sources listed in `source-coverage-manifest.json` as usable.
- The current candidate text in a package is the object under review. It is not an answer key and not evidence.

## What the Crew produces per update

1. A revised claim set in the existing record schema (`claims`, `evidence_references`, `summary`), written as a revision through `content_revision` (`is_new_analysis` false when only edits, true when a new Agent analysis is run). Digest and prompt contract stamp are recomputed by `src/adp/revision_contract.py`; do not hand-edit hashes.
2. For every claim package, a result entry: `CONFIRMED`, `REVISED`, `REMOVED`, `SOURCE_DECISION_NEEDED` or `CANNOT_DETERMINE`, with the evidence refs used (path, line, quote hash at the pinned commit) and a one-line reason in your own words.
3. The run log of the Agent (input bundle hash, output hash, prompt contract id).

## Rules

- FACT needs an Evidence reference that supports the sentence at the pinned commit. Without one, use INFERENCE (with a stated basis in JA and EN) or UNKNOWN (with a stated reason and the sources checked).
- Advice goes into an INFERENCE claim, not into a FACT claim.
- Japanese uses です・ます調, written per claim. No bulk replace, no regex conversion.
- Keep conditions, scope and certainty at or below what the source states.
- Do not lower the severity of any finding. A finding is closed only by the independent review (see `independent-review-plan.md`).
- A claim whose package scope is `FOCUSED_RECHECK` or `EVIDENCE_RECHECK` is first checked at that scope. Escalate to a full reanalysis of the claim if the check fails. Record the escalation.
- Never write under `data/`, `docs/evidence/phase-1.1/`, `docs/design/phase-1.1/`, `sources.json`, or the Quality Gate and test files.
- No audit original text in any output. Use derived IDs and your own wording.

## Checks that must pass before handing back

`python3 -m pytest -q` (with `ADP_FAIL_ON_SKIP=1`), the candidate Quality Gate (`run_candidate_gate`) with 0 BLOCK for every update, `scripts/evidence_integrity_check.py`, `publish-check`, `approval-check`. The gate result is bound to the files by `deliver()`; a hand-edited gate result is refused.

## Hand-back format

One JSON result file per update under a new directory chosen by the task, plus a list of `SOURCE_DECISION_NEEDED` and `CANNOT_DETERMINE` items. These are inputs to the human decisions in `human-decision-package.md`.
