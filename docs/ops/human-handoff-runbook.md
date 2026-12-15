# Human handoff runbook (WP-OPS-05.5)

How a Human Review Package leaves the gateway sandbox (Stage 1), is verified independently on the human Mac (Stage 2) and becomes a pull request that the human opens (Stage 2 end). Stage 3 (automatic delivery) is out of scope.

Nothing in this runbook approves content, opens the Write Gate or writes to a remote. `deliver --execute` still ends with `WRITE_GATE_BLOCKED`.

## Stages

| Stage | Where | What | Remote writes |
| --- | --- | --- | --- |
| 1 | Kiro Web (gateway) | Fixed commit and repository identity check, limited Read Gate, collection, update detection, Decision, Analysis Input Bundle, Agent A and B, Integration, Quality Gate, `trust-check`, `handoff-pack` | none |
| 2 | Human Mac | `handoff-verify`, `handoff-refetch`, `delivery-check`, then the human commits, pushes and opens the PR | the human's own Git and GitHub tooling |
| 3 | not implemented | automatic delivery | out of scope |

## Stage 1 (operator of the Scheduled Task)

Step 14 of `docs/ops/scheduled-tasks/run-prompt.md` ends with the handoff commands: `trust-check --out <WORK>/trust-record.json`, then `handoff-pack ... --out <HANDOFF_ARCHIVE>`. A FAIL verdict of `trust-check` means no archive. The final OUTPUT line names the archive sha256.

Optional encryption without a plaintext archive on disk. `handoff-pack ... --out -` writes the archive bytes to stdout and every message to stderr:

```
PYTHONPATH=src python3 -m adp.cli handoff-pack ... --out - | gpg --encrypt --recipient '<subkey fingerprint>!' --output handoff.tar.gpg
```

On the Mac the human runs `gpg --decrypt handoff.tar.gpg > handoff.tar`. `handoff-verify` then reads the tar. Encryption protects confidentiality in transit and storage only. It does not prove authenticity. Treat the whole archive as private audit material (it holds CHANGELOG excerpts and gateway facts).

## Stage 2 (human Mac), commands in order

Pin the values yourself: the repository ID (`1486524687`), the commit you expect, the package and the update id. Use a machine that is not behind the gateway (`GH_HOST` unset or `github.com`, no `ADP_ENABLE_REMOTE_WRITES`). Keep all result directories outside any git work tree.

1. Verify the archive and extract the verified bytes.

   ```
   PYTHONPATH=src python3 -m adp.cli handoff-verify --archive handoff.tar --expect-repo-id 1486524687 --expect-commit <TARGET_SHA> --expect-package <PACKAGE> --expect-update-id <UPDATE_ID> --out-dir ~/adp/verified --report ~/adp/handoff-report.json
   ```

   Expected: `handoff-verify HANDOFF_CONSISTENT`, `write_gate=BLOCKED publication_approval=NONE`, exit 0.

2. Refetch the primary sources independently.

   ```
   PYTHONPATH=src python3 -m adp.cli handoff-refetch --verified-dir ~/adp/verified --handoff-report ~/adp/handoff-report.json --package <PACKAGE> --environment-label "<your label>" --report ~/adp/refetch-report.json
   ```

   Expected: one line per check, then `handoff-refetch INDEPENDENTLY_MATCHED`, exit 0.

3. In your own clone of the tracker repository: `git fetch origin`, and make sure `main` is clean and equals `origin/main`. Create the branch and copy the delivery files as step 4 describes.

4. Check, copy, check again.

   ```
   PYTHONPATH=src python3 -m adp.cli delivery-check --mode pre-commit --verified-dir ~/adp/verified --handoff-report ~/adp/handoff-report.json --refetch-report ~/adp/refetch-report.json --repo-dir <YOUR_CLONE> --definition docs/ops/scheduled-tasks/<PACKAGE>.json --update-id <UPDATE_ID> --out-dir ~/adp/delivery
   ```

   Expected after you copied the delivery files into the clone: `delivery-check DELIVERY_READY_FOR_HUMAN`, `write_gate=BLOCKED (unchanged) human_gate=REQUIRED`. `~/adp/delivery/delivery-plan.json` lists the exact commands as text and `pr-body.md` is the PR description (the existing `pr_body` text plus a provenance block). In order the plan has you run `git switch -c <branch> origin/main`, copy the files from `~/adp/verified/delivery/<UPDATE_ID>` (the archive holds one delivery set per update under `delivery/<update_id>/`, one PR per update; `--update-id` is required when the archive has more than one update, and you repeat the whole sequence per update from a fresh `origin/main`), `git add <paths>`, `git commit`, `delivery-check --mode post-commit`, `git push -u origin <branch>` and `gh pr create --base main --head <branch> --title <title> --body-file pr-body.md`. Python never runs any of these.

5. Review the PR yourself (the Human Gate). The record stays `REVIEW_REQUIRED`: no `human_review` marker is written by any command here. Check every FACT quote against the upstream release before you approve anything in the PR.

Exit codes: `handoff-verify` 0 consistent, 1 rejected, 2 cannot start. `handoff-refetch` 0 matched, 1 `HUMAN_DECISION_REQUIRED` or `NOT_VERIFIED`, 2 cannot start. `delivery-check` 0 ready, 1 `BLOCKED_*`, 2 cannot start (including a missing or unknown `--update-id`).

If `handoff-refetch` reports `HUMAN_DECISION_REQUIRED`, a primary source differs from what the gateway saw. Decide as a human. Nothing is replaced or re-analyzed automatically. If it reports `NOT_VERIFIED` (fetch failed or not checkable), nothing the gateway delivered becomes trusted; fix the access and run it again.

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
