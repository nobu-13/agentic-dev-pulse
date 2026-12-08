"""Metrics record (adp-metrics/v1). Unmeasured values are NOT_MEASURED with a reason code, never 0."""
from . import schema

METRIC_IDS = ("coverage_rate", "fact_accuracy_rate", "evidence_rate", "duplicate_rate", "time_to_publish",
              "review_effort", "credit_consumption")
REASONS = ("NO_DATA", "NO_INDEPENDENT_INVENTORY", "NOT_YET_RUN", "NOT_OBSERVABLE", "SOURCE_DISABLED")
DEFAULT_REASON = {"credit_consumption": "NOT_OBSERVABLE", "review_effort": "NOT_YET_RUN"}


def not_measured(reason, period, synthetic=False, method=None):
    if reason not in REASONS:
        raise ValueError("unknown reason code: %s" % reason)
    return {"value": None, "numerator": None, "denominator": None, "status": "NOT_MEASURED", "reason_code": reason,
            "sample_size": None, "method": method, "period": period, "synthetic": synthetic}


def ratio(numerator, denominator, period, synthetic=False, method=None, sample_size=None, estimated=False):
    """A zero denominator is NO_DATA, never 100% and never 0."""
    if denominator is None or denominator <= 0 or numerator is None or numerator < 0 or numerator > denominator:
        return not_measured("NO_DATA", period, synthetic, method)
    m = {"value": numerator / denominator, "numerator": numerator, "denominator": denominator, "status": "MEASURED",
         "reason_code": None, "sample_size": sample_size, "method": method, "period": period, "synthetic": synthetic}
    if estimated:
        m["estimated"] = True
    return m


def default_record(package, period, synthetic=False, no_independent_inventory=False):
    ms = {}
    for mid in METRIC_IDS:
        reason = DEFAULT_REASON.get(mid, "NOT_YET_RUN")
        if mid == "coverage_rate" and no_independent_inventory:
            reason = "NO_INDEPENDENT_INVENTORY"
        ms[mid] = not_measured(reason, period, synthetic)
    return {"schema_version": "adp-metrics/v1", "package": package, "period": period, "synthetic": synthetic, "metrics": ms}


def evidence_rate_from_records(records, period, synthetic):
    """Metric 3: FACT claims with evidence_refs that resolve, over all FACT claims. Deterministic, from v2 records."""
    num = den = 0
    for r in records:
        refs = {e["ref_id"] for e in r.get("evidence_references", [])}
        for c in r.get("claims", []):
            if c["kind"] == "FACT":
                den += 1
                er = c.get("evidence_refs") or []
                if er and all(x in refs for x in er):
                    num += 1
    return ratio(num, den, period, synthetic, method="deterministic:gate_output")


def duplicate_rate(published_pairs, period, synthetic):
    """Metric 4 from (update_id, content_sha256, canonical_key) tuples of published records."""
    n = len(published_pairs)
    if n == 0:
        return not_measured("NO_DATA", period, synthetic)
    seen_a, seen_b, dup = set(), set(), 0
    for uid, h, ck in published_pairs:
        if (uid, h) in seen_a or ck in seen_b:
            dup += 1
        seen_a.add((uid, h))
        seen_b.add(ck)
    return ratio(dup, n, period, synthetic, method="deterministic:site_generation")


def validate_metrics(rec):
    errs = schema.validate(rec, "metrics.schema.json")
    if errs:
        return errs
    for mid, m in rec["metrics"].items():
        if m["synthetic"] != rec["synthetic"]:
            errs.append("%s: synthetic flag differs from the record" % mid)
        if m["period"] != rec["period"]:
            errs.append("%s: period differs from the record" % mid)
        if m["status"] == "NOT_MEASURED":
            if m["reason_code"] is None:
                errs.append("%s: NOT_MEASURED needs a reason_code" % mid)
            if m["value"] is not None or m["numerator"] is not None or m["denominator"] is not None:
                errs.append("%s: NOT_MEASURED must not carry a value (never 0 for unmeasured)" % mid)
        else:
            if m["reason_code"] is not None:
                errs.append("%s: MEASURED must not have a reason_code" % mid)
            if m["value"] is None:
                errs.append("%s: MEASURED needs a value" % mid)
            if m["denominator"] is not None and m["denominator"] <= 0:
                errs.append("%s: zero denominator cannot be MEASURED" % mid)
            if m["method"] is None:
                errs.append("%s: MEASURED needs a method" % mid)
            if m["value"] is not None and isinstance(m["value"], (int, float)) and m["denominator"] is None and mid in (
                    "coverage_rate", "fact_accuracy_rate", "evidence_rate", "duplicate_rate"):
                errs.append("%s: ratio metrics need numerator and denominator" % mid)
    return errs
