"""Scope policy (WP8b B2): a human approves a base policy once, the per-run declaration is generated and verified from it.
Synthetic data only, no network. Nothing here is a real approval: the approvals below are synthetic test values."""
import copy
import os
from datetime import datetime, timezone

import pytest

from adp import gate as G
from adp import kiro_scope as KS
from adp import permission_gate as PG
from adp.util import REPO_ROOT, read_json
from adp_helpers import NOW, make_plan
from test_adp_wp4_scope import ALL, REG, declaration, partial_record, report, write_run

PROPOSAL = os.path.join(str(REPO_ROOT), "packages", "kiro", "scope-policy.proposal.json")


@pytest.fixture(autouse=True)
def permit_all_hook():
    with KS._testing_permit(lambda sid, stage: PG.Decision(True, PG.PERMITTED, "PERMITTED", stage, sid, "")):
        yield


def policy(**over):
    d = {k: v for k, v in declaration().items() if k not in ("digest", "approval")}
    d["schema_version"] = KS.POLICY_SCHEMA
    d["status"] = KS.POLICY_PROPOSAL
    d.update(over)
    return d


def approved(**over):
    return KS.approve_policy(policy(**over), "human-reviewer", "2026-12-02")


def codes(errs):
    return {c for c, _ in errs}


def test_an_approved_policy_generates_a_valid_declaration_without_a_per_run_approval():
    decl, errs = KS.generate_declaration(approved(), NOW)
    assert errs == [] and decl["derived_from_policy"] == approved()["digest"]
    assert KS.validate_declaration(decl, report(), None, NOW) == []
    assert KS.evaluate_scope(decl, report(), None, NOW)["scope_state"] == KS.PARTIAL_SCOPE_DECLARED
    # the generated declaration is the approved scope and nothing else
    pol = approved()
    assert decl["approved_scope"] == pol["approved_scope"] and decl["declared_unsupported"] == pol["declared_unsupported"]
    assert decl["package_snapshot"] == pol["package_snapshot"]


@pytest.mark.parametrize("pol,code", [
    (policy(), "POLICY_NOT_APPROVED"),
    (dict(approved(), status=KS.POLICY_PROPOSAL), "POLICY_NOT_APPROVED"),
    (dict(approved(), public_statement_ref="edited"), "POLICY_DIGEST_MISMATCH"),
    ({k: v for k, v in approved().items() if k != "approval"}, "POLICY_APPROVAL_MISSING"),
    (dict(approved(), approval={"approved_by": " ", "approved_at": "2026-12-02", "digest": approved()["digest"]}), "POLICY_APPROVAL_MISSING"),
    (dict(approved(), approval={"approved_by": "x", "approved_at": "2026-12-02", "digest": "0" * 64}), "POLICY_APPROVAL_DIGEST_MISMATCH"),
    (approved(valid_until="2026-12-05"), "POLICY_EXPIRED"),
    ({"status": "APPROVED"}, "POLICY_SCHEMA"),
])
def test_unapproved_edited_or_expired_policy_generates_nothing(pol, code):
    decl, errs = KS.generate_declaration(pol, NOW)
    assert decl is None and code in codes(errs)


def test_scope_never_auto_expands_when_the_run_has_a_new_source_division_or_item():
    decl, _ = KS.generate_declaration(approved(), NOW)
    # a source appears in the crew division that the approved policy does not know
    rep = report()
    rep["divisions"]["crew"]["sources"]["syn-new"] = {"status": "OK", "role": "REQUIRED"}
    assert "PACKAGE_CHANGED" in codes(KS.validate_declaration(decl, rep, None, NOW)) and "SOURCE_OMITTED" in codes(KS.validate_declaration(decl, rep, None, NOW))
    # a new division appears
    rep = report()
    rep["divisions"]["labs"] = {"scope": {}, "sources": {}, "collection_state": "NOT_COVERED"}
    errs = codes(KS.validate_declaration(decl, rep, None, NOW))
    assert "PACKAGE_CHANGED" in errs and "ITEM_OMITTED" in errs
    # generation does not read the run: the declaration is identical whatever the run found
    assert KS.generate_declaration(approved(), NOW)[0] == decl


def test_the_run_is_verified_against_actual_fetch_results():
    decl, _ = KS.generate_declaration(approved(), NOW)
    assert "SOURCE_NOT_OK" in codes(KS.validate_declaration(decl, report(crew_status="FAILED"), None, NOW))
    assert "IN_SCOPE_NOT_COMPLETE" in codes(KS.validate_declaration(decl, report(crew_scope="LIMITED"), None, NOW))
    assert "DECLARATION_EXPIRED" in codes(KS.validate_declaration(decl, report(), None, NOW.replace(year=2028)))


def test_the_permission_gate_still_applies_to_every_approved_source(monkeypatch):
    decl, _ = KS.generate_declaration(approved(), NOW)
    with KS._testing_permit(lambda sid, stage: PG.Decision(False, PG.PROHIBITED, "KNOWN_PROHIBITION", stage, sid, "")):
        assert "SOURCE_PERMISSION_NOT_PERMITTED" in codes(KS.validate_declaration(decl, report(), None, NOW))


def _repo(tmp_path, monkeypatch, policy_doc=None, decl_doc=None, raw=None):
    pkg = tmp_path / "packages" / "syn"
    pkg.mkdir(parents=True)
    if policy_doc is not None:
        (pkg / KS.POLICY_FILE).write_text(__import__("json").dumps(policy_doc), encoding="utf-8")
    if decl_doc is not None:
        (pkg / KS.DECLARATION_FILE).write_text(__import__("json").dumps(decl_doc), encoding="utf-8")
    if raw is not None:
        (pkg / KS.POLICY_FILE).write_text(raw, encoding="utf-8")
    monkeypatch.setattr(KS, "REPO_ROOT", tmp_path)


def run_dir(tmp_path):
    r = partial_record()
    return write_run(str(tmp_path / "run"), make_plan([r], state="COLLECTION_PARTIAL"), [r])


def test_gate_for_run_waives_through_a_generated_declaration(tmp_path, monkeypatch):
    _repo(tmp_path, monkeypatch, approved())
    d = run_dir(tmp_path)
    monkeypatch.setattr(KS, "run_division_report", lambda rd: report())
    res = KS.gate_for_run(d, REG, None, None, None, NOW)
    assert res["scope_declaration"]["applied"] is True and res["scope_declaration"]["scope_errors"] == []


@pytest.mark.parametrize("doc,raw", [(policy(), None), (None, "{not json"), (dict(approved(), public_statement_ref="x"), None)])
def test_gate_for_run_without_a_valid_approved_policy_gives_no_waiver(tmp_path, monkeypatch, doc, raw):
    _repo(tmp_path, monkeypatch, doc, raw=raw)
    d = run_dir(tmp_path)
    monkeypatch.setattr(KS, "run_division_report", lambda rd: report())
    res = KS.gate_for_run(d, REG, None, None, None, NOW)
    assert res["verdict"] == "BLOCK" and res["scope_declaration"]["applied"] is False and res["scope_declaration"]["waived"] == []


def test_no_policy_and_no_declaration_is_exactly_the_unchanged_gate(tmp_path, monkeypatch):
    _repo(tmp_path, monkeypatch)
    d = run_dir(tmp_path)
    assert KS.declaration_for_package("syn", NOW) is None
    assert KS.gate_for_run(d, REG, None, None, None, NOW) == G.run_gate(d, REG, None, None, None, NOW)


def test_a_committed_per_run_declaration_keeps_precedence(tmp_path, monkeypatch):
    own = declaration()
    _repo(tmp_path, monkeypatch, approved(), own)
    assert KS.declaration_for_package("syn", NOW) == own


def test_the_shipped_proposal_is_not_approved_and_nothing_loads_it():  # the proposal file itself; the approved policy is checked below
    pol = read_json(PROPOSAL)
    assert pol["status"] == "PROPOSAL_NOT_APPROVED" and "approval" not in pol and "digest" not in pol
    assert {"POLICY_NOT_APPROVED", "POLICY_APPROVAL_MISSING"} <= codes(KS.validate_policy(pol, NOW))
    assert KS.generate_declaration(pol, NOW)[0] is None
    # the pipeline reads scope-policy.json (and scope-declaration.json) only, never the proposal
    assert KS.POLICY_FILE != os.path.basename(PROPOSAL)
    # the proposal names only what the current package has, and expands nothing: every approved source is in the crew division
    assert {a["division"] for a in pol["approved_scope"]} == {"crew"}
    assert {u["item"] for u in pol["declared_unsupported"]} == set(KS.KD.ITEMS) - {"crew"}


def test_collection_only_runs_do_not_touch_the_scope_policy():
    import inspect
    from adp import kiro_pipeline, kiro_dryrun
    for mod in (kiro_pipeline, kiro_dryrun):
        src = inspect.getsource(mod)
        assert "committed_policy" not in src and "generate_declaration" not in src and "declaration_for_package" not in src


def test_policy_module_text_has_no_em_dash():
    for rel in ("src/adp/kiro_scope.py", "schemas/kiro-scope-policy.schema.json", "packages/kiro/scope-policy.proposal.json",
                "src/adp/division.py", "packages/kiro/package.json"):
        assert "\u2014" not in open(os.path.join(str(REPO_ROOT), rel), encoding="utf-8").read()


# ---- the approved Crew-only policy and declaration committed by the owner (approval comment PR 18 issuecomment-7860922052, 2026-12-19) ----------
OWNER_COMMENT = "https://github.com/nobu-13/agentic-dev-pulse/pull/18#issuecomment-7860922052"
CREW_NOW = datetime(2026, 12, 19, tzinfo=timezone.utc)  # inside the policy period


def test_the_committed_policy_is_approved_by_the_owner_for_the_crew_only_and_excludes_releases():
    pol = KS.committed_policy("kiro")
    assert pol is not None and KS.validate_policy(pol, CREW_NOW) == []
    assert pol["status"] == "APPROVED" and pol["approval"]["approved_by"].startswith("nobu-13") and OWNER_COMMENT in pol["approval"]["approved_by"]
    assert pol["approval"]["approved_at"] == "2026-12-19" and pol["approval"]["digest"] == pol["digest"] == KS.policy_digest(pol)
    assert {a["division"] for a in pol["approved_scope"]} == {"crew", "ide", "cli", "web", "models"}  # WP9/WP10: the kiro.dev Markdown index divisions (and models, source kiro-changelog-md) joined the scope
    assert sorted(a["source_id"] for a in pol["approved_scope"]) == ["kiro-changelog-cli-md", "kiro-changelog-ide-md", "kiro-changelog-md", "kiro-changelog-web-md", "kiro-crew-git-files", "kiro-crew-git-tags"]  # no Releases source in the approved scope
    assert {u["item"] for u in pol["declared_unsupported"]} == {"extensions", "powers", "mobile", "agents", "blog"}  # WP10: models is an approved division now; blog is in the snapshot but LIMITED, so not an approved window
    # WP9: items with an official kiro.dev changelog source but no reader yet are NOT_YET_BUILT; powers and agents have no source
    assert {u["item"]: u["reason_code"] for u in pol["declared_unsupported"]} == {**{i: "NOT_YET_BUILT" for i in ("extensions", "mobile", "blog")},
                                                                                   "powers": "NO_SOURCE", "agents": "NO_SOURCE"}
    assert "WP9 task instruction" in pol["approval"]["approved_by"] and OWNER_COMMENT in pol["approval"]["approved_by"]
    assert "Releases" in pol["note"] and "does not represent formal permission from GitHub or the source owner" in pol["note"]
    # the snapshot is the package's source list for the crew division (the report lists disabled sources too), so it must equal package.json
    cfg = read_json(os.path.join(str(REPO_ROOT), "packages", "kiro", "package.json"))
    assert pol["package_snapshot"]["crew"] == sorted(cfg["divisions"]["crew"]["source_ids"])
    assert {d: pol["package_snapshot"][d] for d in ("ide", "cli", "web", "powers")} == {d: sorted(cfg["divisions"][d]["source_ids"]) for d in ("ide", "cli", "web", "powers")}
    assert pol["package_snapshot"]["powers"] == []


def test_the_committed_declaration_is_the_policy_generated_declaration_and_claims_no_whole_product_coverage():
    pol, decl = KS.committed_policy("kiro"), KS.committed_declaration("kiro")
    gen, errs = KS.generate_declaration(pol, CREW_NOW)
    assert errs == [] and decl == gen and KS.declaration_for_package("kiro", CREW_NOW) == gen
    assert decl["derived_from_policy"] == pol["digest"] and decl["approval"]["approved_by"] == pol["approval"]["approved_by"]
    cfg = read_json(os.path.join(str(REPO_ROOT), "packages", "kiro", "package.json"))
    assert cfg["whole_product_coverage"] is False
    # real source ids are not in the approved scope of any other division
    assert "kiro-crew-release-meta" not in {a["source_id"] for a in decl["approved_scope"]}
