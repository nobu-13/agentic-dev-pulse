"""Phase 1.1 WP4: AWS impact taxonomy. Past audit defects (v0.1.7, v0.1.8, v2.11.4) are regression cases.
The check is a keyword heuristic. A pass does not prove the class is right; the semantic review stays with the reviewer."""
import json

import pytest

from adp import aws_impact as A
from adp import schema
from adp.util import REPO_ROOT


def _claim(text, cls="DIRECT_IMPACT", refs=("r1",), **kw):
    c = {"claim_id": "c1", "kind": "FACT", "text": {"en": text, "ja": "x"}, "classification": cls, "evidence_refs": list(refs)}
    c.update(kw)
    return c


def _refs(excerpt="CodeBuild", terms=("CodeBuild",), path="CHANGELOG.md"):
    return {"r1": {"ref_id": "r1", "excerpt": excerpt, "aws_terms": list(terms), "path": path}}


def _rec(rid):
    return json.loads((REPO_ROOT / "data/site-data/updates" / (rid + ".json")).read_text(encoding="utf-8"))["record"]


def test_P_direct_with_user_effect_passes():
    c = _claim("Where the AWS CLI is installed, Deployment Execution checks the AWS identity before it asks to deploy.")
    assert A.check_claim(c, _refs("AWS identity", ("AWS",))) is None
    assert A.suggest_class(c, _refs("AWS identity", ("AWS",)))[0] == A.DIRECT


def test_N_service_name_alone_cannot_be_direct():
    c = _claim("The release adds support for Amazon Bedrock models.")
    assert A.suggest_class(c, _refs("Amazon Bedrock", ("Amazon", "Bedrock")))[0] != A.DIRECT
    assert A.check_claim(c, _refs("Amazon Bedrock", ("Amazon", "Bedrock"))) is not None


def test_N_no_aws_term_is_not_stated():
    assert A.suggest_class(_claim("Fixes a typo in the README."), _refs("typo", ()))[0] == A.NOT_STATED


def test_B_cdk_only_never_sets_direct():
    c = _claim("The plan writes the CDK and applies what you approved.")
    assert A.suggest_class(c, _refs("CDK", ("CDK",)))[0] == A.CONTEXT


def test_B_only_direct_declarations_are_checked():
    assert A.check_claim(_claim("The release adds Amazon Bedrock.", cls="CONTEXTUAL_IMPACT"), _refs()) is None
    assert A.check_claim({"claim_id": "c", "text": {"en": "x"}}, {}) is None


def test_B_legacy_mapping_and_explicit_class_wins():
    assert A.legacy_to_class("DIRECT_IMPACT") == A.DIRECT and A.legacy_to_class("CONTEXTUAL_IMPACT") == A.CONTEXT
    assert A.legacy_to_class("UNKNOWN") == A.UNDETERMINED and A.legacy_to_class(None) == A.NOT_STATED
    assert A.declared_class({"classification": "DIRECT_IMPACT", "aws_impact_class": "UPSTREAM_REPO_CI_CD"}) == A.UPSTREAM
    assert set(A.LEGACY_MAP.values()) <= set(A.CLASSES)


@pytest.mark.parametrize("rid", ["aidlc-release-v0.1.7", "aidlc-release-v0.1.8"])
def test_R_upstream_codebuild_workflow_is_not_direct_user_impact(rid):
    probs = A.record_problems(_rec(rid))
    assert probs and "UPSTREAM_REPO_CI_CD" in probs[0]


def test_R_v2_11_4_cdk_only_direct_is_flagged():
    probs = A.record_problems(_rec("aidlc-release-v2.11.4"))
    assert len(probs) == 1 and "aws-developer-impact-1" in probs[0]


@pytest.mark.parametrize("rid", ["aidlc-release-v2.11.1", "aidlc-release-v2.11.2"])
def test_R_real_identity_and_profile_effects_stay_direct(rid):
    assert A.record_problems(_rec(rid)) == []


def test_P_schema_accepts_taxonomy_and_rejects_unknown_value():
    assert schema.validate("DIRECT_USER_AWS_IMPACT", "aws-impact-taxonomy.schema.json") == []
    assert schema.validate("DIRECT", "aws-impact-taxonomy.schema.json") != []


def test_R_existing_records_still_validate_with_new_optional_fields():
    n = 0
    for f in sorted((REPO_ROOT / "data/site-data/updates").glob("*.json")):
        rec = json.loads(f.read_text(encoding="utf-8"))["record"]
        if rec.get("schema_version") != "adp-update-record/v2":
            continue
        n += 1
        assert schema.validate(rec, "update-record-v2.schema.json") == [], f.name
    assert n > 20


def test_P_migration_new_fields_validate_on_a_claim():
    rec = _rec("aidlc-release-v2.11.4")
    rec["claims"][0]["aws_impact_class"] = "NOT_STATED"
    rec["claims"][0]["basis_i18n"] = {"en": "a", "ja": "あ"}
    assert schema.validate(rec, "update-record-v2.schema.json") == []
    rec["claims"][0]["aws_impact_class"] = "BOGUS"
    assert schema.validate(rec, "update-record-v2.schema.json") != []
