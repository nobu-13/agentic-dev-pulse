"""Kiro product divisions (WP4). Crew is the only division exercised, on SYNTHETIC GitHub responses.

The real Crew sources are enabled in memory only (PL.local_enable). sources.json is never written and every kiro.dev
site source stays disabled. No human approval is recorded anywhere.
"""
import json

from adp import adapters as A
from adp import agentic as AG
from adp import collection as C
from adp import division as DV
from adp import pipeline as PL
from adp.package import load_package, validate_package
from adp.registry import REGISTRY_PATH, Registry
from adp.util import read_json
from adp_helpers import NOW, FakeClient, file_resp, make_registry, make_source, releases_resp, tags_resp, KIRO_DEV_ENABLED

CREW_TAGS = "repos/kirodotdev/KiroCrew/tags"
CREW_REL = "repos/kirodotdev/KiroCrew/releases"
CREW_FILES = ["repos/kirodotdev/KiroCrew/contents/CHANGELOG.md", "repos/kirodotdev/KiroCrew/contents/README.md"]
CHANGELOG = "# Changelog\n\n## [0.14.3] - 2026-12-01\n\nSynthetic line\n"


def _kiro_crew_only():
    """Real kiro package, real registry, Crew sources enabled in memory, synthetic Crew responses."""
    reg, enabled = PL.local_enable(read_json(str(REGISTRY_PATH)), "kiro", NOW)
    cfg, _ = load_package("kiro", reg)
    cfg = dict(cfg, source_role_overrides=dict(cfg["source_role_overrides"], **{sid: "AUXILIARY" for sid in KIRO_DEV_ENABLED}))  # a Crew only run does not read the kiro.dev sources (NO_ADAPTER)
    client = FakeClient({CREW_TAGS: tags_resp("v0.14.3"), CREW_REL: releases_resp(("v0.14.3", False, False)),
                         CREW_FILES[0]: file_resp("CHANGELOG.md", CHANGELOG), CREW_FILES[1]: file_resp("README.md", "readme")})
    ads = PL.github_adapters(reg, "kiro", client)
    return reg, cfg, ads, enabled


def test_real_registry_unchanged_and_kiro_dev_stays_disabled():
    reg, cfg, ads, enabled = _kiro_crew_only()
    assert sorted(enabled) == ["kiro-crew-git-files", "kiro-crew-git-tags", "kiro-crew-release-meta"]
    on_disk = json.load(open(str(REGISTRY_PATH)))["sources"]
    assert {s["source_id"] for s in on_disk if s["package_id"] == "kiro" and s["enabled"]} == {"kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # owner enablement; every other Kiro source (release-meta, kiro.dev) stays disabled
    for s in reg.sources("kiro"):
        if "kiro.dev" in "".join(s["endpoints"]):
            assert s["enabled"] is (s["source_id"] in KIRO_DEV_ENABLED)  # WP9: feeds and .md indexes enabled; the HTML page and docs stay disabled


def test_crew_ok_division_complete_but_kiro_package_not_complete():
    reg, cfg, ads, _ = _kiro_crew_only()
    col = C.collect_package(reg, "kiro", ads, NOW, role_overrides=cfg["source_role_overrides"])
    assert col.state == "COMPLETE"  # with the package roles every REQUIRED source (the Crew ones) was read; the division step below downgrades the package
    rep = DV.apply(cfg, col, reg)
    crew = rep["divisions"]["crew"]
    assert crew["collection_state"] == "COMPLETE" and crew["review_eligible"] is True
    assert crew["source_availability"] == "PARTIALLY_ENABLED"  # release-notes (CONDITIONAL) is still disabled
    assert rep["package_state"] != "COMPLETE" and rep["package_complete"] is False and col.state != "COMPLETE"
    for other in ("ide", "cli", "web", "models"):
        # WP9: each has its kiro.dev .md index (enabled, AUXILIARY for the package). The Crew GitHub adapters do not read it (NO_ADAPTER),
        # so the division is not collected: never COMPLETE, never review eligible.
        d = rep["divisions"][other]
        assert d["collection_state"] == "NOT_ENABLED" and d["source_availability"] == "ALL_ENABLED" and d["review_eligible"] is False
        assert [v["status"] for v in d["sources"].values()] == ["FAILED"]
    d = rep["divisions"]["powers"]
    assert d["collection_state"] == "NOT_COVERED" and d["source_availability"] == "NONE_MAPPED" and d["review_eligible"] is False
    assert sorted(rep["blocking_divisions"]) == ["cli", "ide", "models", "powers", "web"]
    assert rep["package_scope"]["whole_product_coverage"] is False and rep["package_scope"]["verified_divisions"] == ["crew"]


def test_plan_only_crew_update_is_a_candidate_while_package_is_partial(tmp_path):
    reg, cfg, ads, _ = _kiro_crew_only()
    s = PL.plan_only(reg, cfg, ads, NOW, str(tmp_path / "p"), synthetic=True)
    assert s["outcome"] == "UPDATES" and s["package_state"] != "COMPLETE"
    assert s["to_process"] == ["kiro-release-v0.14.3"]
    r = s["update_review"]["kiro-release-v0.14.3"]
    assert cfg["per_update_publishability"] == "EVIDENCE_BASED"
    assert r == {"divisions": ["crew"], "review_eligible": True, "publishable": True}  # coverage does not block; the gates still decide
    assert s["divisions"]["package_complete"] is False and s["package_state"] != "COMPLETE"
    assert "approv" not in json.dumps(s).lower()


def test_gate_still_blocks_records_while_package_not_complete(tmp_path):
    reg, cfg, ads, _ = _kiro_crew_only()
    quality = read_json("packages/kiro/quality.json")
    s = PL.run_package(reg, cfg, quality, ads, NOW, str(tmp_path / "r"), synthetic=True)
    assert s["package_state"] != "COMPLETE" and s["gate_verdict"] == "BLOCK"
    assert "completeness.failed" in s["gate_reason_codes"] or "completeness.partial" in s["gate_reason_codes"]
    assert s["divisions"]["divisions"]["crew"]["collection_state"] == "COMPLETE"
    assert s["delivery"] == "NOT_RUN" and s["remote_writes"] == 0


def test_prepare_reports_divisions_and_state_not_complete(tmp_path):
    reg, cfg, ads, _ = _kiro_crew_only()
    quality = read_json("packages/kiro/quality.json")
    s = AG.prepare(reg, cfg, quality, ads, NOW, str(tmp_path / "a"), synthetic=True)
    assert s["package_state"] != "COMPLETE" and s["divisions"]["divisions"]["crew"]["review_eligible"] is True


# ------------------------------------------------------------------------ division layer on a synthetic package

def _syn(divisions_covered):
    """Package-wide required source OK, Crew-like division OK, a second division covered or not."""
    srcs = [make_source("syn-wide", endpoints=["repos/example-org/wide/tags"]),
            make_source("syn-crew", endpoints=["repos/example-org/crew/tags"])]
    divs = {"ide": {"required_for_package": True, "verified_in_phase1": False, "source_ids": []},
            "crew": {"required_for_package": True, "verified_in_phase1": True, "source_ids": ["syn-crew"]}}
    if divisions_covered:
        srcs.append(make_source("syn-ide", endpoints=["repos/example-org/ide/tags"]))
        divs["ide"]["source_ids"] = ["syn-ide"]
    cfg = {"id": "syn", "source_ids": [s["source_id"] for s in srcs], "package_wide_source_ids": ["syn-wide"], "divisions": divs,
           "whole_product_coverage": False}
    client = FakeClient({"repos/example-org/%s/tags" % n: tags_resp("v1.0.0") for n in ("wide", "crew", "ide")})
    ads = {s["source_id"]: A.GitHubAdapter(client) for s in srcs}
    return make_registry(*srcs), cfg, ads


def test_all_sources_ok_but_required_division_not_covered_downgrades_to_partial():
    reg, cfg, ads = _syn(False)
    col = C.collect_package(reg, "syn", ads, NOW)
    assert col.state == "COMPLETE"  # the old Completeness Gate sees only sources, and all are OK
    rep = DV.apply(cfg, col, reg)
    assert rep["base_package_state"] == "COMPLETE" and col.state == "COLLECTION_PARTIAL" and rep["package_complete"] is False
    assert rep["divisions"]["crew"]["collection_state"] == "COMPLETE"
    assert rep["divisions"]["ide"]["collection_state"] == DV.NOT_COVERED


def test_package_complete_only_when_every_required_division_is_complete():
    reg, cfg, ads = _syn(True)
    col = C.collect_package(reg, "syn", ads, NOW)
    rep = DV.apply(cfg, col, reg)
    assert rep["package_state"] == "COMPLETE" and rep["blocking_divisions"] == [] and col.state == "COMPLETE"


def test_division_complete_is_independent_of_package_failure():
    reg, cfg, ads = _syn(True)
    ads["syn-wide"] = A.GitHubAdapter(FakeClient({"repos/example-org/wide/tags": A.AdapterError("HTTP", 500, "HTTP_500")}))
    col = C.collect_package(reg, "syn", ads, NOW)
    rep = DV.apply(cfg, col, reg)
    assert rep["divisions"]["crew"]["collection_state"] == "COMPLETE" and rep["divisions"]["ide"]["collection_state"] == "COMPLETE"
    assert rep["package_state"] == "COLLECTION_PARTIAL" and rep["package_complete"] is False


def test_disabled_required_division_source_is_reflected_in_division_and_package():
    reg, cfg, ads = _syn(True)
    srcs = [make_source("syn-wide", endpoints=["repos/example-org/wide/tags"]),
            make_source("syn-crew", endpoints=["repos/example-org/crew/tags"], enabled=False),
            make_source("syn-ide", endpoints=["repos/example-org/ide/tags"])]
    reg2 = make_registry(*srcs)
    col = C.collect_package(reg2, "syn", ads, NOW)
    rep = DV.apply(cfg, col, reg2)
    crew = rep["divisions"]["crew"]
    assert crew["collection_state"] == "NOT_ENABLED" and crew["source_availability"] == "ALL_DISABLED" and crew["review_eligible"] is False
    assert rep["package_state"] == "NOT_ENABLED"


def _ev_cfg(reviewable, mode="EVIDENCE_BASED"):
    reg, cfg, ads = _syn(True)
    cfg = {**cfg, "per_update_publishability": mode, "divisions": {k: dict(v) for k, v in cfg["divisions"].items()}}
    if reviewable is not None:
        cfg["divisions"]["ide"]["evidence_reviewable"] = reviewable  # ide stays verified_in_phase1 false
    return reg, cfg, ads


def test_evidence_reviewable_unverified_division_is_review_eligible_only_when_evidence_based():
    for reviewable, mode, want in ((True, "EVIDENCE_BASED", True), (None, "EVIDENCE_BASED", False), (False, "EVIDENCE_BASED", False),
                                   (True, "PACKAGE_COMPLETE", False)):
        reg, cfg, ads = _ev_cfg(reviewable, mode)
        rep = DV.evaluate(cfg, C.collect_package(reg, "syn", ads, NOW), reg)
        assert rep["divisions"]["ide"]["review_eligible"] is want, (reviewable, mode)
        assert rep["divisions"]["crew"]["review_eligible"] is True
    assert DV.validate_divisions({**cfg, "divisions": {**cfg["divisions"], "ide": {**cfg["divisions"]["ide"], "evidence_reviewable": "yes"}}})


def test_evidence_reviewable_division_with_failed_required_source_is_not_eligible():
    reg, cfg, ads = _ev_cfg(True)
    ads["syn-ide"] = A.GitHubAdapter(FakeClient({"repos/example-org/ide/tags": A.AdapterError("HTTP", 500, "HTTP_500")}))
    rep = DV.evaluate(cfg, C.collect_package(reg, "syn", ads, NOW), reg)
    assert rep["divisions"]["ide"]["review_eligible"] is False
    out = DV.update_review(rep, _plan(("u1", ["syn-ide"])), cfg)
    assert out["u1"]["publishable"] is False


def test_kiro_dev_divisions_are_evidence_reviewable_and_not_verified_in_phase1():
    d = read_json("packages/kiro/package.json")["divisions"]
    assert {k for k, v in d.items() if v.get("evidence_reviewable")} == {"ide", "cli", "web", "models", "blog"}
    assert [k for k, v in d.items() if v["verified_in_phase1"]] == ["crew"]


def test_apply_never_upgrades_a_failed_state():
    reg, cfg, ads = _syn(True)
    col = C.collect_package(reg, "syn", {}, NOW)  # no adapters: every required source FAILED
    base = col.state
    rep = DV.apply(cfg, col, reg)
    assert base == "COLLECTION_FAILED" and rep["package_state"] == base and col.state == base


def test_package_without_divisions_is_unchanged():
    reg, cfg, ads = _syn(True)
    col = C.collect_package(reg, "syn", ads, NOW)
    assert DV.apply({"id": "syn"}, col, reg) is None and col.state == "COMPLETE"
    assert DV.update_review(None, {}) == {}


# ------------------------------------------------------------------------------------ config validation

def test_kiro_package_divisions_config_is_valid_and_keeps_claims_closed():
    reg = Registry.load()
    cfg, _ = load_package("kiro", reg)
    assert set(cfg["divisions"]) == {"ide", "cli", "web", "crew", "powers", "models", "blog"}
    assert [k for k, d in cfg["divisions"].items() if d["verified_in_phase1"]] == ["crew"]
    assert cfg["whole_product_coverage"] is False
    assert all("kiro.dev" not in "".join(reg.get(s)["endpoints"]) for s in cfg["divisions"]["crew"]["source_ids"])


def _bad(mut):
    reg = Registry.load()
    cfg = read_json("packages/kiro/package.json")
    mut(cfg)
    return [c for c, _ in validate_package(cfg, read_json("packages/kiro/quality.json"), reg, "kiro")]


def test_division_validation_rejects_bad_config():
    assert "DIVISION_SOURCE_SHARED" in _bad(lambda c: c["divisions"]["cli"].update(source_ids=["kiro-crew-git-tags"]))
    assert "DIVISION_OFFICIAL_SITE_SOURCE" in _bad(lambda c: c["divisions"]["crew"]["source_ids"].append("kiro-docs"))
    assert "DIVISION_UNKNOWN" in _bad(lambda c: c["divisions"].update(agents={"required_for_package": True, "verified_in_phase1": False, "source_ids": []}))
    assert "DIVISION_SOURCE_UNASSIGNED" in _bad(lambda c: c["package_wide_source_ids"].remove("kiro-docs"))
    assert "DIVISION_SOURCE_UNKNOWN" in _bad(lambda c: c["divisions"]["ide"].update(source_ids=["nope"]))
    assert "DIVISION_NONE_REQUIRED" in _bad(lambda c: [d.update(required_for_package=False) for d in c["divisions"].values()])
    assert "COVERAGE_CLAIM" in _bad(lambda c: c.update(whole_product_coverage=True))
    reg = Registry.load()
    bad = read_json("packages/kiro/package.json")
    bad["divisions"]["cli"]["source_ids"] = ["kiro-crew-git-tags"]
    assert validate_package(bad, read_json("packages/kiro/quality.json"), reg, "kiro")


def _report(**divs):
    return {"divisions": {k: {"sources": {s: {} for s in v[0]}, "review_eligible": v[1]} for k, v in divs.items()},
            "package_wide_sources": {}, "package_complete": False}


def _plan(*pairs):
    return {"candidates": [{"update_id": u, "decision": "NEW", "source_ids": list(s)} for u, s in pairs]}


def test_evidence_based_update_with_own_sources_verified_is_publishable_while_package_partial():
    rep = _report(crew=(["a"], True), ide=(["b"], False))
    plan = _plan(("u1", ["a"]), ("u2", ["b"]), ("u3", ["zzz"]))
    out = DV.update_review(rep, plan, {"per_update_publishability": "EVIDENCE_BASED"})
    assert out["u1"]["publishable"] is True
    assert out["u2"] == {"divisions": ["ide"], "review_eligible": False, "publishable": False}  # its own division is not verified
    assert out["u3"]["publishable"] is False  # a source no division owns: no evidence, nothing guessed


def test_default_and_ai_dlc_publishable_still_needs_complete_package():
    rep = _report(crew=(["a"], True))
    plan = _plan(("u1", ["a"]))
    assert DV.update_review(rep, plan)["u1"]["publishable"] is False
    assert DV.update_review(rep, plan, {"per_update_publishability": "PACKAGE_COMPLETE"})["u1"]["publishable"] is False
    rep["package_complete"] = True
    assert DV.update_review(rep, plan)["u1"]["publishable"] is True


def test_ai_dlc_package_does_not_opt_in():
    assert "per_update_publishability" not in read_json("packages/aidlc/package.json")
