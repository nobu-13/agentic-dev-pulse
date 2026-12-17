"""Collection-first consistency (WP8b Tracks A1-A3). Synthetic data only, no network.

A1  the REAL view and publish_check accept an already published record whose source is COLLECTABLE_PERMISSION_UNCONFIRMED when nothing
    prohibits PUBLISH, and never rewrite the state to GRANTED.
A2  a disabled source is refused for NEW acquire/process/publish; a record published earlier stays displayable.
A3  expired evidence stays UNCONFIRMED but keeps recorded conditions and known prohibitions; revoked and prohibited stay refused.
"""
import copy
from pathlib import Path

import pytest

from adp import permission_gate as G
from adp import publish_check as PC
from adp import registry as R
from adp_helpers import NOW, make_registry, make_source
from test_adp_collection_first import classification, evidence, zeta
from test_adp_publish_check import codes, write_tree

STAGES = ("ACQUIRE", "PROCESS", "PUBLISH")
CHECK = {"ACQUIRE": "collect", "PROCESS": "process", "PUBLISH": "publish"}


def displayable(prohibitions=(), state="UNCONFIRMED", **over):
    """A source of the published fixture (package syn, id syn-tags) that is ELIGIBLE with no publication permission on record."""
    s = zeta(state, prohibitions=prohibitions, sid="syn-tags", **over)
    s["package_id"] = "syn"
    s["publication_permission"] = dict(s["publication_permission"], state=state, basis=["NONE"])
    return s


# ---- A1 -----------------------------------------------------------------------------------------------------------

def test_published_record_of_unconfirmed_source_is_accepted_and_state_is_not_rewritten(tmp_path):
    src = displayable()
    reg = make_registry(src)
    assert codes(write_tree(tmp_path), reg) == set()
    assert reg.get("syn-tags")["publication_permission"]["state"] == "UNCONFIRMED"  # never rewritten to GRANTED
    d = G.display_allowed(reg.get("syn-tags"), NOW)
    assert d.allowed and d.code == G.COLLECTABLE_CODE and d.state == "UNCONFIRMED"


def test_without_classification_the_granted_requirement_is_kept(tmp_path):
    src = make_source()
    src["publication_permission"] = dict(src["publication_permission"], state="UNCONFIRMED", basis=["NONE"])
    assert "PUBLICATION_NOT_GRANTED" in codes(write_tree(tmp_path), make_registry(src))


@pytest.mark.parametrize("edit,expected", [
    (lambda s: s.update(eligibility_status="PENDING", enabled=False), "SOURCE_NOT_ELIGIBLE"),
    (lambda s: s.update(classification=classification(prohibitions=[("PUBLISH",)])), "PUBLICATION_NOT_GRANTED"),
    (lambda s: s["classification"].update(prohibition_review="OPEN"), "PUBLICATION_NOT_GRANTED"),
    (lambda s: s["classification"].update(scope="OUT_OF_SCOPE"), "PUBLICATION_NOT_GRANTED"),
    (lambda s: s["publication_permission"].update(state="NOT_GRANTED"), "PUBLICATION_NOT_GRANTED"),
    (lambda s: s.update(permission_evidence={"PUBLISH": evidence("PUBLISH", revoked=True, revoked_at="2026-12-02")}), "PUBLICATION_NOT_GRANTED"),
    (lambda s: s["publication_permission"].update(basis=["ROBOTS_TXT"]), "PUBLICATION_NOT_GRANTED"),
])
def test_known_restrictions_still_refuse_the_published_record(tmp_path, edit, expected):
    src = displayable(enabled=True)
    edit(src)
    # the registry rejects some of these shapes at load (forbidden basis); the gate decision is always checked directly
    if not R.validate_registry({"schema_version": "adp-sources/v1", "sources": [src]}, NOW):
        assert expected in codes(write_tree(tmp_path), make_registry(src))
    assert not G.display_allowed(dict(src, classification=src["classification"]), NOW)


def test_prohibition_of_another_stage_does_not_block_publish_display():
    assert G.display_allowed(displayable(prohibitions=[("REDISTRIBUTE",)]), NOW)


# ---- A2 -----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("stage", STAGES)
def test_new_processing_of_a_disabled_source_is_refused_at_every_stage(stage):
    s = zeta(enabled=False)
    d = G.evaluate(s, stage, NOW)
    assert not d and d.code == "SOURCE_DISABLED"
    assert R.check_stage(s, CHECK[stage], NOW) == (False, "SOURCE_DISABLED")


@pytest.mark.parametrize("stage", STAGES)
def test_an_enabled_source_is_still_allowed_at_every_stage(stage):
    assert G.evaluate(zeta(), stage, NOW).allowed
    assert R.check_stage(zeta(), CHECK[stage], NOW) == (True, None)


def test_published_record_of_a_since_disabled_source_is_still_displayed(tmp_path):
    src = displayable(enabled=False)
    assert not G.publish_allowed("syn-tags", make_registry(src), NOW)  # new publication: refused
    assert codes(write_tree(tmp_path), make_registry(src)) == set()  # existing record: shown
    assert G.display_allowed(src, NOW)


def test_display_also_survives_an_overdue_reevaluation_date_but_not_a_prohibition():
    src = displayable(enabled=False, reeval_due="2020-01-01")
    assert not G.publish_allowed("syn-tags", make_registry(src), NOW)
    assert G.display_allowed(src, NOW)
    src["classification"] = classification(prohibitions=[("PUBLISH",)])
    assert not G.display_allowed(src, NOW)


def test_disabled_source_in_the_real_view_builder_keeps_existing_items_but_not_new_synthetic_ones():
    reg = make_registry(displayable(enabled=False))
    assert G.display_decision("syn-tags", reg, "PROCESS", NOW).allowed
    assert G.display_decision("syn-tags", reg, "PUBLISH", NOW).allowed
    assert not G.process_allowed("syn-tags", reg, NOW)
    assert G.display_decision("nope", reg, "PUBLISH", NOW).code == "SOURCE_UNREGISTERED"


# ---- A3 -----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("stage", STAGES)
def test_expired_evidence_stays_unconfirmed_and_collectable(stage):
    s = zeta("GRANTED", permission_evidence={stage: evidence(stage, confirmed_at="2025-01-01", expires_at="2026-01-01")})
    d = G.evaluate(s, stage, NOW)
    assert d.allowed and d.code == G.COLLECTABLE_CODE and d.state == "UNCONFIRMED" and d.detail == "EVIDENCE_EXPIRED"


@pytest.mark.parametrize("stage", STAGES)
def test_expired_grant_keeps_its_unsatisfied_conditions(stage):
    s = zeta("GRANTED", permission_evidence={stage: evidence(stage, confirmed_at="2025-01-01", expires_at="2026-01-01")})
    s["conditions"] = [{"text": "attribute the source", "satisfied": False}]
    d = G.evaluate(s, stage, NOW)
    assert not d and d.code == "CONDITIONS_UNSATISFIED" and d.detail == "EVIDENCE_EXPIRED"
    s["conditions"][0]["satisfied"] = True
    assert G.evaluate(s, stage, NOW).allowed


@pytest.mark.parametrize("stage", STAGES)
def test_expired_grant_keeps_known_prohibitions(stage):
    s = zeta("GRANTED", prohibitions=[(stage,)], permission_evidence={stage: evidence(stage, confirmed_at="2025-01-01", expires_at="2026-01-01")})
    d = G.evaluate(s, stage, NOW)
    assert not d and d.code == "KNOWN_PROHIBITION"
    assert R.check_stage(s, CHECK[stage], NOW)[0] is False


def test_expired_grant_is_still_not_a_redistribution_permission():
    s = zeta("GRANTED", permission_evidence={"REDISTRIBUTE": evidence("REDISTRIBUTE", confirmed_at="2025-01-01", expires_at="2026-01-01")})
    d = G.evaluate(s, "REDISTRIBUTE", NOW)
    assert not d and d.code == "EVIDENCE_EXPIRED"


@pytest.mark.parametrize("stage", STAGES)
def test_revoked_evidence_is_refused_by_gate_registry_and_display(stage):
    s = zeta("GRANTED", permission_evidence={stage: evidence(stage, revoked=True, revoked_at="2026-12-02")})
    assert G.evaluate(s, stage, NOW).code == "EVIDENCE_REVOKED"
    assert R.check_stage(s, CHECK[stage], NOW) == (False, "EVIDENCE_REVOKED")
    if stage == "PUBLISH":
        assert not G.display_allowed(s, NOW)


@pytest.mark.parametrize("stage", STAGES)
def test_not_granted_and_known_prohibition_are_refused_by_the_registry_check_too(stage):
    assert R.check_stage(zeta("NOT_GRANTED"), CHECK[stage], NOW)[0] is False
    assert R.check_stage(zeta(prohibitions=[(stage,)]), CHECK[stage], NOW) == (False, "KNOWN_PROHIBITION")


def test_expired_evidence_still_allows_display_without_conditions_but_not_with_unmet_ones():
    s = displayable(permission_evidence={"PUBLISH": evidence("PUBLISH", confirmed_at="2025-01-01", expires_at="2026-01-01")})
    assert G.display_allowed(s, NOW)
    s["conditions"] = [{"text": "c", "satisfied": False}]
    assert not G.display_allowed(s, NOW)


def test_shipped_sources_are_unchanged_by_the_consistency_fix():
    reg = R.Registry.load()
    assert {s["source_id"] for s in reg.sources() if s["enabled"]} == {"aidlc-git-files", "aidlc-pinned-files", "aidlc-tags", "aidlc-release-meta"}
    for s in reg.sources(package_id="kiro"):
        assert not s["enabled"]
        for st in STAGES:
            assert not G.permit(s["source_id"], st, reg, NOW)
