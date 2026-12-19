# Reintegration Runbook (WP7.2-G)

Status: procedure only. NOT EXECUTED. Nothing in this file was run against PR #18, `main`, PR #19 or any Phase 1.1 branch. Every step that changes a shared branch needs a named human owner. This runbook approves nothing.

Preconditions: the human owner has approved the integration goal, named a Phase 2 owner and a Phase 1.1 owner, and decided H6 and the trust anchor D-002 (or accepted them as open notices).

## Step 1. Fix the inputs

1. Record the Phase 1.1 head `cdfc918f0719ef72d7c42dd640553851d1e73ab5` (or a later head named by the Phase 1.1 owner) and the Phase 2 head to integrate.
2. If the Phase 1.1 head moved, repeat the isolated test below before anything else. A later change to root `conftest.py`, `build.yml`, `scripts/` or pinned files repeats conditions C4 to C6.
3. Check `git ls-remote origin` for the heads of both sides and compare with the recorded ids. Stop if they differ from what the human approved.

Stop condition: any head differs from the approved id.

## Step 2. Isolated test merge

1. `git worktree add --detach <dir outside the repository> <phase2 head>`
2. In that worktree: `git merge --no-commit --no-ff <phase1.1 head>`. Expect one conflict in `tests/adp/test_adp_technical_evidence_audit.py`; resolve to the Phase 2 side. Any other conflict is a stop condition and goes to both owners.
3. Record `git write-tree`.

## Step 3. Apply the patch

1. Take the patch from the Phase 1.1 ref with `git show`, verify sha256 against the recorded value, do not edit it.
2. `git apply --check <patch>` then `git apply <patch>`. No `--exclude`, no `--reject`.
3. On failure: classify (wrong base, hunk drift, pin drift) and ask the Phase 1.1 owner for a new patch (r3). Do not hand edit the patch.

## Step 4. Verify in the worktree

Run, with `ADP_FAIL_ON_SKIP=1` and `PYTHONPATH=src`: full pytest; `scripts/evidence_integrity_check.py --base-ref` for the Phase 1.1 merge base, the Phase 2 base and the Phase 2 head; `adp.cli publish-check`; `adp.cli approval-check`; `cd site && npm ci && npm run build && npx astro check && npm test`. Count the 34 Golden Records. Run the browser acceptance (H8) if a browser is available. Record every command and result; mark anything not run NOT_EXECUTED.

Stop condition: any failure that is not explained by a documented skip.

## Step 5. Human review of the sensitive diffs

A human reads: the `build.yml` diff (H3), the `evidence_guard.py` change, the pin changes (S32, S37), the script audit counts, and decides H6 option (A recommended, B, C) and the trust anchor. The agent that ran the test does not approve.

## Step 6. Apply to a real branch (human action)

1. The Phase 2 owner creates the integration commit on the Phase 2 branch (merge commit plus patch commit), or a new branch the owner names. The agent does not push.
2. Push with normal (non-force) push. Open or update the PR through the normal review path.
3. Never push to `main`, never touch PR #19, never move a Phase 1.1 branch ref.

## Step 7. CI and sign-off

1. Wait for the GitHub CI of the pushed head (python job, site job, evidence-integrity job on Linux; macOS and Windows if configured).
2. Compare CI results with the isolated results. Any difference is a finding, not an approval.
3. Record the outcome in a new append-only evidence file and ledger line. Only the human owner marks H3, H6, H8, XR-3 and H-1 items.

## Rollback

Before step 6, delete the worktree (`git worktree remove --force`, `git worktree prune`). After step 6, the Phase 2 owner reverts the integration commit with a normal revert; no force push. See `docs/design/phase-2/wp8-prep/rollback-plan.md`.
