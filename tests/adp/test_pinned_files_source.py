"""TDC WP4: the aidlc-pinned-files source (README and implementation files at exact pinned commits, decisions 6 and 7 of 2026-12-14).

Only the (path, commit, blob, content SHA-256) pins of final_eligibility.use_scope_pins may be read or cited. Anything else is refused before
any request (fetch), and a stored reference that is not a pin is a SOURCE_SCOPE_VIOLATION BLOCK in the Candidate Gate and the Publication
Gate. Release Notes, official docs, Issue and PR text stay disabled. Synthetic clients only: no network."""
import base64
import copy
import hashlib
import json

import pytest

from adp import adapters as A
from adp import candidate_gate as CG
from adp import pinning as PIN
from adp import publish_check as PC
from adp import quality as Q
from adp import registry as R
from adp.util import read_json

import pathlib
from adp_helpers import KIRO_DEV_ENABLED

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

SID = "aidlc-pinned-files"
REPO = "awslabs/aidlc-workflows"


@pytest.fixture(scope="module")
def doc():
    return read_json(REPO_ROOT / "sources.json")


@pytest.fixture(scope="module")
def reg(doc):
    return R.Registry(doc)


@pytest.fixture(scope="module")
def src(reg):
    return reg.get(SID)


class FakeClient:
    def __init__(self, files):
        self.files, self.calls = files, []

    def get(self, endpoint):
        self.calls.append(endpoint)
        path, ref = endpoint.split("/contents/", 1)[1].split("?ref=")
        raw = self.files.get((path, ref))
        if raw is None:
            return A.Response(404, b"{}")
        body = {"sha": PIN.git_blob_sha(raw), "content": base64.b64encode(raw).decode()}
        return A.Response(200, json.dumps(body).encode())


def _pin(src, path, commit_prefix):
    return next(p for p in src["final_eligibility"]["use_scope_pins"] if p["path"] == path and p["commit"].startswith(commit_prefix))


def test_entry_is_enabled_only_for_its_pins(src, reg):
    assert src["enabled"] is True and src["eligibility_status"] == "ELIGIBLE"
    assert SID in CG.approved_source_ids(reg)
    fe = src["final_eligibility"]
    pins = fe["use_scope_pins"]
    assert sorted({p["path"] for p in pins}) == sorted(fe["use_scope_paths"])
    assert {(p["path"], p["commit"][:8]) for p in pins} == {
        (".github/workflows/codebuild.yml", "2556c507"), (".github/labeler.yml", "2556c507"), ("README.md", "2556c507"),
        ("README.md", "9491deae"), ("README.md", "31edd162"), ("scripts/aidlc-codereview/README.md", "e49341db")}
    for p in pins:
        assert p["license"]["spdx"] == "MIT-0" and p["license"]["basis"] and p["findings"] and p["purpose"]
    assert fe["approval"]["github_verified"] is False and fe["approval"]["scope"] == "SOURCE_USE_POLICY_ONLY"
    assert "the Ledger trust anchor" in fe["approval"]["not_approved"]
    # the nested designreview directory (MIT with an attribution condition) and traceability are excluded, never pinned
    assert not any(p["path"].startswith(("scripts/aidlc-designreview/", "scripts/aidlc-traceability/")) for p in pins)


def test_release_notes_docs_issues_and_prs_stay_disabled(doc):
    by = {s["source_id"]: s for s in doc["sources"]}
    for sid in ("aidlc-release-notes", "aidlc-pages", "aidlc-third-party", "aidlc-github-atom", "kiro-docs", "kiro-github-issues"):
        assert by[sid]["enabled"] is False, sid
    assert {s["source_id"] for s in doc["sources"] if s["enabled"]} == {"aidlc-git-files", "aidlc-release-meta", "aidlc-tags", SID, "kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # + the two Crew sources enabled by the owner (2026-12-19)


@pytest.mark.parametrize("path,commit", [
    ("scripts/aidlc-designreview/README.md", "31edd1622284dbcf6c75cd1460f831523b6f2972"),   # outside the use scope
    ("README.md", "e49341dbeb8af82758dd85e96ed7fe9bcf38a447"),                              # a scoped path at an unpinned commit
    (".github/workflows/codebuild.yml", "31edd1622284dbcf6c75cd1460f831523b6f2972"),
    ("CHANGELOG.md", "2556c507641656290e66399d1b52e676e28c44c0"),                           # belongs to aidlc-git-files, not here
    ("scripts/aidlc-codereview/LICENSE", "e49341dbeb8af82758dd85e96ed7fe9bcf38a447"),
])
def test_unpinned_files_are_refused_before_any_request(src, path, commit):
    c = FakeClient({})
    with pytest.raises(PIN.PinError):
        PIN.fetch_pinned_file(c, src, REPO, path, commit)
    assert c.calls == []


def test_a_pinned_file_is_read_once_and_hash_checked(src):
    pin = _pin(src, ".github/labeler.yml", "2556c507")
    raw = b"synthetic stand-in\n"
    # the content differs from the pin: stop, no evidence
    c = FakeClient({(pin["path"], pin["commit"]): raw})
    with pytest.raises(PIN.PinError, match="differs from its pin"):
        PIN.fetch_pinned_file(c, src, REPO, pin["path"], pin["commit"])
    assert len(c.calls) == 1
    # the same file with the pinned bytes passes; simulate by pinning the synthetic bytes in a copy of the entry
    s2 = copy.deepcopy(src)
    p2 = _pin(s2, ".github/labeler.yml", "2556c507")
    p2["blob_sha"], p2["content_sha256"] = PIN.git_blob_sha(raw), hashlib.sha256(raw).hexdigest()
    c2 = FakeClient({(pin["path"], pin["commit"]): raw})
    pf = PIN.fetch_pinned_file(c2, s2, REPO, pin["path"], pin["commit"])
    assert pf.blob_sha == p2["blob_sha"] and len(c2.calls) == 1


def test_a_failed_read_stops(src):
    pin = _pin(src, "README.md", "31edd162")
    with pytest.raises(A.AdapterError):
        PIN.fetch_pinned_file(FakeClient({}), src, REPO, pin["path"], pin["commit"])


def test_rate_limit_stops_after_403(src):
    pin = _pin(src, "README.md", "9491deae")

    class Limited(FakeClient):
        def get(self, endpoint):
            self.calls.append(endpoint)
            return A.Response(403, b"{}", {"retry-after": "60"})

    c = Limited({})
    with pytest.raises(A.AdapterError) as e:
        PIN.fetch_pinned_file(c, src, REPO, pin["path"], pin["commit"])
    assert e.value.kind == "ACCESS_RESTRICTED" and len(c.calls) == 1


@pytest.mark.parametrize("mut,ok", [
    (lambda p: dict(p), True),
    (lambda p: {**p, "use_scope_paths": p["use_scope_paths"] + ["docs/x.md"]}, False),
    (lambda p: {**p, "use_scope_pins": p["use_scope_pins"] + [p["use_scope_pins"][0]]}, False),
    (lambda p: {**p, "use_scope_pins": [{**p["use_scope_pins"][0], "license": {"spdx": "UNKNOWN", "basis": "x"}}] + p["use_scope_pins"][1:]}, False),
])
def test_registry_invariants_of_pins(doc, mut, ok):
    d = copy.deepcopy(doc)
    s = next(x for x in d["sources"] if x["source_id"] == SID)
    s["final_eligibility"] = mut(s["final_eligibility"])
    errs = R.validate_registry(d)
    assert (errs == []) is ok, errs


def _ref(pin, **over):
    e = {"ref_id": "x1", "source_id": SID, "source_kind": "GIT_FILE", "repo": REPO, "path": pin["path"], "source_commit_sha": pin["commit"],
         "blob_sha": pin["blob_sha"], "source_content_sha256": pin["content_sha256"], "line_start": 1, "line_end": 1, "reference_type": "LINK"}
    e.update(over)
    return {"update_id": "u", "evidence_references": [e]}


def test_gate_scope_accepts_a_pin_and_refuses_anything_else(src, reg):
    pin = _pin(src, "scripts/aidlc-codereview/README.md", "e49341db")
    assert CG.scope_findings(_ref(pin), reg) == []
    for over in ({"source_commit_sha": "31edd1622284dbcf6c75cd1460f831523b6f2972"}, {"blob_sha": "0" * 40},
                 {"source_content_sha256": "0" * 64}, {"path": "scripts/aidlc-designreview/README.md"}):
        fs = CG.scope_findings(_ref(pin, **over), reg)
        assert [f["code"] for f in fs] == ["SOURCE_SCOPE_VIOLATION"], over
        assert fs[0]["severity"] == Q.BLOCK


def test_publication_gate_refuses_an_unpinned_reference(src, reg):
    pin = _pin(src, "README.md", "31edd162")
    rec = _ref(pin, source_commit_sha="e49341dbeb8af82758dd85e96ed7fe9bcf38a447")
    rec.update({"claims": [], "summary": {"en": "Summary.", "ja": "要約です。"}})
    bad = []
    PC._check_phase11(rec, "d", reg, lambda code, detail: bad.append(code))
    assert "PHASE11_SOURCE_SCOPE_VIOLATION" in bad


def test_existing_entries_are_byte_identical_to_the_pre_tdc_registry(doc):
    """The only change to sources.json in TDC is the added aidlc-pinned-files entry (checked against a73655e, the commit before TDC)."""
    import subprocess
    r = subprocess.run(["git", "show", "a73655e:sources.json"], cwd=REPO_ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        pytest.skip("pre-TDC tag not available in this checkout")
    old = json.loads(r.stdout)
    crew = ("kiro-crew-git-files", "kiro-crew-git-tags")  # the owner's enablement of 2026-12-19 changed only these two entries (enablement record and permission evidence text)
    crew = crew + tuple(KIRO_DEV_ENABLED)  # WP9 (2026-12-19) changed the kiro.dev feed entries and added the .md index entries (tests/adp/test_adp_wp9_kiro_sources.py checks them)
    assert [s for s in doc["sources"] if s["source_id"] != SID and s["source_id"] not in crew] == [s for s in old["sources"] if s["source_id"] not in crew]
    assert doc["schema_version"] == old["schema_version"]


def test_repository_reference_without_a_registered_source_is_refused(reg):
    """TDC CR-5: a reference with a path or a commit must name a registered source, or no scope applies to it."""
    for e in ({"ref_id": "x", "path": "docs/other.md"}, {"ref_id": "x", "path": "README.md", "source_id": "nope"},
              {"ref_id": "x", "source_commit_sha": "1" * 40}, {"ref_id": "x", "source_id": SID}):
        fs = CG.scope_findings({"evidence_references": [e]}, reg)
        assert [f["code"] for f in fs] == ["SOURCE_SCOPE_VIOLATION"], e
    assert CG.scope_findings({"evidence_references": [{"ref_id": "m", "url": "https://example.test/", "source_kind": "RELEASE_META"}]}, reg) == []


def test_pinned_reference_must_carry_the_pinned_content_hash(src, reg):
    pin = _pin(src, "README.md", "2556c507")
    rec = _ref(pin)
    del rec["evidence_references"][0]["source_content_sha256"]
    assert [f["code"] for f in CG.scope_findings(rec, reg)] == ["SOURCE_SCOPE_VIOLATION"]
