"""CI guard: with ADP_FAIL_ON_SKIP=1 a skipped test is a failure, so a required check that did not run cannot pass.

Only the tests below may skip, each for a reason that is an environment property, not a missing checkout history:
- the WP6 work tree is a local-only directory that is never committed. The logic is covered by test_source_measures_are_recomputed_from_a_synthetic_work_tree, which always runs;
- the real preview build needs site/node_modules. The site job runs it after npm ci with ADP_REQUIRE_PREVIEW_BUILD=1, where a missing node_modules is a failure, not a skip;
- the two private-input handoff tests (regeneration from the pinned audit bundle, audit-line scan) need nobu-13/agentic-dev-pulse-private, which CI cannot read. The
  always-run test_committed_outputs_match_provenance checks the committed outputs against provenance.json instead; see docs/ops/phase-1.1-crew-readiness.md (WP4).
"""
import os

ALLOWED_SKIPS = (
    "tests/adp/test_adp_backfill_wp6_evidence.py::test_source_measures_are_recomputed_when_the_work_tree_bundles_exist",
    "tests/adp/test_preview_artifact.py::test_real_preview_build_passes_inspection",
    "tests/adp/test_phase1_1_crew_handoff.py::test_regeneration_from_private_inputs_is_byte_identical",
    "tests/adp/test_phase1_1_crew_handoff.py::test_no_audit_line_is_committed_to_the_repository",
)


def pytest_report_teststatus(report, config):
    if os.environ.get("ADP_FAIL_ON_SKIP") == "1" and report.skipped and report.nodeid not in ALLOWED_SKIPS:
        return "failed", "F", "SKIPPED-AS-FAILURE"


def pytest_sessionfinish(session, exitstatus):
    if os.environ.get("ADP_FAIL_ON_SKIP") != "1":
        return
    skipped = [r for r in session.config.pluginmanager.get_plugin("terminalreporter").stats.get("skipped", []) if r.nodeid not in ALLOWED_SKIPS]
    if skipped:
        print("\nADP_FAIL_ON_SKIP: unexpected skips: " + ", ".join(sorted({r.nodeid for r in skipped})))
        session.exitstatus = 1
