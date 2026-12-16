# Human handoff runbook (WP-OPS-05.5)

How a Human Review Package leaves the gateway sandbox (Stage 1), is verified independently on the human Mac (Stage 2) and becomes a pull request that the human opens (Stage 2 end). Stage 3 (automatic delivery) is out of scope.

Nothing in this runbook approves content, opens the Write Gate or writes to a remote. Since WP-OPS-07 this runbook is the recovery path: the normal Scheduled Task path delivers a Draft PR itself through `deliver --execute` after the Delivery Gate (`docs/ops/trust-boundary.md`). Use this runbook only when that path cannot run. The old Write Gate (`evaluate_write_gate`) is unchanged and still never opens.

## Stages

| Stage | Where | What | Remote writes |
| --- | --- | --- | --- |
| 1 | Kiro Web (gateway) | Fixed commit and repository identity check, limited Read Gate, collection, update detection, Decision, Analysis Input Bundle, Agent A and B, Integration, Quality Gate, `trust-check`, `handoff-pack` | none |
| 2 | Human Mac | `handoff-verify`, `handoff-refetch`, `delivery-check --mode plan`, fetch, branch, pre-commit and post-commit `delivery-check`, then the human commits, pushes the verified sha and opens a Draft PR | the human's own Git and GitHub tooling |
| 3 | not implemented | automatic delivery | out of scope |

## Stage 1 (operator of the Scheduled Task)

Step 14 of `docs/ops/scheduled-tasks/run-prompt.md` ends with the handoff commands: `trust-check --out <WORK>/trust-record.json`, then one `handoff-pack` per run directory (`<WORK>/agentic` for the ANALYZE updates, `<WORK>/resume/<update_id>` for each RESUME update; `--partial` when the decision holds both, see the prompt). A FAIL verdict of `trust-check` means no archive. On the gateway path `handoff-pack` also gets `--profile <PROFILE_PATH> --profile-sha256 <PROFILE_SHA256>`. The final OUTPUT line names the sha256 of each encrypted archive.

The archive is written encrypted without a plaintext file on disk. `handoff-pack ... --out -` writes the archive bytes to stdout and every message to stderr:

```
set -o pipefail
mkdir -p <WORKSPACE>/adp-handoff
PYTHONPATH=src python3 -m adp.cli handoff-pack ... --out - | gpg --encrypt --recipient '<HANDOFF_RECIPIENT>!' --output <WORKSPACE>/adp-handoff/<PACKAGE>-<run_id>.tar.gpg
```

Encryption protects confidentiality in transit and storage only. It does not prove authenticity. Treat the whole archive as private audit material (it holds CHANGELOG excerpts and gateway facts).

## Stage 2 (human Mac), commands in order

Pin the values yourself: the repository ID (`1486524687`), the commit you expect, the package, the update id(s) and, on the gateway path, the profile sha256 you approved. Use a machine that is not behind the gateway (`GH_HOST` unset or `github.com`, no `ADP_ENABLE_REMOTE_WRITES`). Keep all result directories (`~/adp/...`) outside any git work tree. `<CLONE>` is your own clone of the tracker repository.

No step refers to a result that a later step produces. The branch name, the file list and the exact commands come from step 3 (`--mode plan`), which reads only the verified directory and the two reports, before you touch the clone.

0. Check the sha256 of the encrypted file against the value in the OUTPUT line, then decrypt it (this needs your private key and runs only on the Mac).

   ```
   sha256sum <PACKAGE>-<run_id>.tar.gpg
   gpg --decrypt <PACKAGE>-<run_id>.tar.gpg > ~/adp/handoff.tar
   ```

1. `handoff-verify`: verify the archive and extract the verified bytes.

   ```
   PYTHONPATH=src python3 -m adp.cli handoff-verify --archive ~/adp/handoff.tar --expect-repo-id 1486524687 --expect-commit <TARGET_SHA> --expect-package <PACKAGE> --expect-update-id <UPDATE_ID> [--expect-profile-sha256 <PROFILE_SHA256>] --out-dir ~/adp/verified --report ~/adp/handoff-report.json
   ```

   `--expect-update-id` is the whole set of ids of the archive (set equality). For an archive with several updates give every id, either repeated (`--expect-update-id <ID1> --expect-update-id <ID2>`) or as a comma list (`--expect-update-id <ID1>,<ID2>`). Missing or extra ids give `UPDATE_ID_MISMATCH`. Expected: `handoff-verify HANDOFF_CONSISTENT`, `write_gate=BLOCKED publication_approval=NONE`, exit 0.

2. `handoff-refetch`: refetch the primary sources independently.

   ```
   PYTHONPATH=src python3 -m adp.cli handoff-refetch --verified-dir ~/adp/verified --handoff-report ~/adp/handoff-report.json --package <PACKAGE> --environment-label "<your label>" --report ~/adp/refetch-report.json
   ```

   Expected: one line per check, then `handoff-refetch INDEPENDENTLY_MATCHED`, exit 0.

3. Plan (read-only, nothing in the clone is read or written): print the branch, the files and the ordered commands for ONE update.

   ```
   PYTHONPATH=src python3 -m adp.cli delivery-check --mode plan --verified-dir ~/adp/verified --handoff-report ~/adp/handoff-report.json --refetch-report ~/adp/refetch-report.json --repo-dir <CLONE> --definition docs/ops/scheduled-tasks/<PACKAGE>.json --update-id <UPDATE_ID> --out-dir ~/adp/delivery/<UPDATE_ID>
   ```

   Expected: `delivery-check DELIVERY_READY_FOR_HUMAN`, then `branch=<branch> files=<n>`, the `files:` line and the commands, which are also in `~/adp/delivery/<UPDATE_ID>/delivery-plan.json`. `pr-body.md` there is the PR description. Without `--update-id` an archive with several updates exits 2 (`BLOCKED_UPDATE_ID_REQUIRED`). Steps 4 to 10 are exactly those commands. Python never runs any of them.

4. Fetch and pin the base. In `<CLONE>`:

   ```
   git fetch origin main
   BASE=$(git rev-parse --verify origin/main)
   ```

   Every `delivery-check` below gets `--base "$BASE"` (the 40-hex commit). Do not rely on a stale `origin/main`: the default `--base origin/main` is only as fresh as your last fetch, and each run prints `base=<ref> base_sha=<sha>` so you can see which commit was used.

5. Create the delivery branch from that base and place the delivery files.

   ```
   git switch -c <branch> "$BASE"
   tar -C ~/adp/verified/delivery/<UPDATE_ID> -cf - <paths> | tar -C <CLONE> -xf -
   ```

6. Pre-commit check (read-only on the clone). Expected `DELIVERY_READY_FOR_HUMAN`, exit 0, and `base_sha` equal to `$BASE`.

   ```
   PYTHONPATH=src python3 -m adp.cli delivery-check --mode pre-commit --base "$BASE" --verified-dir ~/adp/verified --handoff-report ~/adp/handoff-report.json --refetch-report ~/adp/refetch-report.json --repo-dir <CLONE> --definition docs/ops/scheduled-tasks/<PACKAGE>.json --update-id <UPDATE_ID>
   ```

7. Human commit: `git add <paths>` and `git commit -m "<title>"` (the plan has the exact text). The commit is yours. No command here commits.

8. Post-commit check. Same command as step 6 with `--mode post-commit`. It requires a clean work tree, the branch name from the plan, the committed blobs equal to the verified files and only the delivery paths changed against `$BASE`. On success it prints `base=<ref> base_sha=<sha> commit=<sha>`. That `commit=` value is the commit to push.

9. Push exactly the verified commit, by sha (no `-u`, nothing else on the branch can go along):

   ```
   git push origin <COMMIT_SHA>:refs/heads/<branch>
   ```

10. Open the pull request as a Draft. Nothing is published, nothing is merged:

    ```
    gh pr create --draft --base main --head <branch> --title "<title>" --body-file ~/adp/delivery/<UPDATE_ID>/pr-body.md
    ```

Then review the PR yourself (the Human Gate). The AI record in the archive (`run/records/`) stays `REVIEW_REQUIRED` without any marker. The delivery files are the merge-gated form (Option B): `delivery_run.build_files`, never the AI and never a command of this runbook, writes the `PR_MERGE` marker, the `github-pr-merge` approval block and `published: true`, and `handoff-verify` accepts only that exact output. On the PR branch `publish-check --merge-context pr` reports `PENDING_MERGE`. Your merge into main is the only approval. Check every FACT quote against the upstream release before you merge; do not merge if a claim is wrong. The Write Gate stays `BLOCKED`. After the merge of PR #21 into PR #19, a correct merge-gated archive passes `handoff-verify` (tests `test_only_the_delivery_code_merge_marker_is_accepted` and `test_delivery_target_swap`); an archive whose delivery files differ from the `build_files` output is still refused.

Exit codes: `handoff-verify` 0 consistent, 1 rejected, 2 cannot start. `handoff-refetch` 0 matched, 1 `HUMAN_DECISION_REQUIRED` or `NOT_VERIFIED`, 2 cannot start. `delivery-check` 0 ready, 1 `BLOCKED_*`, 2 cannot start (including a missing or unknown `--update-id`, and `--mode plan` without `--out-dir`).

If `handoff-refetch` reports `HUMAN_DECISION_REQUIRED`, a primary source differs from what the gateway saw. Decide as a human. Nothing is replaced or re-analyzed automatically. If it reports `NOT_VERIFIED` (fetch failed or not checkable), nothing the gateway delivered becomes trusted; fix the access and run it again.

## Several updates in one archive

The archive and the two Mac reports cover all updates of the run, so steps 0 to 2 run once. Steps 3 to 10 run per update, one Draft PR per update (one branch per update, named by `util.branch_name(update_id, content_sha256)`). The gateway is not re-run per update.

Decision: one delivery unit and one Draft PR for the whole run is NOT implemented, because it is not a small change on top of the existing contract:

- `handoff-verify` re-derives each update's delivery files with `delivery_run.build_files(record, main_index, now)`, which is per update: one record, one site detail file and a main index merged with that one item. A combined index (all items, one `generated_at`, one `data_origin`) is a new byte string that no archive hash covers and `handoff-verify` would have to learn to rebuild and bind it.
- `delivery-check` keys everything by one update id: the delivery set, the branch name, the PR title and body, and the base index test (`BASE_INDEX_DIFFERS` allows only this update's item to differ). Per-article quality and Human Gate evidence are per update and would have to be merged under one title and one branch.
- Doing this means changing `handoff.py`, `delivery_run.py`, `handoff_delivery.py` and the PR text together, with no way to keep the existing hashes. That is a contract change, not a fix, so it is left out.

Minimal supported procedure today (no new code, no gateway re-run): for each update, run steps 3 to 10 from a fresh `git fetch origin main` and a new `$BASE`. Open all Draft PRs against the same `$BASE` (each `delivery-check` passes, because the base index is unchanged until something merges). Merge them one at a time as a human. The main index `data/site-data/index.json` is touched by every PR, so after the first merge each later PR needs its index reconciled with the new `main` (add the item of its own update to the current index). Today that is a manual edit on the PR branch and is outside the verified bytes: re-run `delivery-check --mode post-commit` only for a branch that still matches the verified files, and review the index diff as a human. A later change can add a Mac-side command that rebuilds only the index from the base index and the verified item. Until it exists, `delivery-check` against a `main` that already holds another update of the same run reports `BLOCKED_BASE_INDEX_DIFFERS`, which is the intended refusal.

## What each command proves and does not prove

| Command | Proves | Does not prove |
| --- | --- | --- |
| `handoff-verify` | The archive is consistent with itself and with the values you pinned: hashes, file set, delivery targets, gate result, trust state | Authenticity of the gateway or the sources. A dishonest gateway can produce a consistent archive |
| `handoff-refetch` | Your fetch path and the gateway's agree on the CHANGELOG at the pinned commit, the tag commit, the Release metadata, quotes, line hashes, permalinks, `content_sha256` and claim to evidence links | That your environment is authentic. The API endpoint stays `NOT_VERIFIABLE (operator environment, not proven by code)`. `--environment-label` is only REPORTED. The environment checks (`ENVIRONMENT_NOT_CANONICAL`) are heuristics |
| `delivery-check` | The files in your clone are exactly the verified delivery files (sha256), the changes touch only the update's paths, `origin` fetch and push URLs are the tracker repository, the base index is the one the gateway merged into, the branch name follows `util.branch_name` | Approval, publication, a Write Gate pass, or that the content is correct |

### Guarantee scope of the reports

The two reports (`adp-handoff-verify/v1`, `adp-independent-verification/v1`) are unsigned JSON. Their binding to the archive (`handoff_manifest_sha256`) detects an accidental mismatch only. Anyone with write access to the verified directory and the reports can forge all of them consistently, and no code here can tell. The real independent verification is: you re-run `handoff-verify` (with your `--expect-*` pins on the original archive) and `handoff-refetch` yourself on the trusted Mac, and you confirm the result as a human.

What `delivery-check` does recompute, and never takes from the report text: the consistency of the verified directory (from its own bytes), the set of update ids of the refetch report against the manifest (no missing, duplicate or unknown id), the exact set of checks and every status of every update, the `counts`, the `overall` (a report that says `INDEPENDENTLY_MATCHED` while a check is not `MATCH` is `BLOCKED_REPORT_BINDING`), and `package`, `run_id`, `target_commit`, `schema`, `api_endpoint`, `write_gate=BLOCKED`, `publication_approval=NONE`. A refetch of only some updates (`PARTIAL`) is possible but is never delivery ready (`BLOCKED_HUMAN_DECISION_REQUIRED`). One failing update blocks every update of the archive.

`DELIVERY_READY_FOR_HUMAN` is never a publication approval, never changes the Write Gate and never promotes anything automatically. The `delivery-check` output repeats this in its `note=` line.

The Mac-side results are separate files. The original `trust-provenance.json` is never rewritten and `trust_state` is never promoted by a Mac-side run.

## Time target

The target is under 5 minutes of machine and command time per delivery preparation, excluding your technical review. This is a target, not a claim. Measured machine time (one rehearsal, 5 repetitions, synthetic data, offline, the fetch is served from local files): `handoff-pack` median 0.023 s, `handoff-verify` 0.012 s, `handoff-refetch` 0.021 s, `delivery-check` pre-commit 0.023 s and post-commit 0.032 s. The sum of these commands has a median of 0.11 s (max 0.13 s).

NOT_MEASURED: the real network refetch from GitHub, the time to copy files and run `git` commands, and your reading, typing and technical review time. The 5-minute target is therefore not proven. Measure it on a real Delivery preparation before claiming it.

## Delivery candidates (WP-OPS-05.5 section 10)

- **Candidate A: verify the API endpoint on the Mac and satisfy the existing Write Gate.** Not implementable safely. No code path can verify which host the `gh` connection really targets, and a self-declared human environment is not a trust anchor. A Repository ID match alone does not prove the endpoint. `real_api_endpoint_verification()` stays `NOT_VERIFIABLE` and is never turned into a pass.
- **Candidate B (implemented): reuse the DRY_RUN artifacts and let the human perform normal GitHub operations.** `delivery-check` only reads. It is not a write path and does not bypass the Write Gate or the Ruleset. The human, from a trusted Git environment, commits only the independently verified files and opens the PR.
- **Candidate C: another trust boundary such as GitHub Actions. Design evaluation only.** A workflow run on GitHub could refetch the primary sources from inside GitHub and attest the result. It would prove that the check ran on GitHub's infrastructure from a given commit. It would not prove that the gateway output is honest, it needs a reviewed workflow and permissions (a write path that must go through the Ruleset), and it is Stage 3. Nothing of it is implemented.
