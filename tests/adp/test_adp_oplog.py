import os

import pytest
from adp import oplog as O

SUMMARY = {
    "run_id": "x", "package": "syn", "session_id": "s-1", "package_state": "COLLECTION_PARTIAL", "outcome": "UPDATES",
    "counts": {"candidates": 3, "new": 2, "content_update": 0, "unchanged": 1, "pending": 0, "excluded": 0, "to_process": 2},
    "failures": [{"source_id": "syn-tags", "kind": "HTTP_ERROR", "http_status": 500, "message_code": "HTTP_500"}],
    "auxiliary_failures": [{"source_id": "syn-files", "kind": "ACCESS_RESTRICTED", "http_status": 403, "message_code": "HTTP_403"}],
    "disabled_sources": ["syn-other"], "gate_verdict": "REVIEW", "gate_reason_codes": ["completeness.partial"],
    "delivery_state": "DRY_RUN_OK", "synthetic": True,
}


def test_run_log_markdown_sections_and_synthetic_label():
    md = O.render_run_log(SUMMARY)
    assert md.startswith("# Run log: syn")
    for h in ("## Counts", "## Required source failures", "## Auxiliary source failures", "## Disabled sources", "## Gate reason codes"):
        assert h in md
    assert "SYNTHETIC RUN" in md and "| `syn-tags` | HTTP_ERROR | 500 | HTTP_500 |" in md
    assert "- to_process: 2" in md and "completeness.partial" in md


def test_non_synthetic_has_no_label_and_empty_lists_say_none():
    s = dict(SUMMARY, synthetic=False, failures=[], auxiliary_failures=[], disabled_sources=[], gate_reason_codes=[])
    md = O.render_run_log(s)
    assert "SYNTHETIC" not in md and md.count("None.") == 4


def test_free_text_cannot_enter_through_codes_or_ids():
    s = dict(SUMMARY, failures=[{"source_id": "Source Text: PAGE BODY", "kind": "any text here", "http_status": "500",
                                 "message_code": "<html>BODY</html>"}], package_state="free text", delivery_state="a b")
    md = O.render_run_log(s)
    for bad in ("PAGE BODY", "any text", "BODY", "free text", "a b"):
        assert bad not in md
    assert "INVALID_CODE" in md and "invalid-id" in md


def test_unknown_keys_are_never_printed():
    s = dict(SUMMARY, text="SOURCE TEXT CANARY", body="BODY CANARY", raw="RAW CANARY")
    md = O.render_run_log(s)
    assert "CANARY" not in md


@pytest.mark.parametrize("secret", [
    "ghp_" + "a" * 36, "github_pat_" + "B" * 30, "AKIA" + "A" * 16, "Bearer abcdefghijklmnop", "Authorization: token xyz",
    "password=hunter2", "https://user:pw@example.invalid/x", "someone@example.org",
    "/home/someone/work/repo", "/tmp/adp-private-xyz/file", "/Users/someone/x", "C:\\Users\\someone\\x", "/var/folders/ab/cd",
    "-----BEGIN PRIVATE KEY-----\nabc\n-----END PRIVATE KEY-----",
])
def test_redact_removes_secrets_and_paths(secret):
    out = O.redact("before %s after" % secret)
    for frag in ("ghp_", "github_pat_", "AKIAAAAA", "abcdefghijklmnop", "hunter2", "pw@", "someone", "/tmp/", "adp-private", "PRIVATE KEY"):
        assert frag not in out
    assert out.startswith("before") and "[" in out


def test_redact_cwd():
    assert os.getcwd() not in O.redact("running in %s now" % os.getcwd()) or len(os.getcwd()) <= 3


def test_redact_keeps_normal_text_and_urls():
    t = "See https://example.invalid/releases/v1 for update syn-release-v1"
    assert O.redact(t) == t


def test_failure_issue_title_body():
    s = dict(SUMMARY, outcome="COLLECTION_FAILED", package_state="COLLECTION_FAILED")
    title, body = O.render_failure_issue(s)
    assert title == "Run failed: syn (COLLECTION_FAILED)"
    assert "No source text is included" in body and "403 and 429" in body and "# Run log" not in body
    assert "| `syn-tags` |" in body


def test_failure_issue_redacts_even_if_a_secret_slips_in():
    s = dict(SUMMARY, package="ghp_" + "a" * 36)
    title, body = O.render_failure_issue(s)
    assert "ghp_" not in title + body


def test_no_em_dash_in_output():
    title, body = O.render_failure_issue(SUMMARY)
    assert "\u2014" not in title + body + O.render_run_log(SUMMARY)
