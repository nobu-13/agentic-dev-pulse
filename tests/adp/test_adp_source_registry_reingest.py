"""WP4 to WP6 of the source registry activation: re-ingest of the 34 backfill candidates and the anomalies it must refuse.
Everything here is offline: committed evidence, the formal sources.json and temp directories. No model, no network."""
import copy
import importlib.util
import json
import os

import pytest

from adp import pinning as PIN
from adp import adapters as A
from adp import metadata_only as MO
from adp import publish_check as PC
from adp.registry import Registry
from adp.util import parse_iso, read_json
from adp_helpers import FakeClient, file_resp
from test_adp_publish_check import write_tree, granted_registry, codes as pc_codes  # noqa: F401
from adp_helpers import registered_approval_only  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
_spec = importlib.util.spec_from_file_location("source_registry_reingest", os.path.join(ROOT, "scripts", "source_registry_reingest.py"))
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)

NOW = parse_iso("2026-12-12T00:00:00Z")
OUT = os.path.join(S.ACT)


@pytest.fixture(scope="module")
def reg():
    return Registry.load(now=NOW)


@pytest.fixture(scope="module")
def matrix():
    return S.rj(S.MATRIX)


def entry(matrix, v):
    return copy.deepcopy(next(e for e in matrix["analyzed"] if e["version"] == v))


# ------------------------------------------------------------------------------------------------ committed results

def test_committed_results_cover_34_candidates_with_a_status_and_reason():
    wp4 = S.rj(os.path.join(OUT, "wp4", "wp4-reingest.json"))
    wp5 = S.rj(os.path.join(OUT, "wp5", "wp5-metadata-only.json"))
    rows = wp4["versions"] + wp5["versions"]
    assert len(rows) == 34 and len({r["version"] for r in rows}) == 34
    assert wp4["counts"] == {"INGESTED": 0, "REINGEST_BLOCKED": 27}
    assert wp5["counts"] == {"INGESTED": 7, "REINGEST_BLOCKED": 0}
    for r in rows:
        assert r["status"] in ("INGESTED", "REINGEST_BLOCKED")
        if r["status"] == "REINGEST_BLOCKED":
            assert r["cause_category"] in S.CAUSES and r["cause_detail"] and r["reanalysis_needed"] is True


def test_completeness_and_gates_in_the_committed_results():
    wp6 = S.rj(os.path.join(OUT, "wp6", "wp6-completeness.json"))
    c = wp6["completeness"]
    assert c["complete"] is True and c["candidates"] == 34 and c["problems"] == []
    assert c["quality_gate_block"] == [] and c["quality_gate_source_disabled"] == []
    assert all(p["refused"] for p in wp6["publication_gate"]) and len(wp6["publication_gate"]) == 34
    assert all(r["verdict"] != "BLOCK" for r in wp6["quality_gate"].values())
    assert len(wp6["hashes"]) == 34 and all(h["content_sha256"] and h["record_file_sha256"] for h in wp6["hashes"])


def test_original_and_reingest_timestamps_stay_apart():
    wp4 = S.rj(os.path.join(OUT, "wp4", "wp4-reingest.json"))
    assert wp4["reingested_at"] and "T" in wp4["reingested_at"]
    man = S.rj(os.path.join(ROOT, "docs/evidence/phase-1/backfill-readiness/wp4-rev1/dual-run-manifest.json"))
    assert man["created_at"] != wp4["reingested_at"]


def test_nothing_was_written_to_site_data_and_no_human_approval():
    assert not os.path.exists(os.path.join(ROOT, "data", "site-data")) or registered_approval_only()
    wp6 = S.rj(os.path.join(OUT, "wp6", "wp6-completeness.json"))
    for h in wp6["hashes"]:
        p = os.path.join(ROOT, h["location"])
        text = open(p, encoding="utf-8").read()
        assert "HUMAN_APPROVED" not in text and '"decision": "APPROVED"' not in text


def test_metadata_only_rows_match_the_contract_and_are_refused_without_review(reg):
    for v in ("v0.1.0", "v0.1.1", "v0.1.2", "v0.1.3", "v0.1.4", "v0.1.5", "v0.1.6"):
        r = S.wp5_row(v, reg, NOW)
        assert r["status"] == "INGESTED" and r["contract_errors"] == [] and r["gate_errors"] == []
        assert r["analysis_state"] == "NOT_ANALYZED" and r["publication_refused_without_human_review"] is True
        assert r["reason_not_analyzable"]["code"] and r["official_url"].startswith("https://github.com/")


def test_v2_12_0_is_blocked_by_the_integration_generator_not_by_a_bypass(reg, matrix):
    row = S.wp4_row(entry(matrix, "v2.12.0"), reg, NOW)
    assert row["status"] == "REINGEST_BLOCKED" and row["cause_category"] == "BUNDLE_GENERATOR_CHANGE"
    assert row["bundle_input_sha256_equals_manifest"] is True and row["agent_a_b_verified_under_current_validator"] is True


def test_other_versions_are_blocked_because_the_bundle_is_missing(reg, matrix):
    row = S.wp4_row(entry(matrix, "v2.1.4"), reg, NOW)
    assert row["status"] == "REINGEST_BLOCKED" and row["cause_category"] == "MISSING_ARTIFACT"


# ------------------------------------------------------------------------------------------------ anomalies

def test_out_of_scope_file_is_refused_before_any_request(reg):
    src = reg.get("aidlc-git-files")
    client = FakeClient({})
    for path in ("src/adp/cli.py", "README.md", "../etc/passwd", "docs/CHANGELOG.md"):
        with pytest.raises((PIN.PinError, A.AdapterError)):
            PIN.fetch_pinned_file(client, src, "awslabs/aidlc-workflows", path, "a" * 40)
    assert client.calls == []


def test_changelog_fetch_verifies_the_blob_sha(reg):
    src = reg.get("aidlc-git-files")
    ep = "repos/awslabs/aidlc-workflows/contents/CHANGELOG.md"
    resp = file_resp("CHANGELOG.md", "## [1.0.0] - 2026-01-01\n- x\n", sha="0" * 40)
    with pytest.raises(PIN.PinError):
        PIN.fetch_pinned_file(FakeClient({ep: resp}), src, "awslabs/aidlc-workflows", "CHANGELOG.md", "a" * 40)


def test_unlicensed_source_is_refused_for_metadata_only(matrix):
    doc = copy.deepcopy(read_json(os.path.join(ROOT, "sources.json")))
    for s in doc["sources"]:
        if s["source_id"] == "aidlc-release-meta":
            s["publication_permission"] = {"state": "NOT_GRANTED", "basis": [], "evidence": "not granted", "checked_at": "2026-12-11"}
    bad = Registry(doc, now=NOW)
    rec = S.rj(S.metadata_only_location("v0.1.0"))
    assert any(c == "PUBLICATION_NOT_GRANTED" for c, _ in MO.gate_check(rec, bad))
    assert S.wp5_row("v0.1.0", bad, NOW)["status"] == "REINGEST_BLOCKED"


def test_input_bundle_hash_mismatch_blocks_reingest(matrix, tmp_path):
    e = entry(matrix, "v2.12.0")
    src = os.path.join(ROOT, e["bundle"]["candidates"][0]["path"])
    b = S.rj(src)
    b["prepared_at"] = "2030-01-01T00:00:00Z"
    p = tmp_path / "bundle.json"
    p.write_text(json.dumps(b), encoding="utf-8")
    e["bundle"]["candidates"][0]["path"] = str(p)
    assert S.bundle_for(e) is None
    row = S.wp4_row(e, Registry.load(now=NOW), NOW)
    assert row["status"] == "REINGEST_BLOCKED" and row["cause_category"] == "MISSING_ARTIFACT"


def test_swapped_agent_output_is_detected(matrix, tmp_path):
    e = entry(matrix, "v2.12.0")
    a, b = e["agent_outputs"]["A"]["check"]["file"], e["agent_outputs"]["B"]["check"]["file"]
    e["agent_outputs"]["A"]["check"]["file"], e["agent_outputs"]["B"]["check"]["file"] = b, a
    probs = S.agent_output_problems(e)
    assert any(p.startswith("A output hash differs") for p in probs) and any(p.startswith("B output hash differs") for p in probs)
    row = S.wp4_row(e, Registry.load(now=NOW), NOW)
    assert row["status"] == "REINGEST_BLOCKED" and row["cause_category"] == "HASH_MISMATCH"


def test_stale_revision_is_detected(matrix):
    e = entry(matrix, "v2.12.0")
    e["manifest"] = "docs/evidence/phase-1/dual-agent-optimization/pilot/v2.12.0/dual-run-manifest.json"
    assert any("manifest file hash differs" in p for p in S.agent_output_problems(e))
    # the four corrected Tag-only versions read the closure revision, never the earlier candidate
    for v in S.REVISED:
        assert "tag-only-rev2" in S.record_location(v)[0]
        assert "tag-only-rev2" in entry(matrix, v)["manifest"]


def test_unapproved_article_and_metadata_only_publication_are_refused(reg):
    rec = S.load_record(S.record_location("v0.1.7")[0])
    errs = {c for c, _ in S.publication_refusal(rec, reg)}
    assert "NO_HUMAN_REVIEW" in errs and "REVIEW_STATUS" in errs
    mo = S.rj(S.metadata_only_location("v0.1.0"))
    errs = {c for c, _ in S.publication_refusal(mo, reg, metadata_only=True)}
    assert "NO_HUMAN_REVIEW" in errs
    assert {c for c, _ in MO.publication_check(mo, None, reg)} >= {"NO_HUMAN_REVIEW", "REVIEW_STATUS"}


def test_stale_review_digest_is_refused(tmp_path):
    def edit(index, item, detail, rec):
        pass

    root = write_tree(tmp_path, edit)
    site = tmp_path / "site-data" / "updates"
    f = next(site.iterdir())
    d = json.loads(f.read_text(encoding="utf-8"))
    d["record"]["title"]["en"] = "Edited after the review"
    f.write_text(json.dumps(d), encoding="utf-8")
    c = {code for code, _ in PC.check_published(root, granted_registry(), allow_any_dir=True)}
    assert "RECORD_CHANGED_AFTER_REVIEW" in c


def test_review_digest_of_committed_candidates_is_stable_and_distinct():
    wp6 = S.rj(os.path.join(OUT, "wp6", "wp6-completeness.json"))
    analyzed = [h for h in wp6["hashes"] if h["kind"] == "analyzed"]
    assert len({h["review_digest"] for h in analyzed}) == 27
    for h in analyzed:
        rec = S.load_record(os.path.join(ROOT, h["location"]))
        assert PC.review_digest(rec) == h["review_digest"] and rec["content_sha256"] == h["content_sha256"]


def test_live_check_stops_on_429_and_respects_the_request_limit(reg, matrix):
    class Limited:
        def __init__(self):
            self.n = 0

        def get(self, endpoint):
            self.n += 1
            return A.Response(429, b"", {})

    c = Limited()
    res = S.live_check(matrix, reg, sleep=lambda s: None, client=c)
    assert c.n == 1 and res["stopped_on_http"] == 429
    assert all(r["status"] in ("NOT_EXECUTED", "FETCH_FAILED") for r in res["per_version"].values())
