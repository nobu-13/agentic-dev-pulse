"""Phase 1.1 WP4: source coverage. No source is enabled by this work. Synthetic data only."""
import json

import pytest

from adp import source_proposal as SP
from adp.util import REPO_ROOT, read_json
from adp_helpers import KIRO_DEV_ENABLED

SRC = read_json(REPO_ROOT / "sources.json")
ENTRY = next(s for s in SRC["sources"] if s["source_id"] == "aidlc-release-notes")
# The three sources that were enabled before Phase 1.1 (commit e2aea21). Any other id here means a source was enabled.
BASELINE_ENABLED = ["aidlc-git-files", "aidlc-release-meta", "aidlc-tags"]


def test_R_no_source_was_enabled_in_phase_1_1():
    # TDC (2026-12-14, human decisions 6 and 7) added exactly one source: aidlc-pinned-files, README and implementation files at exact pins
    # (tests/adp/test_pinned_files_source.py). The Release Notes entry below stays disabled.
    # Later (2026-12-19), the repository owner enabled kiro-crew-git-tags and kiro-crew-git-files (approval comment PR 18 issuecomment-7860922052).
    assert SP.enabled_source_ids(SRC) == sorted(sorted(BASELINE_ENABLED + ["aidlc-pinned-files", "kiro-crew-git-files", "kiro-crew-git-tags"]) + list(KIRO_DEV_ENABLED))
    assert ENTRY["enabled"] is False and ENTRY["automation_permission"]["state"] == "UNCONFIRMED"


def test_P_proposal_lists_open_decisions_and_enables_nothing():
    p = SP.proposal_for(ENTRY)
    assert p["status"] == "PROPOSAL_ONLY" and p["enabled"] is False and p["current_enabled"] is False
    text = " ".join(p["open_decisions"])
    assert "automation_permission is UNCONFIRMED" in text and "Confirm that the license covers Release Notes bodies" in text
    assert p["data_handling"]["store_raw_body"] is False


def test_N_disabled_source_is_not_read_without_synthetic_flag():
    with pytest.raises(SP.SourceNotEnabled):
        SP.reduce_body(ENTRY, {"tag_name": "v1", "body": "x"})


def test_B_synthetic_body_is_cut_at_the_quote_limit_and_hashed():
    body = "a" * 200
    r = SP.reduce_body(ENTRY, {"tag_name": "v1", "body": body}, synthetic=True)
    assert len(r["quote"]) == 200 and r["truncated"] is False and r["data_origin"] == SP.SYNTHETIC_ONLY
    r = SP.reduce_body(ENTRY, {"tag_name": "v1", "body": body + "b"}, synthetic=True)
    assert len(r["quote"]) == 200 and r["truncated"] is True and r["body_sha256"] != r["quote_sha256"]


def test_B_synthetic_flag_never_enables_the_registry_entry():
    SP.reduce_body(ENTRY, {"body": "x"}, synthetic=True)
    assert ENTRY["enabled"] is False


def test_R_audit_versions_without_release_notes_have_no_release_notes_evidence():
    """v2.8.0, v2.8.1, v2.8.2 and v2.10.0 were analyzed from the CHANGELOG only; no evidence reference comes from aidlc-release-notes."""
    for v in ("v2.8.0", "v2.8.1", "v2.8.2", "v2.10.0"):
        rec = json.loads((REPO_ROOT / "data/site-data/updates" / ("aidlc-release-%s.json" % v)).read_text(encoding="utf-8"))["record"]
        assert all(e.get("source_id") != "aidlc-release-notes" for e in rec["evidence_references"])
        assert "aidlc-release-notes" not in [s["source_id"] for s in rec["source_references"]]
