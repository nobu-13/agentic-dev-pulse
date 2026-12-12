# Technical evidence audit, round 2 (AI-DLC candidate r2)

Branch `feat/phase1-autonomous-mvp`, starting at `6ea2974`. Goal: a candidate that a human can approve. Nothing is published, `HUMAN_APPROVED` is not set, `data/site-data/` does not exist, and the Publication Gate is not relaxed. Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED. All fact checking here is AI verification.

Start with `human-review.md` (articles, claims, changes, hashes, checklist). Supporting files: `source-terms-review.md`, `pending-wording-supplement.md`, `regression-results.md`. Evidence: `docs/evidence/phase-1/technical-evidence-audit-r2/`.

## Results by work package

| WP | Result |
|---|---|
| WP1 semantic verification | 56 FACT claims read against the pinned official sources (51 earlier `AI_TOKEN_CHECK` claims plus the 6 claims fixed in r1, one in both). Checked text: 39 SUPPORTED, 17 PARTIALLY_SUPPORTED, 0 UNSUPPORTED, 0 CONTRADICTED, 0 INFERENCE, 0 UNKNOWN. Token tier alone: 35 SUPPORTED, 16 PARTIALLY_SUPPORTED. The 6 r1 fixes: 5 hold, 1 (v2.11.4 `specific-changes-10`) misread the exception in CHANGELOG line 379. All 17 were corrected and re-read |
| WP2 verbatim runs | The 10 listed claims plus an 11th (v2.11.5 `specific-changes-2`, whose r1 fix copied 204 characters of CHANGELOG line 72) were rewritten in both languages. Longest run after: 198 characters against the cited lines and the whole CHANGELOG (v2.11.4 `specific-changes-19`, unchanged and below 200), 187 for v2.11.5. Commands, flags, exit codes and error strings are kept |
| WP3 source terms | `source-terms-review.md`: MIT-0 grant and GitHub API terms read, project policy kept apart, agent proposals listed as proposals, unconfirmed items listed |
| WP4 validation | Schema, HTTPS, Source Eligibility, 171 of 171 references, ja/en pairs, quote size (103 characters at most), hashes, Publication Gate refusal: pass. Full `run_gate`: executed through `analyze-prepare` and `analyze-ingest` (verdict REVIEW, only `review.unknowns`) |
| WP5 minor fixes | (a) `_is_internal` tightened, 37 new tests. (b) immutability test no longer skips, it uses a committed manifest and cross-checks git when history exists. (c) preview Markdown has no trailing whitespace. (d) PENDING cell corrected, `pending-wording-supplement.md` |
| WP6 human review document | `human-review.md` |
| WP7 regression | `regression-results.md` |

## Why the earlier round could not run `run_gate`, and why this round could

The r1 documents said that a revision has no `plan.json` and no analysis-input bundle (the bundles are not in git), so `run_gate` was NOT_EXECUTED. That was a limit of how r1 was built, not a property of the engine. `run_gate` needs a run directory, which `analyze-ingest` builds from `analysis-input/<id>.json` (written by `analyze-prepare` through a pinned read of the release) and `analysis-output/<id>.json` (here the r2 output). `scripts/candidate_r2_gate.py` runs those two existing commands. Nothing is invented: the plan comes from a real collection, and the engine builds the records.

Limits (all in `gate-run/twin-comparison.json`): the engine writes its own record, so the Gate ran on a twin with the same claims, evidence references, summary, title and analysis digest, but other timestamps and input hash. The two per-release plans are merged by hand with the engine's own count and outcome functions, and `verify_plan` accepts the result. The regenerated bundle has a different `input_sha256` (it covers `prepared_at`), so the output's `input_sha256` is set to the new bundle in the work copy only. `--local-enable` enables the ELIGIBLE sources in memory; `sources.json` is unchanged and nothing was written to a remote.

## What this round did not do

No human review, no push, no CI, no deployment, no change under `site/`, no change to a workflow, no change to the Kiro official site sources, no `aidlc` command execution, no actual-agent prompt injection test.
