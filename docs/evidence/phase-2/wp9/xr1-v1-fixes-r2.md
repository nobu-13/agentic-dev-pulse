# XR-1 v1 fixes (r2)

Independent review XR-1 v1 of HEAD 026dca5 returned NEEDS_CHANGES (3 Major, 7 Minor, no Critical). This file records the fixes. They have no independent review yet. XR-1 v2 is performed by the orchestrator next. This is not a human or architect approval.

- Major 1: REDISTRIBUTE is now required in `kiro_view.build_view` and `kiro_analysis.render` before verbatim quotes are output. Without it the item is refused.
- Major 2: `kiro_analysis.build_input` requires PROCESS. `kiro_view.build_view` requires PROCESS, PUBLISH and REDISTRIBUTE. Both take a required `registry` argument. The real Kiro entries (10, all disabled, no evidence) are refused.
- Major 3: the public `permit=` parameter is removed from `validate_declaration`, `evaluate_scope` and `run_gate_scoped`. Tests use the private hook `kiro_scope._TEST_PERMIT_HOOK`.
- Minor: a huge `Retry-After` now refuses acknowledgement. Backfill budget has floors, ceilings and date checks. Docs say 10 Kiro entries, not 9.
- Not fixed: adapters accept any transport, and budget approval is self-attested (both in `remaining-work.md`).
- Tests: Python 2424 passed, 1 skipped, 789 subtests passed. Strict guard tests 177 passed. New tests in `tests/adp/test_adp_xr1_fixes.py` fail on the pre-fix source. No site file changed.
- `xr1-cross-cutting-verification.json` and `xr1-verification-summary.md` were not edited. They say 9 Kiro entries and that PROCESS and PUBLISH are unwired. Both statements are superseded by this file.
