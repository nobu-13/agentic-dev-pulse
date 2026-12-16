"""Human Review Package handoff: handoff-pack and handoff-verify (WP-OPS-05.5). tmp_path only, no network, no remote write."""
import copy
import gzip
import hashlib
import io
import json
import os
import subprocess
import tarfile

import pytest

from adp import cli
from adp import handoff as H
from adp import run_state as RS
from adp import trust as TR
from adp.util import read_json, write_json
from adp_helpers import NOW  # noqa: F401
from test_adp_run_state import PKG, cand, files_upto, plan_of, persist, run  # noqa: F401 (run is a fixture)

C = "a" * 40
RID = TR.TRACKER_REPO_ID
CREATED = "2026-12-09T00:00:00Z"
MAN, PROV = H.MANIFEST_FILE, H.PROVENANCE_FILE


def sha(b):
    return hashlib.sha256(b).hexdigest()


def trust_rec(state="UNATTESTED_GATEWAY_APPROVED", head=C):
    ok = state == "CANONICAL_GITHUB"
    return {"trust_state": state, "verdict": "PASS_CANONICAL" if ok else "PASS_UNATTESTED", "write_gate": "BLOCKED", "id_state": "ID_MATCH",
            "integrity": {"head": head, "ok": True}, "delivery_mode": "DRY_RUN", "profile_id": None if ok else "p1", "profile_sha256": None if ok else "b" * 64, "reasons": []}


def pack(run, tmp_path, state="UNATTESTED_GATEWAY_APPROVED", head=C, **kw):
    pp, tp = str(tmp_path / "plan.json"), str(tmp_path / "trust.json")
    write_json(pp, plan_of(cand(run.uid, run.h)))
    write_json(tp, trust_rec(state, head))
    args = dict(manifest_dir=run.mdir, head_after=head, profile_sha256=None if state == "CANONICAL_GITHUB" else "b" * 64, profile_id="p1")
    args.update(kw)
    return H.build_handoff(run.out, pp, tp, PKG, head, RID, CREATED, **args)


@pytest.fixture
def packed(run, tmp_path):
    files, man, prov = pack(run, tmp_path)
    return run, files, man, prov


def reseal(files, man_edit=None, prov_edit=None, files_edit=None):
    """Rebuild provenance and manifest hashes after an edit: what a forger who controls the archive would do."""
    files = dict(files)
    if files_edit:
        files_edit(files)
    prov, man = json.loads(files[PROV]), json.loads(files[MAN])
    arts = {p: b for p, b in files.items() if p not in (MAN, PROV)}
    prov["artifacts"] = [{"path": p, "sha256": sha(arts[p])} for p in sorted(arts)]
    if prov_edit:
        prov_edit(prov)
    prov["manifest_sha256"] = TR._manifest_hash(prov)
    if man_edit:
        man_edit(man)
    man["provenance_manifest_sha256"] = prov["manifest_sha256"]
    man["manifest_sha256"] = TR._manifest_hash(man)
    files[PROV], files[MAN] = H._dumps(prov), H._dumps(man)
    return files


def check(tmp_path, data, name="a.tar", repo_id=RID, commit=C, **kw):
    p = tmp_path / name
    p.write_bytes(data if isinstance(data, bytes) else H.write_archive(data))
    return H.verify_handoff(str(p), repo_id, commit, **kw)


def codes(tmp_path, files, **kw):
    return check(tmp_path, files, **kw)["problems"]


def raw_tar(files, extra=(), fmt=tarfile.PAX_FORMAT):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=fmt) as tf:
        for name in sorted(files):
            ti = tarfile.TarInfo(name)
            ti.size = len(files[name])
            tf.addfile(ti, io.BytesIO(files[name]))
        for ti, data in extra:
            tf.addfile(ti, io.BytesIO(data) if data is not None else None)
    return buf.getvalue()


def entry(name, typ=tarfile.REGTYPE, data=b"x", link=""):
    ti = tarfile.TarInfo(name)
    ti.type, ti.linkname = typ, link
    ti.size = len(data) if typ == tarfile.REGTYPE else 0
    return ti, (data if typ == tarfile.REGTYPE else None)


def edit_man(**kv):
    return lambda m: m.update(kv)


# ------------------------------------------------------------------------------------------------ normal handoff

def test_normal_handoff_verifies_and_extracts_exactly_the_listed_files(packed, tmp_path):
    run, files, man, prov = packed
    out = tmp_path / "outside" / "ex"
    rep = check(tmp_path, files, out_dir=str(out), expect_run_id=man["run_id"], expect_update_ids=[run.uid], expect_package=PKG)
    assert rep["problems"] == [] and rep["verdict"] == "HANDOFF_CONSISTENT" and rep["extracted"] is True
    got = {os.path.relpath(os.path.join(d, f), out).replace(os.sep, "/") for d, _, fs in os.walk(out) for f in fs}
    assert got == set(files)
    assert all((out / p).read_bytes() == b for p, b in files.items())
    assert oct(os.stat(out).st_mode & 0o777) == "0o700" and oct(os.stat(out / MAN).st_mode & 0o777) == "0o600"
    assert rep["write_gate"] == "BLOCKED" and rep["publication_approval"] == "NONE" and "not authenticity" in rep["note"]
    assert rep["verdict"] not in ("PASS", "APPROVED", "WRITE_CONDITIONS_MET")


def test_manifest_reuses_provenance_and_marks_private_files(packed):
    run, files, man, prov = packed
    assert prov["schema"] == TR.PROVENANCE_SCHEMA and prov["write_gate"] == "BLOCKED" and set(prov) == set(TR.MANIFEST_KEYS)
    assert {a["path"] for a in prov["artifacts"]} == {f["path"] for f in man["files"]} == set(files) - {MAN, PROV}
    vis = {f["path"]: (f["kind"], f["visibility"]) for f in man["files"]}
    assert vis["trust/trust-record.json"] == ("TRUST_RECORD", "PRIVATE_AUDIT")
    assert vis["run/analysis-input/%s.json" % run.uid][1] == "PRIVATE_AUDIT" and vis["run/integration-input/%s.json" % run.uid][1] == "PRIVATE_AUDIT"
    assert vis["review/review-package.md"] == ("REVIEW_PACKAGE", "PUBLIC_CANDIDATE")
    assert not any(p.startswith(("dual-final", "run/site")) for p in files)
    text = files["review/review-package.md"].decode()
    assert "Record Hash: " + sha(files["run/records/%s.json" % run.uid]) in text and "check every FACT quote" in text


def test_archive_is_deterministic(run, tmp_path):
    a = H.write_archive(pack(run, tmp_path)[0])
    b = H.write_archive(pack(run, tmp_path)[0])
    assert a == b
    with tarfile.open(fileobj=io.BytesIO(a)) as tf:
        names = tf.getnames()
        assert names == sorted(names) and all(m.mtime == 0 and m.uid == 0 and m.gid == 0 and m.mode == 0o644 and m.isreg() for m in tf)


def test_canonical_github_trust_state_round_trips(run, tmp_path):
    files, man, prov = pack(run, tmp_path, state="CANONICAL_GITHUB")
    assert man["trust_state"] == "CANONICAL_GITHUB" and check(tmp_path, files)["problems"] == []


def test_run_state_files_are_part_of_the_delivery_set(run, tmp_path):
    persist(run, "manifest", "agent_a", "agent_b", "integration", "record", "gate_result")
    files, man, _ = pack(run, tmp_path, state_dir=run.root)
    kinds = {f["kind"] for f in man["files"]}
    assert {"REVIEW_DIGEST", "RUN_STATE"} <= kinds
    assert any(p.startswith("delivery/%s/evidence/runs/%s/%s/" % (run.uid, PKG, run.uid)) for p in files)
    assert check(tmp_path, files)["problems"] == []


# ------------------------------------------------------------------------------------------------ manifest and provenance

def test_manifest_missing_unreadable_and_fields(packed, tmp_path):
    _, files, man, _ = packed
    f = {k: v for k, v in files.items() if k != MAN}
    assert "MANIFEST_MISSING" in codes(tmp_path, f)
    assert "MANIFEST_UNREADABLE" in codes(tmp_path, {**files, MAN: b"{not json"})
    m = copy.deepcopy(man)
    del m["plan_sha256"]
    assert "MISSING_FIELD" in codes(tmp_path, {**files, MAN: H._dumps(m)})
    m = dict(man, extra="x")
    assert "UNKNOWN_FIELD" in codes(tmp_path, {**files, MAN: H._dumps(m)})
    assert "BAD_SCHEMA" in codes(tmp_path, reseal(files, man_edit=edit_man(schema="adp-handoff-manifest/v0")))
    assert "MISSING_FIELD" in codes(tmp_path, reseal(files, man_edit=edit_man(updates="x")))


def test_manifest_field_tamper_is_a_hash_mismatch(packed, tmp_path):
    _, files, man, _ = packed
    m = dict(man, package="other")
    assert "MANIFEST_HASH_MISMATCH" in codes(tmp_path, {**files, MAN: H._dumps(m)})


def test_artifact_tamper_with_manifest_untouched(packed, tmp_path):
    run, files, _, _ = packed
    f = dict(files)
    f["run/analysis-output-a/%s.json" % run.uid] += b" "
    probs = codes(tmp_path, f)
    assert "PROVENANCE_ARTIFACT_HASH_MISMATCH" in probs


def test_wrong_pins(packed, tmp_path):
    run, files, man, _ = packed
    assert "REPO_MISMATCH" in codes(tmp_path, files, repo_id=RID + 1)
    assert "COMMIT_MISMATCH" in codes(tmp_path, files, commit="b" * 40)
    assert "RUN_ID_MISMATCH" in codes(tmp_path, files, expect_run_id="dual-other")
    assert "UPDATE_ID_MISMATCH" in codes(tmp_path, files, expect_update_ids=["syn-other-x"])
    assert "PACKAGE_MISMATCH" in codes(tmp_path, files, expect_package="other")
    assert "BAD_PIN" in codes(tmp_path, files, commit="abc")
    assert "REPO_MISMATCH" in codes(tmp_path, reseal(files, man_edit=edit_man(repository="evil/repo")))
    assert "COMMIT_MISMATCH" in codes(tmp_path, reseal(files, man_edit=edit_man(target_commit="b" * 40)))
    assert "RUN_ID_MISMATCH" in codes(tmp_path, reseal(files, man_edit=edit_man(run_id="dual-forged")))
    assert "UPDATE_ID_MISMATCH" in codes(tmp_path, reseal(files, man_edit=lambda m: m["updates"][0].update(update_id="syn-other-x")))


def test_trust_states(packed, tmp_path):
    _, files, _, _ = packed
    assert "UNKNOWN_TRUST_STATE" in codes(tmp_path, reseal(files, man_edit=edit_man(trust_state="SOMETHING")))
    both = reseal(files, man_edit=edit_man(trust_state="ATTESTED_GATEWAY"), prov_edit=lambda p: p.update(trust_state="ATTESTED_GATEWAY"))
    probs = codes(tmp_path, both)
    assert "UNKNOWN_TRUST_STATE" in probs and "PROVENANCE_ATTESTED_NOT_AVAILABLE" in probs
    assert "UNKNOWN_TRUST_STATE" in codes(tmp_path, reseal(files, man_edit=edit_man(trust_state="UNKNOWN_GATEWAY")))


def test_trust_state_cannot_be_promoted_by_self_declaration(packed, tmp_path):
    _, files, _, _ = packed
    only_man = reseal(files, man_edit=edit_man(trust_state="CANONICAL_GITHUB"))
    assert "TRUST_STATE_MISMATCH" in codes(tmp_path, only_man)
    # both manifests re-forged with matching hashes: trust/trust-record.json still says UNATTESTED. A fully re-forged archive (record too)
    # is only caught by the independent refetch on the Mac (handoff-refetch), which this module does not do.
    both = reseal(files, man_edit=edit_man(trust_state="CANONICAL_GITHUB"), prov_edit=lambda p: p.update(trust_state="CANONICAL_GITHUB"))
    assert "TRUST_STATE_MISMATCH" in codes(tmp_path, both)


def test_trust_state_mismatch_between_provenance_and_manifest_alone(packed, tmp_path):
    _, files, _, _ = packed
    only_prov = reseal(files, prov_edit=lambda p: p.update(trust_state="CANONICAL_GITHUB"))  # manifest and trust record keep UNATTESTED
    assert "TRUST_STATE_MISMATCH" in codes(tmp_path, only_prov)


def test_unattested_artifact_in_trusted_path_is_rejected(tmp_path):
    prov = TR.build_provenance_manifest(trust_rec(), {"data/updates/x/data.json": b"1", "evidence/runs/p/x": b"2", "delivery/data/x.json": b"3"},
                                        "r", CREATED, TR.TRACKER_SLUG, RID, C, C, C, "b" * 64, "p1")
    arts = {"data/updates/x/data.json": b"1", "evidence/runs/p/x": b"2", "delivery/data/x.json": b"3"}
    probs = TR.verify_provenance_manifest(prov, arts, C, RID)
    assert probs == ["UNATTESTED_IN_TRUSTED_PATH"]
    ok = TR.build_provenance_manifest(trust_rec(), {"delivery/data/x.json": b"3", "delivery/evidence/runs/p/x": b"4"}, "r", CREATED,
                                      TR.TRACKER_SLUG, RID, C, C, C, "b" * 64, "p1")
    assert TR.verify_provenance_manifest(ok, {"delivery/data/x.json": b"3", "delivery/evidence/runs/p/x": b"4"}, C, RID) == []


def test_unprovenanced_trusted_path_file_in_archive_is_rejected(packed, tmp_path):
    _, files, _, _ = packed
    f = dict(files)
    f["data/updates/x/e45a9f9d/data.json"] = b"{}"
    assert "PATH_NOT_ALLOWED" in codes(tmp_path, f)
    f = dict(files)
    f["evidence/runs/%s/x" % PKG] = b"{}"
    assert "PATH_NOT_ALLOWED" in codes(tmp_path, f)


def test_provenance_hash_and_head_checks(packed, tmp_path):
    _, files, _, _ = packed
    prov = json.loads(files[PROV])
    prov["head_after"] = "c" * 40
    prov["manifest_sha256"] = TR._manifest_hash(prov)
    probs = codes(tmp_path, {**files, PROV: H._dumps(prov)})
    assert "PROVENANCE_HEAD_CHANGED" in probs and "PROVENANCE_HASH_MISMATCH" in probs
    assert "PROVENANCE_MISSING" in codes(tmp_path, {k: v for k, v in files.items() if k != PROV})


# ------------------------------------------------------------------------------------------------ file registry

def test_unregistered_and_missing_files(packed, tmp_path):
    run, files, _, _ = packed
    f = dict(files)
    f["run/analysis-input/syn-extra-update.json"] = b"{}"
    assert "UNREGISTERED_FILE" in codes(tmp_path, f)
    f = {k: v for k, v in files.items() if k != "run/gate-result.json"}
    probs = codes(tmp_path, f)
    assert "MISSING_FILE" in probs
    assert "KIND_MISMATCH" in codes(tmp_path, reseal(files, man_edit=lambda m: m["files"][0].update(kind="PLAN")))
    assert "DUPLICATE_PATH" in codes(tmp_path, reseal(files, man_edit=lambda m: m["files"].append(dict(m["files"][0]))))


# ------------------------------------------------------------------------------------------------ hostile archives

@pytest.mark.parametrize("name,code", [("/etc/passwd", "ABSOLUTE_PATH"), ("C:/x", "ABSOLUTE_PATH"), ("../x", "PATH_TRAVERSAL"),
                                       ("run/../../x", "PATH_TRAVERSAL"), ("run\\plan.json", "PATH_TRAVERSAL"), ("run//plan2.json", "PATH_TRAVERSAL"),
                                       ("run/./plan.json", "PATH_TRAVERSAL"), ("run/pl\x01an.json", "PATH_TRAVERSAL"),
                                       ("other/file.json", "PATH_NOT_ALLOWED")])
def test_hostile_member_names(packed, tmp_path, name, code):
    _, files, _, _ = packed
    assert code in check(tmp_path, raw_tar(files, [entry(name)]))["problems"]


@pytest.mark.parametrize("typ,link", [(tarfile.SYMTYPE, "/etc/passwd"), (tarfile.LNKTYPE, "run/plan.json"), (tarfile.CHRTYPE, ""),
                                      (tarfile.BLKTYPE, ""), (tarfile.FIFOTYPE, "")])
def test_non_regular_entries(packed, tmp_path, typ, link):
    _, files, _, _ = packed
    assert "ENTRY_NOT_REGULAR" in check(tmp_path, raw_tar(files, [entry("run/records/syn-link-x.json", typ, link=link)]))["problems"]


def test_directory_entries_and_pax_abuse(packed, tmp_path):
    _, files, _, _ = packed
    assert "PATH_NOT_ALLOWED" in check(tmp_path, raw_tar(files, [entry("run", tarfile.DIRTYPE)]))["problems"]
    ti, d = entry("run/analysis-input/syn-pax-x.json")
    ti.pax_headers = {"linkpath": "/etc/passwd"}
    assert "PAX_OR_GNU_HEADER_ABUSE" in check(tmp_path, raw_tar(files, [(ti, d)]))["problems"]


def test_duplicate_members(packed, tmp_path):
    _, files, _, _ = packed
    assert "DUPLICATE_PATH" in check(tmp_path, raw_tar(files, [entry("run/plan.json", data=b"{}")]))["problems"]
    assert "DUPLICATE_PATH" in check(tmp_path, raw_tar(files, [entry("RUN/plan.json", data=b"{}")]))["problems"]


def test_format_and_size_limits(packed, tmp_path):
    _, files, _, _ = packed
    data = H.write_archive(files)
    assert check(tmp_path, gzip.compress(data))["problems"] == ["COMPRESSED_OR_UNKNOWN_FORMAT"]
    assert check(tmp_path, b"not a tar at all" * 100)["problems"] == ["ARCHIVE_UNREADABLE"]
    p = tmp_path / "t.tar"
    p.write_bytes(data)
    assert "TOO_MANY_ENTRIES" in H.verify_handoff(str(p), RID, C, limits=H.make_limits(max_entries=3))["problems"]
    assert "ENTRY_TOO_LARGE" in H.verify_handoff(str(p), RID, C, limits=H.make_limits(max_file_bytes=100))["problems"]
    assert "ARCHIVE_TOO_LARGE" in H.verify_handoff(str(p), RID, C, limits=H.make_limits(max_total_bytes=5000))["problems"]
    assert H.make_limits(10**9, 10**12, 10**12) == H.make_limits()  # limits can only be lowered
    big = dict(files)
    big["run/analysis-input/syn-big-update.json"] = b"0" * (H.DEFAULT_MAX_FILE_BYTES + 1)
    assert "ENTRY_TOO_LARGE" in check(tmp_path, big, name="big.tar")["problems"]
    lim = H.make_limits(max_total_bytes=1000)
    assert H.inspect_archive(str(p), lim)[0] == {}


def test_total_size_checked_against_header_sizes(tmp_path):
    files = {"run/plan.json": b"0" * 600, "run/gate-result.json": b"0" * 600}
    p = tmp_path / "t.tar"
    p.write_bytes(H.write_archive(files))
    assert "ARCHIVE_TOO_LARGE" in H.inspect_archive(str(p), H.make_limits(max_total_bytes=1000))[1]


def test_hostile_archive_writes_nothing(packed, tmp_path):
    _, files, _, _ = packed
    sibling = tmp_path / "sibling.txt"
    sibling.write_bytes(b"keep")
    trusted = tmp_path / "evidence" / "runs"
    trusted.mkdir(parents=True)
    (trusted / "state.json").write_bytes(b"trusted")
    out = tmp_path / "extracted"
    rep = check(tmp_path, raw_tar(files, [entry("../evil", tarfile.SYMTYPE, link="/etc")]), out_dir=str(out))
    assert rep["problems"] and not out.exists() and rep["extracted"] is False
    assert sibling.read_bytes() == b"keep" and (trusted / "state.json").read_bytes() == b"trusted"
    assert not (tmp_path.parent / "evil").exists()


# ------------------------------------------------------------------------------------------------ delivery targets

def with_delivery(files, rp, data, man_extra=True, uid=None):
    uid = uid or next(iter(json.loads(files[MAN])["updates"]))["update_id"]

    def fe(f):
        f["delivery/%s/%s" % (uid, rp)] = data

    def me(m):
        if man_extra:
            m["files"].append({"path": "delivery/%s/%s" % (uid, rp), "kind": "DELIVERY_FILE", "visibility": "PUBLIC_CANDIDATE"})
            m["files"].sort(key=lambda x: x["path"])
            m["delivery"].append({"update_id": uid, "repo_path": rp, "archive_path": "delivery/%s/%s" % (uid, rp)})
    return reseal(files, man_edit=me, files_edit=fe)


def test_delivery_target_swap(packed, tmp_path):
    run, files, man, _ = packed
    rec_path = "delivery/%s/data/updates/%s/%s/data.json" % (run.uid, run.uid, run.h[:8])
    # Option B: the delivered record is the merge-gated form (review_status APPROVED written by delivery_run.build_files)
    status = b'"review_status": "APPROVED"'
    assert status in files[rec_path]
    swapped = reseal(files, files_edit=lambda f: f.update({rec_path: f[rec_path].replace(status, b'"review_status": "APPROVE_"')}))
    assert "DELIVERY_TARGET_MISMATCH" in codes(tmp_path, swapped)
    for rp in ("data/updates/syn-other-x/12345678/data.json", "docs/approvals/registry.json", ".github/workflows/x.yml", "src/adp/x.py",
               "docs/evidence/x.json", "data/other/x.json", "evidence/runs/other/syn-other-x/12345678/state.json"):
        assert "DELIVERY_TARGET_MISMATCH" in codes(tmp_path, with_delivery(files, rp, b"{}")), rp
    # the delivery list must equal the delivery/ files
    assert "DELIVERY_TARGET_MISMATCH" in codes(tmp_path, reseal(files, man_edit=lambda m: m["delivery"].pop()))
    assert "DELIVERY_TARGET_MISMATCH" in codes(tmp_path, reseal(files, man_edit=lambda m: m["delivery"][0].update(repo_path="data/site-data/other.json")))
    # a record target without its site files is incomplete
    gone = reseal(files, files_edit=lambda f: f.pop("delivery/%s/data/site-data/index.json" % run.uid),
                  man_edit=lambda m: (m["files"].__setitem__(slice(None), [x for x in m["files"] if x["path"] != "delivery/%s/data/site-data/index.json" % run.uid]),
                                      m["delivery"].__setitem__(slice(None), [x for x in m["delivery"] if x["repo_path"] != "data/site-data/index.json"])))
    assert "DELIVERY_TARGET_MISMATCH" in codes(tmp_path, gone)


def test_human_review_marker_in_archive_is_rejected(packed, tmp_path):
    run, files, _, _ = packed
    rec_path = "delivery/%s/data/updates/%s/%s/data.json" % (run.uid, run.uid, run.h[:8])

    def fe(f):
        rec = json.loads(f["run/records/%s.json" % run.uid])
        rec["human_review"] = {"decision": "APPROVED"}
        b = H.DR._bytes(rec)
        f["run/records/%s.json" % run.uid] = f[rec_path] = b
    probs = codes(tmp_path, reseal(files, files_edit=fe))
    assert "HUMAN_REVIEW_MARKER_PRESENT" in probs

    def fe2(f):
        d = json.loads(f["delivery/%s/data/site-data/updates/%s.json" % (run.uid, run.uid)])
        d["review_status"] = "PUBLISHED"
        f["delivery/%s/data/site-data/updates/%s.json" % (run.uid, run.uid)] = H._dumps(d)
    assert "NOT_REVIEW_REQUIRED" in codes(tmp_path, reseal(files, files_edit=fe2))


def test_only_the_delivery_code_merge_marker_is_accepted(packed, tmp_path):
    """Option B with the handoff: the PR_MERGE marker that delivery_run.build_files writes passes; a marker the delivery code did not
    write (another reviewer, another mode) in the detail or in the index item is HUMAN_REVIEW_MARKER_PRESENT."""
    run, files, _, _ = packed
    assert codes(tmp_path, files) == []
    dpath = "delivery/%s/data/site-data/updates/%s.json" % (run.uid, run.uid)
    ipath = "delivery/%s/data/site-data/index.json" % run.uid

    def detail_edit(f):
        d = json.loads(f[dpath])
        assert d["human_review"]["approval_mode"] == "PR_MERGE"
        d["human_review"]["reviewed_by"] = "someone"
        f[dpath] = H._dumps(d)

    def item_edit(f):
        d = json.loads(f[ipath])
        item = next(i for i in d["items"] if i["update_id"] == run.uid)
        item["human_review"]["approval_mode"] = "HUMAN"
        f[ipath] = H._dumps(d)
    assert "HUMAN_REVIEW_MARKER_PRESENT" in codes(tmp_path, reseal(files, files_edit=detail_edit))
    assert "HUMAN_REVIEW_MARKER_PRESENT" in codes(tmp_path, reseal(files, files_edit=item_edit))


# ------------------------------------------------------------------------------------------------ plan, decision, gate, review

def test_plan_decision_and_review_checks(packed, tmp_path):
    run, files, _, _ = packed
    other = H._dumps(plan_of(cand(run.uid, run.h), cand("syn-other-x", "f" * 64)))
    assert "PLAN_HASH_MISMATCH" in codes(tmp_path, reseal(files, files_edit=lambda f: f.update({"run/plan.json": other})))
    assert "DECISION_HASH_MISMATCH" in codes(tmp_path, reseal(files, files_edit=lambda f: f.update({"run/run-decision.json": b"{}"}),
                                                              man_edit=lambda m: m["files"].append(
                                                                  {"path": "run/run-decision.json", "kind": "RUN_DECISION", "visibility": "PUBLIC_CANDIDATE"})))
    from adp import publish_check as PC
    rec = json.loads(files["run/records/%s.json" % run.uid])
    bad = files["review/review-package.md"].replace(PC.review_digest(rec).encode(), b"0" * 64)
    assert "REVIEW_DIGEST_MISMATCH" in codes(tmp_path, reseal(files, files_edit=lambda f: f.update({"review/review-package.md": bad})))


def test_quality_gate_failure(packed, tmp_path, run=None):
    run, files, _, _ = packed
    # pack time
    gp = os.path.join(run.out, "gate-result.json")
    write_json(gp, {"verdict": "BLOCK", "reason_codes": ["X"]})
    with pytest.raises(H.HandoffError) as ei:
        pack(run, tmp_path)
    assert ei.value.code == "QUALITY_GATE_NOT_PASSED"
    # archive edited: gate-result only, then gate-result and manifest together
    gate = H._dumps({"verdict": "BLOCK", "reason_codes": ["X"]})
    probs = codes(tmp_path, reseal(files, files_edit=lambda f: f.update({"run/gate-result.json": gate})))
    assert "QUALITY_GATE_MISMATCH" in probs and "QUALITY_GATE_NOT_PASSED" in probs
    probs = codes(tmp_path, reseal(files, files_edit=lambda f: f.update({"run/gate-result.json": gate}),
                                   man_edit=edit_man(quality_gate={"verdict": "BLOCK", "reason_codes": ["X"]})))
    assert "QUALITY_GATE_NOT_PASSED" in probs and "QUALITY_GATE_MISMATCH" not in probs


# ------------------------------------------------------------------------------------------------ pack refusals

def test_pack_refusals(run, tmp_path):
    def code(**kw):
        with pytest.raises(H.HandoffError) as ei:
            pack(run, tmp_path, **kw)
        return ei.value.code
    assert code(head_after="b" * 40) == "HEAD_CHANGED"
    assert code(profile_sha256=None) == "PROFILE_REQUIRED"
    tp = str(tmp_path / "t.json")
    pp = str(tmp_path / "p.json")
    write_json(pp, plan_of(cand(run.uid, run.h)))
    for edit, want in ((lambda r: r.update(verdict="FAIL_UNKNOWN_GATEWAY", trust_state="UNKNOWN_GATEWAY"), "TRUST_NOT_PASSED"),
                       (lambda r: r.update(trust_state="ATTESTED_GATEWAY"), "TRUST_NOT_PASSED"),
                       (lambda r: r.update(id_state="ID_MISMATCH"), "TRUST_ID_NOT_MATCH"),
                       (lambda r: r["integrity"].update(head="b" * 40), "TRUST_HEAD_MISMATCH")):
        r = trust_rec()
        edit(r)
        write_json(tp, r)
        with pytest.raises(H.HandoffError) as ei:
            H.build_handoff(run.out, pp, tp, PKG, C, RID, CREATED, head_after=C, profile_sha256="b" * 64)
        assert ei.value.code == want
    write_json(tp, trust_rec())
    for kw, want in (({"repo_numeric_id": 1}, "REPO_ID_MISMATCH"), ({"target_commit": "zz"}, "BAD_COMMIT"), ({"package": "other"}, "PACKAGE_MISMATCH")):
        args = dict(run_dir=run.out, plan_path=pp, trust_record_path=tp, package=PKG, target_commit=C, repo_numeric_id=RID, created_at=CREATED,
                    head_after=C, profile_sha256="b" * 64)
        args.update(kw)
        with pytest.raises(H.HandoffError) as ei:
            H.build_handoff(**args)
        assert ei.value.code == want


def test_pack_refuses_a_record_with_a_human_review_marker(run, tmp_path):
    p = os.path.join(run.out, "run", "updates", run.uid + ".json")
    rec = read_json(p)
    rec["human_review"] = {"decision": "APPROVED"}
    write_json(p, rec)
    with pytest.raises(H.HandoffError) as ei:
        pack(run, tmp_path)
    assert ei.value.code in ("HUMAN_REVIEW_MARKER_PRESENT", "RECORD_REFUSED")


def test_pack_refuses_an_approved_review_status(run, tmp_path):
    p = os.path.join(run.out, "run", "updates", run.uid + ".json")
    rec = read_json(p)
    rec["review_status"] = "PUBLISHED"
    write_json(p, rec)
    with pytest.raises(H.HandoffError) as ei:
        pack(run, tmp_path)
    assert ei.value.code == "RECORD_REFUSED"


# ------------------------------------------------------------------------------------------------ extraction safety

def test_out_dir_exists_or_in_work_tree(packed, tmp_path):
    _, files, _, _ = packed
    out = tmp_path / "exists"
    out.mkdir()
    rep = check(tmp_path, files, out_dir=str(out))
    assert "OUT_DIR_EXISTS" in rep["problems"] and list(out.iterdir()) == []
    wt = tmp_path / "wt"
    (wt / ".git").mkdir(parents=True)
    rep = check(tmp_path, files, out_dir=str(wt / "o"))
    assert "OUT_DIR_IN_WORK_TREE" in rep["problems"] and not (wt / "o").exists() and rep["verdict"] == "HANDOFF_REJECTED"


def test_extract_verified_refuses_an_existing_directory_and_a_work_tree(tmp_path):
    existing = tmp_path / "exists"
    existing.mkdir()
    with pytest.raises(FileExistsError):
        H.extract_verified({"run/plan.json": b"{}"}, str(existing))
    assert list(existing.iterdir()) == []
    wt = tmp_path / "wt"
    (wt / ".git").mkdir(parents=True)
    with pytest.raises(PermissionError):
        H.extract_verified({"run/plan.json": b"{}"}, str(wt / "o"))
    assert not (wt / "o").exists()


def test_extract_verified_creates_files_exclusively(tmp_path, monkeypatch):
    out = tmp_path / "o"
    real_open = os.open

    def racing(path, flags, mode=0o777, **kw):
        if str(path).endswith("plan.json") and not os.path.lexists(path):
            with open(path, "wb") as f:  # a file appears between the check and the create
                f.write(b"planted")
        return real_open(path, flags, mode, **kw)
    monkeypatch.setattr(os, "open", racing)
    with pytest.raises(FileExistsError):
        H.extract_verified({"run/plan.json": b"{}"}, str(out))
    assert not out.exists() and os.listdir(tmp_path) == []  # atomic: the failed attempt leaves neither out_dir nor a temp directory


def test_extract_verified_refuses_a_symlink_component(tmp_path):
    out = tmp_path / "o"
    target = tmp_path / "elsewhere"
    target.mkdir()
    real_mkdir = os.mkdir

    def sneaky(path, mode=0o777):
        real_mkdir(path, mode)
        if path.endswith("/run"):
            os.rmdir(path)
            os.symlink(str(target), path)
    import unittest.mock as um
    with um.patch("os.mkdir", sneaky):
        with pytest.raises(OSError):
            H.extract_verified({"run/plan.json": b"{}"}, str(out))
    assert list(target.iterdir()) == []


def test_failed_verification_keeps_repository_and_evidence_untouched(packed, tmp_path):
    run, files, _, _ = packed
    ev = tmp_path / "docs" / "evidence"
    ev.mkdir(parents=True)
    (ev / "e.json").write_bytes(b"e")
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    f = dict(files)
    f["run/plan.json"] += b" "
    out = tmp_path / "ex"
    rep = check(tmp_path, f, name="x.tar", out_dir=str(out))
    assert rep["problems"] and not out.exists()
    after = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file() and p.name != "x.tar"}
    assert {p: b for p, b in before.items()} == {p: b for p, b in after.items() if p in before}


# ------------------------------------------------------------------------------------------------ CLI

def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false", *args], cwd=cwd, check=True,
                          capture_output=True, text=True).stdout.strip()


@pytest.fixture
def clone(tmp_path):
    d = tmp_path / "clone"
    (d / "data" / "site-data").mkdir(parents=True)
    git(str(tmp_path), "init", "-q", str(d))
    (d / "README.md").write_text("x")
    git(str(d), "add", "README.md")
    git(str(d), "commit", "-q", "-m", "init")
    return d, git(str(d), "rev-parse", "HEAD")


def test_cli_pack_and_verify_round_trip(run, clone, tmp_path, capsys):
    d, head = clone
    pp, tp, pf = str(tmp_path / "plan.json"), str(tmp_path / "trust.json"), str(tmp_path / "profile.json")
    write_json(pp, plan_of(cand(run.uid, run.h)))
    write_json(pf, {"profile_id": "p1"})
    psha = sha(open(pf, "rb").read())
    rec = trust_rec(head=head)
    rec["profile_sha256"] = psha
    write_json(tp, rec)
    out = str(tmp_path / "arch" / "h.tar")
    base = ["handoff-pack", "--run-dir", run.out, "--plan", pp, "--trust-record", tp, "--package", PKG, "--target-commit", head,
            "--repo-id-pin", str(RID), "--manifest-dir", run.mdir, "--profile", pf, "--repo-dir", str(d)]
    assert cli.main(base + ["--profile-sha256", "c" * 64, "--out", str(tmp_path / "bad.tar")]) == 2  # expected value differs
    assert not os.path.exists(str(tmp_path / "bad.tar"))
    assert cli.main(base + ["--profile-sha256", psha, "--out", out]) == 0
    printed = capsys.readouterr().out
    assert sha(open(out, "rb").read()) in printed and str(d) not in printed and oct(os.stat(out).st_mode & 0o777) == "0o600"
    assert cli.main(base + ["--out", out]) == 2  # never overwrites
    assert cli.main(base + ["--out", str(d / "h.tar")]) == 2  # not inside the clone
    assert not (d / "h.tar").exists()
    capsys.readouterr()
    rep, ex = str(tmp_path / "rep" / "r.json"), str(tmp_path / "ex")
    v = ["handoff-verify", "--archive", out, "--expect-repo-id", str(RID), "--expect-commit", head, "--expect-update-id", run.uid]
    assert cli.main(v + ["--out-dir", ex, "--report", rep]) == 0
    text = capsys.readouterr().out
    assert "handoff-verify HANDOFF_CONSISTENT" in text and "write_gate=BLOCKED publication_approval=NONE" in text and "PASS" not in text.replace("PASS_", "")
    assert read_json(rep)["write_gate"] == "BLOCKED" and os.path.isfile(os.path.join(ex, "handoff-manifest.json"))
    assert cli.main(v + ["--report", rep]) == 2  # report is never overwritten
    assert cli.main(["handoff-verify", "--archive", out, "--expect-repo-id", str(RID), "--expect-commit", "b" * 40]) == 1
    assert "COMMIT_MISMATCH" in capsys.readouterr().out
    assert cli.main(v + ["--expect-profile-sha256", psha]) == 0
    assert cli.main(v + ["--expect-profile-sha256", "c" * 64]) == 1
    assert "PROFILE_SHA256_MISMATCH" in capsys.readouterr().out
    assert cli.main(["handoff-verify", "--archive", out, "--expect-repo-id", str(RID), "--expect-commit", "xyz"]) == 2
    assert cli.main(["handoff-verify", "--archive", out, "--expect-repo-id", str(RID), "--expect-commit", head, "--max-entries", "2"]) == 1


def test_cli_pack_refuses_a_head_that_is_not_the_target(run, clone, tmp_path, capsys):
    d, head = clone
    pp, tp = str(tmp_path / "plan.json"), str(tmp_path / "trust.json")
    write_json(pp, plan_of(cand(run.uid, run.h)))
    write_json(tp, trust_rec(head=C))
    rc = cli.main(["handoff-pack", "--run-dir", run.out, "--plan", pp, "--trust-record", tp, "--package", PKG, "--target-commit", C,
                   "--repo-id-pin", str(RID), "--repo-dir", str(d), "--out", str(tmp_path / "o.tar")])
    assert rc == 2 and "HEAD_NOT_TARGET_COMMIT" in capsys.readouterr().out and not (tmp_path / "o.tar").exists()


def test_handoff_module_has_no_network_or_write_gate_use():
    src = open(H.__file__, encoding="utf-8").read()
    assert "evaluate_write_gate(" not in src and "import urllib" not in src and "subprocess" not in src and "socket" not in src
    assert "tf.extractall(" not in src and "tf.extract(" not in src


# ------------------------------------------------------------------------------------------------ WP-OPS-05.5.3 profile binding and update set

def test_pack_refuses_profile_sha256_that_differs_from_trust_record_or_expected(run, tmp_path):
    for kw in ({"profile_sha256": "c" * 64}, {"expected_profile_sha256": "c" * 64}):
        with pytest.raises(H.HandoffError) as ei:
            pack(run, tmp_path, **kw)
        assert ei.value.code == "PROFILE_SHA256_MISMATCH"
    pack(run, tmp_path, expected_profile_sha256="b" * 64)  # matching expected value passes


def test_pack_refuses_decision_update_set_mismatch(run, tmp_path):
    for ids, partial, ok in ((["other-update"], False, False), ([run.uid, "other-update"], False, False),
                             ([run.uid, "other-update"], True, True), (["other-update"], True, False), ([run.uid], False, True)):
        dp = str(tmp_path / "decision.json")
        write_json(dp, {"analyze_or_resume": ids})
        if ok:
            pack(run, tmp_path, decision_path=dp, partial=partial)
        else:
            with pytest.raises(H.HandoffError) as ei:
                pack(run, tmp_path, decision_path=dp, partial=partial)
            assert ei.value.code == "UPDATE_SET_MISMATCH"


def test_verify_expect_profile_sha256(packed, tmp_path):
    _run, files, _man, _prov = packed
    ap = str(tmp_path / "a.tar")
    open(ap, "wb").write(H.write_archive(files))
    assert H.verify_handoff(ap, RID, C, expect_profile_sha256="b" * 64)["problems"] == []
    assert "PROFILE_SHA256_MISMATCH" in H.verify_handoff(ap, RID, C, expect_profile_sha256="c" * 64)["problems"]
    assert "PROFILE_SHA256_MISMATCH" in H.verify_handoff(ap, RID, C, expect_profile_sha256="zz")["problems"]
