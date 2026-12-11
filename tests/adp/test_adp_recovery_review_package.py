"""Reproducible recovery WP10 and WP9: the committed review package, its scan, and a synthetic session-loss simulation."""
import copy
import importlib.util
import os
import shutil

import pytest

from adp import input_manifest as IM
from adp.publish_check import review_digest
from adp.util import read_json, write_json
from adp_helpers import NOW
from test_adp_agentic import CFG, QUALITY
from test_adp_input_manifest import ManFlow, _bound

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
_spec = importlib.util.spec_from_file_location("recovery_review_package", os.path.join(ROOT, "scripts", "recovery_review_package.py"))
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)
PKG = P.DEFAULT_OUT


@pytest.fixture(scope="module")
def built():
    files, recs = P.build()
    return files, recs


def test_committed_package_equals_a_fresh_build(built):
    files, _ = built
    assert sorted(os.listdir(PKG)) == sorted(files)
    for name, text in files.items():
        with open(os.path.join(PKG, name), encoding="utf-8") as f:
            assert f.read() == text, "review-package/%s is stale: rerun scripts/recovery_review_package.py" % name


def test_all_34_candidates_with_route_counts(built):
    files, recs = built
    assert len(recs) == 34 and len({r["version"] for r in recs}) == 34 and len(files) == 35
    cands = P.load_candidates()
    counts = {}
    for c in cands:
        counts[c["route"]] = counts.get(c["route"], 0) + 1
    assert counts == {"REUSE_AB_NEW_INTEGRATION": 17, "NEW_ANALYSIS": 10, "METADATA_ONLY": 7}
    idx = files["index.md"]
    for c in cands:
        assert "[%s.md](%s.md)" % (c["version"], c["version"]) in idx
    assert "| REUSE_AB_NEW_INTEGRATION | 17 |" in idx and "| NEW_ANALYSIS | 10 |" in idx and "| METADATA_ONLY | 7 |" in idx


def test_hashes_in_the_package_are_recomputed_and_equal_the_recorded_state(built):
    files, recs = built
    overall = P.rj(os.path.join(P.REC, "batches", "overall-state.json"))
    by_v = {r["version"]: r for r in recs}
    for s in overall["versions"]:
        r = by_v[s["version"]]
        assert r["content_sha256"] == s["record_content_sha256"] and review_digest(r) == s["review_digest"]
        t = files[s["version"] + ".md"]
        assert "`%s`" % s["record_content_sha256"] in t and "`%s`" % s["review_digest"] in t
    for r in recs:
        assert r["review_status"] == "REVIEW_REQUIRED" and "human_review" not in r


def test_entry_hash_follows_the_record_not_a_stored_value(tmp_path, monkeypatch):
    c = next(x for x in P.load_candidates() if x["version"] == "v2.1.1")
    rec = P.rj(c["record_path"])
    rec["summary"]["en"] += " changed"
    alt = tmp_path / "record.json"
    write_json(str(alt), rec)
    c2 = dict(c, record_path=str(alt))
    text = P.render_candidate(c2)
    assert review_digest(rec) in text and review_digest(P.rj(c["record_path"])) not in text


def test_old_versus_new_statements_follow_the_route():
    cands = {c["version"]: c for c in P.load_candidates()}
    new = P.render_candidate(cands["v2.1.1"])
    assert "the analysis is new and is not the old one" in new
    reuse = P.render_candidate(cands["v2.7.0"])
    assert "Agent A and Agent B were reused" in reuse and "the Integration is new" in reuse
    mo = P.render_candidate(cands["v0.1.3"])
    assert "same committed file as the old candidate" in mo and "Facts (Metadata-only)" in mo
    # v2.12.0: same Record Hash as the old record, different claims and Review Digest: the package must say why
    t = P.render_candidate(cands["v2.12.0"])
    assert "Record Hash equal to the old one: **yes**" in t and "Review Digest equal to the old one: **no**" in t


def test_tag_only_display_class_is_exact(built):
    files, recs = built
    tag = {r["version"] for r in recs if P.is_tag_only(r)}
    assert tag == {"v2.1.1", "v2.1.2", "v2.1.3", "v2.1.4", "v2.1.5", "v2.1.6", "v2.1.7", "v2.2.0", "v2.3.0", "v2.6.18"}
    assert files["index.md"].count("Tag-only exact") == 10


def test_entries_carry_articles_evidence_unknowns_gate_and_manifest(built):
    files, _ = built
    t = files["v2.1.1.md"]
    for part in ("ja:", "en:", "FACT to Evidence mapping", "https://github.com/awslabs/aidlc-workflows/blob/", "INFERENCE items", "UNKNOWN items",
                 "Quality Gate result", "input-manifest.json", "Latest Record Hash", "Latest Review Digest", "REVIEW_REQUIRED"):
        assert part in t, part


def test_index_states_the_approval_procedure_and_open_human_items(built):
    idx = built[0]["index.md"]
    assert "HUMAN_APPROVED is not set by this work" in idx and "Publication Gate stays strict" in idx
    assert "reviewed_record_sha256" in idx and "reviewed_content_sha256" in idx
    assert "Source enablement approver" in idx and "Fact check" in idx


def test_committed_package_scan_is_clean(built):
    files, recs = built
    assert P.scan(files, recs) == []


def test_scan_finds_credentials_em_dash_and_over_limit_quotes(built):
    files, recs = built
    bad = dict(files)
    bad["x.md"] = "token ghp_" + "a" * 30 + " and a dash \u2014 here"
    found = P.scan(bad, [])
    assert any("credential" in f for f in found) and any("em dash" in f for f in found)
    rec = copy.deepcopy(next(r for r in recs if r["version"] == "v2.1.1"))
    long_quote = "word " * 60
    quote_ref = next(e for e in rec["evidence_references"] if e.get("excerpt"))
    quote_ref["excerpt"] = long_quote
    fact = next(c for c in rec["claims"] if c["kind"] == "FACT" and quote_ref["ref_id"] in c["evidence_refs"])
    fact["text"]["en"] = long_quote
    found = P.scan({}, [rec])
    assert any("quote of" in f for f in found) and any("verbatim run" in f for f in found)


def test_package_contains_no_credentials_or_em_dashes_on_disk():
    for name in os.listdir(PKG):
        with open(os.path.join(PKG, name), encoding="utf-8") as f:
            assert P.scan({name: f.read()}, []) == [], name


# ------------------------------------------------------------------------------------------------ session-loss simulation (WP9)

def test_session_loss_simulation_rebuild_from_persisted_manifest_only(tmp_path):
    """Same-session simulation with a fake fetch (not a separate Kiro Web session): session 1 persists the bound manifest and the agent
    outputs, the whole workspace is deleted, session 2 rebuilds the bundle from the persisted manifest and the (fake) official source only."""
    f, bm = _bound(tmp_path)
    keep = tmp_path / "persisted"
    (keep / "manifests").mkdir(parents=True)
    write_json(IM.manifest_path(str(keep / "manifests"), f.uid), bm)
    client, reg, original_hash = f.client(), f.reg, bm["input_bundle_sha256"]
    shutil.rmtree(f.out)
    assert not os.path.exists(f.out)
    persisted = read_json(IM.manifest_path(str(keep / "manifests"), f.uid))
    assert IM.verify_manifest(persisted) == []
    bundle, rep = IM.rebuild_bundle(persisted, client, reg, CFG, QUALITY, NOW)
    assert rep["result"] == "MATCH" and rep["rebuilt_input_bundle_sha256"] == original_hash
    # the rebuilt bundle is the one the persisted outputs are bound to
    assert persisted["outputs"]["agent_a_output_sha256"] and persisted["outputs"]["integration_output_sha256"]


def test_session_loss_with_a_changed_official_source_is_refused(tmp_path):
    f = ManFlow(tmp_path)
    m = f.make_manifest()
    shutil.rmtree(f.out)
    changed = ManFlow.__new__(ManFlow)
    changed.__dict__.update(f.__dict__)
    changed.text = f.text + "\n- extra line that the original did not have\n"
    with pytest.raises(IM.ManifestError):
        f.rebuild(m, changed.client())


# ------------------------------------------------------------------------------------------------ reuse provenance

_rspec = importlib.util.spec_from_file_location("recovery_reuse_provenance", os.path.join(ROOT, "scripts", "recovery_reuse_provenance.py"))
RP = importlib.util.module_from_spec(_rspec)
_rspec.loader.exec_module(RP)


def test_every_reused_version_has_a_committed_reuse_provenance_equal_to_a_fresh_build():
    files, overall = RP.build()
    assert len(files) == 17
    for v, d in files.items():
        p = RP.path_of(overall, v)
        with open(p, encoding="utf-8") as f:
            assert f.read() == RP.render(d), "%s is stale: rerun scripts/recovery_reuse_provenance.py" % p
        assert d["original_integration_reused"] is False and "NOT run in this recovery" in d["statement"]
        assert d["ab_outputs_index"].endswith("batches/ab-outputs-index.json") and os.path.isfile(os.path.join(ROOT, d["ab_outputs_index"]))
        for role in ("A", "B"):
            r = d["reused"][role]
            assert r["output_hash_equal_in_both_runs"] is True
            assert RP.sha_file(os.path.join(ROOT, r["output_path"])) == r["output_file_sha256"]
        assert os.path.isfile(os.path.join(ROOT, d["original_dual_run"]["manifest_path"]))
        assert RP.sha_file(os.path.join(ROOT, d["original_dual_run"]["manifest_path"])) == d["original_dual_run"]["manifest_file_sha256"]


def test_review_package_and_final_report_point_to_the_reuse_provenance(built):
    files, _ = built
    reuse = [c for c in P.load_candidates() if c["route"] == "REUSE_AB_NEW_INTEGRATION"]
    assert len(reuse) == 17
    for c in reuse:
        text = files["%s.md" % c["version"]]
        assert "reuse-provenance.json" in text and "not run in this recovery" in text
    for c in P.load_candidates():
        if c["route"] != "REUSE_AB_NEW_INTEGRATION":
            assert "reuse-provenance.json" not in files["%s.md" % c["version"]]
    with open(os.path.join(P.REC, "final-report.md"), encoding="utf-8") as f:
        report = f.read()
    assert "reuse-provenance.json" in report and "NOT run in this recovery" in report


def test_reuse_provenance_does_not_alter_the_reused_outputs_or_the_recovery_records():
    files, overall = RP.build()
    for v, d in files.items():
        ev = os.path.dirname(RP.path_of(overall, v))
        nm = read_json(os.path.join(ev, "dual-run-manifest.json"))
        uid = d["update_id"]
        for role in ("A", "B"):
            assert nm["runs"][role]["outputs"][uid]["output_sha256"] == d["reused"][role]["output_canonical_sha256"]
