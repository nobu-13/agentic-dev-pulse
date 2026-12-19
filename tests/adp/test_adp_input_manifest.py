"""Reproducible Input Manifest (adp-input-manifest/v1): roundtrip rebuild and the fail-closed negative cases."""
import copy
import json
import os

import pytest

from adp import adapters as A
from adp import agentic as AG
from adp import dual as DU
from adp import input_manifest as IM
from adp import pinning as PIN
from adp.util import read_json, write_json
from adp_helpers import NOW, FakeClient, file_resp, releases_resp, tags_resp
from test_adp_agentic import CFG, FILE, QUALITY, REL, TAGS, CHANGELOG, _reg
from adp import backfill as BF
from test_adp_dual import Flow


class CommitClient:
    """Serves one file per commit, like the Contents API with ?ref=<commit>. Unknown commits are a 404."""

    def __init__(self, files):
        self.files, self.calls = files, []

    def get(self, endpoint):
        self.calls.append(endpoint)
        ep, _, q = endpoint.partition("?ref=")
        if q not in self.files:
            raise A.AdapterError("HTTP_ERROR", "NOT_FOUND", 404)
        return file_resp("CHANGELOG.md", self.files[q])


class ManFlow(Flow):
    """Dual run over a NON synthetic bundle (the manifest covers real bundles only)."""

    def __init__(self, tmp_path, changelog=None):
        self.reg = _reg()
        client = FakeClient({TAGS: tags_resp("v1.1.0"), REL: releases_resp(("v1.1.0", False, False)),
                             FILE: file_resp("CHANGELOG.md", changelog or CHANGELOG)})
        ad = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
        self.out = str(tmp_path / "out")
        s = AG.prepare(self.reg, CFG, QUALITY, ad, NOW, self.out, synthetic=False)
        self.uid = s["selected"][0]
        self.bundle = read_json(os.path.join(self.out, "analysis-input", self.uid + ".json"))
        self.text = changelog or CHANGELOG
        self.man = DU.dual_prepare(self.out, NOW)

    def pinned(self):
        sec = self.bundle["changelog_section"]
        return PIN.fetch_pinned_file(CommitClient({sec["commit_sha"]: self.text}), self.reg.get("syn-files"), sec["repo"], sec["path"],
                                     sec["commit_sha"])

    def client(self, **extra):
        return CommitClient({self.bundle["changelog_section"]["commit_sha"]: self.text, **extra})

    def make_manifest(self):
        return IM.build_manifest(self.bundle, self.pinned(), self.reg, CFG, QUALITY)

    def rebuild(self, m, client=None):
        return IM.rebuild_bundle(m, client or self.client(), self.reg, CFG, QUALITY, NOW)


@pytest.fixture
def flow(tmp_path):
    return ManFlow(tmp_path)


@pytest.fixture
def man(flow):
    return flow.make_manifest()


def reseal(m):
    return IM.seal(m)


def refuse(code, m, flow, client=None):
    with pytest.raises(IM.ManifestError) as ei:
        flow.rebuild(m, client)
    assert ei.value.code == code, str(ei.value)


# ------------------------------------------------------------------------------------------------ roundtrip

def test_manifest_has_every_required_field(man, flow):
    ch = man["analysis_target"]["changelog"]
    assert man["schema_version"] == IM.SCHEMA_VERSION and man["identity"]["version"] == "v1.1.0"
    assert man["identity"]["source_id"] == "syn-files" and len(ch["commit_sha"]) == 40 and len(ch["blob_sha"]) == 40
    assert ch["path"] == "CHANGELOG.md" and ch["extraction"]["section_range"]["first_line"] >= 1
    assert len(ch["extraction"]["section_sha256"]) == 64
    assert man["generator"]["version"] == IM.GENERATOR_VERSION and man["serialization"]["canonical_json"]
    assert man["input_bundle_sha256"] == AG.input_sha256(flow.bundle)
    assert man["original_fetch"]["fetched_at"] == flow.bundle["prepared_at"]
    assert set(man["outputs"]) >= set(IM.OUTPUT_KEYS) and IM.verify_manifest(man) == []


def test_rebuild_from_manifest_and_official_source_reproduces_the_hash(man, flow):
    bundle, rep = flow.rebuild(man)
    assert bundle == flow.bundle and AG.input_sha256(bundle) == man["input_bundle_sha256"]
    assert rep["result"] == "MATCH" and rep["rebuilt_input_bundle_sha256"] == man["input_bundle_sha256"]


def test_rebuild_does_not_forge_the_original_fetch_time(man, flow):
    later = NOW.replace(year=2030)
    bundle, rep = IM.rebuild_bundle(man, flow.client(), flow.reg, CFG, QUALITY, later)
    assert bundle["prepared_at"] == man["original_fetch"]["fetched_at"] != rep["rebuild"]["rebuilt_at"]
    assert rep["original_fetch_preserved"] == man["original_fetch"] and "NOT the original fetch time" in rep["note"]


def test_manifest_keeps_transport_and_analysis_target_hashes_apart(man):
    tr = man["bundle_inputs"]["transport"]
    assert "transport_response_sha256" in tr and "not an analysis target" in tr["note"]
    blob = json.dumps(man["analysis_target"])
    assert tr["transport_response_sha256"] not in blob
    assert "body" not in json.dumps(man).lower().replace("release notes body", "").replace("never a release notes body", "")


def test_manifest_holds_no_changelog_text_response_or_credential(man, flow):
    text = json.dumps(man, ensure_ascii=False)
    for ln in flow.text.split("\n"):
        if len(ln.strip()) > 12:
            assert ln.strip() not in text
    for bad in ("token", "Authorization", "password", "secret", "base64"):
        assert bad.lower() not in text.lower()


def test_build_refuses_a_bundle_the_manifest_cannot_reproduce(flow):
    b = copy.deepcopy(flow.bundle)
    b["changelog_section"]["chunks"][0]["lines"][1]["text"] = "edited line that the official file does not hold"
    with pytest.raises(IM.ManifestError) as ei:
        IM.build_manifest(b, flow.pinned(), flow.reg, CFG, QUALITY)
    assert ei.value.code == "NOT_REPRODUCIBLE"
    b = copy.deepcopy(flow.bundle)
    b["record_seed"]["title"]["en"] = "not produced by the generator"
    with pytest.raises(IM.ManifestError) as ei:
        IM.build_manifest(b, flow.pinned(), flow.reg, CFG, QUALITY)
    assert ei.value.code == "NOT_REPRODUCIBLE"


# ------------------------------------------------------------------------------------------------ negative cases (each fails closed)

def test_neg1_commit_mismatch_naive_edit(man, flow):
    other = "d" * 40
    m = copy.deepcopy(man)
    m["analysis_target"]["changelog"]["commit_sha"] = other
    refuse("MANIFEST_TAMPERED", m, flow)          # naive edit: self hash no longer matches


def test_neg1b_commit_mismatch_with_other_content_at_the_other_commit(man, flow):
    other = "d" * 40
    m = copy.deepcopy(man)
    m["analysis_target"]["changelog"]["commit_sha"] = other
    reseal(m)
    client = flow.client(**{other: flow.text.replace("breaking for scripts", "changed")})
    refuse("BLOB_SHA_MISMATCH", m, flow, client)


def test_neg1c_commit_not_found_at_the_official_source_fails_closed(man, flow):
    m = copy.deepcopy(man)
    m["analysis_target"]["changelog"]["commit_sha"] = "e" * 40
    reseal(m)
    with pytest.raises(A.AdapterError):
        flow.rebuild(m)


def test_neg2_blob_sha_mismatch(man, flow):
    m = copy.deepcopy(man)
    m["analysis_target"]["changelog"]["blob_sha"] = "0" * 40
    refuse("MANIFEST_TAMPERED", m, flow)
    reseal(m)
    refuse("BLOB_SHA_MISMATCH", m, flow)


def test_neg2b_official_file_changed_at_the_same_commit_is_refused(man, flow):
    sec = flow.bundle["changelog_section"]
    client = CommitClient({sec["commit_sha"]: flow.text + "\nextra line\n"})
    refuse("BLOB_SHA_MISMATCH", man, flow, client)


def test_neg3_extraction_range_change(man, flow):
    m = copy.deepcopy(man)
    m["analysis_target"]["changelog"]["extraction"]["section_range"]["last_line"] += 1
    refuse("MANIFEST_TAMPERED", m, flow)
    reseal(m)
    refuse("EXTRACTION_RANGE_MISMATCH", m, flow)
    m = copy.deepcopy(man)
    m["analysis_target"]["changelog"]["extraction"]["section_sha256"] = "1" * 64
    reseal(m)
    refuse("SECTION_HASH_MISMATCH", m, flow)


def test_neg4_generator_version_mismatch(man, flow):
    m = copy.deepcopy(man)
    m["generator"]["fingerprint_sha256"] = "2" * 64
    reseal(m)
    refuse("GENERATOR_VERSION_MISMATCH", m, flow)
    m = copy.deepcopy(man)
    m["generator"]["version"] = "adp-bundle-generator/0"
    reseal(m)
    refuse("GENERATOR_VERSION_MISMATCH", m, flow)


def test_neg5_manifest_tampering(man, flow):
    for path, val in ((("input_bundle_sha256",), "3" * 64), (("original_fetch", "fetched_at"), "2020-01-01T00:00:00Z"),
                      (("identity", "version"), "v9.9.9"), (("bundle_inputs", "candidate", "title"), "x"),
                      (("bundle_inputs", "transport", "transport_response_sha256"), "4" * 64)):
        m = copy.deepcopy(man)
        d = m
        for k in path[:-1]:
            d = d[k]
        d[path[-1]] = val
        refuse("MANIFEST_TAMPERED", m, flow)
        reseal(m)  # even a resealed edit never reproduces the bundle hash
        with pytest.raises(IM.ManifestError):
            flow.rebuild(m)
    m = copy.deepcopy(man)
    m["extra"] = 1
    assert IM.verify_manifest(m)[0][0] == "MANIFEST_SCHEMA"


def test_neg5b_verify_manifest_offline_detects_tampering(man):
    m = copy.deepcopy(man)
    m["input_bundle_sha256"] = "5" * 64
    assert IM.verify_manifest(m)[0][0] == "MANIFEST_TAMPERED"


def _bound(tmp_path):
    f = ManFlow(tmp_path)
    m = f.make_manifest()
    f.agents().integrate()
    return f, IM.bind_outputs(m, f.out)


def test_bind_and_verify_bindings_roundtrip(tmp_path):
    f, bm = _bound(tmp_path)
    o = bm["outputs"]
    assert o["agent_a_output_sha256"] == DU.output_sha256(f.a) and o["agent_b_output_sha256"] == DU.output_sha256(f.b)
    assert o["integration_output_sha256"] == DU.output_sha256(f.integ) and o["integration_input_sha256"] == f.integ["integration_input_sha256"]
    assert bm["input_manifest_sha256"] == f.make_manifest()["input_manifest_sha256"] and IM.verify_manifest(bm) == []
    assert IM.verify_bindings(bm, f.out) == []
    man_dir = tmp_path / "manifests"
    man_dir.mkdir()
    write_json(IM.manifest_path(str(man_dir), f.uid), bm)
    assert IM.require_manifests(str(man_dir), f.out) == []
    s = DU.dual_ingest(f.reg, CFG, QUALITY, f.out, NOW, input_manifest_dir=str(man_dir))
    assert s["accepted"] and s["dual"]["input_manifest_required"] is True


def test_dual_ingest_requires_a_manifest_when_asked_and_not_otherwise(tmp_path):
    f, bm = _bound(tmp_path)
    empty = tmp_path / "none"
    empty.mkdir()
    s = DU.dual_ingest(f.reg, CFG, QUALITY, f.out, NOW, input_manifest_dir=str(empty))
    assert not s["accepted"] and s["failed_dual"] and "input manifest missing" in s["dual"]["refused"][0]["errors"][0]
    assert DU.dual_ingest(f.reg, CFG, QUALITY, f.out, NOW)["accepted"]  # default behaviour unchanged


def test_neg6_swapped_agent_outputs(tmp_path):
    f, bm = _bound(tmp_path)
    a_path = os.path.join(f.out, DU.ROLE_DIR["A"], f.uid + ".json")
    b_path = os.path.join(f.out, DU.ROLE_DIR["B"], f.uid + ".json")
    a, b = read_json(a_path), read_json(b_path)
    write_json(a_path, b)
    write_json(b_path, a)
    errs = IM.verify_bindings(bm, f.out)
    assert errs and {c for c, _ in errs} == {"OUTPUT_HASH_MISMATCH"}


def test_neg7_integration_input_hash_mismatch(tmp_path):
    f, bm = _bound(tmp_path)
    m = copy.deepcopy(bm)
    m["outputs"]["integration_input_sha256"] = "6" * 64
    assert IM.verify_manifest(m)[0][0] == "MANIFEST_TAMPERED"
    reseal(m)
    assert "INTEGRATION_INPUT_HASH_MISMATCH" in {c for c, _ in IM.verify_bindings(m, f.out)}


def test_neg7b_integration_output_for_another_integration_input(tmp_path):
    f, bm = _bound(tmp_path)
    p = os.path.join(f.out, DU.ROLE_DIR["INTEGRATION"], f.uid + ".json")
    integ = read_json(p)
    integ["integration_input_sha256"] = "7" * 64
    write_json(p, integ)
    codes = {c for c, _ in IM.verify_bindings(bm, f.out)}
    assert "OUTPUT_HASH_MISMATCH" in codes


def test_changed_integration_requirements_need_a_new_integration_run(tmp_path, monkeypatch):
    f, bm = _bound(tmp_path)
    monkeypatch.setattr(DU, "SEMANTIC_CHECKLIST", DU.SEMANTIC_CHECKLIST + [{"item_id": "SC99", "text": "later rule"}])
    codes = {c for c, _ in IM.verify_bindings(bm, f.out)}
    assert "INTEGRATION_INPUT_HASH_MISMATCH" in codes and "INTEGRATION_GENERATOR_MISMATCH" in codes


def test_unbound_manifest_is_not_enough_for_ingest_requirements(tmp_path):
    f = ManFlow(tmp_path)
    m = f.make_manifest()
    f.agents().integrate()
    d = tmp_path / "m"
    d.mkdir()
    write_json(IM.manifest_path(str(d), f.uid), m)
    assert any("OUTPUTS_NOT_BOUND" in p for p in IM.require_manifests(str(d), f.out))


def test_changed_bundle_after_manifest_is_detected(tmp_path):
    f, bm = _bound(tmp_path)
    p = os.path.join(f.out, "analysis-input", f.uid + ".json")
    b = read_json(p)
    b["candidate"]["title"] = "other"
    write_json(p, b)
    assert "INPUT_BUNDLE_HASH_MISMATCH" in {c for c, _ in IM.verify_bindings(bm, f.out)}


def test_schema_file_validates_a_real_manifest(man):
    from adp import schema
    assert schema.validate(man, IM.SCHEMA_FILE) == []


def test_a_changelog_manifest_without_its_commit_or_blob_is_refused_offline(man):
    """WP10: the schema allows a null commit and blob for a kiro.dev entry page manifest only; a CHANGELOG manifest still needs both."""
    for key in ("commit_sha", "blob_sha"):
        m = copy.deepcopy(man)
        m["analysis_target"]["changelog"][key] = None
        assert ("MANIFEST_SCHEMA" in [c for c, _ in IM.verify_manifest(reseal(m))])


def test_backfill_completion_requires_the_manifest_only_when_asked(tmp_path):
    f, bm = _bound(tmp_path)
    DU.dual_ingest(f.reg, CFG, QUALITY, f.out, NOW)
    item = {"commit_sha": f.bundle["changelog_section"]["commit_sha"], "section_sha256": None}
    empty = tmp_path / "none"
    empty.mkdir()
    assert not any(p.startswith("input manifest:") for p in BF._dual_result_problems(item, "v1.1.0", f.out))
    assert any(p.startswith("input manifest:") for p in BF._dual_result_problems(item, "v1.1.0", f.out, str(empty)))
    d = tmp_path / "ok"
    d.mkdir()
    write_json(IM.manifest_path(str(d), f.uid), bm)
    assert not any(p.startswith("input manifest:") for p in BF._dual_result_problems(item, "v1.1.0", f.out, str(d)))


def test_generator_fingerprint_scope_is_documented_and_not_overclaimed():
    from adp import inventory as INV
    assert "could alter a bundle changes the fingerprint" not in (IM.generator_info.__doc__ or "")
    assert "not covered" in IM.GENERATOR_FINGERPRINT_SCOPE and "rebuild" in IM.GENERATOR_FINGERPRINT_SCOPE
    assert "_GEN_FUNCS" in IM.generator_info.__doc__ and "authoritative" in IM.generator_info.__doc__
    assert INV.section_facts not in IM._GEN_FUNCS  # a helper the bundle depends on is outside the fingerprint, as documented
