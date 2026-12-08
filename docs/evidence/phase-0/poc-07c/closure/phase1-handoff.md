# POC-07C Handoff to Phase 1

Base: `24f7b9c8a732239bde77716f3348de73e3bb51f3` (PR #12). Results and limits: `closure-report.md`. Design details of the gate: `../c5/publication-gate-report.md`.

Principle: collect and summarize Kiro / AI-DLC updates accurately and completely. Governance stays proportionate; the Trusted Anchor is not required; `publication_decision` stays disabled.

## Precondition for starting

The C-2 to C-5 code is only in the unmerged Draft PRs #10, #11 and #12 (stacked: #12 into #11 into #10 into `main`). A human reviews and merges them, in that order, before Phase 1 code builds on them. Phase 1 can branch from PR #12 head meanwhile.

## P0 (first Phase 1 milestones)

1. **Multiple new updates in one run.** The contract requires one `data.json` per run, so the gate handles one update per run. Design how several updates are processed efficiently (contract and Evidence shape, PR size).
2. **NO_UPDATES from real collection results.** Today `new_update_count` is supplied by the caller (`count_new_updates` compares update id and content hash with the known set). Base the decision on the real collector output and the real published set, and keep it distinct from a failed or partial collection.
3. **New-update count equals artifact count.** Check that `new_update_count`, the Evidence `sources`, and the files in the run directory agree. Not checked in C-5.
4. **Real GitHub integration.** Implement a remote with the same methods as `SimulatedRemote` (`main_tip`, `run_on_main`, `branch_exists`, `pr_exists`, `write_branch`, `read_branch`, `changed_paths`, `create_pr`). Branch, then PR, never `main`, no force update.
5. **Integrated verification with real data.** One run from scheduled start through collection, analysis, gate, branch write and PR, with a human review. Not done in Phase 0 (POC-05C condition).
6. **Accuracy of collection and summaries.** Measure it with real data. C-2 to C-5 only check form, hashes, source binding and consistency.

## P1

1. **Required and auxiliary sources.** Today any failed source stops publication. Define which sources are required.
2. **Severity of `flagged_claims` and warnings.** Today all of them are review items and none stops a run. Decide which stop, with evidence from real runs.
3. **PR creation call check.** The tests check that no PR is created on a stop, through the simulated remote's call log. Confirm the same with the real remote.
4. **Upstream setting of working branches.** A new branch inherited the upstream of its base branch (`poc/07c-c5-quality-gate` tracked `poc/07c-c3-filesystem-integrity`). Push with an explicit destination or set the upstream when branching.
5. **C-4 raw result.** Saved as `closure/c4-gate-result.json` (done at closure).

## Before publication operation starts

- Re-check, under the final Ruleset, that an unapproved merge is rejected (POC-07A). Not a condition for starting Phase 1 development.

## POC-07E

- Duplicate prevention beyond the existence check (the gate only stops when a run id exists on `main`, as a branch or as a PR).
- Idempotent re-run of the same run id.
- Control of concurrent runs.
- Recovery from partial failure, including a branch left behind after a failed write (the result reports `branch_written`), and `main` moving after the check.
- Persistence: do not rely on `/tmp`, `/dev/shm` or local files across scheduled runs; use GitHub for state (POC-07B).

## Carry-over facts

- Use the C-3 adapter's snapshot bytes for everything after validation; do not re-read from disk.
- The test seams in `filesystem_integrity.py` (`hooks`, `platform`, `kind_override`) must be removed or isolated when productionizing.
- `data.json` is validated with POC-04D `update-schema.json`; the contract name `adp-update-record/v1` matches its `schema_version`. No schema file was added.
