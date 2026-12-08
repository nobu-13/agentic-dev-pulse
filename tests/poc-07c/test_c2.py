"""POC-07C-2 tests: C2-01..C2-24 plus R10/R11/R12/R13 regressions, extra structural cases and baseline observations.

Data driven. Every case records input, expected, actual and verdict from the code under test; the verdict is
computed by `judge()`, never by hand. If ADP_C2_RESULTS is set, all records and a summary are written there.
Synthetic data only. No network, no filesystem inspection of artifacts, no GitHub access.
Expected values were fixed before the first run and are not edited to match measured results.
"""
import copy
import hashlib
import json
import os
import platform
import re
import sys
import unittest
from datetime import datetime, timezone

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts", "poc-07c"))
import strict as S  # noqa: E402
import integrity as I  # noqa: E402
import schema_lite  # noqa: E402  (POC-04D, unmodified)

RUN_ID = "20261208T000000Z-0a1b2c3d"
BASE = "8523e8487535314f3d36ecbf9ab9e1c8008cc322"
HEAD = "b" * 40
NOW = datetime(2026, 12, 8, 0, 10, 0, tzinfo=timezone.utc)
CONTRACT_PATH = os.path.join(ROOT, "scripts", "poc-07c", "contract", "integrity-contract.poc.json")
with open(CONTRACT_PATH, "rb") as _f:
    CONTRACT_BYTES = _f.read()
CONTRACT_OBJ = json.loads(CONTRACT_BYTES)
CTX = I.make_ctx(CONTRACT_BYTES, RUN_ID, BASE, NOW)
ART = I.synthetic(CTX)
ART_N = I.synthetic(CTX, with_notes=True)
MPATH = I.expand_template(CONTRACT_OBJ["manifest_path"], RUN_ID)
EVP, DP, ROOT_P = ART["evidence_path"], ART["data_path"], ART["root"]
DEL = object()
D = I.dumps
SHA = I.sha
RECORDS = []
PRIORITY = {}
R1_TEST_IDS = ["R18-01", "R18-02", "R19-01", "R19-02", "R20-01", "R20-02", "R20-03", "R20-04", "R20-05"]
EXPECTED_TEST_IDS = (["C2-%02d" % i for i in range(1, 25)] + ["R10-01", "R10-02", "R10-03", "R10-04", "R11-01", "R11-02",
                     "R11-03", "R12-01", "R12-02", "R12-03", "R13-01", "R13-02", "R13-03", "R13-04", "R13-05",
                     "R13-06", "R13-07", "X-01", "X-02", "X-03"] + ["OBS-%02d" % i for i in range(1, 7)])


def mut(obj, *ops):
    o = copy.deepcopy(obj)
    for path, val in ops:
        cur = o
        for k in path[:-1]:
            cur = cur[k]
        if val is DEL:
            del cur[path[-1]]
        else:
            cur[path[-1]] = val
    return o


def EV(*ops):
    return D(mut(ART["evidence"], *ops))


def MFO(*ops):
    return mut(ART["manifest"], *ops)


def dup(b):
    return b.replace(b"{\n", b'{\n  "schema_version": "dup",\n', 1)


def mf_with(extras=(), drop=(), art=None, ctx=None):
    art, ctx = art or ART, ctx or CTX
    mpath = I.expand_template(ctx["contract"]["manifest_path"], ctx["run_id"])
    m = copy.deepcopy(art["manifest"])
    local = dict(art["local_files"])
    files = [f for f in m["files"] if f["path"] not in drop]
    for d in drop:
        local.pop(d, None)
    for p, b, k in extras:
        files.append({"path": p, "sha256": SHA(b), "bytes": len(b), "kind": k})
        local[p] = b
    files.sort(key=lambda f: f["path"])
    m["files"] = files
    mb = D(m)
    local[mpath] = mb
    return mb, local


def ctx_mod(*ops):
    cb = D(mut(CONTRACT_OBJ, *ops))
    return cb, I.make_ctx(cb, RUN_ID, BASE, NOW)


def VRD(stage, manifest=None, head="auto", ctx=None):
    ctx = ctx or CTX
    if manifest is None:
        manifest = None if stage == "S1" else ART["manifest_bytes"]
    if head == "auto":
        head = HEAD if stage in ("S4", "S5", "S6", "S7") else None
    return I.build_validation_result(stage, I.catalog_checks(stage), ctx, manifest_bytes=manifest, head_commit_sha=head)


def vrb(stage, *ops, fin=None, **kw):
    v = mut(VRD(stage, **kw), *ops)
    if fin == "all":
        I.finalize_vr(v)
    elif fin == "digest":
        v["checks_digest"] = I.compute_checks_digest(v["checks"])
    return D(v)


def vr_with_results(stage, results, fin=True):
    """fin=True: recompute digest and integrity. fin='digest': recompute digest only (claimed integrity stays PASSED).
    fin=False: change nothing else (digest becomes stale)."""
    v = VRD(stage)
    for i, r in results.items():
        v["checks"][i]["result"] = r
    if fin is True:
        I.finalize_vr(v)
    elif fin == "digest":
        v["checks_digest"] = I.compute_checks_digest(v["checks"])
    return D(v)


# ------------------------------------------------------------------ case machinery

def summarize(x):
    if isinstance(x, (bytes, bytearray)):
        return {"bytes": len(x), "sha256": hashlib.sha256(bytes(x)).hexdigest(),
                "preview": bytes(x[:300]).decode("utf-8", "replace")}
    if isinstance(x, dict) and set(x) <= {"evidence", "manifest", "local_paths"}:
        return {k: (summarize(v) if k != "local_paths" else v) for k, v in x.items()}
    try:
        s = json.dumps(x, ensure_ascii=False, sort_keys=True, default=repr)
    except Exception:
        s = repr(x)
    return {"repr": s[:300]}


class Case:
    def __init__(self, cid, desc, run, expect, inp):
        self.cid, self.desc, self.run, self.expect, self.inp = cid, desc, run, expect, inp


def act_report(rep):
    return {"accepted": rep.accepted, "codes": sorted(rep.codes()), "failed_ids": rep.failed_ids()}


def act_ex(fn):
    try:
        fn()
        return {"accepted": True, "codes": []}
    except S.StrictError as e:
        return {"accepted": False, "codes": [e.code]}


def E(accept, codes=()):
    return {"accept": accept, "codes": list(codes)}


def s1(cid, desc, data, accept=False, codes=(), ctx=None):
    c = ctx or CTX
    return Case(cid, desc, lambda: act_report(I.check_s1(data, c)), E(accept, codes), data)


def s2(cid, desc, accept=False, codes=(), ev=None, man=None, local=None, ctx=None, art=None):
    art, c = art or ART, ctx or CTX
    ev = art["evidence_bytes"] if ev is None else ev
    man = art["manifest_bytes"] if man is None else man
    if local is None:
        local = dict(art["local_files"])
        local[I.expand_template(c["contract"]["manifest_path"], c["run_id"])] = man
    inp = {"evidence": ev, "manifest": man, "local_paths": sorted(local)}
    return Case(cid, desc, lambda: act_report(I.check_s2(ev, man, local, c)), E(accept, codes), inp)


def vr(cid, desc, data, accept=False, codes=()):
    return Case(cid, desc, lambda: act_report(I.validate_validation_result(data, CTX)), E(accept, codes), data)


def pub(cid, desc, data, allowed, code):
    def run():
        a, c, _ = I.publication_decision(data, CTX)
        return {"value": [a, c]}
    return Case(cid, desc, run, {"value": [allowed, code]}, data)


def contract(cid, desc, data, accept=False, codes=()):
    return Case(cid, desc, lambda: act_report(I.validate_contract(data)[0]), E(accept, codes), data)


def anchor(cid, desc, obj_or_bytes, accept=False, codes=()):
    data = obj_or_bytes if isinstance(obj_or_bytes, bytes) else D(obj_or_bytes)
    return Case(cid, desc, lambda: act_report(I.validate_anchor(data, CTX)), E(accept, codes), data)


def js(cid, desc, data, accept=False, codes=()):
    def run():
        try:
            S.load_json_bytes(data)
            return {"accepted": True, "codes": []}
        except S.StrictError as e:
            return {"accepted": False, "codes": [e.code]}
    return Case(cid, desc, run, E(accept, codes), data)


def sch(cid, desc, schema, inst, accept=False, codes=("schema.invalid",)):
    def run():
        errs = S.validate_with_schema(inst, schema)
        c = [] if not errs else (["schema.lint"] if any(m.startswith("schema.lint") for _, m in errs) else ["schema.invalid"])
        return {"accepted": not errs, "codes": c}
    return Case(cid, desc, run, E(accept, codes if not accept else ()), {"schema": schema, "instance": inst})


def lint(cid, desc, schema, accept=False):
    def run():
        errs = S.lint_schema(schema)
        return {"accepted": not errs, "codes": ["schema.lint"] if errs else [], "lint": errs[:3]}
    return Case(cid, desc, run, E(accept, [] if accept else ["schema.lint"]), schema)


def ex(cid, desc, fn, accept, codes=()):
    return Case(cid, desc, lambda: act_ex(fn), E(accept, codes), desc)


def val(cid, desc, fn, expected):
    return Case(cid, desc, lambda: {"value": fn()}, {"value": expected}, desc)


def judge(expect, actual, exc):
    if exc:
        return "EXCEPTION"
    if "internal.exception" in actual.get("codes", []):
        return "EXCEPTION"
    if "value" in expect:
        return "PASS" if actual.get("value") == expect["value"] else "FAIL"
    acc = actual["accepted"]
    if expect["accept"]:
        if not acc:
            return "FALSE_REJECT"
        return "PASS" if not actual["codes"] else "FAIL"
    if acc:
        return "FALSE_ACCEPT"
    return "PASS" if set(expect["codes"]) <= set(actual["codes"]) else "FAIL"


def run_cases(tc, test_id, priority, cases, suite="poc-07c-2"):
    PRIORITY[test_id] = priority
    seen = set()
    for c in cases:
        assert c.cid not in seen, "duplicate case id %s/%s" % (test_id, c.cid)
        seen.add(c.cid)
        with tc.subTest(test_id=test_id, case=c.cid):
            exc, actual = None, {}
            try:
                actual = c.run()
            except Exception as e:  # unexpected exception from the code under test
                exc = "%s: %s" % (type(e).__name__, e)
            verdict = judge(c.expect, actual, exc)
            RECORDS.append({"suite": suite, "test_id": test_id, "case_id": c.cid, "priority": priority, "description": c.desc,
                            "input": summarize(c.inp), "expected": c.expect, "actual": actual, "exception": exc,
                            "verdict": verdict})
            tc.assertEqual(verdict, "PASS", "%s/%s expected=%r actual=%r exc=%r" % (test_id, c.cid, c.expect, actual, exc))


def build_summary():
    ids = sorted({r["test_id"] for r in RECORDS})
    cnt = {}
    for r in RECORDS:
        cnt[r["verdict"]] = cnt.get(r["verdict"], 0) + 1
    p0 = [r for r in RECORDS if r["priority"] == "P0"]
    per_id = {}
    for r in RECORDS:
        d = per_id.setdefault(r["test_id"], {"priority": r["priority"], "cases": 0, "pass": 0})
        d["cases"] += 1
        d["pass"] += r["verdict"] == "PASS"
    return {
        "test_ids": len(ids), "cases": len(RECORDS), "PASS": cnt.get("PASS", 0),
        "FAIL": len(RECORDS) - cnt.get("PASS", 0), "SKIPPED": 0, "INCONCLUSIVE": 0,
        "false_accept": cnt.get("FALSE_ACCEPT", 0), "false_reject": cnt.get("FALSE_REJECT", 0),
        "exceptions": cnt.get("EXCEPTION", 0), "verdict_counts": cnt,
        "p0_test_ids": sorted({r["test_id"] for r in p0}), "p0_cases": len(p0),
        "p0_cases_passed": sum(r["verdict"] == "PASS" for r in p0),
        "per_test_id": per_id,
        "by_suite": {su: {"test_ids": len({r["test_id"] for r in RECORDS if r["suite"] == su}),
                          "cases": sum(1 for r in RECORDS if r["suite"] == su),
                          "PASS": sum(1 for r in RECORDS if r["suite"] == su and r["verdict"] == "PASS"),
                          "p0_test_ids": len({r["test_id"] for r in RECORDS if r["suite"] == su and r["priority"] == "P0"}),
                          "p0_cases": sum(1 for r in RECORDS if r["suite"] == su and r["priority"] == "P0"),
                          "p0_cases_passed": sum(1 for r in RECORDS if r["suite"] == su and r["priority"] == "P0" and r["verdict"] == "PASS")}
                     for su in sorted({r["suite"] for r in RECORDS})},
    }


def tearDownModule():
    path = os.environ.get("ADP_C2_RESULTS")
    if not path:
        return
    out = {"schema": "poc-07c-2-r1-results/v1", "python": platform.python_version(),
           "run_id_fixture": RUN_ID, "base_sha_fixture": BASE, "now_fixture": "2026-12-08T00:10:00Z",
           "summary": build_summary(), "records": RECORDS}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


# ------------------------------------------------------------------ the tests

class C2(unittest.TestCase):

    def test_C2_01_normal(self):
        real_s1 = I.check_s1(ART["evidence_bytes"], CTX)
        real_s2 = I.check_s2(ART["evidence_bytes"], ART["manifest_bytes"], ART["local_files"], CTX)
        v1 = D(I.build_validation_result("S1", real_s1.checks(I.required_checks("S1")), CTX))
        v2 = D(I.build_validation_result("S2", real_s2.checks(I.required_checks("S2")), CTX, manifest_bytes=ART["manifest_bytes"]))
        cases = [
            s1("evidence_valid", "valid Evidence at S1", ART["evidence_bytes"], True),
            s2("s2_valid", "valid Evidence + Manifest + local view at S2", accept=True),
            s2("s2_valid_optional_notes", "valid S2 including an allowed optional notes file", accept=True,
               ev=ART_N["evidence_bytes"], man=ART_N["manifest_bytes"], local=ART_N["local_files"], art=ART_N),
            s1("evidence_smoke_no_sources", "smoke kind without sources", EV((("evidence_kind",), "smoke"), (("sources",), DEL)), True),
            s1("evidence_delivery_report", "delivery_report kind with sources", EV((("evidence_kind",), "delivery_report")), True),
            s1("evidence_run_manifest_sha256", "optional run_manifest_sha256 present", EV((("run_manifest_sha256",), SHA(b"run"))), True),
            s1("evidence_http_status_omitted", "optional http_status omitted", EV((("sources", 0, "http_status"), DEL)), True),
            vr("vr_S1_real", "Validation Result from a real S1 report", v1, True),
            vr("vr_S2_real", "Validation Result from a real S2 report", v2, True),
            vr("vr_S3", "S3 catalogue record (manifest set, head null)", vrb("S3"), True),
            vr("vr_S4", "S4 catalogue record (head set)", vrb("S4"), True),
            vr("vr_S5", "S5 catalogue record", vrb("S5"), True),
            vr("vr_S6", "S6 catalogue record", vrb("S6"), True),
            vr("vr_S7", "S7 catalogue record", vrb("S7"), True),
            contract("contract_valid", "the PoC external contract file as shipped", CONTRACT_BYTES, True),
            anchor("anchor_transport_pre_write", "TRANSPORT anchor, head null", I.build_anchor(CTX, ART), True),
            anchor("anchor_transport_post_write", "TRANSPORT anchor with head", I.build_anchor(CTX, ART, head=HEAD), True),
            anchor("anchor_trusted_structure", "TRUSTED anchor structure from github_actions issuer (structure only)",
                   I.build_anchor(CTX, ART, "TRUSTED", HEAD, "github_actions"), True),
            pub("publish_passed", "R1 spec change: a real PASSED record is still refused in C-2", v2, False, "PUBLICATION_NOT_IMPLEMENTED"),
            val("generator_deterministic", "two synthetic generations give identical bytes",
                lambda: I.synthetic(CTX)["manifest_bytes"] == ART["manifest_bytes"] and I.synthetic(CTX)["evidence_bytes"] == ART["evidence_bytes"], True),
        ]
        for n in ("evidence", "manifest", "validation-result", "contract", "anchor"):
            sc = S.load_schema_file(os.path.join(ROOT, "scripts", "poc-07c", "schemas", "adp-%s-v1.schema.json" % n))
            cases.append(lint("schema_lint_" + n, "shipped %s schema passes the strict lint" % n, sc, True))
        run_cases(self, "C2-01", "P0", cases)

    def test_C2_02_required_missing(self):
        cases = []
        for k in ("schema_version", "run_id", "executed_at_utc", "base_commit_sha", "evidence_kind", "evidence_class", "collection"):
            cases.append(s1("evidence_missing_" + k, "Evidence without %s" % k, EV(((k,), DEL)), False, ["schema.invalid"]))
        cases += [
            s1("evidence_sources_required", "collected_summary without sources", EV((("sources",), DEL)), False, ["evidence.sources_required"]),
            s1("evidence_sources_empty", "collected_summary with empty sources", EV((("sources",), [])), False, ["evidence.sources_required"]),
            s1("evidence_source_field_missing", "source without raw_sha256", EV((("sources", 0, "raw_sha256"), DEL)), False, ["schema.invalid"]),
            s1("evidence_collection_failures_missing", "collection without failures", EV((("collection", "failures"), DEL)), False, ["schema.invalid"]),
        ]
        for k in ("schema_version", "run_id", "base_commit_sha", "generated_at_utc", "contract_sha256", "files"):
            cases.append(s2("manifest_missing_" + k, "Manifest without %s" % k, man=D(MFO(((k,), DEL))), codes=["schema.invalid"]))
        cases += [
            s2("manifest_file_entry_field_missing", "Manifest file entry without sha256", man=D(MFO((("files", 0, "sha256"), DEL))), codes=["schema.invalid"]),
            vr("vr_missing_checks_digest", "Validation Result without checks_digest", vrb("S1", (("checks_digest",), DEL)), False, ["schema.invalid"]),
            vr("vr_missing_target", "Validation Result without target", vrb("S1", (("target",), DEL)), False, ["schema.invalid"]),
            vr("vr_missing_authenticity", "Validation Result without authenticity", vrb("S1", (("authenticity",), DEL)), False, ["schema.invalid"]),
            vr("vr_head_key_missing", "target.head_commit_sha key absent (null is allowed, absence is not)", vrb("S1", (("target", "head_commit_sha"), DEL)), False, ["schema.invalid"]),
            contract("contract_missing_required", "contract without required", D(mut(CONTRACT_OBJ, (("required",), DEL))), False, ["schema.invalid"]),
            anchor("anchor_missing_manifest_sha256", "anchor without manifest_sha256", mut(I.build_anchor(CTX, ART), (("manifest_sha256",), DEL)), False, ["schema.invalid"]),
        ]
        run_cases(self, "C2-02", "P0", cases)

    def test_C2_03_invalid_enum_and_semantic_values(self):
        _, ctx_no_smoke = ctx_mod((("evidence_kinds",), ["collected_summary"]))
        _, ctx_incomplete = ctx_mod((("allow_incomplete_collection",), True))
        cases = [
            s1("evidence_kind_OK", "evidence_kind 'OK'", EV((("evidence_kind",), "OK")), False, ["schema.invalid"]),
            s1("evidence_class_REAL", "evidence_class 'REAL'", EV((("evidence_class",), "REAL")), False, ["schema.invalid"]),
            s1("collection_status_OK", "collection.status 'OK'", EV((("collection", "status"), "OK")), False, ["schema.invalid"]),
            s1("evidence_kind_lowercase", "evidence_kind case variant", EV((("evidence_kind",), "Collected_Summary")), False, ["schema.invalid"]),
            s2("manifest_kind_binary", "Manifest file kind 'binary'", man=D(MFO((("files", 0, "kind"), "binary"))), codes=["schema.invalid"]),
            vr("vr_integrity_OK", "integrity 'OK'", vrb("S1", (("integrity",), "OK")), False, ["schema.invalid"]),
            vr("vr_stage_S9", "stage 'S9'", vrb("S1", (("stage",), "S9")), False, ["schema.invalid"]),
            vr("vr_executor_unknown", "executor 'manual'", vrb("S1", (("verifier", "executor"), "manual")), False, ["schema.invalid"]),
            s1("kind_not_allowed_by_contract", "smoke kind when the contract allows only collected_summary",
               EV((("evidence_kind",), "smoke")), False, ["evidence.kind_not_allowed"], ctx=ctx_no_smoke),
            s1("partial_not_allowed", "partial collection under default contract", EV((("collection",), {"status": "partial", "failures": ["x"]})), False, ["evidence.incomplete_collection"]),
            s1("partial_allowed_when_contract_allows", "partial with failures when contract allows", EV((("collection",), {"status": "partial", "failures": ["x"]})), True, ctx=ctx_incomplete),
            s1("partial_without_failures", "partial with empty failures", EV((("collection",), {"status": "partial", "failures": []})), False, ["evidence.failures_inconsistent"], ctx=ctx_incomplete),
            s1("complete_with_failures", "complete with a failure entry", EV((("collection",), {"status": "complete", "failures": ["x"]})), False, ["evidence.failures_inconsistent"]),
            s1("source_url_http", "source_url with http scheme", EV((("sources", 0, "source_url"), "http://example.invalid/a")), False, ["evidence.source_url"]),
            s1("source_url_space", "source_url with whitespace", EV((("sources", 0, "source_url"), "https://example.invalid/a b")), False, ["evidence.source_url"]),
            s1("source_url_no_host", "source_url without host", EV((("sources", 0, "source_url"), "https:///path/only")), False, ["evidence.source_url"]),
            s1("sha256_uppercase", "raw_sha256 uppercase hex", EV((("sources", 0, "raw_sha256"), SHA(b"a").upper())), False, ["schema.invalid"]),
            s1("sha256_short", "content_sha256 63 chars", EV((("sources", 0, "content_sha256"), SHA(b"a")[:63])), False, ["schema.invalid"]),
            s1("base_sha_uppercase", "base_commit_sha uppercase", EV((("base_commit_sha",), BASE.upper())), False, ["schema.invalid"]),
            s1("base_sha_mismatch", "base_commit_sha valid but differs from the fixed Base", EV((("base_commit_sha",), "c" * 40)), False, ["base_commit.mismatch"]),
        ]
        run_cases(self, "C2-03", "P0", cases)

    def test_C2_04_self_reported_verification(self):
        cases = [
            s1("evidence_with_verification", "Evidence carrying a verification block",
               EV((("verification",), {"kind": "deterministic_script", "status": "PASSED"})), False, ["schema.invalid"]),
            s1("evidence_with_status_PASSED", "Evidence carrying status PASSED", EV((("status",), "PASSED")), False, ["schema.invalid"]),
            s1("evidence_agent_self_report", "Evidence with agent_self_report verification",
               EV((("verification",), {"kind": "agent_self_report", "status": "PASSED"})), False, ["schema.invalid"]),
            s1("evidence_with_integrity", "Evidence carrying integrity PASSED", EV((("integrity",), "PASSED")), False, ["schema.invalid"]),
            s1("evidence_with_authenticity", "Evidence claiming authenticity", EV((("authenticity",), "TRUSTED_ANCHORED")), False, ["schema.invalid"]),
        ]
        run_cases(self, "C2-04", "P0", cases)

    def test_C2_05_not_verified_publication(self):
        passed = vrb("S1")
        failed = vr_with_results("S1", {0: "FAILED"})
        notver = vr_with_results("S1", {0: "NOT_VERIFIED"})
        cases = [
            pub("passed_publishable", "derived PASSED (R1 spec change: refused in C-2)", passed, False, "PUBLICATION_NOT_IMPLEMENTED"),
            pub("failed_not_publishable", "derived FAILED (consistent record)", failed, False, "PUBLICATION_NOT_IMPLEMENTED"),
            pub("not_verified_not_publishable", "derived NOT_VERIFIED (consistent record)", notver, False, "PUBLICATION_NOT_IMPLEMENTED"),
            pub("claims_passed_has_failed", "claims PASSED but a check FAILED", vr_with_results("S1", {0: "FAILED"}, fin=False), False, "PUBLICATION_NOT_IMPLEMENTED"),
            pub("claims_passed_has_not_verified", "claims PASSED but a check is NOT_VERIFIED", vr_with_results("S1", {0: "NOT_VERIFIED"}, fin=False), False, "PUBLICATION_NOT_IMPLEMENTED"),
            pub("claims_not_verified_all_pass", "claims NOT_VERIFIED though all checks passed", vrb("S1", (("integrity",), "NOT_VERIFIED")), False, "PUBLICATION_NOT_IMPLEMENTED"),
            pub("claims_trusted", "claims TRUSTED_ANCHORED", vrb("S1", (("authenticity",), "TRUSTED_ANCHORED")), False, "PUBLICATION_NOT_IMPLEMENTED"),
            pub("garbage", "non-JSON bytes", b"not json", False, "PUBLICATION_NOT_IMPLEMENTED"),
        ]
        run_cases(self, "C2-05", "P0", cases)

    def test_C2_06_invalid_json(self):
        good = ART["evidence_bytes"]
        bad = {"trailing_comma": b'{"a": 1,}', "truncated": good[:-20], "plain_text": b"hello", "single_quotes": b"{'a': 1}",
               "comment": b'{"a": 1} // c', "unquoted_key": b"{a: 1}", "trailing_garbage": b"{} x", "two_documents": b"{}{}"}
        cases = [s1("evidence_" + k, "Evidence bytes: %s" % k, v, False, ["json.invalid"]) for k, v in bad.items()]
        cases += [
            s1("evidence_empty", "Evidence zero bytes", b"", False, ["json.empty"]),
            s1("evidence_array_top_level", "valid JSON but not an object", b"[]", False, ["schema.invalid"]),
            s2("manifest_truncated", "Manifest truncated", man=ART["manifest_bytes"][:-10], codes=["json.invalid"]),
            s2("manifest_empty", "Manifest zero bytes", man=b"", local=dict(ART["local_files"], **{MPATH: b""}), codes=["json.empty"]),
            contract("contract_trailing_comma", "contract with trailing comma", b'{"a":1,}', False, ["json.invalid"]),
            vr("vr_truncated", "Validation Result truncated", vrb("S1")[:-5], False, ["json.invalid"]),
            anchor("anchor_plain_text", "anchor plain text", b"anchor", False, ["json.invalid"]),
        ]
        run_cases(self, "C2-06", "P0", cases)

    def test_C2_07_duplicate_keys(self):
        cases = [
            js("dup_simple", "{\"a\":1,\"a\":2}", b'{"a":1,"a":2}', False, ["json.duplicate_key"]),
            js("dup_same_value", "same value twice", b'{"a":1,"a":1}', False, ["json.duplicate_key"]),
            js("dup_nested", "duplicate in nested object", b'{"o":{"k":1,"k":2}}', False, ["json.duplicate_key"]),
            js("dup_in_array_object", "duplicate inside array element", b'[{"k":1,"k":2}]', False, ["json.duplicate_key"]),
            js("dup_escaped", "\"a\" and \"\\u0061\" decode to the same key", b'{"a":1,"\\u0061":2}', False, ["json.duplicate_key"]),
            js("case_different_keys_ok", "keys differing only by case are distinct", b'{"a":1,"A":2}', True),
        ]
        run_cases(self, "C2-07", "P1", cases)

    def test_C2_08_nan_infinity(self):
        e = ART["evidence_bytes"]
        cases = [
            s1("evidence_NaN", "NaN literal as http_status", e.replace(b'"http_status": 200', b'"http_status": NaN'), False, ["json.nan_rejected"]),
            s1("evidence_Infinity", "Infinity literal", e.replace(b'"http_status": 200', b'"http_status": Infinity'), False, ["json.nan_rejected"]),
            s1("evidence_neg_Infinity", "-Infinity literal", e.replace(b'"http_status": 200', b'"http_status": -Infinity'), False, ["json.nan_rejected"]),
            s1("evidence_1e999", "1e999 overflows to infinity", e.replace(b'"http_status": 200', b'"http_status": 1e999'), False, ["json.nan_rejected"]),
            s1("evidence_neg_1e999", "-1e999 overflows to -infinity", e.replace(b'"http_status": 200', b'"http_status": -1e999'), False, ["json.nan_rejected"]),
            js("top_level_NaN", "{\"a\": NaN}", b'{"a": NaN}', False, ["json.nan_rejected"]),
            js("array_Infinity", "[Infinity]", b"[Infinity]", False, ["json.nan_rejected"]),
            s2("manifest_NaN", "NaN as Manifest bytes", man=re.sub(rb'"bytes": [0-9]+', b'"bytes": NaN', ART["manifest_bytes"], count=1), codes=["json.nan_rejected"]),
            js("finite_float_loads", "finite float is valid JSON (type is judged by the schema)", b'{"a": 1.5}', True),
        ]
        run_cases(self, "C2-08", "P0", cases)

    def test_C2_09_unknown_fields(self):
        cases = [
            s1("evidence_top_level", "unknown top-level field", EV((("extra",), 1)), False, ["schema.invalid"]),
            s1("evidence_source_item", "unknown field in a source", EV((("sources", 0, "extra"), 1)), False, ["schema.invalid"]),
            s1("evidence_collection", "unknown field in collection", EV((("collection", "extra"), 1)), False, ["schema.invalid"]),
            s2("manifest_top_level", "unknown field in Manifest", man=D(MFO((("extra",), 1))), codes=["schema.invalid"]),
            s2("manifest_file_item", "unknown field in a file entry", man=D(MFO((("files", 0, "extra"), 1))), codes=["schema.invalid"]),
            vr("vr_top_level", "unknown field in Validation Result", vrb("S1", (("extra",), 1)), False, ["schema.invalid"]),
            vr("vr_target", "unknown field in target", vrb("S1", (("target", "extra"), 1)), False, ["schema.invalid"]),
            vr("vr_check_item", "unknown field in a check", vrb("S1", (("checks", 0, "extra"), 1), fin="digest"), False, ["schema.invalid"]),
            contract("contract_top_level", "unknown field in contract", D(mut(CONTRACT_OBJ, (("extra",), 1))), False, ["schema.invalid"]),
            contract("contract_required_item", "unknown field in a required entry", D(mut(CONTRACT_OBJ, (("required", 0, "extra"), 1))), False, ["schema.invalid"]),
            anchor("anchor_top_level", "unknown field in anchor", mut(I.build_anchor(CTX, ART), (("extra",), 1)), False, ["schema.invalid"]),
        ]
        run_cases(self, "C2-09", "P1", cases)

    def test_C2_10_legacy_shape(self):
        legacy = {"poc_id": "POC-05C4-E", "executed_at_utc": "2026-12-07T14:05:53Z", "transport": "github_rest_api",
                  "base_commit_sha": "e597d9f3ab54b56c8d628ba7095960e04378b7d1", "synthetic": True, "status": "EVIDENCE_CREATED"}
        cases = [
            s1("legacy_api_pr_smoke", "legacy api-pr-smoke.json shape as a new payload", D(legacy), False, ["schema.invalid"]),
            s1("legacy_plus_schema_version", "legacy shape with only schema_version added", D(dict(legacy, schema_version="adp-evidence/v1")), False, ["schema.invalid"]),
        ]
        run_cases(self, "C2-10", "P1", cases)

    def test_C2_11_manifest_ref_in_evidence(self):
        cases = [
            s1("manifest_ref_object", "Evidence with manifest_ref {path, sha256}", EV((("manifest_ref",), {"path": MPATH, "sha256": SHA(b"m")})), False, ["schema.invalid"]),
            s1("manifest_ref_null", "Evidence with manifest_ref null", EV((("manifest_ref",), None)), False, ["schema.invalid"]),
            s1("manifest_sha256_field", "Evidence with manifest_sha256", EV((("manifest_sha256",), SHA(b"m"))), False, ["schema.invalid"]),
        ]
        run_cases(self, "C2-11", "P0", cases)

    def test_C2_12_manifest_forbidden_fields(self):
        cases = [
            s2("manifest_verification", "Manifest with verification block", man=D(MFO((("verification",), {"status": "PASSED"}))), codes=["schema.invalid"]),
            s2("manifest_required_artifacts", "Manifest with required_artifacts", man=D(MFO((("required_artifacts",), [EVP]))), codes=["schema.invalid"]),
            s2("manifest_entry_required_flag", "file entry with required flag", man=D(MFO((("files", 0, "required"), True))), codes=["schema.invalid"]),
            s2("manifest_self_hash_field", "Manifest embedding its own hash", man=D(MFO((("manifest_sha256",), SHA(b"x")))), codes=["schema.invalid"]),
        ]
        run_cases(self, "C2-12", "P0", cases)

    def test_C2_13_verification_kind_forgery(self):
        cases = [
            s1("nested_verification_kind", "verification.kind deterministic_script + PASSED inside Evidence",
               EV((("verification",), {"kind": "deterministic_script", "status": "PASSED", "verifier": {"name": "x"}})), False, ["schema.invalid"]),
            s1("evidence_checks_array", "Evidence embedding a checks array", EV((("checks",), [{"id": "x", "result": "PASSED", "detail": ""}])), False, ["schema.invalid"]),
            vr("vr_claim_passed_without_required_checks", "agent-written V: PASSED with only one check",
               vrb("S1", (("checks",), [{"id": "json.strict", "result": "PASSED", "detail": ""}]), (("integrity",), "PASSED"), fin="digest"),
               False, ["vr.check_missing", "vr.overall_mismatch"]),
            pub("forged_v_not_publishable", "forged PASSED V lacking required checks is not publishable",
                vrb("S1", (("checks",), [{"id": "json.strict", "result": "PASSED", "detail": ""}]), (("integrity",), "PASSED"), fin="digest"),
                False, "PUBLICATION_NOT_IMPLEMENTED"),
        ]
        run_cases(self, "C2-13", "P0", cases)

    def test_C2_14_unsupported_schema_keywords(self):
        def obj(**props):
            return {"type": "object", "additionalProperties": False, "properties": props}
        rej = {
            "oneOf": obj(a={"oneOf": [{"type": "string"}]}),
            "not": obj(a={"not": {"type": "string"}}),
            "uniqueItems": obj(a={"type": "array", "uniqueItems": True}),
            "patternProperties": {"type": "object", "additionalProperties": False, "patternProperties": {"^a": {}}},
            "dependencies": {"type": "object", "additionalProperties": False, "dependencies": {"a": ["b"]}},
            "format": obj(a={"type": "string", "format": "date-time"}),
            "exclusiveMinimum": obj(a={"type": "integer", "exclusiveMinimum": 0}),
            "multipleOf": obj(a={"type": "integer", "multipleOf": 2}),
            "propertyNames": {"type": "object", "additionalProperties": False, "propertyNames": {"pattern": "^a\\Z"}},
            "minProperties_in_then": {"type": "object", "additionalProperties": False, "if": {"const": 1}, "then": {"minProperties": 1}},
            "unsupported_in_definitions": {"type": "object", "additionalProperties": False, "definitions": {"d": {"oneOf": []}}},
            "pattern_unanchored": obj(a={"type": "string", "pattern": "^a$"}),
            "pattern_no_caret": obj(a={"type": "string", "pattern": "a\\Z"}),
            "pattern_unicode_class": obj(a={"type": "string", "pattern": "^\\d+\\Z"}),
            "pattern_not_compiling": obj(a={"type": "string", "pattern": "^[\\Z"}),
            "open_object": {"type": "object", "properties": {"a": {"type": "string"}}},
            "additional_schema_valued": {"type": "object", "properties": {}, "additionalProperties": {"type": "string"}},
            "additional_true": {"type": "object", "properties": {}, "additionalProperties": True},
            "items_list": obj(a={"type": "array", "items": [{"type": "string"}]}),
            "ref_missing": obj(a={"$ref": "#/definitions/nope"}),
            "ref_external": obj(a={"$ref": "http://example.invalid/s.json"}),
            "unknown_type": obj(a={"type": "date"}),
            "required_undeclared": {"type": "object", "additionalProperties": False, "required": ["z"], "properties": {"a": {"type": "string"}}},
            "empty_enum": obj(a={"enum": []}),
            "nested_open_object": obj(a={"type": "object", "properties": {"b": {"type": "string"}}}),
        }
        cases = [lint("reject_" + k, "schema with %s must fail the lint" % k, v, False) for k, v in rej.items()]
        good = obj(a={"type": "string", "pattern": "^[a-z]+\\Z"})
        cases += [
            lint("accept_minimal", "minimal closed schema with anchored pattern", good, True),
            sch("fail_closed_validate", "validate_strict refuses to validate against a schema with an unsupported keyword",
                obj(a={"oneOf": [{"type": "string"}]}), {"a": "x"}, False, ["schema.lint"]),
            sch("fail_closed_unevaluated_branch", "unsupported keyword in a branch that would never be evaluated still fails",
                {"type": "object", "additionalProperties": False, "if": {"const": 1}, "then": {"minProperties": 1}}, 2, False, ["schema.lint"]),
            sch("valid_instance_ok", "same minimal schema validates a valid instance", good, {"a": "abc"}, True),
        ]
        run_cases(self, "C2-14", "P0", cases)

    def test_C2_15_datetimes(self):
        def ex_at(v):
            return EV((("executed_at_utc",), v))
        nonexist = ["2026-02-30T00:00:00Z", "2026-12-08T24:00:00Z", "2026-12-08T23:59:60Z", "2026-13-01T00:00:00Z",
                    "2027-02-29T00:00:00Z", "0000-01-01T00:00:00Z", "1969-12-31T23:59:59Z", "2101-01-01T00:00:00Z",
                    "2026-04-31T00:00:00Z", "2026-12-08T00:60:00Z"]
        badfmt = ["2026-1-1T0:0:0Z", "２０２６-12-08T00:05:00Z", "2026-12-08T00:05:00Z\n", "2026-12-08 00:05:00Z",
                  "2026-12-08T00:05:00+00:00", "2026-12-08T00:05:00", "2026-12-08T00:05:00z", "2026-12-08T00:05:00.000Z",
                  "", " 2026-12-08T00:05:00Z", "20261208", 20261208, None, True]
        cases = [s1("nonexistent_%d" % i, "executed_at_utc %r" % v, ex_at(v), False, ["datetime.invalid"]) for i, v in enumerate(nonexist)]
        cases += [s1("badformat_%d" % i, "executed_at_utc %r" % (v,), ex_at(v), False, ["schema.invalid"]) for i, v in enumerate(badfmt)]
        cases += [
            s1("before_run_id_time", "executed before the run_id timestamp", ex_at("2026-12-07T23:59:59Z"), False, ["datetime.before_run"]),
            s1("future_beyond_skew", "one second beyond now+300s", ex_at("2026-12-08T00:15:01Z"), False, ["datetime.future"]),
            s1("future_boundary_ok", "exactly now+300s", ex_at("2026-12-08T00:15:00Z"), True),
            s1("equal_run_time_ok", "equal to the run_id timestamp", ex_at("2026-12-08T00:00:00Z"), True),
            s1("source_retrieved_invalid", "source retrieved_at 2026-02-30", EV((("sources", 0, "retrieved_at"), "2026-02-30T00:00:00Z")), False, ["datetime.invalid"]),
            s1("source_retrieved_future", "source retrieved_at in the future", EV((("sources", 0, "retrieved_at"), "2026-12-09T00:00:00Z")), False, ["datetime.future"]),
            s2("manifest_generated_invalid", "Manifest generated_at 2026-02-30", man=D(MFO((("generated_at_utc",), "2026-02-30T00:00:00Z"))), codes=["datetime.invalid"]),
            vr("vr_started_invalid", "Validation Result started_at 24:00:00", vrb("S1", (("started_at_utc",), "2026-12-08T24:00:00Z")), False, ["datetime.invalid"]),
            anchor("anchor_issued_invalid", "anchor issued_at 2026-13-01", mut(I.build_anchor(CTX, ART), (("issued_at_utc",), "2026-13-01T00:00:00Z")), False, ["datetime.invalid"]),
        ]
        run_cases(self, "C2-15", "P0", cases)

    def test_C2_16_bool_int(self):
        ev_ok = {"type": "object", "additionalProperties": False, "properties": {"n": {"type": "integer"}}}
        cases = [
            s1("http_status_true", "http_status true", EV((("sources", 0, "http_status"), True)), False, ["schema.invalid"]),
            s1("http_status_false", "http_status false", EV((("sources", 0, "http_status"), False)), False, ["schema.invalid"]),
            s1("http_status_string", "http_status \"200\"", EV((("sources", 0, "http_status"), "200")), False, ["schema.invalid"]),
            s2("manifest_bytes_true", "Manifest files[0].bytes true", man=D(MFO((("files", 0, "bytes"), True))), codes=["schema.invalid"]),
            vr("vr_manifest_bytes_true", "target.manifest_bytes true (nullable integer)", vrb("S2", (("target", "manifest_bytes"), True)), False, ["schema.invalid"]),
            anchor("anchor_manifest_bytes_true", "anchor manifest_bytes true", mut(I.build_anchor(CTX, ART), (("manifest_bytes",), True)), False, ["schema.invalid"]),
            contract("contract_max_files_true", "contract max_files true", D(mut(CONTRACT_OBJ, (("max_files",), True))), False, ["schema.invalid"]),
            contract("contract_bool_as_int", "allow_incomplete_collection 0", D(mut(CONTRACT_OBJ, (("allow_incomplete_collection",), 0))), False, ["schema.invalid"]),
            contract("contract_bool_as_string", "allow_incomplete_collection \"false\"", D(mut(CONTRACT_OBJ, (("allow_incomplete_collection",), "false"))), False, ["schema.invalid"]),
            sch("const_1_true", "const 1 vs true", {"const": 1}, True, False),
            sch("const_true_1", "const true vs 1", {"const": True}, 1, False),
            sch("enum_01_true", "enum [0,1] vs true", {"enum": [0, 1]}, True, False),
            sch("enum_01_false", "enum [0,1] vs false", {"enum": [0, 1]}, False, False),
            sch("enum_nested", "enum [[1]] vs [true]", {"enum": [[1]]}, [True], False),
            sch("const_1_int", "const 1 vs 1", {"const": 1}, 1, True),
            sch("enum_12_int", "enum [1,2] vs 2", {"enum": [1, 2]}, 2, True),
            sch("integer_type_true", "type integer vs true", ev_ok, {"n": True}, False),
        ]
        run_cases(self, "C2-16", "P0", cases)

    def test_C2_17_float_int(self):
        cases = [
            s2("manifest_bytes_float", "Manifest bytes 10.0", man=D(MFO((("files", 0, "bytes"), 10.0))), codes=["schema.invalid"]),
            s2("manifest_bytes_exponent", "Manifest bytes 1e2 (float)", man=re.sub(rb'"bytes": [0-9]+', b'"bytes": 1e2', ART["manifest_bytes"], count=1), codes=["schema.invalid"]),
            s1("http_status_float", "http_status 200.0", EV((("sources", 0, "http_status"), 200.0)), False, ["schema.invalid"]),
            s1("http_status_exponent", "http_status 2e2", ART["evidence_bytes"].replace(b'"http_status": 200', b'"http_status": 2e2'), False, ["schema.invalid"]),
            vr("vr_bytes_float", "target.manifest_bytes 5.5", vrb("S2", (("target", "manifest_bytes"), 5.5)), False, ["schema.invalid"]),
            contract("contract_max_files_float", "max_files 20.0", D(mut(CONTRACT_OBJ, (("max_files",), 20.0))), False, ["schema.invalid"]),
            sch("const_1_float", "const 1 vs 1.0", {"const": 1}, 1.0, False),
            sch("const_float_int", "const 1.0 vs 1", {"const": 1.0}, 1, False),
            sch("enum_1_float", "enum [1] vs 1.0", {"enum": [1]}, 1.0, False),
            sch("integer_type_1_5", "type integer vs 1.5", {"type": "integer"}, 1.5, False),
            sch("number_type_accepts_int_and_float", "type number vs 1.5", {"type": "number"}, 1.5, True),
            sch("number_type_accepts_int", "type number vs 1", {"type": "number"}, 1, True),
        ]
        run_cases(self, "C2-17", "P0", cases)

    def test_C2_18_encoding(self):
        cases = [
            js("invalid_utf8_ff_fe", "bytes FF FE 7B 7D", b"\xff\xfe{}", False, ["json.utf8"]),
            js("truncated_multibyte", "truncated 3-byte sequence", b'{"a":"\xe3\x81"}', False, ["json.utf8"]),
            js("overlong_encoding", "overlong C0 AF", b'{"a":"\xc0\xaf"}', False, ["json.utf8"]),
            js("encoded_surrogate", "UTF-8 encoded surrogate ED A0 80", b'{"a":"\xed\xa0\x80"}', False, ["json.utf8"]),
            js("bom_prefix", "UTF-8 BOM", b"\xef\xbb\xbf{}", False, ["json.bom"]),
            js("lone_high_surrogate_value", "\\ud800 in a value", b'{"a":"\\ud800"}', False, ["json.surrogate"]),
            js("lone_low_surrogate_value", "\\udc00 in a value", b'{"a":"\\udc00"}', False, ["json.surrogate"]),
            js("lone_surrogate_key", "\\ud800 in a key", b'{"\\ud800":1}', False, ["json.surrogate"]),
            js("reversed_pair", "low then high surrogate", b'{"a":"\\ude00\\ud83d"}', False, ["json.surrogate"]),
            js("utf16le_document", "'{}' encoded as UTF-16LE", "{}".encode("utf-16-le"), False, ["json.invalid"]),
            js("raw_control_char", "raw 0x01 inside a string", b'{"a":"\x01"}', False, ["json.invalid"]),
            js("valid_surrogate_pair", "escaped surrogate pair is a valid character", b'{"a":"\\ud83d\\ude00"}', True),
            js("valid_japanese", "valid UTF-8 text", '{"a":"日本語"}'.encode("utf-8"), True),
            s1("evidence_with_bom", "valid Evidence preceded by a BOM", b"\xef\xbb\xbf" + ART["evidence_bytes"], False, ["json.bom"]),
            s1("evidence_surrogate_in_failures", "lone surrogate escape in collection.failures",
               ART["evidence_bytes"].replace(b'"failures": []', b'"failures": ["\\ud800"]'), False, ["json.surrogate"]),
        ]
        run_cases(self, "C2-18", "P0", cases)

    def test_C2_19_duplicate_keys_in_documents(self):
        cases = [
            s1("dup_evidence", "duplicate key in Evidence", dup(ART["evidence_bytes"]), False, ["json.duplicate_key"]),
            s2("dup_manifest", "duplicate key in Manifest", man=dup(ART["manifest_bytes"]), codes=["json.duplicate_key"]),
            contract("dup_contract", "duplicate key in contract", dup(D(CONTRACT_OBJ)), False, ["json.duplicate_key"]),
            vr("dup_vr", "duplicate key in Validation Result", dup(vrb("S1")), False, ["json.duplicate_key"]),
            anchor("dup_anchor", "duplicate key in anchor", dup(D(I.build_anchor(CTX, ART))), False, ["json.duplicate_key"]),
            s1("dup_nested_evidence", "duplicate nested key in Evidence collection",
               ART["evidence_bytes"].replace(b'"collection": {', b'"collection": {\n    "status": "complete",', 1), False, ["json.duplicate_key"]),
        ]
        run_cases(self, "C2-19", "P0", cases)

    def test_C2_20_run_id(self):
        def rid(v):
            return EV((("run_id",), v))
        sch_bad = {"trailing_newline": RUN_ID + "\n", "fullwidth_digits": "２０２６１２０８T000000Z-0a1b2c3d", "uppercase_hex": "20261208T000000Z-0A1B2C3D",
                   "short_hex": "20261208T000000Z-0a1b2c3", "long_hex": "20261208T000000Z-0a1b2c3d0", "no_Z": "20261208T000000-0a1b2c3d",
                   "empty": "", "leading_space": " " + RUN_ID, "lowercase_t": "20261208t000000Z-0a1b2c3d", "number": 20261208}
        cases = [s1("format_" + k, "run_id %r" % (v,), rid(v), False, ["schema.invalid"]) for k, v in sch_bad.items()]
        cases += [
            s1("impossible_date", "run_id with month 13", rid("20261340T000000Z-0a1b2c3d"), False, ["run_id.invalid"]),
            s1("impossible_time", "run_id with hour 24", rid("20261208T240000Z-0a1b2c3d"), False, ["run_id.invalid"]),
            s1("impossible_feb30", "run_id with Feb 30", rid("20260230T000000Z-0a1b2c3d"), False, ["run_id.invalid"]),
            s1("valid_but_other_run", "valid run_id, different time", rid("20261208T000001Z-0a1b2c3d"), False, ["run_id.mismatch"]),
            s1("valid_but_other_suffix", "valid run_id, different suffix", rid("20261208T000000Z-ffffffff"), False, ["run_id.mismatch"]),
            s2("manifest_other_run", "Manifest with another valid run_id", man=D(MFO((("run_id",), "20261208T000001Z-0a1b2c3d"))), codes=["run_id.mismatch"]),
            vr("vr_run_id_trailing_newline", "Validation Result target.run_id with newline", vrb("S1", (("target", "run_id"), RUN_ID + "\n")), False, ["schema.invalid"]),
            ex("strict_parse_ok", "parse_run_id accepts the fixture", lambda: S.parse_run_id(RUN_ID), True),
            ex("strict_parse_newline", "parse_run_id rejects trailing newline", lambda: S.parse_run_id(RUN_ID + "\n"), False, ["run_id.invalid"]),
            ex("strict_parse_fullwidth", "parse_run_id rejects full-width digits", lambda: S.parse_run_id("２０２６１２０８T000000Z-0a1b2c3d"), False, ["run_id.invalid"]),
        ]
        run_cases(self, "C2-20", "P0", cases)

    def test_C2_21_limits(self):
        deep_ok = b"[" * 30 + b"]" * 30
        deep_bad = b"[" * 40 + b"]" * 40
        pad = b'{"a":1}' + b" " * S.MAX_JSON_BYTES
        _, ctx2 = ctx_mod((("max_files",), 2))
        art2 = I.synthetic(ctx2, with_notes=True)
        _, ctx3 = ctx_mod((("max_bytes_per_file",), 100))
        art3 = I.synthetic(ctx3)
        many = MFO((("files",), [dict(ART["manifest"]["files"][0], path=ROOT_P + "f%02d.json" % i) for i in range(21)]))
        cases = [
            js("depth_30_ok", "30 nested arrays", deep_ok, True),
            js("depth_40_rejected", "40 nested arrays", deep_bad, False, ["json.too_deep"]),
            js("depth_100000_recursion", "100000 nested arrays (parser recursion)", b"[" * 100000, False, ["json.too_deep"]),
            js("oversize_document", "document larger than 1 MiB", pad, False, ["json.too_large"]),
            js("huge_integer_literal", "5000-digit integer literal", b'{"a":' + b"1" * 5000 + b"}", False, ["json.number_invalid"]),
            s2("manifest_400_digit_integer", "Manifest bytes with a 400-digit integer",
               man=re.sub(rb'"bytes": [0-9]+', b'"bytes": ' + b"9" * 400, ART["manifest_bytes"], count=1), codes=["schema.invalid"]),
            s2("manifest_21_files", "Manifest with 21 files (schema maxItems 20)", man=D(many), codes=["schema.invalid"]),
            s2("manifest_bytes_over_cap", "files[0].bytes 1048577", man=D(MFO((("files", 0, "bytes"), 1048577))), codes=["schema.invalid"]),
            s2("manifest_bytes_zero", "files[0].bytes 0", man=D(MFO((("files", 0, "bytes"), 0))), codes=["schema.invalid"]),
            s2("contract_max_files_exceeded", "3 files under a contract with max_files 2", art=art2, ev=art2["evidence_bytes"],
               man=art2["manifest_bytes"], local=art2["local_files"], ctx=ctx2, codes=["manifest.too_many_files"]),
            s2("contract_max_bytes_exceeded", "evidence larger than max_bytes_per_file 100", art=art3, ev=art3["evidence_bytes"],
               man=art3["manifest_bytes"], local=art3["local_files"], ctx=ctx3, codes=["manifest.file_too_large"]),
            contract("contract_max_files_21", "contract max_files 21", D(mut(CONTRACT_OBJ, (("max_files",), 21))), False, ["schema.invalid"]),
            contract("contract_max_bytes_over", "contract max_bytes_per_file 1048577", D(mut(CONTRACT_OBJ, (("max_bytes_per_file",), 1048577))), False, ["schema.invalid"]),
            contract("contract_max_bytes_zero", "contract max_bytes_per_file 0", D(mut(CONTRACT_OBJ, (("max_bytes_per_file",), 0))), False, ["schema.invalid"]),
        ]
        run_cases(self, "C2-21", "P1", cases)

    def test_C2_22_overall_derivation(self):
        req1 = I.required_checks("S1")
        allp = I.catalog_checks("S1")

        def with_res(i, r):
            c = copy.deepcopy(allp)
            c[i]["result"] = r
            return c
        bad_ev = I.check_s1(b"{", CTX)
        v_bad = I.build_validation_result("S1", bad_ev.checks(req1), CTX)
        good_ev = I.check_s2(ART["evidence_bytes"], ART["manifest_bytes"], ART["local_files"], CTX)
        cases = [
            val("derive_all_passed", "all PASSED", lambda: I.derive_overall("S1", allp)[0], "PASSED"),
            val("derive_one_failed", "one FAILED", lambda: I.derive_overall("S1", with_res(0, "FAILED"))[0], "FAILED"),
            val("derive_one_not_verified", "one NOT_VERIFIED", lambda: I.derive_overall("S1", with_res(1, "NOT_VERIFIED"))[0], "NOT_VERIFIED"),
            val("derive_failed_beats_not_verified", "FAILED + NOT_VERIFIED", lambda: I.derive_overall("S1", [dict(c, result=("FAILED" if i == 0 else "NOT_VERIFIED")) for i, c in enumerate(allp)])[0], "FAILED"),
            val("derive_missing_required", "required check absent", lambda: I.derive_overall("S1", allp[1:])[0], "FAILED"),
            val("derive_unknown_result", "unknown result string", lambda: I.derive_overall("S1", with_res(0, "OK"))[0], "FAILED"),
            val("derive_bool_result", "result is boolean true", lambda: I.derive_overall("S1", with_res(0, True))[0], "FAILED"),
            val("derive_empty", "empty checks", lambda: I.derive_overall("S1", [])[0], "FAILED"),
            val("derive_bad_stage", "unknown stage", lambda: I.derive_overall("S0", allp)[0], "FAILED"),
            val("derive_not_a_list", "checks is not a list", lambda: I.derive_overall("S1", "PASSED")[0], "FAILED"),
            val("e2e_bad_evidence_yields_FAILED", "S1 on broken Evidence gives integrity FAILED and a structurally valid record",
                lambda: [v_bad["integrity"], I.validate_validation_result(D(v_bad), CTX).accepted], ["FAILED", True]),
            val("e2e_bad_evidence_unrun_checks_not_verified", "checks after the parse failure are NOT_VERIFIED, not PASSED",
                lambda: sorted({c["result"] for c in v_bad["checks"] if c["id"] != "json.strict"}), ["NOT_VERIFIED"]),
            val("e2e_valid_yields_PASSED", "real S2 on valid artifacts gives PASSED with every required id recorded once",
                lambda: [I.derive_overall("S2", good_ev.checks(I.required_checks("S2")))[0], [c["id"] for c in good_ev.checks(I.required_checks("S2"))] == I.required_checks("S2")], ["PASSED", True]),
        ]
        run_cases(self, "C2-22", "P0", cases)

    def test_C2_23_overall_inconsistency(self):
        cases = [
            vr("claims_passed_with_failed", "claims PASSED, a check FAILED (digest fixed)", vr_with_results("S1", {0: "FAILED"}, fin="digest"), False, ["vr.overall_mismatch"]),
            vr("claims_passed_with_not_verified", "claims PASSED, a check NOT_VERIFIED", vr_with_results("S1", {0: "NOT_VERIFIED"}, fin="digest"), False, ["vr.overall_mismatch"]),
            vr("claims_failed_all_pass", "claims FAILED, all PASSED", vrb("S1", (("integrity",), "FAILED")), False, ["vr.overall_mismatch"]),
            vr("claims_not_verified_all_pass", "claims NOT_VERIFIED, all PASSED", vrb("S1", (("integrity",), "NOT_VERIFIED")), False, ["vr.overall_mismatch"]),
            vr("claims_passed_digest_stale", "check flipped to FAILED, digest and integrity left stale",
               vrb("S1", (("checks", 0, "result"), "FAILED")), False, ["vr.digest_mismatch"]),
            vr("claims_failed_when_not_verified", "claims FAILED while derived NOT_VERIFIED",
               D(mut(json.loads(vr_with_results("S1", {0: "NOT_VERIFIED"})), (("integrity",), "FAILED"))), False, ["vr.overall_mismatch"]),
        ]
        run_cases(self, "C2-23", "P0", cases)

    def test_C2_24_not_verified_handling(self):
        nv = vr_with_results("S1", {2: "NOT_VERIFIED"})
        fl = vr_with_results("S1", {2: "FAILED"})
        cases = [
            vr("nv_record_is_structurally_valid", "consistent NOT_VERIFIED record is a valid record", nv, True),
            pub("nv_not_publishable", "NOT_VERIFIED is not publishable", nv, False, "PUBLICATION_NOT_IMPLEMENTED"),
            pub("failed_distinct_from_nv", "R1: FAILED is refused too (the FAILED / NOT_VERIFIED distinction is now checked through evaluate_result)", fl, False, "PUBLICATION_NOT_IMPLEMENTED"),
            val("nv_and_failed_codes_differ", "R1: NOT_VERIFIED stays distinguishable from FAILED, now via evaluate_result",
                lambda: I.evaluate_result(nv, CTX)["derived_integrity"] != I.evaluate_result(fl, CTX)["derived_integrity"], True),
            val("nv_recorded_for_unreached_checks", "an invalid Evidence leaves later checks NOT_VERIFIED in the report",
                lambda: [r.result for r in I.check_s1(b"{}", CTX).records if r.id == "evidence.semantics"], ["NOT_VERIFIED"]),
        ]
        run_cases(self, "C2-24", "P1", cases)

    # ---------------------------------------------------------------- R10

    def test_R10_01_s1_nullability(self):
        cases = [
            vr("s1_manifest_null_head_null", "S1 with manifest fields and head null", vrb("S1"), True),
            vr("s1_manifest_present", "S1 with a valid manifest hash and size", vrb("S1", manifest=ART["manifest_bytes"]), True),
            vr("s1_sha_only", "S1 sha set, bytes null", vrb("S1", (("target", "manifest_sha256"), SHA(b"m"))), False, ["vr.manifest_fields_inconsistent"]),
            vr("s1_bytes_only", "S1 bytes set, sha null", vrb("S1", (("target", "manifest_bytes"), 10)), False, ["vr.manifest_fields_inconsistent"]),
            vr("s1_head_valid_allowed", "S1 with a valid head sha", vrb("S1", head=HEAD), True),
        ]
        run_cases(self, "R10-01", "P0", cases)

    def test_R10_02_manifest_required_from_s2(self):
        cases = []
        for st in ("S2", "S3", "S4", "S5", "S6", "S7"):
            cases.append(vr("%s_manifest_null" % st.lower(), "%s with null manifest fields" % st,
                            vrb(st, (("target", "manifest_sha256"), None), (("target", "manifest_bytes"), None)), False, ["vr.manifest_required"]))
        cases += [
            vr("s2_sha_only", "S2 bytes null only", vrb("S2", (("target", "manifest_bytes"), None)), False, ["vr.manifest_fields_inconsistent", "vr.manifest_required"]),
            vr("s2_both_set", "S2 with both set", vrb("S2"), True),
        ]
        run_cases(self, "R10-02", "P0", cases)

    def test_R10_03_head_rules(self):
        cases = [
            vr("s2_head_null", "S2 head null", vrb("S2"), True),
            vr("s3_head_null", "S3 head null", vrb("S3"), True),
            vr("s3_head_set", "S3 head set", vrb("S3", head=HEAD), True),
        ]
        for st in ("S4", "S5", "S6", "S7"):
            cases.append(vr("%s_head_null" % st.lower(), "%s with head null" % st, vrb(st, head=None), False, ["vr.head_required"]))
            cases.append(vr("%s_head_set" % st.lower(), "%s with head set" % st, vrb(st), True))
        run_cases(self, "R10-03", "P0", cases)

    def test_R10_04_value_formats(self):
        cases = [
            vr("head_uppercase", "head sha uppercase", vrb("S4", (("target", "head_commit_sha"), HEAD.upper())), False, ["schema.invalid"]),
            vr("head_39_chars", "head sha 39 chars", vrb("S4", (("target", "head_commit_sha"), HEAD[:39])), False, ["schema.invalid"]),
            vr("head_integer", "head sha integer", vrb("S4", (("target", "head_commit_sha"), 1)), False, ["schema.invalid"]),
            vr("manifest_sha_uppercase", "manifest sha256 uppercase", vrb("S2", (("target", "manifest_sha256"), SHA(b"m").upper())), False, ["schema.invalid"]),
            vr("manifest_bytes_zero", "manifest bytes 0", vrb("S2", (("target", "manifest_bytes"), 0)), False, ["schema.invalid"]),
            vr("manifest_bytes_negative", "manifest bytes -1", vrb("S2", (("target", "manifest_bytes"), -1)), False, ["schema.invalid"]),
            vr("manifest_sha_not_string", "manifest sha256 integer", vrb("S2", (("target", "manifest_sha256"), 5)), False, ["schema.invalid"]),
        ]
        run_cases(self, "R10-04", "P0", cases)

    # ---------------------------------------------------------------- R11

    def test_R11_01_optional_paths_bound_to_run(self):
        other = "20261208T000001Z-0a1b2c3d"
        upper = "20261208T000000Z-0A1B2C3D"

        def opt(path, kind="doc"):
            mb, local = mf_with([(path, b"# n\n", kind)])
            return mb, local
        cases = []

        def add(cid, desc, path, accept, codes=(), kind="doc"):
            mb, local = opt(path, kind)
            cases.append(s2(cid, desc, accept=accept, codes=codes, man=mb, local=local))
        add("current_run_ok", "notes under the current run", ROOT_P + "notes-a1.md", True)
        add("name_with_digits_dash", "notes-0-9.md", ROOT_P + "notes-0-9.md", True)
        add("name_40_chars_ok", "40 chars after notes-", ROOT_P + "notes-" + "a" * 40 + ".md", True)
        add("name_41_chars_rejected", "41 chars after notes-", ROOT_P + "notes-" + "a" * 41 + ".md", False, ["manifest.path_not_allowed"])
        add("other_run_id", "valid run_id of a different run", "docs/evidence/runs/%s/notes-a.md" % other, False, ["manifest.outside_publish_root", "manifest.path_not_allowed"])
        add("uppercase_hex_run_id", "uppercase hex in run_id directory", "docs/evidence/runs/%s/notes-a.md" % upper, False, ["manifest.outside_publish_root", "manifest.path_not_allowed"])
        add("run_id_with_suffix", "run_id directory with an extra suffix", ROOT_P[:-1] + "-x/notes-a.md", False, ["manifest.outside_publish_root", "manifest.path_not_allowed"])
        add("uppercase_name", "notes-A.md", ROOT_P + "notes-A.md", False, ["manifest.path_not_allowed"])
        add("wrong_extension", "notes-a.txt", ROOT_P + "notes-a.txt", False, ["manifest.path_not_allowed"])
        add("nested_directory", "notes-a/b.md", ROOT_P + "notes-a/b.md", False, ["manifest.path_not_allowed"])
        add("wrong_prefix", "NOTES-a.md", ROOT_P + "NOTES-a.md", False, ["manifest.path_not_allowed"])
        add("unlisted_name", "extra.json under the run directory", ROOT_P + "extra.json", False, ["manifest.path_not_allowed"])
        add("kind_mismatch", "notes file registered with kind data", ROOT_P + "notes-a.md", False, ["manifest.kind_mismatch"], kind="data")
        run_cases(self, "R11-01", "P0", cases)

    def test_R11_02_contract_regex_lint(self):
        def opt(rx):
            return D(mut(CONTRACT_OBJ, (("optional",), [{"path_regex": rx, "kind": "doc"}])))
        cases = [
            contract("old_style_no_placeholder", "regex fixed to [0-9TZ-]+ without {run_id}", opt("^docs/evidence/runs/[0-9TZ-]+/notes-[a-z0-9-]{1,40}\\.md\\Z"), False, ["contract.optional_not_run_bound"]),
            contract("dollar_instead_of_Z", "ends with $ (allows trailing newline)", opt("^docs/evidence/runs/{run_id}/notes-[a-z0-9-]{1,40}\\.md$"), False, ["contract.regex_unanchored"]),
            contract("no_caret", "no ^ anchor", opt("docs/evidence/runs/{run_id}/notes-[a-z0-9-]{1,40}\\.md\\Z"), False, ["contract.regex_unanchored"]),
            contract("dot_star", "contains .*", opt("^docs/evidence/runs/{run_id}/notes-.*\\.md\\Z"), False, ["contract.regex_unsafe"]),
            contract("alternation", "contains |", opt("^docs/evidence/runs/{run_id}/(a|b)\\.md\\Z"), False, ["contract.regex_unsafe"]),
            contract("unicode_class", "contains \\d", opt("^docs/evidence/runs/{run_id}/notes-\\d+\\.md\\Z"), False, ["contract.regex_unsafe"]),
            contract("placeholder_twice", "two {run_id}", opt("^docs/evidence/runs/{run_id}/{run_id}\\.md\\Z"), False, ["contract.optional_not_run_bound"]),
            contract("broken_regex", "uncompilable character class", opt("^docs/evidence/runs/{run_id}/[\\Z"), False, ["contract.optional_regex_invalid"]),
            contract("outside_publish_root", "regex outside publish_root", opt("^docs/other/{run_id}/n\\.md\\Z"), False, ["contract.optional_outside_root"]),
            contract("valid_variant", "valid run-bound regex", opt("^docs/evidence/runs/{run_id}/notes-[a-z0-9-]{1,40}\\.md\\Z"), True),
            contract("no_optional_ok", "empty optional list", D(mut(CONTRACT_OBJ, (("optional",), []))), True),
        ]
        run_cases(self, "R11-02", "P0", cases)

    def test_R11_03_run_id_expansion(self):
        c = CONTRACT_OBJ
        other = "20261208T000001Z-0a1b2c3d"
        cases = [
            ex("expand_ok", "expand_template with the fixed run_id", lambda: I.expand_template(c["publish_root"], RUN_ID), True),
            ex("expand_regex_metachar", "run_id '..*' is refused before substitution", lambda: I.expand_template(c["publish_root"], "..*"), False, ["run_id.invalid"]),
            ex("expand_newline", "run_id with trailing newline is refused", lambda: I.expand_template(c["publish_root"], RUN_ID + "\n"), False, ["run_id.invalid"]),
            ex("expand_uppercase", "uppercase hex run_id is refused", lambda: I.expand_template(c["publish_root"], RUN_ID.upper()), False, ["run_id.invalid"]),
            ex("expand_two_placeholders", "template with two placeholders is refused", lambda: I.expand_template("a/{run_id}/{run_id}", RUN_ID), False, ["contract.template_invalid"]),
            ex("expand_no_placeholder", "template without a placeholder is refused", lambda: I.expand_template("a/b", RUN_ID), False, ["contract.template_invalid"]),
            ex("match_optional_bad_run", "match_optional refuses an invalid run_id", lambda: I.match_optional(c, "x.*", ROOT_P + "notes-a.md"), False, ["run_id.invalid"]),
            val("match_current_run", "matches a path of the current run", lambda: I.match_optional(c, RUN_ID, ROOT_P + "notes-a.md"), "doc"),
            val("no_match_other_run", "does not match a path of another run", lambda: I.match_optional(c, RUN_ID, "docs/evidence/runs/%s/notes-a.md" % other), None),
            val("no_match_uppercase_run", "does not match an uppercase-hex run directory", lambda: I.match_optional(c, RUN_ID, "docs/evidence/runs/%s/notes-a.md" % RUN_ID.upper()), None),
            val("no_match_trailing_newline", "does not match a path with a trailing newline", lambda: I.match_optional(c, RUN_ID, ROOT_P + "notes-a.md\n"), None),
            val("other_run_matches_its_own", "the same regex fixed to the other run matches that run only", lambda: [I.match_optional(c, other, "docs/evidence/runs/%s/notes-a.md" % other), I.match_optional(c, other, ROOT_P + "notes-a.md")], ["doc", None]),
        ]
        run_cases(self, "R11-03", "P0", cases)

    # ---------------------------------------------------------------- R12

    def test_R12_01_local_sets(self):
        stray = dict(ART["local_files"], **{ROOT_P + "stray.txt": b"x"})
        no_data = {k: v for k, v in ART["local_files"].items() if k != DP}
        no_manifest = {k: v for k, v in ART["local_files"].items() if k != MPATH}
        diff_manifest = dict(ART["local_files"], **{MPATH: ART["manifest_bytes"] + b" "})
        tweaked = dict(ART["local_files"], **{DP: ART["local_files"][DP][:-2] + b"X\n"})
        grown = dict(ART["local_files"], **{DP: ART["local_files"][DP] + b"\n"})
        empty = dict(ART["local_files"], **{DP: b""})
        mb_nodata, local_nodata = mf_with(drop=[DP])
        mb_noev, local_noev = mf_with(drop=[EVP])
        ev_other = EV((("sources", 0, "retrieved_at"), "2026-12-08T00:04:30Z"))
        mb_kind = D(MFO((("files", 1, "kind"), "data")))
        cases = [
            s2("sets_equal_ok", "local files equal the Manifest entries plus MANIFEST.json", accept=True),
            s2("unregistered_local_file", "extra local file not in the Manifest", local=stray, codes=["sets.unregistered_local_file"]),
            s2("missing_local_file", "Manifest entry without a local file", local=no_data, codes=["sets.missing_local_file"]),
            s2("manifest_absent_locally", "no MANIFEST.json in the local view", local=no_manifest, codes=["manifest.not_present"]),
            s2("manifest_differs_locally", "local MANIFEST.json bytes differ from the checked bytes", local=diff_manifest, codes=["manifest.not_present"]),
            s2("hash_mismatch", "local data.json changed, same size", local=tweaked, codes=["files.hash_mismatch"]),
            s2("size_and_hash_mismatch", "local data.json grown by one byte", local=grown, codes=["files.hash_mismatch", "files.size_mismatch"]),
            s2("empty_local_file", "local data.json is empty", local=empty, codes=["files.empty", "files.hash_mismatch"]),
            s2("evidence_unbound", "checked Evidence differs from the registered one", ev=ev_other, codes=["files.evidence_unbound"]),
            s2("kind_mismatch_evidence_as_data", "evidence entry registered with kind data", man=mb_kind, codes=["manifest.kind_mismatch"]),
            s2("contract_hash_mismatch", "Manifest contract_sha256 differs from the Base contract", man=D(MFO((("contract_sha256",), SHA(b"other")))), codes=["manifest.contract_mismatch"]),
            s2("base_sha_mismatch", "Manifest base_commit_sha differs", man=D(MFO((("base_commit_sha",), "c" * 40))), codes=["base_commit.mismatch"]),
            s2("required_missing_both_sides", "data.json removed from Manifest and local view", man=mb_nodata, local=local_nodata, codes=["contract.required_missing"]),
            s2("evidence_removed_both_sides", "evidence.json removed from Manifest and local view", man=mb_noev, local=local_noev, codes=["contract.required_missing", "files.evidence_unbound"]),
        ]
        for nm, p in (("upper_same_dir", ROOT_P + "MANIFEST.json"), ("lower_same_dir", ROOT_P + "manifest.json"),
                      ("upper_ext", ROOT_P + "MANIFEST.JSON"), ("nested", ROOT_P + "sub/MANIFEST.json")):
            mb, local = mf_with([(p, b"x\n", "doc")])
            cases.append(s2("self_reference_" + nm, "Manifest lists %s" % p, man=mb, local=local, codes=["manifest.self_reference"]))
        bad_paths = [("traversal", ROOT_P + "../x.md"), ("absolute", "/etc/x.md"), ("backslash", ROOT_P + "a\\b.md"), ("nul", ROOT_P + "a\x00b.md"),
                     ("dot_git", ROOT_P + ".git/x.md"), ("space", ROOT_P + "a b.md"), ("dot_component", ROOT_P + "./x.md"), ("double_slash", ROOT_P + "a//b.md")]
        for nm, p in bad_paths:
            mb, local = mf_with([(p, b"x\n", "doc")])
            cases.append(s2("path_invalid_" + nm, "Manifest path %r" % p, man=mb, local=local, codes=["manifest.path_invalid"]))
        mb, local = mf_with([(ROOT_P + "Data.json", b"y\n", "data")])
        cases.append(s2("duplicate_casefold", "Data.json next to data.json", man=mb, local=local, codes=["manifest.duplicate_path"]))
        dm = MFO()
        dm["files"].append(copy.deepcopy(dm["files"][0]))
        dm["files"].sort(key=lambda f: f["path"])
        cases.append(s2("duplicate_exact", "the same entry listed twice", man=D(dm), codes=["manifest.duplicate_path"]))
        um = MFO()
        um["files"] = list(reversed(um["files"]))
        cases.append(s2("not_sorted", "files not in ascending path order", man=D(um), codes=["manifest.not_sorted"]))
        for nm, p in (("scripts", "scripts/x.py"), ("contracts", "docs/contracts/x.json"), ("github", ".github/x.yml")):
            mb, local = mf_with([(p, b"x\n", "doc")])
            cases.append(s2("protected_" + nm, "Manifest registers protected path %s" % p, man=mb, local=local, codes=["manifest.protected_path" if nm != "scripts" else "manifest.protected_path", "manifest.outside_publish_root"]))
        run_cases(self, "R12-01", "P0", cases)

    def test_R12_02_no_github_checks_at_s2(self):
        rep = I.check_s2(ART["evidence_bytes"], ART["manifest_bytes"], ART["local_files"], CTX)
        ids = [c["id"] for c in rep.checks(I.required_checks("S2"))]
        gh = ("github.", "main.", "payload.", "merge.", "review.", "verifier.", "anchor.")
        cases = [
            val("s2_records_exactly_the_required_ids", "S2 report ids equal required_checks('S2') in order", lambda: ids == I.required_checks("S2"), True),
            val("s2_has_no_github_ids", "no GitHub-side check id appears in an S2 report", lambda: [i for i in ids if i.startswith(gh) or "changeset" in i], []),
            val("s4_ids_are_github_side", "GitHub-side ids belong to S3 or later only", lambda: [i for i in I.required_checks("S2") if i in sum((I.STAGE_ADDS[s] for s in ("S3", "S4", "S5", "S6", "S7")), [])], []),
            val("s2_needs_no_changeset_input", "check_s2 takes no changed-path input (valid without any GitHub data)", lambda: list(I.check_s2.__code__.co_varnames[:I.check_s2.__code__.co_argcount]), ["evidence_bytes", "manifest_bytes", "local_files", "ctx"]),
            val("s2_catalogue_cumulative", "required_checks('S3') extends S2 without removing ids", lambda: I.required_checks("S2") == I.required_checks("S3")[:len(I.required_checks("S2"))], True),
        ]
        run_cases(self, "R12-02", "P0", cases)

    def test_R12_03_requirements_come_from_contract(self):
        mb_only_ev, local_only_ev = mf_with(drop=[DP])
        # a manifest that is internally consistent but dropped a required entry, checked under the Base contract
        cases = [
            s2("drop_required_consistent_manifest", "internally consistent Manifest without data.json", man=mb_only_ev, local=local_only_ev, codes=["contract.required_missing"]),
            val("contract_required_ignores_manifest", "required set is derived from the contract, not the Manifest",
                lambda: sorted(I.expand_template(r["path"], RUN_ID) for r in CTX["contract"]["required"]), sorted([EVP, DP])),
            s2("manifest_cannot_add_required_flag", "Manifest cannot mark extra files as required", man=D(MFO((("files", 0, "required"), True))), codes=["schema.invalid"]),
        ]
        run_cases(self, "R12-03", "P0", cases)

    # ---------------------------------------------------------------- R13

    def _base_checks(self, stage="S1"):
        return copy.deepcopy(I.catalog_checks(stage))

    def _vr_from_checks(self, stage, checks, fin="all"):
        v = VRD(stage)
        v["checks"] = checks
        if fin == "all":
            I.finalize_vr(v)
        elif fin == "digest":
            v["checks_digest"] = I.compute_checks_digest(checks)
        return D(v)

    def test_R13_01_missing_check_id(self):
        cases = []
        for i, cid in enumerate(I.required_checks("S1")):
            ch = [c for c in self._base_checks() if c["id"] != cid]
            cases.append(vr("missing_" + cid, "S1 record without %s (digest and integrity recomputed)" % cid, self._vr_from_checks("S1", ch), False, ["vr.check_missing"]))
        ch = [c for c in self._base_checks("S2") if c["id"] != "sets.local_equal"]
        cases.append(vr("s2_missing_sets_local_equal", "S2 record without sets.local_equal", self._vr_from_checks("S2", ch), False, ["vr.check_missing"]))
        run_cases(self, "R13-01", "P0", cases)

    def test_R13_02_duplicate_check_id(self):
        ch = self._base_checks()
        ch2 = ch + [copy.deepcopy(ch[0])]
        ch3 = self._base_checks()
        ch3[1] = dict(ch3[1], id=ch3[0]["id"])
        cases = [
            vr("duplicate_appended", "first check repeated at the end", self._vr_from_checks("S1", ch2), False, ["vr.check_duplicate"]),
            vr("duplicate_replacing", "second check renamed to the first check id (also leaves one missing)", self._vr_from_checks("S1", ch3), False, ["vr.check_duplicate", "vr.check_missing"]),
            vr("duplicate_with_conflicting_results", "same id PASSED and FAILED", self._vr_from_checks("S1", ch + [dict(ch[0], result="FAILED")]), False, ["vr.check_duplicate"]),
        ]
        run_cases(self, "R13-02", "P0", cases)

    def test_R13_03_unknown_check_id(self):
        ch = self._base_checks()
        cases = [
            vr("unknown_bogus", "extra check 'bogus.check'", self._vr_from_checks("S1", ch + [{"id": "bogus.check", "result": "PASSED", "detail": ""}]), False, ["vr.check_unknown"]),
            vr("later_stage_id_in_s1", "S1 record containing github.ancestry", self._vr_from_checks("S1", ch + [{"id": "github.ancestry", "result": "PASSED", "detail": ""}]), False, ["vr.check_unknown"]),
            vr("renamed_check", "a required id renamed", self._vr_from_checks("S1", [dict(ch[0], id="json.strict2")] + ch[1:]), False, ["vr.check_unknown", "vr.check_missing"]),
            vr("s2_ids_in_s1_record", "S2 check ids inside an S1 record", self._vr_from_checks("S1", I.catalog_checks("S2")), False, ["vr.check_unknown"]),
            vr("empty_id", "empty check id", self._vr_from_checks("S1", ch + [{"id": "", "result": "PASSED", "detail": ""}]), False, ["schema.invalid"]),
        ]
        run_cases(self, "R13-03", "P0", cases)

    def test_R13_04_invalid_result_value(self):
        def with_result(v):
            ch = self._base_checks()
            ch[0]["result"] = v
            return self._vr_from_checks("S1", ch, fin="digest")
        cases = [vr("result_%s" % nm, "result %r" % (v,), with_result(v), False, ["vr.result_invalid"])
                 for nm, v in (("OK", "OK"), ("lowercase_passed", "passed"), ("true", True), ("null", None), ("one", 1), ("empty", ""), ("padded", "PASSED "), ("skipped", "SKIPPED"))]
        run_cases(self, "R13-04", "P0", cases)

    def test_R13_05_digest(self):
        v = json.loads(vrb("S1"))
        swapped = copy.deepcopy(v)
        swapped["checks"][0], swapped["checks"][1] = swapped["checks"][1], swapped["checks"][0]
        cases = [
            vr("digest_zeroed", "checks_digest all zeros", vrb("S1", (("checks_digest",), "0" * 64)), False, ["vr.digest_mismatch"]),
            vr("digest_of_other_data", "checks_digest of different bytes", vrb("S1", (("checks_digest",), SHA(b"x"))), False, ["vr.digest_mismatch"]),
            vr("detail_changed_after_digest", "check detail edited, digest not recomputed", vrb("S1", (("checks", 0, "detail"), "edited")), False, ["vr.digest_mismatch"]),
            vr("order_changed_after_digest", "checks reordered, digest not recomputed", D(swapped), False, ["vr.digest_mismatch"]),
            vr("digest_uppercase", "checks_digest uppercase", vrb("S1", (("checks_digest",), v["checks_digest"].upper())), False, ["schema.invalid"]),
            val("digest_is_stable", "compute_checks_digest is deterministic", lambda: I.compute_checks_digest(v["checks"]) == v["checks_digest"], True),
        ]
        run_cases(self, "R13-05", "P0", cases)

    def test_R13_06_overall_rederivation(self):
        cases = [
            vr("claim_passed_missing_checks_digest_fixed", "claims PASSED with a missing check, digest recomputed",
               self._vr_from_checks("S1", self._base_checks()[1:], fin="digest") if False else D(mut(json.loads(self._vr_from_checks("S1", self._base_checks()[1:])), (("integrity",), "PASSED"))), False, ["vr.check_missing", "vr.overall_mismatch"]),
            vr("claim_passed_with_duplicate", "claims PASSED with a duplicate id, digest recomputed",
               D(mut(json.loads(self._vr_from_checks("S1", self._base_checks() + [self._base_checks()[0]])), (("integrity",), "PASSED"))), False, ["vr.check_duplicate", "vr.overall_mismatch"]),
            vr("claim_passed_with_unknown", "claims PASSED with an unknown id, digest recomputed",
               D(mut(json.loads(self._vr_from_checks("S1", self._base_checks() + [{"id": "zzz", "result": "PASSED", "detail": ""}])), (("integrity",), "PASSED"))), False, ["vr.check_unknown", "vr.overall_mismatch"]),
            vr("consistent_failed_is_valid", "FAILED derived and claimed: a valid record", vr_with_results("S1", {3: "FAILED"}), True),
            vr("consistent_not_verified_is_valid", "NOT_VERIFIED derived and claimed: a valid record", vr_with_results("S1", {3: "NOT_VERIFIED"}), True),
            val("derivation_never_reads_claim", "derive_overall output is unchanged by a claimed integrity value",
                lambda: I.derive_overall("S1", json.loads(vrb("S1", (("integrity",), "FAILED")))["checks"])[0], "PASSED"),
        ]
        run_cases(self, "R13-06", "P0", cases)

    def test_R13_07_exact_id_set(self):
        cases = []
        for st in I.STAGES:
            ids = I.required_checks(st)
            cases.append(val("ids_unique_%s" % st, "required ids of %s are unique" % st, lambda ids=ids: len(ids) == len(set(ids)), True))
        cases += [
            val("stage_sizes", "required id counts per stage are cumulative", lambda: [len(I.required_checks(s)) for s in I.STAGES], [7, 24, 26, 32, 34, 36, 39]),
            vr("catalogue_each_stage_valid_S3", "S3 catalogue with all PASSED is a valid record", vrb("S3"), True),
        ]
        run_cases(self, "R13-07", "P0", cases)

    # ---------------------------------------------------------------- extra structural cases

    def test_X01_contract_validation(self):
        def c(*ops):
            return D(mut(CONTRACT_OBJ, *ops))
        r0 = CONTRACT_OBJ["required"]
        cases = [
            contract("control_files_enabled", "control_files_enabled non-empty (disabled in Phase 1)", c((("control_files_enabled",), ["ANCHOR.json"])), False, ["schema.invalid"]),
            contract("no_evidence_required", "no required entry of kind evidence", c((("required", 0, "kind"), "data")), False, ["contract.evidence_count"]),
            contract("two_evidence_required", "two required entries of kind evidence", c((("required", 1, "kind"), "evidence")), False, ["contract.evidence_count"]),
            contract("duplicate_required_path", "required paths equal after casefold", c((("required", 1, "path"), r0[0]["path"].replace("evidence.json", "EVIDENCE.JSON"))), False, ["contract.duplicate_path"]),
            contract("required_without_placeholder", "required path without {run_id}", c((("required", 1, "path"), "docs/evidence/runs/fixed/data.json")), False, ["contract.path_invalid"]),
            contract("required_outside_root", "required path outside publish_root", c((("required", 1, "path"), "docs/other/{run_id}/data.json")), False, ["contract.path_invalid"]),
            contract("required_traversal", "required path with ..", c((("required", 1, "path"), "docs/evidence/runs/{run_id}/../x.json")), False, ["contract.path_invalid"]),
            contract("protected_overlaps_root", "protected path covering publish_root", c((("protected_paths",), ["docs/evidence/"])), False, ["contract.protected_overlap"]),
            contract("protected_no_slash", "protected path without trailing slash", c((("protected_paths",), ["scripts"])), False, ["contract.path_invalid"]),
            contract("manifest_outside_root", "manifest_path outside publish_root", c((("manifest_path",), "docs/other/{run_id}/MANIFEST.json")), False, ["contract.path_invalid"]),
            contract("manifest_listed_as_required", "manifest_path also listed as required", c((("required", 1, "path"), CONTRACT_OBJ["manifest_path"])), False, ["contract.path_invalid"]),
            contract("publish_root_no_placeholder", "publish_root without {run_id}", c((("publish_root",), "docs/evidence/runs/fixed/")), False, ["contract.path_invalid"]),
            contract("required_exceeds_max_files", "2 required entries with max_files 1", c((("max_files",), 1)), False, ["contract.limits_inconsistent"]),
            contract("evidence_kinds_empty", "evidence_kinds empty", c((("evidence_kinds",), [])), False, ["schema.invalid"]),
            contract("evidence_kind_unknown", "evidence_kinds with an unknown value", c((("evidence_kinds",), ["other"])), False, ["schema.invalid"]),
            contract("schema_label_bad", "required.schema label malformed", c((("required", 0, "schema"), "Bad Label")), False, ["schema.invalid"]),
        ]
        run_cases(self, "X-01", "P1", cases)

    def test_X02_anchor_structure(self):
        a = I.build_anchor(CTX, ART)
        cases = [
            anchor("trusted_head_null", "TRUSTED anchor with head null", mut(I.build_anchor(CTX, ART, "TRUSTED", HEAD, "github_actions"), (("head_commit_sha",), None)), False, ["anchor.head_required"]),
            anchor("trusted_no_verifier_sha", "TRUSTED anchor without verifier commit", mut(I.build_anchor(CTX, ART, "TRUSTED", HEAD, "github_actions"), (("verifier_code_commit_sha",), None)), False, ["anchor.verifier_not_pinned"]),
            anchor("trusted_verifier_not_base", "TRUSTED anchor with verifier commit other than Base", mut(I.build_anchor(CTX, ART, "TRUSTED", HEAD, "github_actions"), (("verifier_code_commit_sha",), "c" * 40)), False, ["anchor.verifier_not_pinned"]),
            anchor("trusted_agent_issuer", "TRUSTED anchor issued by agent_process", I.build_anchor(CTX, ART, "TRUSTED", HEAD, "agent_process"), False, ["anchor.issuer_not_independent"]),
            anchor("trusted_human_ok", "TRUSTED structure by human_out_of_band (structure only)", I.build_anchor(CTX, ART, "TRUSTED", HEAD, "human_out_of_band"), True),
            anchor("anchor_other_run", "anchor with another valid run_id", mut(a, (("run_id",), "20261208T000001Z-0a1b2c3d")), False, ["run_id.mismatch"]),
            anchor("anchor_other_base", "anchor with another base sha", mut(a, (("base_commit_sha",), "c" * 40)), False, ["base_commit.mismatch"]),
            anchor("anchor_type_unknown", "anchor_type 'SIGNED'", mut(a, (("anchor_type",), "SIGNED")), False, ["schema.invalid"]),
            anchor("anchor_issuer_unknown", "issuer.kind 'robot'", mut(a, (("issuer", "kind"), "robot")), False, ["schema.invalid"]),
            anchor("anchor_head_bad", "head sha uppercase", mut(a, (("head_commit_sha",), HEAD.upper())), False, ["schema.invalid"]),
            val("anchor_validation_is_not_authenticity", "a structurally valid TRUSTED anchor does not make the verifier output TRUSTED_ANCHORED",
                lambda: json.loads(vrb("S6"))["authenticity"], "NOT_PROVEN"),
        ]
        run_cases(self, "X-02", "P1", cases)

    def test_X03_vr_binding_and_authenticity(self):
        cases = [
            vr("authenticity_trusted_claimed", "TRUSTED_ANCHORED cannot be accepted in C-2", vrb("S6", (("authenticity",), "TRUSTED_ANCHORED")), False, ["vr.authenticity_unverifiable"]),
            vr("other_run", "target.run_id of another run", vrb("S1", (("target", "run_id"), "20261208T000001Z-0a1b2c3d")), False, ["run_id.mismatch"]),
            vr("other_base", "target.base_commit_sha differs", vrb("S1", (("target", "base_commit_sha"), "c" * 40)), False, ["base_commit.mismatch", "vr.contract_not_base_pinned", "vr.code_not_base_pinned"]),
            vr("contract_commit_not_base", "contract.commit_sha differs from Base", vrb("S1", (("contract", "commit_sha"), "c" * 40)), False, ["vr.contract_not_base_pinned"]),
            vr("code_commit_not_base", "verifier.code_commit_sha differs from Base (code from the PR head)", vrb("S1", (("verifier", "code_commit_sha"), HEAD)), False, ["vr.code_not_base_pinned"]),
            vr("contract_hash_differs", "contract.sha256 differs from the Base contract", vrb("S1", (("contract", "sha256"), SHA(b"other"))), False, ["vr.contract_mismatch"]),
            vr("times_reversed", "finished before started", vrb("S1", (("started_at_utc",), "2026-12-08T00:06:05Z"), (("finished_at_utc",), "2026-12-08T00:06:00Z")), False, ["vr.time_order"]),
            vr("started_before_run", "started before the run_id timestamp", vrb("S1", (("started_at_utc",), "2026-12-07T00:00:00Z"), (("finished_at_utc",), "2026-12-07T00:00:01Z")), False, ["datetime.before_run"]),
            vr("finished_in_future", "finished beyond now+300s", vrb("S1", (("finished_at_utc",), "2026-12-08T01:00:00Z")), False, ["datetime.future"]),
            vr("executor_github_actions_ok", "executor github_actions is a valid value (no trust implied)", vrb("S1", (("verifier", "executor"), "github_actions")), True),
        ]
        run_cases(self, "X-03", "P0", cases)

    # ---------------------------------------------------------------- baseline observations (04D code, unmodified)

    def test_OBS_baseline_schema_lite(self):
        base = schema_lite.Validator
        cases = [
            val("OBS-01a_const_accepts_bool_for_int", "baseline Validator accepts true for const 1", lambda: base({"const": 1}).validate(True) == [], True),
            val("OBS-01b_enum_accepts_bool_for_int", "baseline Validator accepts true for enum [0,1]", lambda: base({"enum": [0, 1]}).validate(True) == [], True),
            val("OBS-01c_enum_accepts_float_for_int", "baseline Validator accepts 1.0 for enum [1]", lambda: base({"enum": [1]}).validate(1.0) == [], True),
            val("OBS-01d_strict_rejects_all_three", "StrictValidator rejects the same three inputs",
                lambda: [bool(S.validate_with_schema(True, {"const": 1})), bool(S.validate_with_schema(True, {"enum": [0, 1]})), bool(S.validate_with_schema(1.0, {"enum": [1]}))], [True, True, True]),
        ]
        run_cases(self, "OBS-01", "P2", cases)

    def test_OBS_02_pattern_dollar(self):
        cases = [
            val("OBS-02a_dollar_accepts_trailing_newline", "baseline: pattern ^abc$ accepts 'abc\\n'", lambda: schema_lite.Validator({"type": "string", "pattern": "^abc$"}).validate("abc\n") == [], True),
            val("OBS-02b_backslash_Z_rejects", "pattern ^abc\\Z rejects 'abc\\n'", lambda: schema_lite.Validator({"type": "string", "pattern": "^abc\\Z"}).validate("abc\n") != [], True),
        ]
        run_cases(self, "OBS-02", "P2", cases)

    def test_OBS_03_run_id_re(self):
        rx = S.C.RUN_ID_RE
        cases = [
            val("OBS-03a_trailing_newline_matches", "adp_common.RUN_ID_RE matches a run_id with trailing newline", lambda: rx.match(RUN_ID + "\n") is not None, True),
            val("OBS-03b_fullwidth_digits_match", "adp_common.RUN_ID_RE matches full-width digits", lambda: rx.match("２０２６１２０８T000000Z-0a1b2c3d") is not None, True),
            val("OBS-03c_strict_parse_rejects_both", "strict.parse_run_id rejects both",
                lambda: [act_ex(lambda: S.parse_run_id(RUN_ID + "\n"))["accepted"], act_ex(lambda: S.parse_run_id("２０２６１２０８T000000Z-0a1b2c3d"))["accepted"]], [False, False]),
        ]
        run_cases(self, "OBS-03", "P2", cases)

    def test_OBS_04_unsupported_keywords_not_fatal(self):
        v1 = schema_lite.Validator({"oneOf": [{"type": "string"}]})
        e1 = v1.validate(5)
        v2 = schema_lite.Validator({"if": {"const": 1}, "then": {"oneOf": []}})
        e2 = v2.validate(2)
        cases = [
            val("OBS-04a_unsupported_recorded_not_failing", "baseline: oneOf is recorded in .unsupported and validation returns no error", lambda: [e1, sorted(v1.unsupported)], [[], ["oneOf"]]),
            val("OBS-04b_unevaluated_branch_not_recorded", "baseline: keyword inside a branch that is not evaluated is not recorded at all", lambda: [e2, sorted(v2.unsupported)], [[], []]),
        ]
        run_cases(self, "OBS-04", "P2", cases)

    def test_OBS_05_additional_properties_schema(self):
        cases = [
            val("OBS-05a_schema_valued_additional_not_enforced", "baseline: additionalProperties {type: string} does not reject {a: 1}",
                lambda: schema_lite.Validator({"type": "object", "properties": {}, "additionalProperties": {"type": "string"}}).validate({"a": 1}) == [], True),
        ]
        run_cases(self, "OBS-05", "P2", cases)

    def test_OBS_06_strptime_leniency(self):
        def lenient():
            datetime.strptime("2026-1-1T0:0:0Z", "%Y-%m-%dT%H:%M:%SZ")
            return True
        cases = [
            val("OBS-06a_strptime_accepts_short_fields", "datetime.strptime accepts '2026-1-1T0:0:0Z' for the full format", lenient, True),
            val("OBS-06b_strict_rejects_it", "strict.parse_utc rejects it", lambda: act_ex(lambda: S.parse_utc("2026-1-1T0:0:0Z"))["accepted"], False),
            val("OBS-06c_strptime_rejects_second_60", "datetime.strptime rejects second 60 (so the strict path is not stricter here)",
                lambda: _strptime_ok("2026-12-08T23:59:60Z"), False),
        ]
        run_cases(self, "OBS-06", "P2", cases)


R1 = "poc-07c-2-r1"
PNI = "PUBLICATION_NOT_IMPLEMENTED"


def osch(**props):
    return {"type": "object", "additionalProperties": False, "properties": props}


def v_cat(st, results="PASSED", **kw):
    """Structurally valid record built from the synthetic catalogue: nothing was executed to produce it."""
    return D(I.build_validation_result(
        st, I.catalog_checks(st, results), CTX, manifest_bytes=(None if st == "S1" else ART["manifest_bytes"]),
        head_commit_sha=(HEAD if st in ("S4", "S5", "S6", "S7") else None), **kw))


def pub_refused(cid, desc, data):
    return pub(cid, desc, data, False, PNI)


def pad(b, size):
    return b + b" " * (size - len(b))


def big_blobs(n, size):
    blobs = {EVP: pad(ART["evidence_bytes"], size), DP: pad(ART["local_files"][DP], size)}
    for i in range(n - 2):
        blobs[ROOT_P + "notes-%02d.md" % (i + 1)] = b"n" * size
    return blobs


def manifest_for(blobs):
    m = {"schema_version": "adp-manifest/v1", "run_id": RUN_ID, "base_commit_sha": BASE,
         "generated_at_utc": "2026-12-08T00:05:30Z", "contract_sha256": CTX["contract_sha256"],
         "files": [{"path": p, "sha256": SHA(b), "bytes": len(b),
                    "kind": ("evidence" if p == EVP else "data" if p == DP else "doc")} for p, b in sorted(blobs.items())]}
    mb = D(m)
    local = dict(blobs)
    local[MPATH] = mb
    return mb, local


def ctx_lim(**lim):
    return I.make_ctx(CONTRACT_BYTES, RUN_ID, BASE, NOW, limits=lim)


def opt_contract(rx):
    return D(mut(CONTRACT_OBJ, (("optional",), [{"path_regex": rx, "kind": "doc"}])))


class R1Additions(unittest.TestCase):
    """POC-07C-2-R1 additions. Separate suite: the 510 original cases are kept in class C2."""

    def test_R18_01_publication_always_refused(self):
        real1 = I.check_s1(ART["evidence_bytes"], CTX)
        real2 = I.check_s2(ART["evidence_bytes"], ART["manifest_bytes"], ART["local_files"], CTX)
        cases = [pub_refused("catalogue_%s" % st, "catalogue record for %s, no check executed" % st, v_cat(st)) for st in I.STAGES]
        for st in ("S2", "S7"):
            h = HEAD if st == "S7" else None
            cases.append(pub_refused("foreign_manifest_%s" % st, "%s record whose manifest hash/size are not those of the real Manifest" % st,
                                     D(I.build_validation_result(st, I.catalog_checks(st), CTX, manifest_bytes=b"some other manifest\n", head_commit_sha=h))))
        cases += [
            pub_refused("self_declared_github_actions", "S7 record declaring executor github_actions", v_cat("S7", executor="github_actions")),
            pub_refused("real_s1_report", "record built from a real S1 execution", D(I.build_validation_result("S1", real1.checks(I.required_checks("S1")), CTX))),
            pub_refused("real_s2_report", "record built from a real S2 execution", D(I.build_validation_result("S2", real2.checks(I.required_checks("S2")), CTX, manifest_bytes=ART["manifest_bytes"]))),
            pub_refused("all_failed", "S1 record with every check FAILED", v_cat("S1", "FAILED")),
            pub_refused("all_not_verified", "S1 record with every check NOT_VERIFIED", v_cat("S1", "NOT_VERIFIED")),
            pub_refused("garbage", "non-JSON bytes", b"not json"),
            val("matrix_never_allowed", "3 results x 7 stages: allowed is False for all 21 records",
                lambda: [I.publication_decision(v_cat(st, rs), CTX)[0] for st in I.STAGES for rs in I.RESULTS], [False] * 21),
            val("non_bytes_inputs_refused", "None, int, str, list, bytearray all give (False, PNI) without raising",
                lambda: [list(I.publication_decision(x, CTX)[:2]) for x in (None, 5, "text", [], bytearray(b"{}"))], [[False, PNI]] * 5),
            val("text_prefix", "the explanation text starts with PUBLICATION_NOT_IMPLEMENTED:",
                lambda: I.publication_decision(v_cat("S7"), CTX)[2].startswith("PUBLICATION_NOT_IMPLEMENTED:"), True),
            val("return_shape_is_3_tuple", "return contract (allowed, code, text) is kept",
                lambda: [type(x).__name__ for x in I.publication_decision(v_cat("S1"), CTX)], ["bool", "str", "str"]),
        ]
        run_cases(self, "R18-01", "P0", cases, R1)

    def test_R18_02_structure_vs_execution_vs_decision(self):
        def pick(d):
            return [d["structure_valid"], d["check_bodies_implemented"], d["execution_proven"], d["derived_integrity"]]
        real1 = I.check_s1(ART["evidence_bytes"], CTX)
        v1 = D(I.build_validation_result("S1", real1.checks(I.required_checks("S1")), CTX))
        forged = vrb("S1", (("checks",), [{"id": "json.strict", "result": "PASSED", "detail": ""}]), (("integrity",), "PASSED"), fin="digest")
        cases = [
            val("catalogue_S3", "S3 catalogue: structure valid, check bodies NOT implemented, execution not proven", lambda: pick(I.evaluate_result(v_cat("S3"), CTX)), [True, False, False, "PASSED"]),
            val("catalogue_S7", "S7 catalogue: same", lambda: pick(I.evaluate_result(v_cat("S7"), CTX)), [True, False, False, "PASSED"]),
            val("real_S1", "S1 from a real run: bodies exist, but the record alone still proves nothing", lambda: pick(I.evaluate_result(v1, CTX)), [True, True, False, "PASSED"]),
            val("failed_vs_not_verified", "derived integrity distinguishes FAILED from NOT_VERIFIED",
                lambda: [I.evaluate_result(vr_with_results("S1", {2: r}), CTX)["derived_integrity"] for r in ("FAILED", "NOT_VERIFIED")], ["FAILED", "NOT_VERIFIED"]),
            val("garbage_not_structurally_valid", "non-JSON: structure invalid, nothing derived", lambda: pick(I.evaluate_result(b"nope", CTX)), [False, None, False, None]),
            val("forged_record_codes", "forged record lacking required checks: structure invalid with vr.check_missing",
                lambda: [I.evaluate_result(forged, CTX)["structure_valid"], "vr.check_missing" in I.evaluate_result(forged, CTX)["structure_codes"]], [False, True]),
            val("evaluate_never_raises", "evaluate_result returns structure_valid False for None/int/list/bytearray",
                lambda: [I.evaluate_result(x, CTX)["structure_valid"] for x in (None, 5, [], bytearray(b"x"))], [False] * 4),
            val("implemented_stage_table", "only S1 and S2 have check bodies", lambda: sorted(s for s, v in I.STAGE_CHECKS_IMPLEMENTED.items() if v), ["S1", "S2"]),
            val("table_covers_all_stages", "STAGE_CHECKS_IMPLEMENTED has exactly the seven stages", lambda: sorted(I.STAGE_CHECKS_IMPLEMENTED), list(I.STAGES)),
            val("checks_executed_only_for_s1_s2", "no check function exists for S3..S7 in the module",
                lambda: sorted(n for n in dir(I) if n.startswith("check_")), ["check_s1", "check_s2"]),
            val("decision_ignores_evaluation", "decision is identical for a PASSED and a FAILED record except in the diagnostic text",
                lambda: [I.publication_decision(v_cat("S1"), CTX)[:2] == I.publication_decision(v_cat("S1", "FAILED"), CTX)[:2]], [True]),
        ]
        run_cases(self, "R18-02", "P0", cases, R1)

    def test_R19_01_lint_positions(self):
        rej = {
            "allOf_element": osch(a={"allOf": [{"oneOf": []}]}),
            "anyOf_element": osch(a={"anyOf": [{"not": {}}]}),
            "items_dict": osch(a={"type": "array", "items": {"uniqueItems": True}}),
            "if_branch": {"type": "object", "additionalProperties": False, "if": {"oneOf": [{}]}, "then": {"type": "object", "additionalProperties": False}},
            "else_branch": {"type": "object", "additionalProperties": False, "if": {"const": 1}, "else": {"not": {}}},
            "then_branch": {"type": "object", "additionalProperties": False, "if": {"const": 1}, "then": {"propertyNames": {}}},
            "nested_items_allOf_if_else": osch(a={"type": "array", "items": {"allOf": [{"if": {"const": 1}, "else": {"oneOf": []}}]}}),
            "via_ref_definition": {"type": "object", "additionalProperties": False, "properties": {"a": {"$ref": "#/definitions/d"}},
                                   "definitions": {"d": {"anyOf": [{"minProperties": 1}]}}},
            "inside_additionalProperties_dict": {"type": "object", "properties": {}, "additionalProperties": {"oneOf": []}},
            "deep_property_chain": osch(a=osch(b=osch(c={"type": "array", "items": osch(d={"exclusiveMaximum": 3})}))),
            "allOf_inside_anyOf": osch(a={"anyOf": [{"allOf": [{"multipleOf": 2}]}]}),
        }
        ok = {
            "allOf_supported": osch(a={"allOf": [{"type": "string"}]}),
            "anyOf_supported": osch(a={"anyOf": [{"type": "string"}, {"type": "null"}]}),
            "items_supported": osch(a={"type": "array", "items": {"type": "string", "maxLength": 3}}),
            "if_then_else_supported": {"type": "object", "additionalProperties": False, "if": {"const": 1}, "then": {"type": "object", "additionalProperties": False}, "else": {"type": "object", "additionalProperties": False}},
        }
        cases = [lint("reject_" + k, "unsupported keyword at position %s" % k, v, False) for k, v in rej.items()]
        cases += [lint("accept_" + k, "supported keywords at position %s" % k, v, True) for k, v in ok.items()]
        cases += [
            sch("fail_closed_when_branch_not_taken", "else holds an unsupported keyword, instance takes the then path; still refused",
                {"type": "object", "additionalProperties": False, "if": {"type": "object"}, "else": {"oneOf": []}}, {}, False, ["schema.lint"]),
            sch("fail_closed_array_element", "unsupported keyword in items; instance is an empty array; still refused",
                osch(a={"type": "array", "items": {"uniqueItems": True}}), {"a": []}, False, ["schema.lint"]),
        ]
        run_cases(self, "R19-01", "P0", cases, R1)

    def test_R19_02_keyword_value_types_and_exceptions(self):
        bad = {
            "minLength_string": osch(a={"type": "string", "minLength": "3"}),
            "maxLength_negative": osch(a={"type": "string", "maxLength": -1}),
            "minItems_float": osch(a={"type": "array", "minItems": 1.5}),
            "maxItems_bool": osch(a={"type": "array", "maxItems": True}),
            "minimum_string": osch(a={"type": "integer", "minimum": "a"}),
            "maximum_null": osch(a={"type": "integer", "maximum": None}),
            "minimum_nan": osch(a={"type": "number", "minimum": float("nan")}),
            "maximum_bool": osch(a={"type": "integer", "maximum": False}),
            "type_integer_literal": osch(a={"type": 5}),
            "type_nested_list": osch(a={"type": [["string"]]}),
            "type_dict": osch(a={"type": {"x": 1}}),
            "type_empty_list": osch(a={"type": []}),
            "enum_string": osch(a={"enum": "xy"}),
            "required_string": {"type": "object", "additionalProperties": False, "required": "a", "properties": {"a": {"type": "string"}}},
            "required_non_string": {"type": "object", "additionalProperties": False, "required": [1], "properties": {"a": {"type": "string"}}},
            "properties_list": {"type": "object", "additionalProperties": False, "properties": []},
            "properties_int": {"type": "object", "additionalProperties": False, "properties": 5},
            "definitions_list": {"type": "object", "additionalProperties": False, "properties": {}, "definitions": []},
            "allOf_dict": osch(a={"allOf": {}}),
            "allOf_empty": osch(a={"allOf": []}),
            "ref_integer": osch(a={"$ref": 5}),
            "additionalProperties_null": {"type": "object", "properties": {}, "additionalProperties": None},
            "if_string": {"type": "object", "additionalProperties": False, "if": "x"},
            "pattern_integer": osch(a={"type": "string", "pattern": 5}),
            "root_none": None,
            "root_list": [],
            "root_string": "x",
            "property_schema_true": osch(a=True),
        }
        cases = [lint("lint_" + k, "invalid schema value: %s (lint reports, does not raise)" % k, v, False) for k, v in bad.items()]
        cases += [sch("validate_" + k, "validate_with_schema returns a failure for %s instead of raising" % k, v, {"a": "x"}, False, ["schema.lint"])
                  for k, v in bad.items()]
        cyc = {"definitions": {"a": {"$ref": "#/definitions/a"}}, "$ref": "#/definitions/a"}
        cases += [
            sch("cyclic_ref_exception_is_failure", "cyclic $ref passes lint but recurses at validation: RecursionError becomes a failure", cyc, 1, False, ["schema.lint"]),
            lint("cyclic_ref_passes_static_lint", "the cyclic schema itself is statically resolvable (so the runtime guard is what stops it)", cyc, True),
            sch("valid_types_accepted", "correct keyword value types still validate", osch(a={"type": "integer", "minimum": 0, "maximum": 10}), {"a": 5}, True),
        ]
        run_cases(self, "R19-02", "P0", cases, R1)

    def test_R20_01_json_limits(self):
        def env_free(n):
            old = sys.get_int_max_str_digits()
            try:
                sys.set_int_max_str_digits(0)
                return act_ex(lambda: S.load_json_bytes(b'{"a":' + b"9" * n + b"}"))
            finally:
                sys.set_int_max_str_digits(old)
        d = lambda n: b'{"a":' + b"9" * n + b"}"
        cases = [
            js("size_at_limit", "1048576 bytes", b'{"a":1}' + b" " * (1048576 - 7), True),
            js("size_over_limit", "1048577 bytes", b'{"a":1}' + b" " * (1048577 - 7), False, ["json.too_large"]),
            js("depth_32_ok", "32 nested arrays", b"[" * 32 + b"]" * 32, True),
            js("depth_33_rejected", "33 nested arrays", b"[" * 33 + b"]" * 33, False, ["json.too_deep"]),
            js("int_4300_digits_ok", "4300-digit integer", d(4300), True),
            js("int_4301_digits_rejected", "4301-digit integer", d(4301), False, ["json.number_invalid"]),
            js("neg_int_4300_ok", "-(4300 digits)", b'{"a":-' + b"9" * 4300 + b"}", True),
            js("neg_int_4301_rejected", "-(4301 digits)", b'{"a":-' + b"9" * 4301 + b"}", False, ["json.number_invalid"]),
            js("float_4300_chars_ok", "float literal of 4300 characters", b'{"a":0.' + b"1" * 4298 + b"}", True),
            js("float_4301_chars_rejected", "float literal of 4301 characters", b'{"a":0.' + b"1" * 4299 + b"}", False, ["json.number_invalid"]),
            val("limit_independent_of_interpreter_4301", "with the interpreter's own limit disabled, 4301 digits are still refused",
                lambda: env_free(4301), {"accepted": False, "codes": ["json.number_invalid"]}),
            val("limit_independent_of_interpreter_4300", "with the interpreter's own limit disabled, 4300 digits are accepted",
                lambda: env_free(4300), {"accepted": True, "codes": []}),
            val("interpreter_limit_restored", "the interpreter limit was restored after the check", lambda: sys.get_int_max_str_digits() > 0, True),
            s1("evidence_at_size_limit", "Evidence padded with whitespace to exactly 1048576 bytes", pad(ART["evidence_bytes"], 1048576), True),
            s1("evidence_over_size_limit", "Evidence of 1048577 bytes", pad(ART["evidence_bytes"], 1048577), False, ["json.too_large"]),
        ]
        run_cases(self, "R20-01", "P0", cases, R1)

    def test_R20_02_manifest_and_total_limits(self):
        blobs20 = big_blobs(20, 1048576)
        mb20, local20 = manifest_for(blobs20)
        tot = sum(f["bytes"] for f in ART["manifest"]["files"])
        mx = max(f["bytes"] for f in ART["manifest"]["files"])
        blobs21 = dict(big_blobs(20, 100))
        blobs21[ROOT_P + "notes-99.md"] = b"extra"
        mb21, local21 = manifest_for(blobs21)
        cases = [
            s2("at_limit_20_files_of_1MiB", "20 files x 1048576 bytes = 20971520 bytes in total (all three limits exactly at the ceiling)",
               accept=True, ev=blobs20[EVP], man=mb20, local=local20),
            s2("manifest_21_entries", "21 Manifest entries", ev=blobs21[EVP], man=mb21, local=local21, codes=["schema.invalid"]),
            s2("manifest_exactly_1MiB", "Manifest padded to exactly 1048576 bytes", accept=True,
               man=pad(ART["manifest_bytes"], 1048576)),
            s2("manifest_1MiB_plus_1", "Manifest of 1048577 bytes", man=pad(ART["manifest_bytes"], 1048577), codes=["json.too_large"]),
            s2("tightened_total_at_limit", "total_bytes tightened to the exact sum: accepted", accept=True, ctx=ctx_lim(total_bytes=tot)),
            s2("tightened_total_over", "total_bytes one below the sum", ctx=ctx_lim(total_bytes=tot - 1), codes=["manifest.total_too_large", "files.local_total_too_large"]),
            s2("tightened_file_at_limit", "file_bytes tightened to the largest file: accepted", accept=True, ctx=ctx_lim(file_bytes=mx)),
            s2("tightened_file_over", "file_bytes one below the largest file", ctx=ctx_lim(file_bytes=mx - 1), codes=["manifest.file_too_large", "files.local_file_too_large"]),
            s2("tightened_files_at_limit", "files tightened to 2 with 2 files: accepted", accept=True, ctx=ctx_lim(files=2)),
            s2("tightened_files_over", "files tightened to 1 with 2 files", ctx=ctx_lim(files=1), codes=["manifest.too_many_files", "files.local_too_many"]),
            val("total_limit_equals_files_times_file_limit", "the real ceilings coincide: 20 x 1048576 == 20971520 (so the total is only reachable through tightened limits)",
                lambda: I.LIMITS["files"] * I.LIMITS["file_bytes"] == I.LIMITS["total_bytes"], True),
        ]
        run_cases(self, "R20-02", "P0", cases, R1)

    def test_R20_03_local_files_limits(self):
        many = dict(ART["local_files"])
        for i in range(19):
            many[ROOT_P + "x%02d.txt" % i] = b"x"
        many20 = dict(ART["local_files"])
        for i in range(18):
            many20[ROOT_P + "x%02d.txt" % i] = b"x"
        blobs2 = big_blobs(2, 1048576)
        mb2, local2 = manifest_for(blobs2)
        local_big = dict(local2)
        local_big[DP] = blobs2[DP] + b"x"
        not_bytes = dict(ART["local_files"])
        not_bytes[DP] = "text"
        big_manifest_local = dict(ART["local_files"])
        big_manifest_local[MPATH] = pad(ART["manifest_bytes"], 1048577)
        cases = [
            s2("local_21_payload_files", "21 local payload files (2 registered + 19 extra)", local=many, codes=["files.local_too_many"]),
            s2("local_20_payload_files_unregistered", "20 local payload files: the count is within the limit, the extra files are unregistered",
               local=many20, codes=["sets.unregistered_local_file"]),
            s2("local_file_over_file_limit", "a local file of 1048577 bytes (limit 1048576)", ev=blobs2[EVP], man=mb2, local=local_big, codes=["files.local_file_too_large"]),
            s2("local_files_two_at_file_limit", "two local files of exactly 1048576 bytes", accept=True, ev=blobs2[EVP], man=mb2, local=local2),
            s2("local_value_not_bytes", "a local file given as str", local=not_bytes, codes=["files.local_not_bytes"]),
            s2("local_view_is_a_list", "the local view is a list, not a dict", local=[EVP, DP], codes=["files.local_not_mapping"]),
            s2("local_manifest_over_limit", "local MANIFEST.json of 1048577 bytes", local=big_manifest_local, codes=["files.local_manifest_too_large"]),
            val("limit_check_does_not_hash_oversized_view", "an oversized view is refused before hashing: no hash code is reported",
                lambda: sorted(c for c in I.check_s2(ART["evidence_bytes"], ART["manifest_bytes"], many, CTX).codes() if c.startswith("files.hash")), []),
        ]
        run_cases(self, "R20-03", "P0", cases, R1)

    def test_R20_04_regex_grammar(self):
        P = "^docs/evidence/runs/{run_id}/"
        rej = {
            "repeat_65": P + "n-[a-z]{1,65}\\.md\\Z", "unbounded_comma": P + "n-[a-z]{1,}\\.md\\Z", "plus": P + "n-[a-z]+\\.md\\Z",
            "star": P + "n-[a-z]*\\.md\\Z", "question": P + "n-[a-z]?\\.md\\Z", "nested_group": P + "(a{1,3}){1,3}\\.md\\Z",
            "classic_redos": P + "(a+)+\\Z", "backreference": P + "n\\1\\.md\\Z", "lookahead": P + "(?=a)n\\.md\\Z",
            "negated_class": P + "n-[^a]{1,3}\\.md\\Z", "unknown_class": P + "n-[a-f]{1,3}\\.md\\Z", "class_without_quantifier": P + "n-[a-z]\\.md\\Z",
            "lo_greater_than_hi": P + "n-[a-z]{5,2}\\.md\\Z", "zero_lower_bound": P + "n-[a-z]{0,3}\\.md\\Z", "leading_zero": P + "n-[a-z]{01,5}\\.md\\Z",
            "five_quantified": P + "[a-z]{1,2}[a-z]{1,2}[a-z]{1,2}[a-z]{1,2}[a-z]{1,2}\\.md\\Z", "dot_wildcard": P + "n.md\\Z",
            "word_class": P + "n-\\w{1,3}\\.md\\Z", "uppercase_class": P + "n-[A-Z]{1,3}\\.md\\Z", "space_literal": P + "n x\\.md\\Z",
            "alternation": P + "a|b\\Z", "braces_literal": P + "n{2}\\.md\\Z",
        }
        ok = {
            "digits_1_5": P + "notes-[0-9]{1,5}\\.md\\Z", "repeat_64": P + "n-[a-z]{1,64}\\.md\\Z",
            "four_quantified": P + "[a-z]{1,2}-[a-z]{1,2}-[a-z]{1,2}-[a-z]{1,2}\\.md\\Z", "literal_only": P + "readme\\.md\\Z",
            "mixed_class": P + "n-[a-z0-9_-]{1,10}\\.md\\Z",
        }
        cases = [contract("reject_" + k, "path_regex outside the restricted grammar: %s" % k, opt_contract(v), False, ["contract.regex_unsafe"]) for k, v in rej.items()]
        cases += [contract("accept_" + k, "path_regex inside the restricted grammar: %s" % k, opt_contract(v), True) for k, v in ok.items()]
        unsafe_obj = mut(CONTRACT_OBJ, (("optional",), [{"path_regex": P + "(a+)+\\Z", "kind": "doc"}]))
        cases += [
            contract("regex_301_chars", "path_regex longer than 300 characters", opt_contract(P + "a" * 290 + "\\Z"), False, ["schema.invalid"]),
            ex("match_optional_refuses_unsafe", "match_optional re-checks the grammar and refuses an unvalidated unsafe contract",
               lambda: I.match_optional(unsafe_obj, RUN_ID, ROOT_P + "aaaa"), False, ["contract.regex_unsafe"]),
            val("shipped_contract_regex_in_grammar", "the shipped contract's own path_regex is inside the grammar",
                lambda: [I.regex_grammar_ok(o["path_regex"]) for o in CONTRACT_OBJ["optional"]], [True]),
            val("redos_input_is_not_evaluated", "a classic ReDoS-shaped contract is refused at validation, before any matching",
                lambda: I.validate_contract(opt_contract(P + "(a+)+\\Z"))[0].accepted, False),
        ]
        run_cases(self, "R20-04", "P0", cases, R1)

    def test_R20_05_constants_and_overrides(self):
        def raises(**lim):
            try:
                I.make_ctx(CONTRACT_BYTES, RUN_ID, BASE, NOW, limits=lim)
                return False
            except ValueError:
                return True
        cases = [
            val("limits_table", "the PoC provisional limits equal the adopted values",
                lambda: dict(I.LIMITS), {"json_bytes": 1048576, "json_depth": 32, "int_digits": 4300, "files": 20, "file_bytes": 1048576, "total_bytes": 20971520}),
            val("override_zero", "override 0 refused", lambda: raises(files=0), True),
            val("override_above_ceiling_files", "override files=21 refused", lambda: raises(files=21), True),
            val("override_above_ceiling_total", "override total_bytes=20971521 refused", lambda: raises(total_bytes=20971521), True),
            val("override_unknown_key", "unknown override key refused", lambda: raises(bogus=1), True),
            val("override_bool", "override files=True refused", lambda: raises(files=True), True),
            val("override_float", "override files=1.5 refused", lambda: raises(files=1.5), True),
            val("override_valid", "tightening within the ceiling is accepted", lambda: raises(files=5, total_bytes=1000), False),
            val("strict_constants_match", "strict.py constants equal the adopted values",
                lambda: [S.MAX_JSON_BYTES, S.MAX_JSON_DEPTH, S.MAX_NUMBER_DIGITS], [1048576, 32, 4300]),
        ]
        run_cases(self, "R20-05", "P0", cases, R1)


class ZZCatalog(unittest.TestCase):
    """Runs last (class name sorts last): every expected Test ID recorded at least one case."""

    def test_catalog_complete(self):
        have = {r["test_id"] for r in RECORDS}
        expected = EXPECTED_TEST_IDS + R1_TEST_IDS
        missing = [t for t in expected if t not in have]
        self.assertEqual(missing, [], "Test IDs with no recorded case: %s" % missing)
        self.assertEqual(sorted(have - set(expected)), [], "unexpected Test IDs")
        self.assertEqual(sum(1 for r in RECORDS if r["suite"] == "poc-07c-2"), 510, "original suite must still have 510 cases")


def _strptime_ok(s):
    try:
        datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
        return True
    except ValueError:
        return False


if __name__ == "__main__":
    unittest.main()
