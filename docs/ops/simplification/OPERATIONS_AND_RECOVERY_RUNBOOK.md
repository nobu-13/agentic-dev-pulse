# Operations and recovery runbook

Roles: the scheduled task creates PRs only. A human reviews and merges. Deployment follows the merge (when enabled). Every rollback is `git revert` through a reviewed PR.

Emergency stop for everything that publishes: set repository variable `ADP_AUTO_DEPLOY` to `disabled` (or delete it). To stop article creation, disable the Kiro Web scheduled task.

| Case | Where to check | Likely cause | Rerun | Fix | Emergency stop | Recovery |
|---|---|---|---|---|---|---|
| Scheduled task did not run or failed | Kiro Web task history; failure Issue the task opens | task disabled, auth expired, remote state unreadable (`FAILED_REMOTE_STATE`) | run the task manually with DELIVERY_MODE DRY_RUN first | renew auth, enable the task | disable the task | nothing was published; the next run detects the same targets |
| Generation failure (analysis output invalid) | task report, `analyze-ingest` exit code | schema or Quality Gate finding, source fetch problem | rerun the task; RESUME picks up the stored checkpoint | fix the input or leave the update pending | disable the task | no PR was created for the failed update |
| Quality Gate failure | `gate` output, PR checks | MUST_FIX finding in the record | rerun after the cause is fixed | edit nothing by hand in a merged article; open a new PR | none needed (blocked before merge) | the record stays a draft |
| PR creation failure | task report (`REFUSED_*`, `STOPPED_*`) | branch or PR exists, base moved, token scope | rerun after the human closes the old branch or PR | resolve the state named in the report | disable the task | no partial publication; the run state shows the stopped item |
| CI failure (`build` red) | Actions tab, job logs of `publication-check`, `python`, `site` | publish-check refusal, protected file edit, test failure, site build error | push a fix to the PR branch | fix the cause named in the log | do not merge | a red PR cannot publish (required check `build` once the human configured it) |
| Deploy failure | Actions run `auto-deploy-pages`, jobs `build` and `deploy` | publish-check, site build, Pages permission, environment protection | re-run failed jobs, or dispatch `deploy-pages` | fix the named step | `ADP_AUTO_DEPLOY` not `enabled` | the previous site stays online (deploy-pages replaces the site only on success) |
| Wrong article published | the live page; the merged PR | a reviewer missed an error | none | open a PR that reverts the merge commit (`git revert -m 1 <sha>` for a merge commit) | `ADP_AUTO_DEPLOY` not `enabled` while the revert is prepared; merge the revert, then re-enable | the auto deploy publishes the revert; record the cause in the Issue |
| Duplicate article | `publish-check` code `DUPLICATE_UPDATE_ID` or `DUPLICATE_VERSION`; `run-state-decide` skip reasons | two PRs for one version, state lost | none | close the duplicate PR; if merged, revert it | disable the task | dedupe uses the committed run state and `data/`; verify after the revert |
| Source fetch failure | task report, `FAILED_REMOTE_STATE`, `verify-refs` output | GitHub API error, rate limit, source moved | rerun later | none in the repository; check the source registry if the source was removed | disable the task | nothing is published from a failed fetch |
| Smoke test red after deploy | `deploy-smoke FAILED` in the run | Pages propagation delay, base path error | rerun the job; open the site | revert the PR if the site is broken | `ADP_AUTO_DEPLOY` not `enabled` | revert and let the deploy publish it |

## Checks after any recovery

1. `PYTHONPATH=src python3 -m adp.cli publish-check --merge-context main` passes on `main`.
2. The live site lists the expected articles.
3. `docs/approvals/registry.json`, `docs/evidence/phase-0` and `phase-1`, and the approved records are unchanged (`publication-check` enforces this on every PR).
