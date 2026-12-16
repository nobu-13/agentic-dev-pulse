# WP2b.1 verification summary

Start HEAD `70dfe5bd599c0b9cf85fa58b1f1aeb90005d732c`, base `origin/main` `e2aea21c420b76867e6718f86115508d95a11359`.

These are local results on the working tree before this file and its ledger entry existed. The run after registration, the final HEAD
and the GitHub Actions results are in `docs/design/phase-2/wp2b-1/final-report.md`. A file cannot record a run that includes its own
registration, so this summary does not try.

| Check | Result |
|---|---|
| Baseline before changes | 1876 passed, 2 skipped, 789 subtests passed |
| After changes, default environment | 1963 passed, 2 skipped, 789 subtests passed, 0 failed |
| After changes, `GITHUB_ACTIONS=true` (strict mode) | 1963 passed, 2 skipped, 789 subtests passed, 0 failed |
| New tests | 87 (S01 to S33, P01 to P07, with parametrized cases) |
| WP2b N1 to N24 | 24 of 24 ids, 37 of 37 cases pass |
| Mutation probe | 12 mutants, 12 killed |
| Phase-0/1 tracked files | 1540; 0 changed against the start HEAD and against `origin/main`; 0 untracked |
| `data/`, `sources.json`, `schemas/`, `site/`, `docs/ops/`, `packages/`, `.kiro/` | unchanged against `origin/main` |
| Sources enabled | 0. H-1 UNAPPROVED |
