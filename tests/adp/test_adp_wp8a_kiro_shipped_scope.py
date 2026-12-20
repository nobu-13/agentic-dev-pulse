"""WP8-A closeout Track C: the shipped packages/kiro definition, per division completion and the Crew scope declaration.

Every test here uses the shipped package definition as it is on disk (adp.package.load_package without a packages directory). Only the external responses
(FakeClient), the Agent outputs, the remote (SimulatedRemote) and the human scope declaration (a synthetic approved one, made the committed one through the
pytest only seam adp.kiro_scope._testing_declaration) are synthetic. sources.json and packages/kiro are never written.

Proved: the shipped package is COLLECTION_PARTIAL (ide, cli, web and powers have no source) but the collected Crew division is analysed and, with a valid
Crew scope declaration, delivered as a Draft PR (en and ja). Kept blocking: a failed or truncated required Crew source, a record outside the approved scope
or window, an ungrounded quote, a version-only title, no declaration. A Crew analysis is never whole-Kiro coverage."""
import copy
import json
import os
import re

import pytest
from adp import adapters as A
from adp import agentic as AG
from adp import delivery as D
from adp import dual as DU
from adp import kiro_scope as KS
from adp import kiro_view as KV
from adp import quality as Q
from adp.package import load_package, validate_package
from adp.registry import REGISTRY_PATH
from adp.util import REPO_ROOT, read_json, sha256_text
from adp_helpers import NOW, KIRO_DEV_ENABLED
from kiro_flow_fx import CREW, TAGS, World, crew_declaration, deliver, ingest, kiro_run, run_agents, run_integration, uid_of
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

V = "1.1.0"
UID = uid_of(V)
PKG = os.path.join(str(REPO_ROOT), "packages", "kiro", "package.json")
HERE = os.path.dirname(os.path.abspath(__file__))


def _sha(path):
    with open(path, "rb") as f:
        return sha256_text(f.read().decode("utf-8"))


def run_to_gate(tmp_path, w, titled=True, mut_a=None, mut_b=None):
    plan = w.plan()
    rc, rep, a = kiro_run(tmp_path, w, plan, mode="EXECUTE")
    assert rc == 0 and rep["analyses"] == [UID], rep
    d = os.path.join(a.out, "analyze")
    outs = run_agents(d, titled=titled, mut_a=mut_a, mut_b=mut_b)
    run_integration(d, outs)
    return plan, a, d, ingest(w, d)


def blocks(d):
    return {c["id"] for c in read_json(os.path.join(d, "gate-result.json"))["checks"] if c["result"] == "FAILED" and c["severity"] == "BLOCK"}


# ----------------------------------------------------------------------------------------------- the shipped definition

def test_the_kiro_flow_fixtures_use_the_shipped_package_and_never_mutate_a_package_copy():
    """No temp copy of packages/kiro, no lifted required division, no changed display_name, no moved kiro-crew-release-notes in the Kiro flow tests."""
    files = ["kiro_flow_fx.py", "test_adp_kiro_flow_e2e.py", "test_adp_wp8a_kiro_view.py", "test_adp_wp8a_realpath.py", "test_adp_wp8a_deliver_cli.py",
             "test_adp_wp8a_e2e.py", "test_adp_kiro_generation.py", "test_adp_kiro_cli_run.py", "test_adp_kiro_ops_report.py", os.path.basename(__file__)]
    banned = [r"copytree\([^)]*packages", r"\[\"required_for_package\"\]\s*=", r"\[\"display_name\"\]\s*=", r"package_wide_source_ids\"\]\s*=",
              r"\[\"source_ids\"\]\s*=", r"synthetic_packages_dir", r"narrow_crew_division", r"pkgdir"]
    for f in files:
        with open(os.path.join(HERE, f), encoding="utf-8") as fh:
            text = fh.read()
        if f == os.path.basename(__file__):
            text = text.split("banned = [", 1)[0]  # the pattern list itself
        for pat in banned:
            assert not re.search(pat, text), (f, pat)


def test_the_shipped_package_is_valid_named_kiro_and_keeps_every_division_required(tmp_path):
    w = World(tmp_path)
    cfg = read_json(PKG)
    assert w.cfg["divisions"] == load_package("kiro", w.reg)[0]["divisions"]  # the Crew world (World.loader) only makes its disabled kiro.dev sources AUXILIARY
    assert cfg["display_name"] == "Kiro" and cfg["whole_product_coverage"] is False
    assert all(d["required_for_package"] for k, d in cfg["divisions"].items() if k != "blog")  # nothing lifted (WP10: blog holds the AUXILIARY blog feed)
    assert cfg["divisions"]["crew"]["source_ids"] == ["kiro-crew-git-tags", "kiro-crew-release-meta", "kiro-crew-git-files", "kiro-crew-release-notes"]
    # the alternate RSS and HTML paths of the official changelog are AUXILIARY for this package only; the registry entries are unchanged
    # Pilot 2 readiness: Releases (release-meta) are AUXILIARY and stay disabled; git-files (CHANGELOG.md, README.md) is a primary (REQUIRED) Crew source for this package
    # WP9: the kiro.dev .md indexes and the blog feed are AUXILIARY for this package until an adapter reads them (the Crew run reports them NO_ADAPTER)
    # WP9 (adp.kiro_web reads them): the kiro.dev .md indexes and both feeds are REQUIRED for the package; the HTML page stays AUXILIARY (disabled)
    assert cfg["source_role_overrides"] == {"kiro-changelog-feed": "REQUIRED", "kiro-changelog-page": "AUXILIARY", "kiro-crew-release-meta": "AUXILIARY",
                                            "kiro-crew-git-files": "REQUIRED", "kiro-changelog-md": "REQUIRED", "kiro-changelog-ide-md": "REQUIRED",
                                            "kiro-changelog-cli-md": "REQUIRED", "kiro-changelog-web-md": "REQUIRED", "kiro-blog-feed": "AUXILIARY"}
    raw = {s["source_id"]: s for s in read_json(REGISTRY_PATH)["sources"]}
    assert raw["kiro-changelog-feed"]["role"] == raw["kiro-changelog-page"]["role"] == "REQUIRED"
    assert {sid for sid, s in raw.items() if s["package_id"] == "kiro" and s["enabled"]} == {"kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # owner enablement 2026-12-19; Releases stay disabled


def test_a_role_override_can_only_make_a_package_source_auxiliary_or_required(tmp_path):
    w = World(tmp_path)
    cfg = read_json(PKG)
    quality = read_json(os.path.join(os.path.dirname(PKG), "quality.json"))
    for bad in ({"kiro-crew-git-files": "OPTIONAL"}, {"aidlc-git-tags": "AUXILIARY"}, {"aidlc-git-tags": "REQUIRED"}, ["kiro-changelog-feed"]):
        c = copy.deepcopy(cfg)
        c["source_role_overrides"] = bad
        assert {e[0] for e in validate_package(c, quality, w.reg, "kiro")} & {"SOURCE_ROLE_OVERRIDE", "SOURCE_ROLE_OVERRIDES"}
    assert validate_package(cfg, quality, w.reg, "kiro") == []


def test_the_pipeline_uses_the_same_exhaustive_scopes_as_the_adapters():
    from adp import kiro_pipeline as KP
    assert KP.EXHAUSTIVE_SCOPES == A.EXHAUSTIVE_SCOPES


def test_the_committed_kiro_scope_declaration_is_the_owner_approved_crew_only_one():
    """Since 2026-12-19 packages/kiro ships the Crew-only policy and declaration approved by the repository owner (approval comment PR 18 issuecomment-7860922052).
    The fixtures here make the no-declaration state explicit (World.scope), so the other tests still prove the gate without a declaration."""
    assert os.path.exists(os.path.join(os.path.dirname(PKG), KS.DECLARATION_FILE))
    assert KS.committed_declaration("../kiro") is None
    decl = KS.committed_declaration("kiro")
    assert {a["division"] for a in decl["approved_scope"]} == {"crew", "ide", "cli", "web", "models"} and "kiro-crew-release-meta" not in {a["source_id"] for a in decl["approved_scope"]}
    # WP9: items with an official changelog source but no division of their own are NOT_YET_BUILT; powers and agents have no source
    assert {u["item"] for u in decl["declared_unsupported"]} == {"extensions", "powers", "mobile", "agents", "blog"}
    assert {u["reason_code"] for u in decl["declared_unsupported"]} == {"NO_SOURCE", "NOT_YET_BUILT"} and read_json(PKG)["whole_product_coverage"] is False


# ----------------------------------------------------------------------------------------------- per division completion

def test_the_shipped_package_is_partial_but_the_crew_division_is_complete(tmp_path):
    w = World(tmp_path)
    plan = w.plan()
    rep = read_json(os.path.join(str(tmp_path), "plan-dir", "plan-summary.json"))["divisions"]
    assert plan["package_state"] == "COLLECTION_PARTIAL" and rep["base_package_state"] == "COMPLETE" and rep["package_complete"] is False
    assert rep["divisions"]["crew"]["collection_state"] == "COMPLETE"
    # WP9: ide, cli and web hold an enabled kiro.dev .md index that the Crew run does not read (AUXILIARY, NO_ADAPTER): not collected, never COMPLETE
    assert {k: v["collection_state"] for k, v in rep["divisions"].items() if k != "crew"} == {"ide": "NOT_ENABLED", "cli": "NOT_ENABLED", "web": "NOT_ENABLED", "models": "NOT_ENABLED", "blog": "NOT_ENABLED",
                                                                                              "powers": "NOT_COVERED"}
    assert sorted(rep["blocking_divisions"]) == ["cli", "ide", "models", "powers", "web"]
    # the disabled kiro-crew-release-notes is an AUXILIARY source of the division: it does not keep the division from COMPLETE
    notes = rep["divisions"]["crew"]["sources"]["kiro-crew-release-notes"]
    assert notes["status"] == "DISABLED" and notes["role"] == "AUXILIARY"


def test_a_valid_crew_scope_declaration_exists_for_the_shipped_division_layout(tmp_path):
    w = World(tmp_path)
    w.plan()
    rep = read_json(os.path.join(str(tmp_path), "plan-dir", "plan-summary.json"))["divisions"]
    decl = crew_declaration(w.cfg)
    assert KS.validate_declaration(decl, rep, w.reg, NOW) == []
    ev = KV.evaluate_scope(decl, rep, w.reg, NOW)
    assert ev["scope_state"] == KS.PARTIAL_SCOPE_DECLARED and ev["package_state"] == KS.PARTIAL_SCOPE_DECLARED
    # a Crew analysis is never whole-Kiro coverage
    assert ev["product_coverage"]["all_products_complete"] is False and ev["product_coverage"]["items"]["crew"] == KS.COVERED
    assert all(ev["product_coverage"]["items"][i] == KS.UNSUPPORTED_DECLARED for i in ("ide", "cli", "web", "powers"))
    assert KS.public_statement(decl)["sentence"] == KS.NOT_COMPLETE_SENTENCE
    # still invalid: naming the disabled source, leaving out a required source, a declaration that marks a NOT_COVERED division as approved
    with_notes = crew_declaration(w.cfg, sources=CREW + ("kiro-crew-release-notes",))
    assert "SOURCE_NOT_OK" in {c for c, _ in KS.validate_declaration(with_notes, rep, w.reg, NOW)}
    no_tags = crew_declaration(w.cfg, sources=("kiro-crew-release-meta", "kiro-crew-git-files"))
    assert "SOURCE_OMITTED" in {c for c, _ in KS.validate_declaration(no_tags, rep, w.reg, NOW)}
    ide = copy.deepcopy(decl)
    ide["approved_scope"].append({"division": "ide", "source_id": "kiro-crew-git-tags", "window": dict(decl["approved_scope"][0]["window"])})
    ide["declared_unsupported"] = [u for u in ide["declared_unsupported"] if u["item"] != "ide"]
    ide = KS.approve(ide, "synthetic-human-reviewer", "2026-12-02")
    assert {"IN_SCOPE_NOT_COMPLETE", "SOURCE_NOT_IN_DIVISION"} <= {c for c, _ in KS.validate_declaration(ide, rep, w.reg, NOW)}


def test_shipped_config_end_to_end_gives_a_bilingual_draft_pr_candidate_for_the_crew_division(tmp_path):
    w = World(tmp_path, versions=(V,))
    plan, a, d, s = run_to_gate(tmp_path, w)
    assert plan["package_state"] == "COLLECTION_PARTIAL"
    assert s["accepted"] == [UID] and s["gate_verdict"] in ("PASS", "REVIEW"), s
    g = read_json(os.path.join(d, "gate-result.json"))
    # EVIDENCE_BASED: the package level completeness.failed is not raised for a publishable Crew record; only completeness.partial is left to waive
    assert g["scope_declaration"]["applied"] and set(g["scope_declaration"]["waived"]) == {"completeness.partial"}
    assert not any(c["result"] == "FAILED" and c["severity"] == "BLOCK" for c in g["checks"])
    rec = read_json(os.path.join(d, "run", "updates", UID + ".json"))
    assert rec["title"]["en"].startswith("Kiro v1.1.0: ") and rec["title"]["ja"].startswith("Kiro v1.1.0: ")
    assert Q.title_problems(rec) == [] and rec["summary"]["en"].strip() and rec["summary"]["ja"].strip()
    assert rec["collection"]["status"] == "COLLECTION_PARTIAL"  # the record never claims a complete package
    remote = D.SimulatedRemote()
    r = deliver(w, d, remote)
    assert r["state"] == "DELIVERY_OK" and r["delivery"]["overall"] == "DELIVERED" and remote.log == ["write_branch", "create_pr"]


# ----------------------------------------------------------------------------------------------- still blocking

def test_without_a_declaration_collection_partial_alone_does_not_block_a_publishable_crew_record(tmp_path):
    # EVIDENCE_BASED (packages/kiro/package.json): COLLECTION_PARTIAL stays reported as completeness.partial (REVIEW, for the Human Gate) but no
    # longer blocks a record whose own sources were collected and verified. Delivery is a Draft PR for human review, as for any REVIEW verdict.
    w = World(tmp_path, versions=(V,), declared=False)
    plan, a, d, s = run_to_gate(tmp_path, w)
    g = read_json(os.path.join(d, "gate-result.json"))
    assert plan["package_state"] == "COLLECTION_PARTIAL" and s["gate_verdict"] == "REVIEW" and "completeness.failed" not in blocks(d)
    assert "completeness.partial" in g["reason_codes"] and "scope_declaration" not in g
    remote = D.SimulatedRemote()
    assert deliver(w, d, remote)["state"] == "DELIVERY_OK" and remote.log == ["write_branch", "create_pr"]


def test_a_version_only_title_still_blocks_with_title_version_only(tmp_path):
    for t in ("Kiro v1.1.0 (stable)", "Kiro v1.1.0", "kiro 1.1.0 release"):
        assert Q.title_version_only(t, "v1.1.0", "kiro")
    w = World(tmp_path, versions=(V,))
    plan, a, d, s = run_to_gate(tmp_path, w, titled=False)  # no agent title: the version-only seed title stays
    rec = read_json(os.path.join(d, "run", "updates", UID + ".json"))
    assert rec["title"]["en"] == "Kiro v1.1.0 (stable)" and Q.title_version_only(rec["title"]["ja"], "v1.1.0", "kiro")
    assert s["gate_verdict"] == "BLOCK" and "content.title_version_only" in blocks(d)
    remote = D.SimulatedRemote()
    assert deliver(w, d, remote)["state"] == "DELIVERY_FAILED" and remote.log == []


def test_an_agent_title_must_reflect_confirmed_content_and_is_refused_for_insufficient_sources(tmp_path):
    w = World(tmp_path, versions=(V,))
    plan = w.plan()
    rc, rep, a = kiro_run(tmp_path, w, plan, mode="EXECUTE")
    d = os.path.join(a.out, "analyze")
    bundle = read_json(os.path.join(d, "analysis-input", UID + ".json"))
    from test_adp_agentic import _out_c2
    good = _out_c2(bundle)
    good["title"] = {"en": "Kiro v1.1.0: Amazon Bedrock runtime now used, scripts may break", "ja": "Kiro v1.1.0: Amazon Bedrock ランタイムを使用"}
    assert not [e for e in AG.validate_analysis_output(good, bundle) if e.startswith("title")]
    for title, frag in (({"en": "Kiro v1.1.0 (stable)", "ja": "Kiro v1.1.0(安定版)"}, "names only"),
                        ({"en": "Kiro v1.1.0: update", "ja": "Kiro v1.1.0: 更新"}, "names only"),
                        ({"en": "Amazon Bedrock runtime now used, scripts may break", "ja": "Kiro v1.1.0: Amazon Bedrock ランタイムを使用"}, "version"),
                        ({"en": "v1.1.0: Amazon Bedrock runtime now used, scripts may break", "ja": "Kiro v1.1.0: Amazon Bedrock ランタイムを使用"}, "product")):
        o = copy.deepcopy(good)
        o["title"] = title
        errs = [e for e in AG.validate_analysis_output(o, bundle) if e.startswith("title")]
        assert errs and frag in errs[0], (title, errs)
    ins = copy.deepcopy(good)
    ins["status"] = "INSUFFICIENT_SOURCES"
    assert any("INSUFFICIENT_SOURCES" in e for e in AG.validate_analysis_output(ins, bundle) if e.startswith("title"))


def _client_with(w, **routes):
    c = w.make_client()
    c.routes.update(routes)
    return c


def test_a_failed_required_crew_source_stops_the_run(tmp_path):
    w = World(tmp_path, versions=(V,))
    plan = w.plan(client=_client_with(w, **{TAGS: A.Response(500, b"")}))
    assert plan["package_state"] in ("COLLECTION_PARTIAL", "COLLECTION_FAILED")
    assert any(r["status"] != "OK" for r in plan["source_completeness"]["required"])
    rc, rep, a = kiro_run(tmp_path, w, plan, mode="EXECUTE")
    assert rc == 1 and rep["outcome"] == "STOPPED" and rep["analyses"] == [] and not os.path.exists(os.path.join(a.out, "analyze"))


def test_a_limited_tags_page_does_not_stop_the_evidence_based_run_but_an_incomplete_source_does(tmp_path):
    w = World(tmp_path, versions=(V,))
    base = w.make_client().routes[TAGS]
    paged = A.Response(200, base.body, {"Link": '<https://api.github.com/%s?page=2>; rel="next"' % TAGS})
    plan = w.plan(client=_client_with(w, **{TAGS: paged}))
    tags = next(r for r in plan["source_completeness"]["required"] if r["source_id"] == "kiro-crew-git-tags")
    assert tags["status"] == "OK" and tags["scope"] == "LIMITED" and plan["package_state"] == "COLLECTION_PARTIAL"
    rc, rep, a = kiro_run(tmp_path, w, plan, mode="EXECUTE")
    assert rc == 0 and rep["analyses"] == [uid_of(V)] and rep["stop_codes"] == []  # LIMITED alone: coverage stays partial, the update is judged by its own evidence
    bad = copy.deepcopy(plan)
    next(r for r in bad["source_completeness"]["required"] if r["source_id"] == "kiro-crew-git-tags")["scope"] = "INCOMPLETE"
    rc, rep, a = kiro_run(tmp_path, w, bad, mode="DRY_RUN", name="inc")
    assert rc == 1 and rep["outcome"] == "STOPPED" and rep["analyses"] == []


def test_a_record_outside_the_approved_window_or_sources_is_not_waived(tmp_path):
    w = World(tmp_path, versions=(V,))
    w.declaration = crew_declaration(w.cfg, window=("2026-01-01", "2026-11-30"))  # the release is dated 2026-12-01
    plan, a, d, s = run_to_gate(tmp_path, w)
    g = read_json(os.path.join(d, "gate-result.json"))
    # no waiver: completeness.partial stays FAILED (REVIEW) for the Human Gate; EVIDENCE_BASED does not raise completeness.failed for the Crew record
    assert s["gate_verdict"] == "REVIEW" and g["scope_declaration"]["reason"] == "RECORD_OUT_OF_SCOPE" and g["scope_declaration"]["waived"] == []
    assert "completeness.partial" in g["reason_codes"]
    w2 = World(tmp_path / "w2", versions=(V,))
    (tmp_path / "w2").mkdir(exist_ok=True)
    w2.declaration = crew_declaration(w2.cfg, sources=("kiro-crew-git-tags", "kiro-crew-release-meta"))  # the CHANGELOG source is not approved
    plan, a, d, s = run_to_gate(tmp_path / "w2", w2)
    g = read_json(os.path.join(d, "gate-result.json"))
    # git-files (CHANGELOG.md) is a REQUIRED Crew source now, so a declaration that leaves it out is not valid at all; either way nothing is waived
    assert s["gate_verdict"] == "REVIEW" and g["scope_declaration"]["reason"] in ("RECORD_OUT_OF_SCOPE", "DECLARATION_NOT_VALID") and g["scope_declaration"]["waived"] == []
    assert "completeness.partial" in g["reason_codes"]


def test_an_expired_or_edited_declaration_gives_no_waiver(tmp_path):
    w = World(tmp_path, versions=(V,))
    w.declaration = crew_declaration(w.cfg, declared_at="2026-01-01", valid_until="2026-06-01")
    plan, a, d, s = run_to_gate(tmp_path, w)
    g = read_json(os.path.join(d, "gate-result.json"))
    assert s["gate_verdict"] == "REVIEW" and g["scope_declaration"]["reason"] == "DECLARATION_NOT_VALID" and "completeness.partial" in g["reason_codes"]
    assert "DECLARATION_EXPIRED" in {e[0] for e in g["scope_declaration"]["scope_errors"]}
    edited = crew_declaration(w.cfg)
    edited["valid_until"] = "2028-01-01"  # changed after approval
    assert "DIGEST_MISMATCH" in {c for c, _ in KS.validate_declaration(edited, {"divisions": {}, "base_package_state": "COMPLETE"}, w.reg, NOW)}


def test_missing_evidence_is_refused_before_any_record(tmp_path):
    w = World(tmp_path, versions=(V,))

    def unground(o):
        o["evidence"][0]["quote"] = "A quote that is not in the pinned source."

    plan = w.plan()
    rc, rep, a = kiro_run(tmp_path, w, plan, mode="EXECUTE")
    d = os.path.join(a.out, "analyze")
    run_agents(d, mut_a=unground)
    res = DU.dual_integration_prepare(d, NOW)
    assert [r["result"] for r in res["results"]] == ["REFUSED"] and "not verbatim" in res["results"][0]["errors"][0]
    s = ingest(w, d)
    assert s["accepted"] == [] and s["gate_verdict"] != "PASS"
    assert not os.path.isdir(os.path.join(d, "run", "updates")) or not os.listdir(os.path.join(d, "run", "updates"))


def test_a_missing_division_report_gives_no_waiver(tmp_path):
    w = World(tmp_path, versions=(V,))
    plan, a, d, s = run_to_gate(tmp_path, w)
    os.remove(os.path.join(d, "prepare-summary.json"))
    with w.scope():
        g = KS.gate_for_run(os.path.join(d, "run"), w.reg, w.gate_cfg, None, None, NOW)
    assert g["verdict"] == "BLOCK" and g["scope_declaration"]["reason"] == "DECLARATION_NOT_VALID"
    assert ["REPORT_MISSING", "no division report"] in g["scope_declaration"]["scope_errors"]


def test_the_declaration_seam_is_closed_outside_a_running_test(monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    with pytest.raises(KS.TestHookError, match=KS.TEST_HOOK_OUTSIDE_PYTEST):
        with KS._testing_declaration({"package": "kiro"}):
            pass
    for top in ("src", "scripts"):
        for root, dirs, files in os.walk(os.path.join(str(REPO_ROOT), top)):
            dirs[:] = [x for x in dirs if x not in ("__pycache__", "node_modules")]
            for f in files:
                if f.endswith(".py") and f != "kiro_scope.py":
                    with open(os.path.join(root, f), encoding="utf-8", errors="replace") as fh:
                        assert "_testing_declaration" not in fh.read(), f


def test_the_shipped_files_are_not_written(tmp_path):
    before = {p: _sha(p) for p in (PKG, str(REGISTRY_PATH))}
    w = World(tmp_path, versions=(V,))
    run_to_gate(tmp_path, w)
    assert {p: _sha(p) for p in before} == before
    json.dumps(before)
