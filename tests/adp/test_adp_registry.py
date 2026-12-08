import copy

import pytest
from adp import registry as R
from adp.registry import Registry, RegistryError, validate_registry
from adp_helpers import NOW, make_source


def doc(*sources):
    return {"schema_version": "adp-sources/v1", "sources": list(sources)}


def codes(d, now=NOW):
    return {c for c, _ in validate_registry(d, now)}


def test_real_registry_loads_and_all_initial_sources_disabled():
    reg = Registry.load()
    assert len(reg.sources()) == 17
    assert all(s["enabled"] is False for s in reg.sources())
    assert all(s["enabled_by"] is None and s["verified_by"] is None for s in reg.sources())
    assert reg.packages() == ["aidlc", "kiro"]


def test_each_source_belongs_to_one_package_and_ids_unique():
    ids = [s["source_id"] for s in Registry.load().sources()]
    assert len(ids) == len(set(ids))


def test_kiro_official_site_sources_not_eligible():
    reg = Registry.load()
    for sid in ("kiro-changelog-feed", "kiro-changelog-page", "kiro-blog-feed"):
        s = reg.get(sid)
        assert s["enabled"] is False and s["eligibility_status"] == "CONDITIONAL"
        assert s["automation_permission"]["state"] == "UNCONFIRMED"


def test_valid_enabled_source():
    assert codes(doc(make_source())) == set()


def test_enabled_requires_eligible():
    for st in ("CONDITIONAL", "PENDING", "EXCLUDED"):
        assert "ENABLED_NOT_ELIGIBLE" in codes(doc(make_source(eligibility_status=st)))


def test_enabled_requires_automation_permission():
    s = make_source()
    s["automation_permission"]["state"] = "UNCONFIRMED"
    assert "ENABLED_WITHOUT_AUTOMATION_PERMISSION" in codes(doc(s))


def test_unverified_permission_means_disabled():
    s = make_source(verified_by=None)
    assert "ENABLED_UNVERIFIED" in codes(doc(s))
    s = make_source(enabled_by=None)
    assert "ENABLED_WITHOUT_HUMAN_RECORD" in codes(doc(s))
    with pytest.raises(RegistryError):
        Registry(doc(make_source(verified_by=None)), NOW)


@pytest.mark.parametrize("kind", ["ROBOTS_TXT", "FEED_EXISTS", "NON_COMMERCIAL", "ACCESS_SUCCEEDED"])
def test_forbidden_basis_kinds_rejected(kind):
    s = make_source()
    s["automation_permission"]["basis"] = [kind]
    assert "SCHEMA" in codes(doc(s))  # rejected by the schema enum
    with pytest.raises(RegistryError):
        Registry(doc(s))


def test_forbidden_basis_also_checked_semantically():
    s = make_source()
    s["processing_permission"]["basis"] = ["LICENSE"]
    s["processing_permission"]["basis"].append("ROBOTS_TXT")
    assert codes(doc(s))


def test_granted_needs_basis():
    s = make_source()
    s["publication_permission"]["basis"] = ["NONE"]
    assert "GRANTED_WITHOUT_BASIS" in codes(doc(s))


def test_email_in_evidence_rejected():
    s = make_source()
    s["automation_permission"]["evidence"] = "reply from someone@example.org"
    assert "EMAIL_IN_EVIDENCE" in codes(doc(s))


def test_duplicate_source_id_rejected():
    assert "DUPLICATE_SOURCE_ID" in codes(doc(make_source(), make_source()))


def test_missing_field_and_wrong_version_rejected():
    s = make_source()
    del s["project_policy"]
    assert "SCHEMA" in codes(doc(s))
    d = doc(make_source())
    d["schema_version"] = "adp-sources/v0"
    assert "SCHEMA" in codes(d)


def test_quote_limit_cannot_exceed_200():
    s = make_source()
    s["project_policy"]["quote_limit_chars"] = 201
    assert "SCHEMA" in codes(doc(s))


def test_non_manual_needs_endpoints():
    assert "NO_ENDPOINTS" in codes(doc(make_source(endpoints=[])))


def test_stage_collect_conditions():
    s = make_source()
    assert R.check_stage(s, "collect", NOW) == (True, None)
    assert R.check_stage(make_source(enabled=False), "collect", NOW) == (False, "SOURCE_DISABLED")
    assert R.check_stage(make_source(reeval_due="2026-12-01"), "collect", NOW) == (False, "REEVAL_OVERDUE")
    c = make_source()
    c["eligibility_status"] = "CONDITIONAL"
    assert R.check_stage(c, "collect", NOW) == (False, "NOT_ELIGIBLE")
    a = make_source()
    a["automation_permission"]["state"] = "CONDITIONAL"
    assert R.check_stage(a, "collect", NOW) == (False, "AUTOMATION_PERMISSION_MISSING")


def test_stage_permissions_are_independent():
    s = make_source()
    s["processing_permission"]["state"] = "UNCONFIRMED"
    assert R.check_stage(s, "collect", NOW)[0] is True
    assert R.check_stage(s, "process", NOW) == (False, "PROCESS_NOT_GRANTED")
    assert R.check_stage(s, "publish", NOW)[0] is True
    s["publication_permission"]["state"] = "NOT_GRANTED"
    assert R.check_stage(s, "publish", NOW) == (False, "PUBLISH_NOT_GRANTED")


def test_redistribution_not_required():
    s = make_source()
    s["redistribution_permission"]["state"] = "NOT_GRANTED"
    assert R.check_stage(s, "publish", NOW)[0] is True


def test_unknown_stage_and_unknown_source():
    with pytest.raises(ValueError):
        R.check_stage(make_source(), "deploy")
    with pytest.raises(KeyError):
        Registry.load().get("nope")


def test_manual_registration_flag():
    s = make_source()
    assert R.check_manual(s)[0] is True
    s["manual_registration"]["allowed"] = False
    assert R.check_manual(s) == (False, "MANUAL_NOT_ALLOWED")
