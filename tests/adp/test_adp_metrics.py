import copy

import pytest
from adp import metrics as M
from adp_helpers import make_record


def test_default_record_is_all_not_measured_with_reasons():
    r = M.default_record("kiro", "2026-12")
    assert M.validate_metrics(r) == []
    assert set(r["metrics"]) == set(M.METRIC_IDS) and len(M.METRIC_IDS) == 7
    for m in r["metrics"].values():
        assert m["status"] == "NOT_MEASURED" and m["value"] is None and m["reason_code"] in M.REASONS
    assert r["metrics"]["credit_consumption"]["reason_code"] == "NOT_OBSERVABLE"
    assert r["metrics"]["coverage_rate"]["reason_code"] == "NOT_YET_RUN"


def test_kiro_coverage_no_independent_inventory():
    r = M.default_record("kiro", "2026-12", no_independent_inventory=True)
    assert r["metrics"]["coverage_rate"]["reason_code"] == "NO_INDEPENDENT_INVENTORY"
    assert M.validate_metrics(r) == []


def test_synthetic_flag_propagates():
    r = M.default_record("syn", "2026-12", synthetic=True)
    assert r["synthetic"] and all(m["synthetic"] for m in r["metrics"].values())
    r["metrics"]["coverage_rate"]["synthetic"] = False
    assert any("synthetic" in e for e in M.validate_metrics(r))


def test_zero_denominator_is_no_data_not_100_percent_or_zero():
    m = M.ratio(0, 0, "2026-12")
    assert m["status"] == "NOT_MEASURED" and m["reason_code"] == "NO_DATA" and m["value"] is None
    assert M.ratio(1, 0, "p")["value"] is None


def test_ratio_values():
    m = M.ratio(3, 4, "p", True, method="x")
    assert m["value"] == 0.75 and m["status"] == "MEASURED" and m["denominator"] == 4
    assert M.ratio(5, 4, "p")["status"] == "NOT_MEASURED"
    assert M.ratio(-1, 4, "p")["status"] == "NOT_MEASURED"
    assert M.ratio(1, 4, "p", estimated=True, sample_size=4)["estimated"] is True


def valid_with(metric_id, metric):
    r = M.default_record("syn", "p")
    r["metrics"][metric_id] = metric
    return r


def test_validator_rejects_zero_for_unmeasured():
    m = M.not_measured("NOT_YET_RUN", "p")
    m["value"] = 0
    assert any("never 0" in e for e in M.validate_metrics(valid_with("evidence_rate", m)))
    m2 = M.not_measured("NOT_YET_RUN", "p")
    m2["numerator"] = 0
    assert M.validate_metrics(valid_with("evidence_rate", m2))


def test_validator_requires_reason_code():
    m = M.not_measured("NOT_YET_RUN", "p")
    m["reason_code"] = None
    assert any("reason_code" in e for e in M.validate_metrics(valid_with("evidence_rate", m)))
    m["reason_code"] = "BECAUSE"
    assert M.validate_metrics(valid_with("evidence_rate", m))


def test_validator_measured_rules():
    ok = M.ratio(1, 2, "p", method="m")
    assert M.validate_metrics(valid_with("evidence_rate", ok)) == []
    bad = dict(ok, method=None)
    assert M.validate_metrics(valid_with("evidence_rate", bad))
    bad = dict(ok, reason_code="NO_DATA")
    assert M.validate_metrics(valid_with("evidence_rate", bad))
    bad = dict(ok, denominator=0)
    assert M.validate_metrics(valid_with("evidence_rate", bad))
    bad = dict(ok, value=None)
    assert M.validate_metrics(valid_with("evidence_rate", bad))
    bad = dict(ok, denominator=None)
    assert M.validate_metrics(valid_with("evidence_rate", bad))


def test_validator_period_mismatch_and_missing_metric_and_extra_metric():
    r = M.default_record("syn", "p")
    r["metrics"]["coverage_rate"]["period"] = "other"
    assert M.validate_metrics(r)
    r = M.default_record("syn", "p")
    del r["metrics"]["duplicate_rate"]
    assert M.validate_metrics(r)
    r = M.default_record("syn", "p")
    r["metrics"]["extra"] = copy.deepcopy(r["metrics"]["coverage_rate"])
    assert M.validate_metrics(r)


def test_unknown_reason_code_rejected_on_build():
    with pytest.raises(ValueError):
        M.not_measured("MAYBE", "p")


def test_time_to_publish_can_carry_distribution():
    m = M.not_measured("NOT_YET_RUN", "p")
    m.update(status="MEASURED", reason_code=None, value={"median_hours": 5, "p90_hours": 20, "precision": "day"}, method="pr_merge_minus_published")
    assert M.validate_metrics(valid_with("time_to_publish", m)) == []


def test_evidence_rate_from_records():
    r = make_record()
    m = M.evidence_rate_from_records([r], "2026-12", True)
    assert m["value"] == 1.0 and m["synthetic"] is True and m["denominator"] == 1
    r["claims"][0]["evidence_refs"] = []
    assert M.evidence_rate_from_records([r], "2026-12", True)["value"] == 0.0
    assert M.evidence_rate_from_records([], "2026-12", True)["status"] == "NOT_MEASURED"


def test_duplicate_rate():
    pairs = [("a", "h1", "k1"), ("b", "h2", "k2")]
    assert M.duplicate_rate(pairs, "p", True)["value"] == 0.0
    assert M.duplicate_rate(pairs + [("a", "h1", "k3")], "p", True)["numerator"] == 1
    assert M.duplicate_rate(pairs + [("c", "h3", "k1")], "p", True)["numerator"] == 1
    assert M.duplicate_rate([], "p", True)["status"] == "NOT_MEASURED"
