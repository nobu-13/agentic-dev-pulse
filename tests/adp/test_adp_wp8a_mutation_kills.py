"""WP8a collection-first round: direct tests of safety boundaries that the mutation run (task-wp8a-collection-first/mutation-results.md) showed
were not pinned by a test of their own. Each test fails when the named guard is removed. Synthetic data only, no network."""
import pytest
from adp import agentic as AG
from adp import kiro_net_state as NS
from adp import kiro_pipeline as P
from adp import kiro_run_state as KRS
from adp import kiro_scope as KS
from adp import registry as R
from adp.util import sha256_bytes
from adp_helpers import NOW
from test_adp_collection_first import zeta
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)


# ---- registry.check_stage -----------------------------------------------------------------------------------------------------------------

def test_check_stage_collect_refuses_an_entry_that_is_not_eligible():
    assert R.check_stage(zeta(), "collect", NOW) == (True, None)
    s = zeta()
    s["eligibility_status"] = "CONDITIONAL"
    assert R.check_stage(s, "collect", NOW) == (False, "NOT_ELIGIBLE")


# ---- kiro_pipeline per division completion -----------------------------------------------------------------------------------------------

def _req(status="OK", scope="COMPLETE_HISTORY", sid="kiro-crew-git-tags"):
    return {"source_id": sid, "status": status, "scope": scope}


@pytest.mark.parametrize("state", (None, "COMPLETE", "COLLECTION_PARTIAL"))
def test_a_required_source_that_is_not_ok_is_never_complete(state):
    assert P._collection_complete({"package_state": state, "source_completeness": {"required": [_req(), _req("FAILED", None, "b")]}}) is False
    assert P._collection_complete({"package_state": state, "source_completeness": {"required": [_req(), "x"]}}) is False


def test_only_complete_or_per_division_partial_collection_is_complete():
    ok = {"required": [_req(), _req(sid="kiro-crew-release-meta", scope="INCREMENTAL_REACHED_KNOWN")]}
    assert P._collection_complete({"package_state": "COLLECTION_PARTIAL", "source_completeness": ok}) is True
    assert P._collection_complete({"package_state": "COMPLETE", "source_completeness": ok}) is True
    for state in ("COLLECTION_FAILED", "COLLECTION_BLOCKED", "OTHER"):
        assert P._collection_complete({"package_state": state, "source_completeness": ok}) is False
    assert P._collection_complete({"package_state": "COLLECTION_PARTIAL", "source_completeness": {"required": []}}) is False
    assert P._collection_complete({"package_state": "COLLECTION_PARTIAL"}) is False
    assert P._collection_complete({"package_state": "COLLECTION_PARTIAL", "source_completeness": {"required": [_req(scope="LIMITED")]}}) is False


def _partial_plan(required, cands=()):
    return {"schema_version": "adp-plan/v1", "package": "kiro", "outcome": "COLLECTION_FAILED", "package_state": "COLLECTION_PARTIAL",
            "source_completeness": {"required": required}, "candidates": list(cands)}


def _cand(n=1, decision="NEW"):
    return {"update_id": "kiro-upd-%d" % n, "content_sha256": sha256_bytes(b"c%d" % n), "decision": decision,
            "dedupe": {"published": False, "open_pr": None, "orphan_branch": None}}


def test_nothing_new_in_the_collected_divisions_is_a_normal_end_only_when_collection_is_complete(tmp_path):
    root = str(tmp_path / "kiro-state")
    r = P.prepare_run(_partial_plan([_req()]), root, NOW)
    assert r["outcome"] == "NO_UPDATES" and r["reason"] == "NO_UPDATES_IN_COLLECTED_DIVISIONS" and r["analyses"] == []
    # a required source that failed: stop, not a normal end
    r = P.prepare_run(_partial_plan([_req(), _req("FAILED", None, "b")]), root, NOW)
    assert r["outcome"] == "STOPPED" and r["reason"] == "INCOMPLETE_COLLECTION"
    # an incompletely read required source: stop
    r = P.prepare_run(_partial_plan([_req(scope="INCOMPLETE")]), root, NOW)
    assert r["outcome"] == "STOPPED" and r["reason"] == "INCOMPLETE_COLLECTION"
    # a LIMITED (for example one tags page) source read OK: not a stop for the EVIDENCE_BASED Kiro package, still a stop under the stricter default rule
    assert P.evidence_based() is True and P._collection_complete(_partial_plan([_req(scope="LIMITED")]), True) is True
    assert P._collection_complete(_partial_plan([_req(scope="LIMITED")])) is False
    r = P.prepare_run(_partial_plan([_req(scope="LIMITED")]), root, NOW)
    assert r["outcome"] == "NO_UPDATES" and r["reason"] == "NO_UPDATES_IN_COLLECTED_DIVISIONS"


@pytest.mark.parametrize("decision", ("NEW", "CONTENT_UPDATE"))
def test_a_new_candidate_never_ends_as_no_updates_under_a_partial_package_that_reported_a_failure(tmp_path, decision):
    r = P.prepare_run(_partial_plan([_req()], [_cand(1, decision)]), str(tmp_path / "kiro-state"), NOW)
    assert r["outcome"] == "STOPPED" and r["reason"] == "INCOMPLETE_COLLECTION" and r["analyses"] == []


def test_an_interrupted_run_state_is_never_a_normal_no_updates_end(tmp_path):
    root = str(tmp_path / "kiro-state")
    st = KRS.new_state("b-1", "kiro-pipeline", NOW)
    st["status"] = "BUDGET_EXHAUSTED"
    KRS.save(KRS.check_root(root), st, NOW)
    r = P.prepare_run(_partial_plan([_req()]), root, NOW)
    assert r["outcome"] == "STOPPED" and r["reason"] == "INCOMPLETE_COLLECTION"


# ---- kiro_scope base state ----------------------------------------------------------------------------------------------------------------

def test_the_base_state_blocks_a_declaration_for_a_package_wide_required_source_that_is_not_ok():
    wide = {"s1": {"role": "REQUIRED", "status": "OK"}}
    assert KS._base_blocks({"base_package_state": "COMPLETE"}) is None
    assert KS._base_blocks({"base_package_state": "COLLECTION_PARTIAL", "package_wide_sources": wide}) is None
    assert "not waivable" in KS._base_blocks({"base_package_state": "COLLECTION_FAILED", "package_wide_sources": wide})
    bad = dict(wide, s2={"role": "REQUIRED", "status": "FAILED"})
    assert "s2" in KS._base_blocks({"base_package_state": "COLLECTION_PARTIAL", "package_wide_sources": bad})
    aux = dict(wide, s3={"role": "AUXILIARY", "status": "FAILED"})
    assert KS._base_blocks({"base_package_state": "COLLECTION_PARTIAL", "package_wide_sources": aux}) is None


# ---- agentic _check_title -----------------------------------------------------------------------------------------------------------------

BUNDLE = {"candidate": {"version": "1.1.0"}, "product": "Kiro"}
GOOD = {"en": "Kiro v1.1.0: Amazon Bedrock runtime now used, scripts may break", "ja": "Kiro v1.1.0: Amazon Bedrock ランタイムを使用"}


def _title_errors(title, status="OK"):
    return AG._check_title({"title": title, "status": status}, BUNDLE)


def test_check_title_accepts_a_descriptive_title_and_no_title():
    assert _title_errors(GOOD) == []
    assert AG._check_title({"status": "OK"}, BUNDLE) == []


@pytest.mark.parametrize("lang,value,fragment", (
    ("en", "", "required"),
    ("ja", "   ", "required"),
    ("en", "Kiro v1.1.0: " + "x" * 140, "at most"),
    ("ja", "Kiro v1.1.0: " + "あ" * 140, "at most"),
    ("en", "Amazon Bedrock runtime now used, scripts may break", "must contain the version"),
    ("ja", "Amazon Bedrock ランタイムを使用", "must contain the version"),
    ("en", "v1.1.0: Amazon Bedrock runtime now used, scripts may break", "must name the product"),
    ("ja", "v1.1.0: Amazon Bedrock ランタイムを使用", "must name the product"),
    ("en", "Kiro v1.1.0 (stable)", "names only"),
    ("en", "Kiro v1.1.0: update now", "names only"),
    ("ja", "Kiro v1.1.0: 更新", "names only"),
))
def test_check_title_refuses_each_bad_form_in_each_language(lang, value, fragment):
    t = dict(GOOD)
    t[lang] = value
    errs = _title_errors(t)
    assert len(errs) == 1 and errs[0].startswith("title.%s" % lang) and fragment in errs[0], errs


def test_check_title_is_not_allowed_for_insufficient_sources():
    errs = _title_errors(GOOD, "INSUFFICIENT_SOURCES")
    assert len(errs) == 1 and "INSUFFICIENT_SOURCES" in errs[0]


# ---- kiro_net_state ------------------------------------------------------------------------------------------------------------------------

def test_record_class_adds_to_a_measured_class_and_refuses_another_budget_in_init(tmp_path):
    root = str(tmp_path / "kiro-state")
    init = {"source_id": "kiro-pipeline", "budget_id": "kiro-run-budget", "max_requests": 10}
    st = NS.record_class(root, NS.STATE_CHECK, 2, NOW, init=init)
    assert st["requests_by_class"]["state_check"] == 2 and st["request_budget"] == 10
    st = NS.record_class(root, NS.STATE_CHECK, 3, NOW)
    assert st["requests_by_class"]["state_check"] == 5 and st["requests_total"] == 5
    with pytest.raises(KRS.KiroRunStateError) as e:
        NS.record_class(root, NS.DELIVERY, 1, NOW, init=dict(init, max_requests=20))
    assert e.value.code == "BUDGET_CONFLICT"
    assert KRS.load(root)["requests_total"] == 5 and KRS.load(root)["request_budget"] == 10
