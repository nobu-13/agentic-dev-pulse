"""AI-DLC package, prerelease policy, platform fixes and the pipeline. Fixtures are SYNTHETIC (example-org).
The committed real-data evidence is checked for consistency only (no network)."""
import tempfile
import base64
import json
import os

import pytest

from adp import adapters as A
from adp import collection as C
from adp import delivery as D
from adp import gate as G
from adp import pipeline as PL
from adp import plan as P
from adp import record as Rec
from adp import sitedata as S
from adp.package import PackageError, load_package, validate_package
from adp.registry import Registry
from adp.util import REPO_ROOT, read_json
from adp_helpers import NOW, FakeClient, file_resp, jresp, make_record, make_registry, make_source, releases_resp, tags_resp, KIRO_DEV_ENABLED

REL = "repos/example-org/example-repo/releases"
TAGS = "repos/example-org/example-repo/tags"
FILE = "repos/example-org/example-repo/contents/CHANGELOG.md"
CHANGELOG = "# Changelog\n\n## [1.1.0] - 2026-12-01\n\nCompatibility: breaking for scripts\n\nbody text\n\n## [1.0.0] - 2026-11-01\n"


def _reg():
    return make_registry(make_source("syn-tags", endpoints=[TAGS]), make_source("syn-rel", endpoints=[REL]),
                         make_source("syn-files", role="AUXILIARY", endpoints=[FILE]))


def _collect(reg, rels, tags):
    client = FakeClient({TAGS: tags_resp(*tags), REL: releases_resp(*rels), FILE: file_resp("CHANGELOG.md", CHANGELOG)})
    ad = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
    return C.collect_package(reg, "syn", ad, NOW)


RELS = [("v1.1.0", False, False), ("v1.2.0-preview.1", True, False), ("v0.9.0", False, True)]
TAGLIST = ("v1.1.0", "v1.2.0-preview.1", "v1.3.0-rc.1", "v1.0.0")


def test_prerelease_excluded_for_mvp_policy_and_pending_when_undecided():
    col = _collect(_reg(), RELS, TAGLIST)
    ex = {d["update_id"]: d for d in P.build_plan(col, "s", NOW, prerelease_policy="EXCLUDE_MVP")["candidates"]}
    assert ex["syn-release-v1.2.0-preview.1"]["reason_code"] == "PRERELEASE_EXCLUDED_MVP"
    assert ex["syn-release-v1.2.0-preview.1"]["decision"] == "EXCLUDED"
    assert ex["syn-release-v0.9.0"]["reason_code"] == "DRAFT_RELEASE"
    assert ex["syn-release-v1.1.0"]["decision"] == "NEW"
    # tag-only prerelease (no release entry) is a prerelease by its name and is excluded too
    assert ex["syn-tag-v1.3.0-rc.1"]["reason_code"] == "PRERELEASE_EXCLUDED_MVP"
    assert ex["syn-tag-v1.1.0"]["reason_code"] == "TAG_COVERED_BY_RELEASE"
    assert ex["syn-tag-v1.0.0"]["decision"] == "NEW"
    assert ex["syn-file-changelog.md"]["reason_code"] == "SUPPORTING_FILE_ONLY"
    und = {d["update_id"]: d for d in P.build_plan(col, "s", NOW)["candidates"]}
    assert und["syn-release-v1.2.0-preview.1"]["reason_code"] == "PRERELEASE_POLICY_UNDECIDED"
    assert und["syn-tag-v1.3.0-rc.1"]["reason_code"] == "PRERELEASE_POLICY_UNDECIDED"
    with pytest.raises(ValueError):
        P.build_plan(col, "s", NOW, prerelease_policy="MAYBE")


def test_plan_with_policy_verifies_and_counts_reconcile():
    plan = P.build_plan(_collect(_reg(), RELS, TAGLIST), "s", NOW, prerelease_policy="EXCLUDE_MVP")
    assert P.verify_plan(plan) == []
    assert plan["counts"]["to_process"] == plan["counts"]["new"] == 2


def test_gate_blocks_prerelease_record_when_policy_excludes_it(tmp_path):
    from adp_helpers import make_plan, write_run
    rec = make_record(release_status="prerelease")
    reg = make_registry(make_source())
    run = write_run(str(tmp_path / "r"), make_plan([rec]), [rec])
    assert G.run_gate(run, reg, {"prerelease_policy": "EXCLUDE_MVP"}, None, None, NOW)["reason_codes"].count("policy.release_status") == 1
    assert "policy.release_status" not in G.run_gate(run, reg, None, None, None, NOW)["reason_codes"]
    draft = make_record("syn-release-d", release_status="draft")
    run2 = write_run(str(tmp_path / "r2"), make_plan([draft]), [draft])
    assert "policy.release_status" in G.run_gate(run2, reg, None, None, None, NOW)["reason_codes"]
    with pytest.raises(G.ConfigError):
        G.resolve_severity({"severity": {"policy.release_status": "REVIEW"}})


def test_count_prs_sends_owner_prefix_and_filters_on_head_ref():
    calls = []

    def run(args):
        calls.append(" ".join(args))
        return 0, json.dumps([{"head": {"ref": "adp/x/aaaaaaaa"}}, {"head": {"ref": "other"}}]).encode(), b""
    g = D.GhApiRemote("example-org/example-repo", run, enabled=True, env={})
    assert g.count_prs("adp/syn-release-v1/aaaaaaaa") == 0
    assert "head=example-org:adp/syn-release-v1/aaaaaaaa" in calls[0]


def test_remote_distinguishes_not_found_from_failure():
    g404 = D.GhApiRemote("example-org/example-repo", lambda a: (1, b"", b"gh: Not Found (HTTP 404)"), enabled=True, env={})
    assert g404.branch_exists("adp/syn-a-b/aaaaaaaa") is False
    g500 = D.GhApiRemote("example-org/example-repo", lambda a: (1, b"", b"gh: boom (HTTP 502)"), enabled=True, env={})
    with pytest.raises(D.DeliveryError) as e:
        g500.branch_exists("adp/syn-a-b/aaaaaaaa")
    assert e.value.code == "REMOTE_READ_FAILED"


# ----------------------------------------------------------------- packages

def test_packages_load_and_aidlc_policy_is_exclude_mvp():
    reg = Registry.load()
    cfg, gate_cfg = load_package("aidlc", reg)
    assert cfg["prerelease_policy"] == "EXCLUDE_MVP" and gate_cfg["prerelease_policy"] == "EXCLUDE_MVP"
    assert cfg["whole_product_coverage"] is False
    kcfg, kgate = load_package("kiro", reg)
    assert kcfg["prerelease_policy"] == "INCLUDE_LABELED"
    assert {s["source_id"] for s in reg.sources() if s["enabled"]} == {"aidlc-git-files", "aidlc-pinned-files", "aidlc-release-meta", "aidlc-tags", "kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # + aidlc-pinned-files: pinned README/implementation files only (TDC 2026-12-14, decisions 6 and 7)


def test_package_validation_rejects_bad_configs(tmp_path):
    reg = Registry.load()
    cfg = read_json(REPO_ROOT / "packages" / "aidlc" / "package.json")
    q = read_json(REPO_ROOT / "packages" / "aidlc" / "quality.json")
    bad = dict(cfg, source_ids=cfg["source_ids"][:-1])
    assert any(c == "SOURCE_IDS" for c, _ in validate_package(bad, q, reg))
    assert any(c == "COVERAGE_CLAIM" for c, _ in validate_package(dict(cfg, whole_product_coverage=True), q, reg))
    assert any(c == "PRERELEASE_POLICY" for c, _ in validate_package(dict(cfg, prerelease_policy="X"), q, reg))
    assert any(c == "QUALITY_CONFIG" for c, _ in validate_package(cfg, {"severity": {"schema.plan": "REVIEW"}}, reg))
    assert any(c == "QUALITY_POLICY_MISMATCH" for c, _ in validate_package(cfg, dict(q, prerelease_policy="UNDECIDED"), reg))
    import shutil
    bad_dir = tmp_path / "packages" / "aidlc"
    bad_dir.mkdir(parents=True)
    shutil.copy(REPO_ROOT / "packages" / "aidlc" / "quality.json", bad_dir / "quality.json")
    (bad_dir / "package.json").write_text(json.dumps(dict(cfg, id="other")), encoding="utf-8")
    with pytest.raises(PackageError):
        load_package("aidlc", reg, packages_dir=tmp_path / "packages")


def test_kiro_official_site_enabled_is_rejected():
    doc = read_json(REPO_ROOT / "sources.json")
    for s in doc["sources"]:
        if s["source_id"] == "kiro-changelog-page":  # WP9: the HTML page stays CONDITIONAL and disabled (the feeds and .md indexes are enabled)
            s.update(enabled=True)
    from adp.registry import RegistryError
    with pytest.raises(RegistryError):  # not ELIGIBLE, so the registry itself refuses before a package can load
        Registry(doc)


def test_local_enable_is_in_memory_and_only_github_eligible():
    doc = read_json(REPO_ROOT / "sources.json")
    reg, enabled = PL.local_enable(doc, "aidlc", NOW)
    assert sorted(enabled) == ["aidlc-git-files", "aidlc-pinned-files", "aidlc-release-meta", "aidlc-tags"]  # + aidlc-pinned-files: pinned README/implementation files only (TDC 2026-12-14, decisions 6 and 7)
    assert not reg.get("aidlc-release-notes")["enabled"] and not reg.get("aidlc-pages")["enabled"]
    assert read_json(REPO_ROOT / "sources.json") == doc  # local_enable works on a copy
    _, none = PL.local_enable(doc, "kiro", NOW)
    assert "kiro-changelog-feed" not in none and "kiro-docs" not in none


# ----------------------------------------------------------------- pipeline (synthetic)

def _syn_cfg(policy="EXCLUDE_MVP"):
    return {"id": "syn", "product": "Synthetic product", "max_updates_per_session": 5, "prerelease_policy": policy,
            "changelog_file": "CHANGELOG.md"}


def test_pipeline_synthetic_end_to_end_is_labelled_and_template_only(tmp_path):
    reg = _reg()
    client = FakeClient({TAGS: tags_resp(*TAGLIST), REL: releases_resp(*RELS), FILE: file_resp("CHANGELOG.md", CHANGELOG)})
    ad = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
    remote = D.SimulatedRemote()
    s = PL.run_package(reg, _syn_cfg(), {"prerelease_policy": "EXCLUDE_MVP"}, ad, NOW, str(tmp_path / "out"), remote=remote,
                       synthetic=True, delivery_target="SIMULATED")
    assert s["data_origin"] == "SYNTHETIC" and s["remote_writes"] == 0 and remote.log == []
    assert s["analysis"]["ai_generated"] is False and s["analysis"]["accuracy"] == "NOT_MEASURED"
    assert s["gate_verdict"] == "REVIEW" and s["delivery"] == "DRY_RUN_OK"
    out = str(tmp_path / "out")
    rec = read_json(os.path.join(out, "run", "updates", "syn-release-v1.1.0.json"))
    assert Rec.validate_record(rec) == [] and rec["synthetic"] is True and rec["model_claim"] is None
    assert rec["source_metadata"]["analysis"]["origin"] == "DETERMINISTIC_TEMPLATE"
    assert any(e["excerpt"] == "## [1.1.0] - 2026-12-01" for e in rec["evidence_references"])
    assert "SECRET BODY TEXT" not in json.dumps(rec) and "body text" not in json.dumps(rec)
    assert any(c["kind"] == "INFERENCE" and c["basis"] for c in rec["claims"])
    m = read_json(os.path.join(out, "metrics.json"))
    assert m["metrics"]["coverage_rate"]["reason_code"] == "NO_INDEPENDENT_INVENTORY" and m["synthetic"] is True
    assert m["metrics"]["fact_accuracy_rate"]["status"] == "NOT_MEASURED"
    idx = read_json(os.path.join(out, "site-data", "index.json"))
    assert idx["data_origin"] == "SYNTHETIC" and idx["preview_not_published"] is True
    assert "SYNTHETIC RUN" in open(os.path.join(out, "run-log.md"), encoding="utf-8").read()


def test_pipeline_required_failure_never_no_updates(tmp_path):
    reg = _reg()
    client = FakeClient({TAGS: A.Response(500), REL: releases_resp(*RELS), FILE: file_resp("CHANGELOG.md", CHANGELOG)})
    ad = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
    s = PL.run_package(reg, _syn_cfg(), {"prerelease_policy": "EXCLUDE_MVP"}, ad, NOW, str(tmp_path / "o"), synthetic=True)
    assert s["package_state"] == "COLLECTION_PARTIAL" and s["outcome"] == "UPDATES" and s["gate_verdict"] == "BLOCK"
    assert s["delivery"] == "NOT_RUN"


def test_content_update_record_carries_previous_hash(tmp_path):
    reg = _reg()
    col = _collect(reg, [("v1.1.0", False, False)], ("v1.1.0",))
    c = next(m for m in col.candidates if m.update_id == "syn-release-v1.1.0").candidate
    pub = {c.update_id: {"content_sha256": "a" * 64, "canonical_key": c.canonical_key}}
    plan = P.build_plan(col, "s", NOW, published=pub)
    d = next(x for x in plan["candidates"] if x["update_id"] == c.update_id)
    assert d["decision"] == "CONTENT_UPDATE"
    from adp import analysis as AN
    rec = AN.build_record(next(m for m in col.candidates if m.update_id == c.update_id), d, reg, col, NOW, _syn_cfg(), None, True)
    assert rec["supersedes_content_sha256"] == "a" * 64 and Rec.validate_record(rec) == []


def test_changelog_facts_are_short_and_absent_section_is_empty():
    from adp import analysis as AN
    f = AN.changelog_facts(CHANGELOG, "v1.1.0")
    assert f == {"heading": "## [1.1.0] - 2026-12-01", "compatibility": "Compatibility: breaking for scripts"}
    assert AN.changelog_facts(CHANGELOG, "v9.9.9") == {}
    assert AN.changelog_facts(CHANGELOG, "v1.0.0") == {"heading": "## [1.0.0] - 2026-11-01"}


# ----------------------------------------------------------------- site data

def test_site_export_excludes_removed_warns_duplicates_and_requires_published(tmp_path):
    a = make_record("syn-a-one", review_status="PUBLISHED", approval={"approved_by": "x", "approved_at": "t", "approval_ref": "r"},
                    publication={"published_at": "t", "deployment_ref": "d"})
    b = dict(a, update_id="syn-b-two", discussion={"key": "syn-b-two", "discussion_id": None, "url": None})
    gone = dict(a, update_id="syn-c-three", removed=True, discussion={"key": "syn-c-three", "discussion_id": None, "url": None})
    pend = make_record("syn-d-four")
    idx = S.export_site_data([a, b, gone, pend], str(tmp_path), NOW)
    assert [i["update_id"] for i in idx["items"]] == ["syn-a-one", "syn-b-two"]
    assert [w["code"] for w in idx["warnings"]] == ["DUPLICATE_CANONICAL_KEY"]
    assert idx["data_origin"] == "SYNTHETIC" and idx["unofficial"] is True and idx["whole_product_coverage"] is False
    assert not os.path.exists(tmp_path / "updates" / "syn-c-three.json")
    assert S.export_site_data([], str(tmp_path / "e"), NOW)["items"] == []


def test_site_export_rejects_invalid_record(tmp_path):
    with pytest.raises(ValueError):
        S.export_site_data([{"schema_version": "adp-update-record/v2"}], str(tmp_path), NOW)


# ----------------------------------------------------------------- committed real-data evidence (offline checks)

EVID = REPO_ROOT / "docs" / "evidence" / "phase-1" / "m3" / "aidlc-real-run"


def test_committed_real_run_is_consistent_and_labelled():
    s = read_json(EVID / "run-summary.json")
    assert s["data_origin"] == "REAL" and s["remote_writes"] == 0 and s["package"] == "aidlc"
    assert s["analysis"]["ai_generated"] is False
    plan = read_json(EVID / "run" / "plan.json")
    assert P.verify_plan(plan) == [] and "synthetic" not in plan
    reasons = {d.get("reason_code") for d in plan["candidates"]}
    assert "PRERELEASE_POLICY_UNDECIDED" not in reasons
    assert all(d["decision"] != "PENDING" for d in plan["candidates"])
    for fn in os.listdir(EVID / "run" / "updates"):
        r = read_json(EVID / "run" / "updates" / fn)
        assert Rec.validate_record(r) == [] and r["release_status"] == "stable" and r["synthetic"] is False
        assert r["source_metadata"]["data_origin"] == "REAL" and r["review_status"] == "REVIEW_REQUIRED"
        assert all(x["source_id"].startswith("aidlc-") for x in r["source_references"])
        assert not any(x["source_id"] == "aidlc-release-notes" for x in r["source_references"])
    idx = read_json(EVID / "site-data" / "index.json")
    assert idx["data_origin"] == "REAL" and idx["preview_not_published"] is True
    assert read_json(EVID / "gate-result.json")["verdict"] in ("PASS", "REVIEW")
    m = read_json(EVID / "metrics.json")["metrics"]["evidence_rate"]
    assert m["status"] == "NOT_MEASURED" and m["value"] is None
    d = read_json(EVID / "delivery-dry-run.json")
    assert all(x["dry_run"] for x in d["results"]) and all("write_branch" not in x["steps"] for x in d["results"])


def test_breaking_inference_ignores_negation():
    from adp import analysis as AN
    assert AN._mentions_breaking("Breaking changes: config format changed")
    assert not AN._mentions_breaking("No breaking changes")
    assert not AN._mentions_breaking("Fully backward compatible, non-breaking")


def test_load_published_reads_data_dir(tmp_path):
    import json
    d = tmp_path / "updates" / "u1" / "abcd1234"
    d.mkdir(parents=True)
    (d / "data.json").write_text(json.dumps({"content_sha256": "a" * 64, "canonical_key": "k"}))
    assert PL.load_published(str(tmp_path)) == {"u1": {"content_sha256": "a" * 64, "canonical_key": "k"}}
    assert PL.load_published(str(tmp_path / "missing")) == {}


def test_private_store_keeps_caller_supplied_root(tmp_path):
    from adp import collection as C
    import os
    root = os.path.join(tempfile.gettempdir(), "adp-keep-%d" % os.getpid())
    st = C.PrivateStore(root)
    try:
        st.cleanup()
        assert os.path.isdir(root)
    finally:
        import shutil
        shutil.rmtree(root, ignore_errors=True)


def test_write_404_is_a_failure_not_absence():
    from adp import delivery as D
    r = D.GhApiRemote("o/r", lambda a: (1, b"", b"HTTP 404 Not Found"), enabled=True, env={"ADP_ENABLE_REMOTE_WRITES": "1"}, write_authorization="WRITE_CONDITIONS_MET")
    assert r._call("GET", "git/ref/heads/x") is None
    try:
        r._call("POST", "git/refs", {}, write=True)
        assert False
    except D.DeliveryError as e:
        assert "REMOTE_WRITE_FAILED" in str(e)


def test_load_published_picks_head_of_supersedes_chain(tmp_path):
    def put(h, sha, sup=None):
        d = tmp_path / "updates" / "u1" / h
        d.mkdir(parents=True)
        rec = {"content_sha256": sha, "canonical_key": "k"}
        if sup:
            rec["supersedes_content_sha256"] = sup
        (d / "data.json").write_text(json.dumps(rec))
    put("zzzz0000", "a" * 64)
    put("aaaa0000", "b" * 64, "a" * 64)
    assert PL.load_published(str(tmp_path))["u1"]["content_sha256"] == "b" * 64
    put("mmmm0000", "c" * 64)
    with pytest.raises(ValueError):
        PL.load_published(str(tmp_path))
