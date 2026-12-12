# Morning handoff

State: branch feat/phase2-kiro-information-pipeline, local commits only. Origin branch and Draft PR #18 still point at bb2325c. Nothing was pushed by this run. CI has not run on any new commit.

## What to do first

1. Push the branch (the orchestrator does this) and watch CI. Python, strict evidence guard and site jobs have only been run locally.
2. Read `cross-cutting-review.md` (what is connected and what is not) and `remaining-work.md`.
3. Decide the items in `FINAL_REPORT_JA.md` section "朝の人間判断事項".

## Facts to keep in mind

- All Kiro entries in `sources.json` are disabled. H-1 is UNAPPROVED. Nothing touched a real source.
- WP8 was not executed. Its drafts in `docs/design/phase-2/wp8-prep/` are not approved.
- Independent review files exist outside the repository (task directory) for WP2 to WP7. XR-1 review v1 (HEAD 026dca5) returned NEEDS_CHANGES (3 Major, 7 Minor). The fixes made afterwards have no independent review yet; XR-1 v2 is performed by the orchestrator next. No WP is approved by a human or architect.
- Local verification after the XR-1 v1 fixes: 2424 passed, 1 skipped, 789 subtests; 177 strict guard tests; vitest 403 and the site build are from before the fixes (no site file changed); 403 vitest; build and `astro check` clean.
- Browser verification of the Kiro page was not done.

## Commands

```
python3 -m pytest -q
ADP_EVIDENCE_STRICT=1 python3 -m pytest -q tests/adp/test_adp_evidence_guard.py tests/adp/test_adp_evidence_guard_strict.py
cd site && ASTRO_TELEMETRY_DISABLED=1 npm run build && npx astro check && npm test
git diff --stat origin/main -- docs/evidence/phase-0 docs/evidence/phase-1 data
```
